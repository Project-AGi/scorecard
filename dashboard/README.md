# AIVA Eval Dashboard

Queue eval runs, watch progress, and compare models — without an LLM
driving the runs. Stdlib-only Python, no CDN, works offline.

## Run

```bash
python3 dashboard/server.py                 # http://127.0.0.1:13530/
python3 dashboard/server.py --port 9000
```

Default port is **13530**, pairing with Telepathy WebUI on **13520**.
Reserved AGi ports: Telepathy 13520, TIC 8850, TOC 8851, API 8852,
lighting 8854. `--port` overrides if 13530 is taken.

Tabs: **Queue** (run builder, now-running, queue, history),
**Custom evals** (every AIVA suite/version, what it tests for, screening
vs capability layer, counts, support flags), **Official evals**
(IFEval, LiveCodeBench, EQ-Bench v4, Creative Writing v3, LongMemEval,
BFCL, EvalPlus, IFBench — tests-for, judge/protocol notes, status),
**Scorecard** (one column per eval with per-suite version selector,
Current/archived model registry, sortable composite, per-model
radar/bars/Pareto charts + all runs), **Models** (Current-weights
model cards with inference perf and per-category scores, capability
polygon overlaying all listed models, Pareto comparison), **Timeline**
(versioned AIVA evaluation profiles + evolution checkpoints with
compare-two deltas), **System** (GPU%/VRAM per card via nvidia-smi, CPU%, RAM,
disk, detected inference engine + model/port, history sparkline). A
system strip in the header shows the same at a glance. The header
**Refresh** button (or `R` key) rescans results, weights, system
and queue in place without a page reload and shows the
last-refreshed time.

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

Battery card presets lock the protocol so no agent improvises it:
**Screening stage 1** queues the Archie v3 temp sweep (m1-m5 at
0 / 0.7 / 1.0, 15 runs; frozen Archie v2 is never offered);
**Screening stage 2** queues the remaining screening suites once
each at the optimum temp (13 runs: WebGame v2 hero/pacman/
restaurant, Coding/Agent/Tools/Research/Safety v3, Cowork v2,
Repair v4 x4 sub-runs repairing the Archie m4 / WebGame outputs
-- the Qwen/Inkling screening ruler, not newest
versions). Stage 2 uses the recorded Archie optimum when one
exists, else the fixed temp you pick after reading the sweep; it
refuses to invent one. **Final candidate** queues latest versions
at 3 temps, one run each (39 runs; repair sub-runs follow the
latest WebGame layout). Queued runs pass --output
(<version>/results[/<sub>]), --single-run and AIVA_ARCHIE_TEMP
so the queued temperature is the temperature that runs; labels
carry the temp tag (…-t00/t07/t10). No preset repeats a run --
never the 6x sweep+repeats expansion. The plain battery remains
latest versions, checked suites, one temperature choice.

Weights scan also surfaces **unknown** groups -- .gguf/safetensors
matching no known model -- with a suggested id from the filename,
size, path and shard completeness. Register as Current is one
click plus confirmation (id editable); nothing auto-registers,
and a manual Archived mark on the suggested id wins (register
under a different id instead).

Scorecard models are filtered by weights ownership. Mark a model
**Mark Current** or **Mark archived** in its row (or bulk-mark every
visible row under All/Unregistered); the decision persists
to local `dashboard/models.json` (gitignored, may hold local
`path`/`notes`). The tracked `dashboard/models.registry.json` is the
sanitized base registry (canonical `id` + `owned` only — never local
paths/notes), so Current/Archived marks survive a fresh clone; local
`models.json` overrides it (a local mark wins, local path/notes merge
in). After marking, click **Export registry for git** (Scorecard tab)
to regenerate the tracked file, then:

```bash
git add dashboard/models.registry.json
git commit -m "chore: update model registry"
git push
```

Result model ids are canonicalized through an explicit alias map
(`MODEL_ALIASES` in `server.py`, e.g. `spark` -> `spark-x2.6-4b`,
`twil` -> `twil-8b`, `zaya` -> `zaya1.5-8b-diffusion`,
`agentsa1` -> `agents-a1-4b`); raw result paths are preserved.
Distinct weights never merge: `agents-a1` / `agents-a1-4b` /
`agents-a1-apex`, `caveling` / `caveling-gsq`, and `inkling` /
`inkling-gsq-iq3s` stay separate rows. The Current view
(default) shows strictly models marked as weights still on disk —
unregistered models are hidden there and nothing is guessed current;
All, Unregistered and Archived views are one click away for marking.
With zero marked Current, both Scorecard and Models show an empty
state with a button to the All view. `dashboard/models.example.json` is a
seeded template of discovered models if you prefer editing JSON
(`id`, `owned` — `null` = unregistered, the seeded default —
optional `path`/`notes`). Each eval gets one column;
choose its version in the column header (default latest recorded) or
reset with **Latest version for all**. Composites are split into
**Screening** (Layer 1 model selection), **AIVA capability** (Layer 2:
can AIVA do the job) and **Overall** (broad overview only, not the
headline metric, muted in the UI). Each is the mean of per-suite
percentages over included suites (checkbox per column) that have a
score, with included and missing counts shown. Missing suites are
excluded from the mean, never zero. Percentages are within-suite;
composites do not normalize difficulty across suites. Model detail
shows run-to-run **reliability** (mean/std/worst/hard-fail rate/median
elapsed, n) grouped by identical configuration only
(model+suite+version+harness+temperature+manifest hash) — differing
configurations are never aggregated together.

Current screening cells are selected by the checked-in
`dashboard/result_selection.json` manifest: a manifested cell uses exactly
its canonical paths, never file time. Sweeps, repeats, superseded,
invalid, incomplete, and partial runs remain in the API with a status and
reason; invalid/incomplete/partial runs are excluded from reliability
aggregates. Tools v3 canonical cells are derived
`*.canonical.checks.json` artifacts: the recorded screen-winner checks
plus the four `photo_grade` checks from the first post-fix repeat,
with the source recorded in `photo_rerun` provenance. Raw screen/repeat
files are never rewritten. Inkling's single fresh post-fix run still hit
the turn cap, so its cell stays the unspliced screen winner.

A model marked `dropped` in the manifest's `model_status`
(currently `qwen4-gsq-iq3xxs`, replaced by SC117 as the only Qwen4
candidate) stays in the raw results API as historical evidence but is
excluded from the current scorecard, composites, and reliability aggregates. Only unmanifested cells keep legacy latest-run selection,
ordered by recorded `finished_at`/`started_at`, then `run_id`, then path,
with file mtime labelled *inferred* for historical files. The result parser is
explicit: every run carries a parser status (`recognized` schema /
manifest / timestamp fields present, `legacy` historical shape, or
`unsupported` skipped with a warning surfaced in the Scorecard tab
and `/api/parser-warnings`), score-vs-passed/total conflicts warn,
out-of-range values are rejected, and zero is a valid score. Runs
also carry an attribution label — model / harness / integrated,
derived from the component manifest and labelled *inferred* unless
the result states it explicitly.

The **Timeline** tab holds versioned **AIVA evaluation profiles**
(model, engine, harness, memory, tools, delegation, component
manifest) persisted to gitignored `dashboard/profiles.json`. Saving
an existing id creates the next version; a version used by a run is
immutable. The queue form's profile selector fills model/backend/
harness, and each run captures its actual configuration (plus the
profile snapshot) at start. **Evolution checkpoints** (gitignored
`dashboard/checkpoints.json`) snapshot recorded suite/category/
composite scores for the profile model — the timeline starts empty,
no fabricated milestones — and any two checkpoints compare with
per-suite/category/composite deltas (missing stays missing).

The **Models** tab lists strictly Current-marked models (tick *include
unregistered* to preview before marking; with none marked Current it
says so and lists the unregistered instead of showing an empty tab).
Each card shows path/notes, composite, per-suite scores at the
Scorecard tab's chosen versions, median elapsed, missing suites,
hard fails, and inference perf parsed from
`benchmarks/inference_perf/RESULTS.md` (TTFT / prefill / decode per
context, peak VRAM; known id aliases mapped, unknown models say no
roster row). Below the cards: a capability polygon (agentic, tool
calls, coding, research, safety, … — category = mean of its suites,
missing = 0, legend click toggles a model) and a Pareto graph over
listed models (score = composite or a chosen suite; x = total
elapsed, peak VRAM, or decode @8K; frontier starred/dashed, models
missing either value omitted, never zero).

The Models tab also scans disk for weights: configurable model dirs
(default `~/AGi/models`, `~/models`, `./models`; `DASHBOARD_MODEL_DIRS` env, or the UI field persisted to gitignored
`dashboard/settings.json`), read-only, symlinked dirs not followed.
`.gguf` files are grouped by shard set with mmproj companions;
safetensors dirs count as one model. Filenames match model ids by
normalized tokens (case/punctuation-insensitive, quant-aware) with
found / missing / ambiguous status, path, size and shard
completeness. Found + unregistered suggests Current; **Accept all
found as Current** applies it, but manual Archived marks always win
and conflicts are flagged, never overwritten. Rescan button +
last-scan time shown.

Discovery is dynamic: any `benchmarks/aiva/<suite>/v<N>/*_eval.py` runner
appears automatically, and only flags that runner declares are passed.
Results are scanned from `benchmarks/aiva/**/results/**/*.json`
(`*checks*.json`, `summary.json`) for the scorecard and charts.

## Viewing while away (Tailscale)

```bash
DASHBOARD_TOKEN=$(openssl rand -hex 16) \
  python3 dashboard/server.py --host 0.0.0.0 --token "$DASHBOARD_TOKEN"
```

Then open `http://<tailscale-name>:13530/#token=<token>` from your phone.
The token travels in the URL fragment (never sent to the server or
kept in history/logs): the page strips it immediately, keeps it in
sessionStorage, and sends it only as the `X-Dashboard-Token` header.
Query-string tokens do not authenticate. API responses carry
`Cache-Control: no-store`. Do not expose
this port to the public internet: anyone with the token can queue eval
runs against your model endpoint.

## Security model

- Run argv is built only from validated values (suite/version from
  discovery allowlist, model-id regex, http(s) endpoint, enum backend /
  harness / env-backend, ranged numbers) and only flags the target
  runner itself declares. No shell, no user-supplied command strings.
- Binds `127.0.0.1` by default; non-localhost without a token prints a
  warning. A non-localhost eval endpoint requires explicit
  confirmation (`confirm_remote_endpoint`) before queueing.
- Cancel terminates the runner's whole process group (SIGTERM, then
  SIGKILL after a wait), so spawned subprocesses do not survive.
  Queue state writes are atomic (tmp + rename); a run interrupted by
  a dashboard restart is recorded `interrupted`, and a corrupt state
  file is backed up (`state.json.corrupt-*`) with a warning instead
  of crashing.
- The dashboard executes eval runners with your user's permissions —
  same trust level as running them by hand.

## API

| Endpoint | Purpose |
|---|---|
| `GET /api/suites` | discovered suites/versions/runners/flags |
| `GET /api/results` | normalized recorded runs |
| `GET /api/scorecard` | matrix + suites/versions + registry + composite; optional `?versions=suite:v1,suite2:v2&include=suite,suite2` recomputes composite |
| `GET /api/weights` · `POST /api/weights/rescan` · `POST /api/weights/accept` | disk scan report / rescan / accept found as Current |
| `GET/POST /api/settings` | model dirs setting |
| `GET /api/models-overview` | Current cards + radar axes + pareto metrics; `?versions=&include=&unregistered=1` |
| `GET /api/models` | local Current-weights registry |
| `POST /api/models/export-registry` | regenerate tracked sanitized `models.registry.json` (id + owned only) |
| `POST /api/models` | `{model, owned, path?, notes?}` mark Current/archived (persisted to gitignored `models.json`) |
| `GET /api/status` | current run, queue, history, log tail, elapsed, ETA, live resources |
| `GET /api/optima` | per-model Archie optimum temp + source |
| `GET /api/catalog` | custom evals: description, layer, counts, support |
| `GET /api/official` | official benchmarks: tests-for, judge, status |
| `GET /api/system` | GPU/CPU/RAM/disk/engines/ports + history samples |
| `GET /api/result?path=` | readable result detail for one checks.json |
| `GET /api/run/<id>` | queue/history run + matched result + estimate + log |
| `GET /api/servers` | configured/managed server presets and battery suites |
| `POST /api/queue` | add run (validated spec) |
| `POST /api/queue/battery` | expand and queue a validated battery, or `{preset: screening\|final, stage: sweep\|rest}` preset |
| `POST /api/weights/register` | `{path, model?}` register an unknown weights group as Current |
| `POST /api/queue/<id>/move` | `{delta: -1|1}` reorder |
| `POST /api/queue/<id>/remove` | remove queued run |
| `POST /api/control` | `{action: start|pause|cancel}` |
| `GET /api/parser-warnings` | skipped/flagged result files with reasons |
| `GET /api/reliability` | reliability aggregates per identical configuration |
| `GET/POST /api/profiles` | list / create next version of an AIVA profile |
| `GET/POST /api/checkpoints` | list / add evolution checkpoint |
| `GET /api/checkpoints/compare?a=&b=` | per-suite/category/composite deltas |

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
- Manifested scorecard cells show exactly `result_selection.json` paths;
  unmanifested cells use legacy latest-run selection. Update the manifest
  when a canonical screening run changes.
- Results parsing is tolerant across historical checks.json shapes,
  but explicit: unrecognized shapes are skipped with a surfaced
  warning, never guessed. Recovery rate is not observable from
  checks.json and is reported as null, not invented.
- Charts use recorded elapsed/VRAM where present; missing data means
  missing points, not zeros.
