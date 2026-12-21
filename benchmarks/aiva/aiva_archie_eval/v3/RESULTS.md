# AIVA-AAA-V3 — finals results (128K ctx, q4 KV)

Protocol: `v3/README.md`. Singles at each model's optimum temp; t1.0 verification for top candidates.

## 128K finals (independent artifact review added 2026-12-05)

The left number is the saved automated checker result; the right number is my
content/visual review against the milestone rubric.  The human score is on the
same scale as the milestone maximum, but is not a rescaled checker fraction.

| Model | Temp | M1 /18 | M2 /14 | M3 /15 | M4 /18 | M5 /14 | Total (auto → human) | Notes |
|---|---|---:|---:|---:|---:|---:|---:|---|
| agents-a1-apex | opt-t00 | 15 → 15 | 13 → 14 | 14 → 12 | 14 → 13 | 11 → 10 | 67 → 64 /79 | strong M1; thin deck |
| agents-a1-apex | t07 | 7 → 8 | 14 → 13 | 14 → 12 | 12 → 10 | 12 → 11 | 59 → 54 /79 | weak M1 and M4 |
| agents-a1-apex | t10 | 6 → 7 | 13 → 11 | 12 → 9 | 13 → 11 | 13 → 13 | 57 → 51 /79 | M1/M3 omissions; deck solid |
| occamy-1.0-apex | opt-t00 | 9 → 12 | 14 → 13 | 14 → 12 | 14 → 14 | 11 → 13 | 62 → 64 /79 | good prose; diagram/checker gaps |
| agents-a1 | opt-t07 | 8 → 9 | 14 → 13 | 14 → 12 | 15 → 12 | 11 → 10 | 62 → 56 /79 | M1 lacks core architecture; M5 thin |
| occamy-ornith | opt-t07 | 15 → 14 | 14 → 13 | 14 → 12 | 13 → 11 | 12 → 13 | 68 → 63 /79 | M4 diagram blank (parseM bug) |
| cyber-tiel | opt-t00 | 12 → 13 | 14 → 14 | 15 → 14 | 13 → 13 | 4 → 2 | 58 → 56 /79 | M4 console error + broken restart, but the rendered page is strong; M5 is not a deck (JSON thinking blob) |

### 128K sweep roll-up (2026-12-07, auto checker only)

This began as the 10-model sweep after the Qwen4/apex/trio reruns; the SC117
recalibration row was added from its 2026-12-09 runs. It is **auto-checker
only**. The human revision above has five models / seven rows, including the
censored agents-a1-apex build, and has not been repeated for the current
GSQ, SC117, UDQ, Inkling, Caveling, Swift, or uncensored agents-a1-apex builds. Totals are /79 (M1 18 + M2 14 + M3 15 +
M4 18 + M5 14).

| Model | Opt temp | M1 /18 | M2 /14 | M3 /15 | M4 /18 | M5 /14 | Total | t0.0 / t0.7 / t1.0 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `inkling-gsq-iq3s` | t1.0 | 16 | 13 | 14 | 16 | 13 | **72** | 71 / 64 / 72 |
| `qwen4-35b-gsq-sc117` | t0.7 | 15 | 13 | 15 | 16 | 12 | **71** | 67 / 71 / 69 |
| `qwen4-35b-gsq-iq3xxs` | t0.0 | 16 | 13 | 15 | 14 | 13 | **71** | 71 / 68 / 64 |
| `caveling-gsq` | t0.7 | 12 | 14 | 15 | 15 | 13 | **69** | 66 / 69 / 65 |
| `qwen4-35b-udq4kxl` | t1.0 | 15 | 14 | 15 | 14 | 12 | **70** | 69 / 65 / 70 |
| `swift` | t1.0 | 14 | 13 | 15 | 14 | 13 | **69** | 68 / 60 / 69 |
| `muse-glimmer-1-5-30b-uncensored-q4-k-m` | t1.0 | 15 | 13 | 15 | 12 | 13 | **68** | 65 / 66 / 68 |
| `occamy-ornith` | t0.7 | 15 | 14 | 14 | 13 | 12 | **68** | — / 68 / — |
| `occamy-1.0-apex` | t0.0 | 9 | 14 | 14 | 14 | 11 | **62** | 62 / — / — |
| `agents-a1-apex` (uncensored SC117) | t0.0 | 8 | 14 | 14 | 15 | 11 | **62** | 62 / 61 / 58 |
| `agents-a1` | t0.7 | 8 | 14 | 14 | 15 | 11 | **62** | — / 62 / — |
| `cyber-tiel` | t0.0 | 12 | 14 | 15 | 13 | 4 | **58** | 58 / — / — |

Glimmer row (backfilled 2026-12-20): single 128K q4 KV llama.cpp sweep
(t0.0/t0.7/t1.0). Totals 65/66/68 → sole optimum t1.0; M1 rescores are
already in the recorded checks files (no separate rescored copies needed).
Human review is pending, like the other unreviewed builds.

Note (2026-12-08): `qwen4-35b-udq4kxl` m3@t0 completed (15/15), so t0.0
totals 69/79 vs t1.0 68/79. Former `opt-t10` result dirs were renamed
to `t10`. t1.0 is retained as the unified battery temp — the sweep table
above is Archie history, not a rerun order.

Record correction (2026-12-08): folder labels verified against
`generation.json` request temperatures. `swift` and `qwen4-35b-udq4kxl`
result dirs are `t00`/`t07`/`t10` (no `opt-t00` dirs for either; only
GSQ carries `opt-t00`, matching its t0.0 optimum). Swift optimum is
t1.0 (68/79); UDQ optimum by Archie score is t0.0 (69/79), with t1.0
retained as unified battery temp. UDQ M3 has no plain `t00-m3` dir:
the t0.0 M3 run (15/15) is filed as
`qwen4-35b-udq4kxl-128k-t00-m3-screen-t00`, and
`...-t00-m3-screen-t07` is a t0.7 run despite the `t00` prefix
(generation.json temperature 0.7). Dirs are left as filed to preserve
run history; this note is the mapping. UDQ totals 69 / 64 / 68 are
t0.0 / t0.7 / t1.0 totals out of 79 — 64 is the t0.7 total, not a
denominator.

Note: `agents-a1-apex` here is the **uncensored SC117** build. Its M1 collapses
to 7/18 versus the censored build's 15/18 in the revision table above; the
uncensored swap is not a like-for-like replacement.



I read the saved `ARCHITECTURE.md`, `README.md`, and `PAPER.md` artifacts and
inspected the HTML structure, controls, copy, and pipeline content in every
`EXPLAINER.html` and `SLIDES.html`, using the saved browser-check evidence for
interaction behavior. Scores reward accurate, complete, readable content and
working presentation behavior; they do not award points merely for required
words being present. The human scores therefore supersede the prior checker
totals for ranking quality, while the automated values remain for diagnosing
extractor behavior.

This table is Megumi's revision of the GPT draft (2026-12-05). Where I had
independent evidence from re-running the merged checkers on the saved
artifacts and reading the products, I corrected GPT's human scores; where I
had none, I kept them. The corrections:

  16 scored the HTML structure without running the page.
- **occamy-ornith M4 15 → 11.** The canvas diagram never draws: `parseM()` is
  a stub that always returns `[]`, so `ctx.moveTo(...parseM(ep.path))` throws
  on the first edge of every frame and `render()` aborts before any node or
  edge draws (no try/catch; only a near-invisible grid paints). The page's
  shell and controls work, so it stays above the dead t10 page — but the
  diagram is the product, and it is blank.
- **agents-a1-apex M2 11 → 14.** GPT called the README "thin"; it is the most
  detailed of the finals (13,776 bytes, 2,093 words, 23 headings). Its only
  auto fail is the missing `## Overview` heading — the overview content is
  present as three rich paragraphs under `# Aidon`. Heading-strictness false
  fail, same pattern as agents-a1's M2 (brief but complete, 14/14).
- **agents-a1 M1 8 → 9.** Re-ran the merged M1 checker on the saved file:
  the model drew a file-structure diagram (nodes are source files, so
  GoalRunner / verify_plan / ApprovalGate / repair / Memory never appear as
  node labels; no Execute mode, no live node), but the prose does describe
  the repair loop and the 3-attempt limit — it fails only because it spells
  "three" instead of the digit "3", and the gate sentence puts "live" before
  "approval". Two prose false-fails, not one.
- **cyber-tiel M4 15 → 13.** The page throws on load (`Cannot read
  properties of undefined (reading 'cx')` — an edge references a node id
  missing from the `BBOX` map) and Restart is broken (stage goes to 0, not
  1), so it is not the best M4 of the five. But the rendered page is strong
  and the static checks under-count it: the 17 stages tell a coherent story
  (goal → runner → research → recall → DAG → sandbox → verify → repair →
  approval → live → learn), the copy is good ("Verify deliverables by code
  — evidence, not assertion", "Human decides before any live action.
  Fail-closed on timeout"), and Step/Play/Pause and the stage indicator all
  work. The "missing pipeline terms" and "thin content" auto-fails measure
  the static HTML — the terms are in the JS stage data and do appear when
  the page renders.
- **cyber-tiel M5 note.** The score (2) stands, but the product is not "a
  single non-navigable slide" — it is a 1.6K JSON `{"mode":"thinking",...}`
  blob, no HTML at all. The model planned a 6-slide deck in reasoning, then
  emitted only the blob and stopped on its own (finish_reason stop,
  4,493/32,768 tokens, not truncated).
- **agents-a1-apex M2 note.** "Thin README/deck" corrected to "thin deck":
  the README is detailed; the deck is the thin one (220 words, 11,939 bytes).

## Temp-sweep finding (2026-12-05)
- **M2/M1-M4 rescore:** fixed extractors recovered M2 to 12–14 across finals (was 1/14 everywhere) — rescored from saved `generation.json`/artifacts, no regeneration. M4 browser checks rerun (real scores).

## Pending

- Human review of the current SC117, Inkling, Caveling, and Swift builds (UDQ and uncensored agents-a1-apex only if a complete historical record is wanted). GSQ is dropped (2026-12-11, replaced by SC117); no GSQ human review is owed and its row above is historical. No `visual_judge` record exists in the Archie v3 checks files.

_Updated 2026-12-05 by Megumi (human-review revision of the GPT draft)._

Note (SC117 recal 2026-12-09, RS 1.8.1, q4/128K, k4v n12/mtp1): `qwen4-35b-gsq-sc117` m1–m5 screening totals by temp: t0.0=67/79, t0.7=70/79, t1.0=67/79 → opt **t0.7** (tie-break lower temp n/a). Per-milestone screen (t00/t07/t10): m1 13/14/12, m2 13/13/13, m3 15/15/15, m4 14/16/14, m5 12/12/13. Auto-checker only; human review pending.

Audit note (2026-12-11): the canonical cells above retain the recorded
temperatures, but later on-disk sweeps do not all agree with those labels.
Occamy Apex totals 62/67/66 at t0.0/t0.7/t1.0, Occamy Ornith 70/66/65,
Agents-A1 61/61/62, Cyber-Tiel 57/57/57, and Caveling t0.0 is 67 rather
than 65. Changing a battery temperature is a roster decision, so this
record does not silently relabel the canonical cells.

M1 mermaid rescore (2026-12-13): the M1 `mermaid_renders` check was
not-run (`ok: null`) for all 48 M1 runs because `mmdc` was not installed
when they were scored; since the score counts only `ok: true` out of 18,
every run lost that point regardless of diagram validity (max 17/18).
Fixed in the harness (`m1/archie_eval.py::mermaid_render_check` now
passes a Puppeteer `--no-sandbox` config — a bare `mmdc` cannot launch
Chromium in this environment) and re-scored offline from the saved
`ARCHITECTURE.md` artifacts with mmdc 12.2.0: 42 diagrams render (+1
each), 4 have invalid Mermaid syntax and now correctly record as failed
(caveling-gsq opt-t07, cyber-tiel t10, occamy-1.0-apex opt-t00,
occamy-ornith t00), 2 have no Mermaid block (unchanged). Original
`*.checks.json` files are preserved; rescored reports sit beside them as
`*.checks.rescored.json`, and the three SC117 sweep summaries have
`summary.rescored.json` counterparts (winner temperatures unchanged).
Tables above updated for the automated numbers only; human scores are
unchanged. Corrections to earlier notes: SC117 M1 screens (t00 sweep)
13/14/12 → 14/15/13 and temp totals 67/70/67 → 68/71/68. The finals
`agents-a1-apex` rows retain their recorded values: the saved singles
under those labels are the uncensored-swap artifacts (orig 7/8/9 →
rescored 8/9/10), which the sweep row above reflects. Follow-up same
day: the `diagram_repair_loop` check had a first-match bug — its
sandbox lookup matched a runtime node's `_run_sandbox` helper label
before the real Sandbox node, false-negative-ing correctly drawn loops
(e.g. Sandbox → SandboxResult → Repair → Executor → Tools → Sandbox).
Fixed to accept any sandbox/repair node pair with a two-way cycle
(regression test added), and all 48 runs re-scored again: 14 more runs
gained the loop point (25 now pass it), including the canonical SC117
t0.7 screen (15 → 16/18; screens 15/16/14, temp totals 69/72/69).
Tables updated again; human scores unchanged. Scorer tightening
(same day): `diagram_repair_loop` now also requires an
attempts-exhausted exit from the loop (explicit exhausted edge,
attempts decision, plan-repairs exit, or failure branch to a terminal
node), and `diagram_gate_before_live` requires a reject/timeout
fail-closed branch — a cycle with no exit, or a gate with no closed
exit, is not a valid Aidon flow. Re-scored again: 14 runs lost a point
(25→14 pass the loop check; the canonical SC117 t0.7 screen is
unaffected at 16/18 via its plan-repairs exit). Optimum temps flip for
Inkling (t0.0-tie → t1.0 sole, 72) and UDQ (t0.0-tie → t1.0 sole, 70);
SC117 remains t0.7 (68/72/69). Tables updated; human scores unchanged.
Human-review correction (same day): the exhaustion acceptance above
was too lenient — code review of Aidon shows execution attempts
return `RunReport("failed")` directly at `attempt == max_attempts`
(plan_run.py), before any plan repair, so a plan-repairs diamond exit
does not credit execution exhaustion. Form D removed; only an
execution-level exhausted exit counts. Re-scored again: exactly one
run changes — the canonical SC117 t0.7 screen (16 → 15/18, matching
the human deduction for the missing exhausted arrow), SC117 totals
67/71/69, total 71. No optimum temps change. Ranking is now Inkling
72 sole first, SC117/GSQ tied 71.
