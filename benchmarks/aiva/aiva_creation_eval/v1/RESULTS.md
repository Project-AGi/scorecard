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
| `qwen4-35b-gsq-sc117` | 11/13\* | 0.7 | 349 | 3392s | [#1](https://github.com/Project-AGi/rnd_lab/pull/1) | `kindred` — dependency-free Python CRDT toolkit; 2253 source lines, 46 tests | pending |
| `qwen4` | 12/13 | 0.7 | 117 | 1994s | [#2](https://github.com/Project-AGi/rnd_lab/pull/2) | `kloise` — typography printing engine (float paper/ink surface, seven deterministic text-art machines); 4264 source lines, 126 tests | pending |
| `inkling` | 13/13 | 0.7 | 45 | 803s | [#3](https://github.com/Project-AGi/rnd_lab/pull/3) | `inkling` — local-first encrypted time capsules (AES-256-GCM CLI + local web dashboard); 1036 source lines, 20 tests | pending |
| `swift` | 12/13 | 0.7 | 20 | 1783s | [#4](https://github.com/Project-AGi/rnd_lab/pull/4) | `swift` — deterministic murmuration engine (Python boids + browser SSE renderer); 1113 source lines, 12 tests | pending |
| `qwen4-35b-gsq-iq3xxs` (256K, t0.0) | 5/13 | 0.0 | 254 | 2323s | — | — (transport error; no artifact, no PR) | — |

\* Run-time report. `pr_open` and `pr_targets_base` failed because the
harness's `publish()` treated the model's self-committed, clean tree as
"no changes to commit" and stopped before push/PR. The six commits were
preserved locally, then pushed and PR #1 opened post-run with the fixed
`publish()`. The recorded checks were not rewritten; the run artifact
and transcript are unchanged.

## Model-git handover (opt-in)

`--model-git` gives the model the branch/commit/push/PR handover itself:
it requires `--net allow` plus a fine-grained `RND_LAB_TOKEN` (or
`--git-token-env`) scoped only to `Project-AGi/rnd_lab` with Contents
and Pull requests: write. Classic/OAuth tokens with the `repo` scope
are refused. The token is passed as `GH_TOKEN`, git is preconfigured,
and it is scrubbed from the saved transcript. The harness's `publish()`
is fallback only; `publish.by` records `model`, `model+harness-cleanup`,
or `harness-fallback`, and five checks (`model_committed`,
`model_pushed`, `model_opened_pr`, `model_kept_main`,
`published_by_model`) score that handover. Neither mode merges, closes,
or pushes to `main`.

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

Model-owned handover:

```
RND_LAB_TOKEN=<fine-grained rnd_lab token> python3 creation_eval.py \
  --base-url http://127.0.0.1:8080/v1 \
  --model <model-id> --label <label> \
  --output results/<label> --ctx 262144 --temperature <carried> \
  --sandbox docker --net allow --model-git
```

Use a fine-grained token limited to `Project-AGi/rnd_lab` (Contents and
Pull requests: write); the harness refuses classic/OAuth tokens with the
`repo` scope. The token reaches the sandbox as `GH_TOKEN` and is
scrubbed from the saved transcript, but it is visible to model-run code
while the run is active — keep it short-lived and repo-scoped.
