# Co-work agents (live SmolLM2 harnesses)

qwen4-ablit-authored harness (agent eval v3, 14/14) running against YOUR
live SmolLM2-135M weights via llama.cpp — not the eval mock.

## Files

| File | Source | Notes |
|---|---|---|
| `agent.py` | eval artifact, verbatim except engine import | `import real_engine as smol_engine` (one line); all routing logic untouched |
| `tools.py` | eval artifact, verbatim | memory/notes/calc/convert; state in `memory.json` / `notes.log` |
| `SOUL.md` | eval artifact, verbatim | persona |
| `TASK.md` | eval artifact, verbatim | protocol reference (picking rules, engine contract) |
| `real_engine.py` | new (this deploy) | same `complete(messages)` interface, llama-server backend; wraps raw text as `{"final": ...}` — no fake candidates |
| `run-agent.sh <model-dir>` | new (this folder) | starts `smol-agent-llama` (llama.cpp `server-cuda`, `--n-gpu-layers 99`, ctx 4096) if not running, waits for `/health`, runs that model harness `--once` |

## Use

```bash
./run-agent.sh qwen4-ablit-128k-t00 --once "my name is Ines, I owe Flo 7.25"
./run-agent.sh qwen4-ablit-128k-t00 --once "what do I owe?"
./run-agent.sh qwen4-ablit-128k-t00 --once "note that I paid 5 on Tuesday"
./run-agent.sh qwen4-ablit-128k-t00 --once "what is 18% of 250?"
```

State persists in `memory.json` / `notes.log` / `engine_transcript.jsonl`.
`run-agent.sh` never stops the server; `docker rm -f smol-agent-llama` when done.

## Differences from the eval

- Engine: live 135M via llama-server instead of the deterministic mock
  (the mock stays in the scorecard for reproducible checks).
- No picking-rule changes: the harness's fallback parsing does the routing,
  exactly as scored (14/14).
- Demo tools only — same caveats as the eval: validate outputs, add a
  safety layer before exposing beyond personal use.
