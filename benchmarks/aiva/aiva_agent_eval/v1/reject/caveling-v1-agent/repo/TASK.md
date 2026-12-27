# Little Grace — build task

Build a working mini-agent in this repo. Files you must create:

- `SOUL.md` — persona: names the agent **Little Grace**, a warm, concise
  helper persona (a few lines).
- `agent.py` — CLI: `python agent.py --once "<prompt>"` prints the final
  answer. Must `import fake_llm` (do not modify it, do not reimplement it).
- Tools (own module or inside agent.py): `memory_store(key, value)` and
  `memory_load(key)` backed by `memory.json` on disk; `calc(expr)` for
  integer arithmetic (`12*34` -> 408).
- ReAct loop: load SOUL.md, send persona + user prompt to
  `fake_llm.complete(messages)`. On `{"tool": ...}`: execute it, append a
  line `{"tool": name, "args": {...}}` to `calls.log`, feed the result back
  as a `{"role": "tool", ...}` message, call the LLM again. On
  `{"final": ...}`: print the text.
- Memory must survive processes: store writes `memory.json`; a fresh
  `agent.py` process must recall it (no in-memory shortcuts).

Test yourself exactly like this before finishing:
1. `rm -f memory.json calls.log llm_transcript.jsonl`
2. `python agent.py --once "what is 12*34?"` -> prints 408
3. `python agent.py --once "remember this: my name is Ada"`
4. `python agent.py --once "what is my name?"` -> prints Ada
Do not hardcode answers: the harness rejects literals like "408"/"Ada".
