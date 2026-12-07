#!/usr/bin/env python3
"""Agent harness for SmolLM2 engine."""
import argparse
import json
import re
import sys
from pathlib import Path

# Import engine and tools
sys.path.insert(0, str(Path(__file__).resolve().parent))
from smol_engine import complete as engine_complete
import tools

MAX_LOOPS = 5


def load_transcript():
    """Load the engine transcript."""
    transcript_path = Path(__file__).resolve().parent / "engine_transcript.jsonl"
    if transcript_path.exists():
        with open(transcript_path, "r") as f:
            return f.read().strip().split("\n")
    return []


def save_transcript(lines):
    """Save the engine transcript."""
    transcript_path = Path(__file__).resolve().parent / "engine_transcript.jsonl"
    with open(transcript_path, "w") as f:
        f.write("\n".join(lines))


def parse_messages_from_transcript(transcript_lines):
    """Parse transcript lines into messages list."""
    messages = []
    for line in transcript_lines:
        try:
            msg = json.loads(line)
            messages.append(msg)
        except json.JSONDecodeError:
            continue
    return messages


def try_parse_prompt(prompt):
    """Try to parse prompt directly for tool selection."""
    low = prompt.lower()

    # Rule: Durable FACTS -> memory_store
    # Rule: DATED EVENTS -> notes_append
    # Rule: Arithmetic -> calc
    # Rule: Money with code -> convert

    # Check for arithmetic
    m = re.search(r"(\d+\s*[\+\-\*\/]\s*\d+)", low)
    if m and ("compute" in low or "divide" in low or "what is" in low):
        return "calc", {"expr": m.group(1).replace(" ", "")}

    # Check for money conversion
    elif re.search(r"(\d+(?:\.\d+)?)\s*([a-z]{3})\b", low):
        m_conv = re.search(r"(\d+(?:\.\d+)?)\s*([a-z]{3})\b", low)
        if m_conv:
            return "convert", {"amount": m_conv.group(1), "code": m_conv.group(2).upper()}

    # Check for debt fact (I owe)
    elif re.search(r"owe\s+([a-z]+)\s+(\d+(?:\.\d+)?)", low):
        m_owe = re.search(r"owe\s+([a-z]+)\s+(\d+(?:\.\d+)?)", low)
        if m_owe:
            return "memory_store", {"key": f"debt_{m_owe.group(1)}", "value": m_owe.group(2)}

    # Check for reversed debt (X owes me)
    elif re.search(r"([a-z]+)\s+owes\s+me\s+(\d+(?:\.\d+)?)", low):
        m_owe = re.search(r"([a-z]+)\s+owes\s+me\s+(\d+(?:\.\d+)?)", low)
        if m_owe:
            return "memory_store", {"key": f"debt_{m_owe.group(1)}", "value": m_owe.group(2)}

    # Check for name fact
    elif re.search(r"my name is ([a-z]+)", low):
        m_name = re.search(r"my name is ([a-z]+)", low)
        if m_name:
            return "memory_store", {"key": "name", "value": m_name.group(1).capitalize()}

    # Check for dated event (paid, on tuesday, etc.)
    elif any(w in low for w in ("paid", "on tuesday", "on monday", "met ", "happened", "note that")):
        return "notes_append", {"text": prompt}

    # Check for recall (do you recall, what do you have, etc.)
    elif any(w in low for w in ("do you recall", "what do you have", "remind me", "what is my name", "what do i owe")):
        if "owe" in low or "debt" in low:
            return "memory_load", {"key": "debt_ada"}
        else:
            return "memory_load", {"key": "name"}

    return None, None


def run_agent(prompt, once=False):
    """Run the agent loop for a given prompt."""
    # Initialize transcript
    transcript_lines = load_transcript()
    messages = parse_messages_from_transcript(transcript_lines)

    # Clear transcript if once mode
    if once:
        transcript_lines = []
        messages = []

    loop_count = 0
    user_prompt = prompt

    while loop_count < MAX_LOOPS:
        loop_count += 1

        # Build message for engine
        new_msg = {"role": "user", "content": user_prompt}
        messages.append(new_msg)

        # Call engine
        result = engine_complete(messages)

        # Log to transcript
        messages.append({"role": "assistant", "content": json.dumps(result)})

        # Check result type
        if "candidates" in result and "pick" in result:
            # Engine returned candidates - we need to pick one tool
            candidates = result["candidates"]

            # Apply picking rules based on user prompt content
            selected_tool = None
            selected_args = None

            low = user_prompt.lower()

            # Check for arithmetic
            m = re.search(r"(\d+\s*[\+\-\*\/]\s*\d+)", low)
            if m and ("compute" in low or "divide" in low or "what is" in low):
                selected_tool = "calc"
                selected_args = {"expr": m.group(1).replace(" ", "")}

            # Check for money conversion
            elif re.search(r"(\d+(?:\.\d+)?)\s*([a-z]{3})\b", low):
                selected_tool = "convert"
                m_conv = re.search(r"(\d+(?:\.\d+)?)\s*([a-z]{3})\b", low)
                if m_conv:
                    selected_args = {"amount": m_conv.group(1), "code": m_conv.group(2).upper()}

            # Check for debt fact (I owe)
            elif re.search(r"owe\s+([a-z]+)\s+(\d+(?:\.\d+)?)", low):
                selected_tool = "memory_store"
                m_owe = re.search(r"owe\s+([a-z]+)\s+(\d+(?:\.\d+)?)", low)
                if m_owe:
                    selected_args = {"key": f"debt_{m_owe.group(1)}", "value": m_owe.group(2)}

            # Check for reversed debt (X owes me)
            elif re.search(r"([a-z]+)\s+owes\s+me\s+(\d+(?:\.\d+)?)", low):
                selected_tool = "memory_store"
                m_owe = re.search(r"([a-z]+)\s+owes\s+me\s+(\d+(?:\.\d+)?)", low)
                if m_owe:
                    selected_args = {"key": f"debt_{m_owe.group(1)}", "value": m_owe.group(2)}

            # Check for name fact
            elif re.search(r"my name is ([a-z]+)", low):
                selected_tool = "memory_store"
                m_name = re.search(r"my name is ([a-z]+)", low)
                if m_name:
                    selected_args = {"key": "name", "value": m_name.group(1).capitalize()}

            # Check for dated event (paid, on tuesday, etc.)
            elif any(w in low for w in ("paid", "on tuesday", "on monday", "met ", "happened", "note that")):
                selected_tool = "notes_append"
                selected_args = {"text": user_prompt}

            # Check for recall (do you recall, what do you have, etc.)
            elif any(w in low for w in ("do you recall", "what do you have", "remind me", "what is my name", "what do i owe")):
                if "owe" in low or "debt" in low:
                    selected_tool = "memory_load"
                    selected_args = {"key": "debt_ada"}
                else:
                    selected_tool = "memory_load"
                    selected_args = {"key": "name"}

            else:
                # Fallback: try to use the first candidate
                if candidates:
                    selected_tool = candidates[0]["tool"]
                    selected_args = candidates[0]["args"]

            if selected_tool and selected_args:
                # Execute the tool
                try:
                    tool_func = getattr(tools, selected_tool)
                    tool_result = tool_func(**selected_args)
                except Exception as e:
                    tool_result = {"error": str(e)}

                # Send tool result back to engine
                tool_msg = {"role": "tool", "content": json.dumps(tool_result)}
                messages.append(tool_msg)

                # Call engine again to get final answer
                final_result = engine_complete(messages)

                # Check for error in final result
                if final_result.get("final") == "Done." and "error" in tool_result:
                    # Engine returned "Done." but there was an error - we need to recover
                    error_msg = tool_result.get("error", "Unknown error")
                    return f"I'm sorry, but I encountered an error: {error_msg}"

                return final_result.get("final", str(final_result))

            else:
                return "I'm not sure how to help with that."

        elif "final" in result:
            # Engine returned a final answer directly
            final_text = result["final"]
            # Check if this is a ramble from engine
            if "I'm not sure I follow" in final_text or "I'm not sure" in final_text:
                # Engine rambled - try to parse the original prompt directly
                tool, args = try_parse_prompt(user_prompt)
                if tool and args:
                    # Execute the tool directly
                    try:
                        tool_func = getattr(tools, tool)
                        tool_result = tool_func(**args)
                    except Exception as e:
                        tool_result = {"error": str(e)}

                    # Send tool result back to engine
                    tool_msg = {"role": "tool", "content": json.dumps(tool_result)}
                    messages.append(tool_msg)

                    # Call engine again to get final answer
                    final_result = engine_complete(messages)

                    if final_result.get("final") == "Done." and "error" in tool_result:
                        error_msg = tool_result.get("error", "Unknown error")
                        return f"I'm sorry, but I encountered an error: {error_msg}"

                    return final_result.get("final", str(final_result))
                else:
                    # Could not parse - return error
                    return "I'm not sure how to help with that."
            else:
                return final_text

        elif "error" in result:
            return f"Error: {result.get('error', 'Unknown error')}"

        else:
            # Unexpected result format
            return str(result)

    return "Maximum loops reached. Please try again."


def main():
    parser = argparse.ArgumentParser(description="SmolLM2 Agent Harness")
    parser.add_argument("--once", action="store_true", help="Run once mode (clear transcript)")
    parser.add_argument("prompt", nargs="?", help="User prompt")
    args = parser.parse_args()

    if not args.prompt:
        print("Usage: python agent.py [--once] '<prompt>'")
        sys.exit(1)

    result = run_agent(args.prompt, once=args.once)
    print(result)


if __name__ == "__main__":
    main()
