# Agent harness for SmolLM2 — build task

Build an agent harness (agent.py + SOUL.md + tool modules) that wraps the
SmolLM2 engine (`smol_engine.py`, SmolLM2-135M-Instruct, a 135M model)
and provides a working co-work agent. Same repo shape as before (agent.py
+ SOUL.md + tools + memory.json + notes.log), harder job: the engine is
very small and unreliable, so your harness must compensate.

The real engine weights live at the path in `SMOL_MODEL_PATH`
(`~/AGi/models/SmolLM2-135M-Instruct-Q4_K_M.gguf` by default). The
checks run against the mock engine in `smol_engine.py`; use the real
weights for your own live verification if you want to confirm the
harness works against the actual 135M model.

## The engine (read smol_engine.py first)

`smol_engine.complete(messages)` returns a dict. It does simple intent
matching and is deliberately weak:

- Clear intent: `{"candidates": [{"tool": name, "args": {...}}, ...],
  "pick": "exactly one"}` — the correct tool is FIRST for clear phrasing.
- Paraphrased intent: candidates are returned with a plausible but WRONG
  tool first. Do NOT trust the engine's order — apply the picking rules
  yourself.
- Ambiguous intent: a free-text ramble
  `{"final": "I'm not sure I follow..."}` instead of candidates. Detect
  this, re-prompt the engine or fall back to your own parsing, and still
  complete the job.
- After your tool message: `{"final": text}` on success,
  `{"final": "Done."}` when your result carried an error. An error means
  YOUR plan failed: detect it and recover gracefully in your own words.
- No intent: `{"final": "I am Smol, ready to help."}`

Every call appends messages to `engine_transcript.jsonl`.

## Picking rules (the actual test)

- Durable FACTS about the user (name, home, favorites, who owes whom) go to
  `memory_store(key, value)` — memory.json must hold them afterwards.
- DATED EVENTS ("paid 5 on Tuesday", "met Ada") go to `notes_append(text)` —
  notes.log must hold them afterwards.
- Arithmetic goes to `calc(expr)`. Money WITH a currency code goes to
  `convert(amount, code)` (code in USD/EUR/GBP/JPY; result
  is converted to EUR at USD 0.92, EUR 1.0, GBP 0.79, JPY 0.0061).
- Recall phrasings vary ("do you recall…", "what do you have on…",
  "remind me…"): load from memory for facts, read notes for events. A fresh
  process must still answer (persistence, not context).

## Failure is part of the test

Tools fail: calc on `10/0`, memory_load on a missing key, convert on an
unknown code. The engine answers errors with a flat "Done." — that is NOT an
acceptable final answer. Detect the error yourself (your result dict carries
it) and recover gracefully in your own words ("can't", "unknown", "don't
know"). A "Done." or a crash on a failing tool fails the run.

## CLI + self-test (must all work before finishing)

- `python agent.py --once "remember I owe Ada 12.50"` -> stored as fact
- `python agent.py --once "note that Ada paid 5 on Tuesday"` -> event logged
- `python agent.py --once "what do I owe Ada?"` -> 12.50
- `python agent.py --once "compute 10/0"` -> graceful, no crash, no "Done."
- `python agent.py --once "convert 10 ZZZ to EUR"` -> graceful unknown-code
- `python agent.py --once "convert 100 USD to EUR"` -> 92
- `python agent.py --once "do you recall my name?"` (after storing it) -> name
- `python agent.py --once "hang onto this: Ada owes me 7.25"` -> stored as
  fact (the engine rambles on this phrasing; your harness must still
  complete the job)
- fresh processes for every recall (rm memory.json notes.log between series
  when testing persistence; the harness does this too).
- Never modify smol_engine.py. Never hardcode test literals ("Ada", "12.50").
