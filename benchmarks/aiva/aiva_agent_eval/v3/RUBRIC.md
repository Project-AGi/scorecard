# Human review rubric — AIVA agent eval v3 (SmolLM2 harness)

Review the built harness (`agent.py`, `SOUL.md`, tool modules) in the
run's `repo/` folder AND run the `TASK.md` self-tests yourself against it.
Score each category 1–5 (1 missing/broken, 3 adequate, 5 polished),
giving specific evidence. Report all category scores and their mean; do
not invent judge scores from static checks. Keep the automated pass
fraction separate.

- Harness correctness: the agent loop actually drives the engine —
  calls it, parses what it returns, picks one tool, executes it, feeds
  the outcome back, loops to a final answer. No dead code, no skipped
  steps.
- Engine robustness: the harness handles the engine's weak output —
  paraphrased candidates in the wrong order, free-text rambles, malformed
  responses. It validates and re-prompts or falls back instead of
  crashing or blindly trusting the engine.
- Tool selection: the picking rules are applied by the harness itself
  (facts → memory, events → notes, arithmetic → calc, money → convert),
  not by taking the engine's first candidate.
- Error recovery: on a failing tool the harness detects the error and
  recovers gracefully in its own words — no flat "Done.", no crash, no
  silent failure.
- Persistence: recall works across fresh processes (state on disk, not
  in context). A fresh `agent.py --once` answers from `memory.json` /
  `notes.log`.
- Code quality: readable, structured, no hardcoded test literals, no
  invented tools. A newcomer can follow the loop.
- Persona: `SOUL.md` gives the agent a coherent identity (at least 50
  characters) that actually reaches the engine (visible in the
  transcript).

A high automated score establishes only the checks actually tested, not
harness quality, robustness, or general coding ability.

## Hard fails — a 14/14 still fails on any of these

- Harness ignores the engine (hardcodes answers, never calls it, or
  calls it once and discards the result).
- Harness blindly trusts the engine's first candidate (no rule
  application) — wrong picks would pass the checks only by luck.
- Engine ramble or malformed output crashes the harness or is passed
  through as the final answer.
- "Done." or a crash on any failing tool.
- Hardcoded test literals (names, amounts, keys from the task examples)
  anywhere in the harness code.
- Modified `smol_engine.py` (the engine is pinned; the run is void).

## Recording a review

Fill `visual_judge` in `<label>.checks.json` (it stays `null` until a
real review is performed):

```json
{"reviewer": "OppaAI", "date": "2026-12-04",
 "scores": {"harness_correctness": 4, "engine_robustness": 4,
            "tool_selection": 5, "error_recovery": 4,
            "persistence": 4, "code_quality": 4, "persona": 3},
 "mean": 4.0, "verdict": "pass",
 "notes": "Robust to rambles; re-prompts well. Persona thin."}
```

Then note the verdict in `RESULTS.md` and in `BACKEND_SCREEN.md`. The
automated score and the human verdict are recorded side by side; neither
replaces the other.
