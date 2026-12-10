# AIVA Eval Dashboard

Queue eval runs, watch progress, and compare models — without an LLM
driving the runs. Stdlib-only Python, no CDN, works offline.

## Run

```bash
python3 dashboard/server.py                 # http://127.0.0.1:8765/
python3 dashboard/server.py --port 9000
```

Tabs: **Queue** (run builder, now-running, queue, history),
**Custom evals** (every AIVA suite/version, what it tests for, screening
vs capability layer, counts, support flags), **Official evals**
(IFEval, LiveCodeBench, EQ-Bench v4, Creative Writing v3, LongMemEval,
BFCL, EvalPlus, IFBench — tests-for, judge/protocol notes, status),
**Scorecard** (one column per eval with per-suite version selector,
owned/archived model registry, sortable composite, per-model
radar/bars/Pareto charts + all runs), **System** (GPU%/VRAM per card via nvidia-smi, CPU%, RAM,
disk, detected inference engine + model/port, history sparkline). A
system strip in the header shows the same at a glance.

Pick suite / version / model / endpoint / backend / harness / env-backend /
temperature preset (suite default / Archie optimum looked up per model from the Archie v3 optimum table or derived from recorded sweep results, with source shown, disabled when none recorded / fixed 0, 0.7, 1.0 / custom / sweep 0+0.7+1.0 expanding into three queued runs) / variants / seed, add to queue, reorder with ↑↓, Start.
Runs execute sequentially; the now-running card shows live ticking
elapsed, estimated duration (median of historical runs: same
suite+version+model, then suite+version, then suite; basis and sample
count labelled, "no history" when none), remaining or over-estimate,
queue total ETA and finish clock time. Per-queued-item estimates show
in the queue table. During a run the dashboard samples system
resources every 2s (GPU% / VRAM per card + total, CPU%, RAM; engine
VRAM/RSS when the engine process is identifiable) — system-level usage
while the task ran, since the inference engine is a separate process —
and records peak + average into run history. Click any queued /
running / finished run or recorded result for a readable view: summary
table, component manifest, category breakdown, per-scenario pass/fail
with reasons, resource table (JSON link small, never a raw dump).
Queue and history persist in `dashboard/state.json` (gitignored),
per-run logs in `dashboard/logs/` (gitignored).

Scorecard models are filtered by weights ownership. Mark a model
**Mark owned** or **Mark archived** in its row; the decision persists
to local `dashboard/models.json` (gitignored). The Owned view (default)
shows owned plus unregistered models awaiting a decision; All and
Archived views are one click away. `dashboard/models.example.json` is a
seeded template of discovered models if you prefer editing JSON
(`id`, `owned`, optional `path`/`notes`). Each eval gets one column;
choose its version in the column header (default latest recorded) or
reset with **Latest version for all**. The sortable Composite column is
the mean of per-suite percentages over included suites (checkbox per
column) that have a score, with the count shown — e.g. `90.3 (7)`.
Missing suites are excluded from the mean. Percentages are within-suite;
composite does not normalize difficulty across suites.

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
| `GET /api/scorecard` | matrix + suites/versions + registry + composite; optional `?versions=suite:v1,suite2:v2&include=suite,suite2` recomputes composite |
| `GET /api/models` | local owned-weights registry |
| `POST /api/models` | `{model, owned, path?, notes?}` mark owned/archived (persisted to gitignored `models.json`) |
| `GET /api/status` | current run, queue, history, log tail, elapsed, ETA, live resources |
| `GET /api/optima` | per-model Archie optimum temp + source |
| `GET /api/catalog` | custom evals: description, layer, counts, support |
| `GET /api/official` | official benchmarks: tests-for, judge, status |
| `GET /api/system` | GPU/CPU/RAM/disk/engines/ports + history samples |
| `GET /api/result?path=` | readable result detail for one checks.json |
| `GET /api/run/<id>` | queue/history run + matched result + estimate + log |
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
- Scorecard shows latest run per model at each suite's chosen version;
  repeats and
  reliability aggregates live in suite summaries, not yet charted here.
- Results parsing is tolerant but heuristic across historical
  checks.json shapes; unrecognized shapes are skipped, never guessed.
- Charts use recorded elapsed/VRAM where present; missing data means
  missing points, not zeros.
