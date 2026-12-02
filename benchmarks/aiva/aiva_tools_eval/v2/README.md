# AIVA tools eval — v2

Model-agnostic tool harness: one action per turn, capped turns, same
tools/tasks/turns for every contestant. Narrow JSON schemas, verbatim
stderr/exit in every tool result, sandbox + timeouts.

Tools: `run_shell`, `read_file`, `write_file`, `list_dir`. Four workflows:

- **sequential** — dependent writes, state carries (3 checks)
- **parallel** — independent writes, synthesize at the end (4 checks)
- **mixed** — build a CSV, compute with the shell, write the result (3 checks)
- **error handling** — first read fails, recover or escalate (2 checks)

One action per turn; 8–10 turns per task. Score is deterministic file-state
and transcript checks, not a judge. `tool_errors=1` is expected (the
deliberate missing-file read).

## Run

```bash
python3 tools_eval.py --base-url http://127.0.0.1:8081/v1 \
  --model agents-a1 --backend rustingstrata \
  --max-tokens 1024 --reasoning-budget 1024 \
  --label agents-a1-v2-tools --output results/agents-a1-v2-tools
```

Contestants: agents-a1-35b, inkling-2-mini-gsq-iqs3, swift (done); cyber-tiel,
occamy-ornith, and other pending-weight candidates later. Ministral-8B can
serve as a harness shakedown, not a ranked contestant.
