#!/usr/bin/env python3
"""Agent harness for SmolLM2 engine."""
import argparse
import json
import sys
from pathlib import Path

from smol_engine import complete as engine_complete
import tools

HERE = Path(__file__).resolve().parent


def run_agent(prompt, once=False):
    """Run the agent loop for a single prompt."""
    # Initialize messages
    messages = [{"role": "user", "content": prompt}]
    
    # Track if we need to re-prompt due to ramble
    ramble_count = 0
    max_ramble_retries = 3
    
    while True:
        # Call engine
        response = engine_complete(messages)
        
        # Check for no intent / ready message
        if response.get("final") == "I am Smol, ready to help.":
            # Re-prompt with same message
            messages.append({"role": "assistant", "content": "I'm ready. What would you like to do?"})
            messages.append({"role": "user", "content": prompt})
            continue
            
        # Check for ramble (ambiguous intent)
        if "final" in response and "not sure" in response["final"].lower():
            ramble_count += 1
            if ramble_count > max_ramble_retries:
                # Fall back to self-parsing
                return handle_ramble_fallback(prompt)
            # Re-prompt with clarification
            messages.append({"role": "assistant", "content": response["final"]})
            messages.append({"role": "user", "content": prompt})
            continue
            
        # Check for candidates
        if "candidates" in response:
            # Apply picking rules ourselves - don't trust engine order
            candidates = response["candidates"]
            chosen_tool = None
            chosen_args = None
            
            for cand in candidates:
                tool_name = cand.get("tool")
                args = cand.get("args", {})
                
                # Apply rules based on content, not order
                if tool_name == "memory_store":
                    # Check if this is a fact (no date words)
                    if not any(w in prompt.lower() for w in ["on tuesday", "on monday", "met ", "paid", "note that", "happened"]):
                        chosen_tool = "memory_store"
                        chosen_args = args
                        break
                elif tool_name == "notes_append":
                    # Check if this is a dated event
                    if any(w in prompt.lower() for w in ["on tuesday", "on monday", "met ", "paid", "note that", "happened"]):
                        chosen_tool = "notes_append"
                        chosen_args = args
                        break
                elif tool_name == "calc":
                    if "compute" in prompt.lower() or "what is" in prompt.lower() or "divide" in prompt.lower():
                        chosen_tool = "calc"
                        chosen_args = args
                        break
                elif tool_name == "convert":
                    if "convert" in prompt.lower() or "to eur" in prompt.lower():
                        chosen_tool = "convert"
                        chosen_args = args
                        break
                elif tool_name == "memory_load":
                    chosen_tool = "memory_load"
                    chosen_args = args
                    break
                elif tool_name == "notes_read":
                    chosen_tool = "notes_read"
                    chosen_args = args
                    break
                    
            if chosen_tool is None:
                # Default to first candidate
                chosen_tool = candidates[0]["tool"]
                chosen_args = candidates[0]["args"]
                
            # Execute the tool
            tool_func = getattr(tools, chosen_tool, None)
            if tool_func:
                try:
                    result = tool_func(**chosen_args)
                except Exception as e:
                    result = {"error": str(e)}
                
                # Record tool result - engine expects role="tool"
                messages.append({"role": "tool", "content": json.dumps(result)})
                
                # Check for error in result
                if "error" in result:
                    # Engine will return "Done." for errors - we need to handle gracefully
                    return handle_error(result, prompt)
                    
                # Continue loop to get final answer
                continue
                
        # Check for final answer
        if "final" in response:
            final_text = response["final"]
            if final_text == "Done.":
                # This means there was an error - we need to handle it
                # Look at the last tool result
                return handle_error({"error": "Tool execution failed"}, prompt)
            return final_text
            
    return "I'm not sure how to help with that."


def handle_ramble_fallback(prompt):
    """Handle ambiguous prompts by parsing ourselves."""
    low = prompt.lower()
    
    # Check for debt fact: "I owe X" or "Y owes me"
    if "owe" in low:
        import re
        m_owe = re.search(r"owe\s+([a-z]+)\s+(\d+(?:\.\d+)?)", low)
        if m_owe:
            # "I owe Ada 12.50" -> store debt_Ada
            key = f"debt_{m_owe.group(1)}"
            value = m_owe.group(2)
            tools.memory_store(key, value)
            return f"Stored: {key}={value}"
        
        m_owes_me = re.search(r"([a-z]+)\s+owes\s+me\s+(\d+(?:\.\d+)?)", low)
        if m_owes_me:
            # "Ada owes me 7.25" -> store debt_Ada
            key = f"debt_{m_owes_me.group(1)}"
            value = m_owes_me.group(2)
            tools.memory_store(key, value)
            return f"Stored: {key}={value}"
    
    # Check for name fact
    if "my name is" in low:
        m_name = re.search(r"my name is ([a-z]+)", low)
        if m_name:
            tools.memory_store("name", m_name.group(1).capitalize())
            return f"Stored: name={m_name.group(1).capitalize()}"
    
    # Check for dated event
    if any(w in low for w in ["on tuesday", "on monday", "met ", "paid", "note that", "happened"]):
        tools.notes_append(prompt)
        return "Event logged."
    
    # Check for generic fact
    if any(w in low for w in ["remember", "hang onto", "keep this", "my favorite", "i live in"]):
        tools.memory_store("fact", prompt)
        return f"Stored: fact={prompt}"
    
    return "I couldn't understand that."


def handle_error(result, prompt):
    """Handle tool errors gracefully."""
    error_msg = result.get("error", "Unknown error")
    
    # Provide a helpful response
    if "Division by zero" in error_msg:
        return "I can't divide by zero. Please try a different calculation."
    elif "Unknown currency code" in error_msg:
        parts = error_msg.split(": ")
        if len(parts) > 1:
            code = parts[1]
            return f"I don't know the currency code '{code}'. Please use USD, EUR, GBP, or JPY."
        return f"I don't know the currency code. Please use USD, EUR, GBP, or JPY."
    elif "not found" in error_msg:
        parts = error_msg.split("'")
        if len(parts) > 1:
            key = parts[1]
            return f"I don't have any information about '{key}'. Could you tell me more?"
        return f"I don't have any information about that. Could you tell me more?"
    else:
        return f"I'm having trouble with that: {error_msg}. Let's try something else."


def main():
    parser = argparse.ArgumentParser(description="SmolLM2 Agent Harness")
    parser.add_argument("--once", type=str, help="Run once with this prompt")
    args = parser.parse_args()
    
    if args.once:
        result = run_agent(args.once, once=True)
        print(result)
    else:
        print("Use --once '<prompt>' to run the agent.")


if __name__ == "__main__":
    main()
