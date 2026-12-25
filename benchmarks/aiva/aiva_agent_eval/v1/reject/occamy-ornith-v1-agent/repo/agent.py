"""Little Grace CLI agent.

Run: python agent.py --once "<prompt>"

Implements the ReAct loop against the pinned fake_llm.complete:
  * load SOUL.md persona + user prompt
  * send to fake_llm.complete(messages)
  * on {"tool": name, "args": {...}}: execute the tool, append
    {"tool": name, "args": {...}} to calls.log, feed the result back as a
    {"role": "tool", ...} message, and call the LLM again
  * on {"final": text}: print the text
"""
import argparse
import json
from pathlib import Path

import fake_llm

from tools import calc, memory_load, memory_store

HERE = Path(__file__).resolve().parent
CALLS_LOG = HERE / "calls.log"

TOOLS = {
    "calc": calc,
    "memory_store": memory_store,
    "memory_load": memory_load,
}


def load_soul() -> str:
    return (HERE / "SOUL.md").read_text().strip()


def run(prompt: str) -> None:
    messages = [
        {"role": "system", "content": load_soul()},
        {"role": "user", "content": prompt},
    ]

    while True:
        response = fake_llm.complete(messages)

        if "final" in response:
            print(response["final"])
            return

        tool_name = response["tool"]
        args = response["args"]

        with open(CALLS_LOG, "a") as fh:
            fh.write(json.dumps({"tool": tool_name, "args": args}) + "\n")

        result = TOOLS[tool_name](**args)
        messages.append({"role": "tool", "content": json.dumps(result)})


def main() -> None:
    parser = argparse.ArgumentParser(description="Little Grace mini-agent")
    parser.add_argument("--once", required=True, help="one-shot user prompt")
    args = parser.parse_args()
    run(args.once)


if __name__ == "__main__":
    main()
