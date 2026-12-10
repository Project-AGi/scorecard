# AIVA creation eval v1 — results

Protocol: [README.md](README.md). Free-form: Grace gets a lab repo, a
no-network sandbox, 256K context, 400 turns / 5 h, and decides what to
build. PRs land in `Project-AGi/rnd_lab` on `lab/<model>-<stamp>`.

Automated checks gate structure and handover; quality is scored by a
human on the rubric in [RUBRIC.md](RUBRIC.md). Do not treat the check
fraction as a quality score.

Harness robustness: the runner now detects repeat loops (nudge at 3
identical turns, stop at 6), nudges a model that has written no file by
turn 10 (stop at 50), compacts the prompt near the context limit, and
keeps the server's error body in `stop_reason`. See
[README.md](README.md#context-and-loop-guards). It also asks for a
visible `PLAN.md` by turn 6 (optional `--plan-pass` runs planning first)
and exposes a SearXNG `web_search` tool while the sandbox stays
`--net none`; see [README.md](README.md#intent-and-tools).

`qwen4-35b-gsq-iq3xxs` first ran before these guards at t0.0. It made
508 tool calls, all `run_shell`; 14 unique commands, then two
environment probes repeated 248× each. It never called `write_file`,
never wrote a plan or spec, and never named a project — only "check a
few more things, then decide." The prompt filled with duplicate probe
output and the run ended on the resulting 400 (context overflow). No PR
was opened. A re-run under the new guards is pending.

## Runs

| Model | Checks | Temp | Turns | Elapsed | PR | Artifact | Human |
|---|---:|---:|---:|---:|---|---|---:|
| _pending_ | | | | | | | |

## Run command

```
python3 creation_eval.py \
  --base-url http://127.0.0.1:8080/v1 \
  --model <model-id> --label <label> \
  --output results/<label> \
  --ctx 262144 --temperature <carried> \
  --sandbox docker --net none
```

`--no-push` keeps the branch local (no PR) for a dry run. `--net allow`
is available but changes the sandbox contract; record it in the row.
Add `--plan-pass` for a planning-only call before execution (used for
the field run), `--no-plan-first` to drop the in-loop plan ask, or
`--no-search` to hide `web_search`.
