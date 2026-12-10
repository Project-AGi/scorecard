# AIVA Eval Dashboard

Queue eval runs, watch progress, and compare models — without an LLM
driving the runs. Stdlib-only Python, no CDN, works offline.

## Run

```bash
python3 dashboard/server.py                 # http://127.0.0.1:8765/
python3 dashboard/server.py --port 9000
```

Pick suite / version / model / endpoint / backend / harness / env-backend /
temperature / variants / seed, add to queue, reorder with ↑↓, Start.
Runs execute sequentially; live log tail and elapsed time show in the
Progress card. Queue and history persist in `dashboard/state.json`
(gitignored), per-run logs in `dashboard/logs/` (gitignored).

Discovery is dynamic: any `benchmarks/aiva/<suite>/v<N>/*_eval.py` runner
appears automatically, and only flags that runner declares are passed.
Results are scanned from `benchmarks/aiva/**/results/**/*.json`
(`*checks*.json`, `summary.json`) for the scorecard and charts.

## Viewing while away (Tailscale)

```bash
DASHBOARD_TOKEN=$(openssl rand -hex 16) \
  python3 dashboard/server.py --host 0.0.0.0 --token "$DASHBOARD_TOKEN"
```

Then open `http://<tailscale-name>:8765/?token=<token>` from your phone.
The token is required for every page/API call when set. Do not expose
this port to the public internet: anyone with the token can queue eval
runs against your model endpoint.

## Security model

- Run argv is built only from validated values (suite/version from
  discovery allowlist, model-id regex, http(s) endpoint, enum backend /
  harness / env-backend, ranged numbers) and only flags the target
  runner itself declares. No shell, no user-supplied command strings.
- Binds `127.0.0.1` by default; non-localhost without a token prints a
  warning.
- The dashboard executes eval runners with your user's permissions —
  same trust level as running them by hand.

## API

| Endpoint | Purpose |
|---|---|
| `GET /api/suites` | discovered suites/versions/runners/flags |
| `GET /api/results` | normalized recorded runs |
| `GET /api/scorecard` | per-model matrix, missing cells = null |
| `GET /api/status` | current run, queue, history, log tail, elapsed |
| `POST /api/queue` | add run (validated spec) |
| `POST /api/queue/<id>/move` | `{delta: -1|1}` reorder |
| `POST /api/queue/<id>/remove` | remove queued run |
| `POST /api/control` | `{action: start|pause|cancel}` |

## Telepathy integration path

`static/theme.css` holds the shared `--tp-*` tokens (dark mint / rose /
dark green, no pastel; `html[data-theme="dark|light"]`). Telepathy UI
imports the same file so pages stay consistent; component CSS in
`index.html` uses tokens only, no hard-coded colors. Later integration:
mount the dashboard views as a Telepathy panel and reuse the JSON API
above; the queue worker stays a standalone process so runs survive UI
restarts.

## Tests

```bash
python3 dashboard/test_dashboard.py
```

## Limitations

- One run at a time (by design: one GPU stack).
- Scorecard shows latest run per model/suite/version; repeats and
  reliability aggregates live in suite summaries, not yet charted here.
- Results parsing is tolerant but heuristic across historical
  checks.json shapes; unrecognized shapes are skipped, never guessed.
- Charts use recorded elapsed/VRAM where present; missing data means
  missing points, not zeros.
