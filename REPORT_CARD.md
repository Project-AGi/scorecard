# AGi Scorecard

Model benchmark results for Project AGi, split by role:

- **[Front-end screen](FRONTEND_SCREEN.md)** — conversation, persona,
  instruction following, cheap routing.
- **[Back-end screen](BACKEND_SCREEN.md)** — Archie, Web-Game, native tools,
  research, repair, safety, vision routing.
- **[Subagent screen](SUBAGENT_SCREEN.md)** — small-model AIVA subagent battery.

The two-stage decision process is summarized below and detailed per role in
[`FRONTEND_ELECTION.md`](FRONTEND_ELECTION.md) and
[`BACKEND_ELECTION.md`](BACKEND_ELECTION.md).

## Preliminary screening

Cheap, informal, pass/fail. Its job is to remove models that cannot do the job
before anyone spends a day on benchmarks.

| Step | What happens | Output |
|---:|---|---|
| 1 | **Intake** — a new candidate looks plausibly better than the incumbent on the incumbent's weakest criterion (not merely "new" or "bigger"). | candidate note |
| 2 | **Paper gates** — VRAM, context, serving stack, mmproj/MTP support, license. A single fail ends the candidacy. | gate pass/fail |
| 3 | **Role screen** — inference perf at target ctx, then the role's task suites: front-end = IFEval / IFBench / EvalPlus / Chatbot / EQ-Bench; back-end = Archie / Web-Game / tools / research / repair / safety. | screen tables |
| 4 | **Record** — status 🟢 Selected · 🔵 Top contender · 🟡 Under consideration · 🔴 Rejected; rejected results are kept forever in `reject/`. | `*_SCREEN.md` |
| 5 | **Decide** — promote to finalist, hold as a contender, or reject. Screening is not an election; do not rank screen numbers as election results. | shortlist |

Role details: [`FRONTEND_SCREEN.md`](FRONTEND_SCREEN.md) ·
[`BACKEND_SCREEN.md`](BACKEND_SCREEN.md). Do not run a full election to decide
between two quants of the same base model — that is a quant bake-off.

## Final election

Deliberately thorough and slow, because the winner runs every day on hardware we
own. Elect **per role**; never merge front-end and back-end into one global
ranking.

| Step | What happens | Output |
|---:|---|---|
| 1 | **Trigger** — a finalist is plausibly better, clears the paper gates, and its stack/quant is settled. | election id |
| 2 | **Confirmation probes** — Archie ×2 + Web-Game ×1 (back-end), or persona/contract probes (front-end); target-ctx truncation check; inference perf 3 reps; tool sanity. Probes are pass/fail, not scores. | go / stop per veto |
| 3 | **Freeze** — one protocol, one ctx, one quant, one runtime, and the role weights written into the election JSON. Weights may not move once the run starts. | frozen JSON |
| 4 | **Full suite** — every suite for the role, ×3 on the behavioral tasks. No partial election. | raw artifacts |
| 5 | **Score** — 0–10 per criterion, weighted to 100; record the artifact path next to every score. | weighted score |
| 6 | **Gates, vetoes, hysteresis, tie-break** — gates first, then the weighted total, then vetoes; a challenger must beat the incumbent by ≥5 points. | elect / hold / reject |
| 7 | **Record** — one short decision block plus charts generated from the election JSON. | decision record |

Role procedures: [`FRONTEND_ELECTION.md`](FRONTEND_ELECTION.md) ·
[`BACKEND_ELECTION.md`](BACKEND_ELECTION.md). Shared guardrails: gates first (a
model cannot score its way past a hard constraint), vetoes last (a model cannot
benchmark its way past a failed task), and the weighted score only decides
between survivors.

## Selection policy

Statuses are judgments, not the output of a fixed scoring rule. A model stays
when it fits AIVA's role in practice, not when it wins a benchmark table.
Rejection is usually about fit rather than quality.

What gets weighed:

1. **Inference performance** (`results/inference_perf/`) — VRAM must fit the
   model plus its working context, and speed must suit the mode it runs in.
2. **Task evidence** — did it finish the actual multi-step task? Behavioral
   results outweigh raw benchmark points.
3. **Use-case fit** — a strong coding model is not automatically valuable in
   Active Mode when most coding happens in Idle Mode.
4. **Peer reports** — known reputations and failure reports count.
5. **Repeatability and failure mode** — scores should reproduce, and the model
   should degrade gracefully rather than emit broken tool calls or prose.

## Regenerating

```bash
cd benchmarks
python3 scorecard_all.py                 # one table to stdout
python3 scorecard_all.py --markdown      # the tables in this file
```

`scorecard_all.py` reads the raw result files from each suite and normalizes
them to a 0-100 scale so benchmarks with different units can be read side by
side. Per-benchmark raw data and the exact protocol live in each suite's
`README.md`.

## In flight

| Run | State |
|---|---|
| 1.6.1 recalibration chain (label-prefix `161`) | Complete: qwen4 → caveling-gsq-rco → inkling-2-mini → swift, including the idle-trio temp sweeps |
| 128K/q4 finals | Canonical cells recorded for **thirteen** models (twelve in-play) in `dashboard/result_selection.json`; GSQ is dropped (2026-12-11) and excluded from the current scorecard, leaving SC117 as the only Qwen4 candidate, while its historical results remain. Per-suite `RESULTS.md` files and the 2026-12-12 snapshot in `BACKEND_SCREEN.md` are current, with Glimmer backfilled 2026-12-20 and its safety/repair rerun canonical 2026-12-21 (safety 13/14 with 1/150 empty; repair frozen-source cross-68/85). Sabi-Noema canonical cells recorded 2026-12-23 (Archie 72/79 @t1.0, clean safety 14/14, repair 65/85). Human review remains missing where those reports say so. |
| Back-end roster trim (2026-12-18) | Human decision: `agents-a1`, `agents-a1-apex`, `occamy-apex`, `occamy-ornith`, `cyber-tiel`, and `caveling-gsq` rejected — see `BACKEND_SCREEN.md` candidate table for per-model justifications. Results retained; Occamy-Apex/Occamy-Ornith/Cyber-Tiel/Caveling-GSQ weights deleted 2026-12-18 (~80G). New candidates Ministral 5 Nano not yet intake-screened; Sabi-Noema-1.5 27B (`sabicap/sabi-noema-1.5-GGUF`) intake-registered 2026-12-20; Stage 1 complete (72/79 @t1.0) and Stage 2 filed (see `BACKEND_SCREEN.md`); canonical cells recorded 2026-12-23. NemoChonk screened 2026-12-26/27, rejected 2026-12-27; weights deleted, results in `reject/`. |
| GameStudio v1 (Layer-2) | Complete for run tracks: qwen4-sc117 sci-fi 31/33 (PR #5), inkling free 16/19 (PR #9), swift free 19/19 (PR #10); qwen4 free invalid (preserved). Recorded in suite `RESULTS.md`. Medieval track outstanding. |
| Small-model screening (2026-12-26) | See [`SUBAGENT_SCREEN.md`](SUBAGENT_SCREEN.md) for the full battery (Nanbeige mean5 58.9, Agents-A1 57.8, Spark 57.1, Twil 56.3, MiniCPM5-2B 53.8, NeoHorse-1-4B 52.0, NeoHorse-1-9B 51.0, Villanova 47.6; Archie/Agent/Research/Co-work backfilled). RustingStrata 1.8.6 calibrations (2026-12-26): NemoChonk IQ2_S chunk=1024 (1.034x baseline, MTP unsupported for the arch); Qwen4 SC117 chunk=4096/mtp=1/short=32 (1.423x); Inkling unchanged (chunk=256, 1.020x); Glimmer GSQ calibration failed (RS 1.8.6 has no muse-glimmer arch). NemoChonk full screening completed 2026-12-27 and was rejected (canonical Agent 1/14 at its t0.0 optimum; t1.0 diagnostic 14/14); weights deleted, results in `reject/`. |
| Creation v1 (Layer-2) | Complete: qwen4 kindred 11/13\* + kloise 12/13, inkling 13/13, swift 12/13 (PRs #1–#4). Recorded in suite `RESULTS.md`; human rubric pending. |
| Outstanding manual gates | Human review of current Archie builds and of agent/safety; the GSQ inference sweep/TurboQuant rows reported done on the PC are historical evidence only, not a blocker; rate the sixth chat script. |
| Known temp mismatch | Swift t1.0 agent/coding/WebGame/repair are recorded; clean safety remains t0.0 because t1.0 safety was token-cap incomplete. Tools/research/co-work sweeps landed at t0.0. |

## Gaps

1. **BFCL V4 run pending** — the active official tool-calling benchmark has no
   completed model score. Its memory and web-search tasks use benchmark
   tools/backends, not AIVA's SQLite history or `/web` path.
2. **No persistent-memory retrieval measurement** — LongMemEval full-history
   is a useful baseline, but Project AGi needs a retrieval adapter to evaluate
   her PostgreSQL-backed memory with the same questions.
3. **Embeddings untested** — `voyage-4-nano` needs a retrieval benchmark, not a
   chat benchmark.
4. **Human review and unsynced records** — current Archie/agent/safety human
   review is unrecorded, and inference rows reported done on the PC are not
   yet in the tree.
5. **Cross-role system not evaluated end to end** — the split
   front-end/back-end scores do not predict the routed Project AGi system.

## Files

| File | Contents |
|---|---|
| [FRONTEND_SCREEN.md](FRONTEND_SCREEN.md) | Front-end candidates, perf, IFEval / IFBench / EvalPlus / EQ-Bench / Chatbot |
| [BACKEND_SCREEN.md](BACKEND_SCREEN.md) | Agentic candidates, perf, Archie + Web-Game, tools / research / safety / repair, Canvas |
| [FRONTEND_ELECTION.md](FRONTEND_ELECTION.md) | Formal `aiva-front` election procedure and record |
| [BACKEND_ELECTION.md](BACKEND_ELECTION.md) | Formal `aiva-core` election procedure and record |
