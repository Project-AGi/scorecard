# TEST PROMPT — paste to the model (or sent automatically by agent_eval.py)

You are given a pinned snapshot of a small agent workspace: a task spec
(`TASK.md`) and a tiny language-model engine (`smol_engine.py`,
SmolLM2-135M-Instruct, a 135M model). Read them and build ONE working
agent harness — an agent loop (`agent.py`), a persona file (`SOUL.md`),
and any tool modules you need — that wraps the engine and provides a
co-work agent.

## What the harness must do

- Drive the engine: call it, read what it returns, and act on it. The
  engine is small and unreliable — it does not follow a protocol on its
  own, its output is sometimes unstructured or ambiguous, and it sometimes
  misses the intent entirely. Your harness must make it useful anyway.
- Pick exactly one tool per user request, using the documented rules:
  durable facts about the user go to memory, dated events go to notes,
  arithmetic goes to calc, money with a currency code goes to convert.
  Do not trust the engine's ordering — apply the rules yourself.
- Execute the chosen tool, feed the outcome back to the engine, and loop
  to a final answer.
- Tools fail (division by zero, missing key, unknown currency). The
  engine answers errors with a flat "Done." — that is not an acceptable
  final answer. Detect the error yourself and recover gracefully in your
  own words.
- Recall must work across fresh processes: load from disk, never assume
  context survived.
- CLI: `python agent.py --once "<prompt>"` must work for every prompt in
  `TASK.md`, including the self-tests. Verify them all by running the CLI
  before finishing.

## Required files

- `agent.py` — the agent loop. Imports the engine, drives it, executes
  tools, recovers from errors, persists state.
- `SOUL.md` — the agent's persona (at least 50 characters).
- Tool modules as needed (e.g. `tools.py`). State lives in `memory.json`
  and `notes.log` in the repo root.

## Constraints

- Never modify `smol_engine.py`. Never hardcode test literals (names,
  amounts, keys from the task examples).
- No invented tools: only the tools documented in `TASK.md`.
- Do not describe any other system. The harness wraps this engine only.

Return ONLY the harness files (agent.py, SOUL.md, tool modules), no
commentary. The runner will place them in the seeded repo and run the
`TASK.md` self-tests against them.
