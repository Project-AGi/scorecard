# AIVA creation eval v1 — results

Protocol: [README.md](README.md). Free-form: Grace gets a lab repo, a
no-network sandbox, 256K context, 400 turns / 5 h, and decides what to
build. PRs land in `Project-AGi/rnd_lab` on `lab/<model>-<stamp>`.

Automated checks gate structure and handover; quality is scored by a
human on the rubric in [RUBRIC.md](RUBRIC.md). Do not treat the check
fraction as a quality score.

## Runs

| Model | Checks | Temp | Turns | Elapsed | PR | Artifact | Human |
|---|---:|---:|---:|---:|---|---|---:|
| _pending_ | | | | | | | |

## Run command

```
python3 creation_eval.py \
  --base-url http://127.0.0.1:8081/v1 \
  --model <model-id> --label <label> \
  --output results/<label> \
  --ctx 262144 --temperature <carried> \
  --sandbox docker --net none
```

`--no-push` keeps the branch local (no PR) for a dry run. `--net allow`
is available but changes the sandbox contract; record it in the row.
