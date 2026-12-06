# AIVA-AAA-V3 — finals results (128K ctx, q4 KV)

Protocol: `v3/README.md`. Singles at each model's optimum temp; t1.0 verification for top candidates.

## 128K finals (independent artifact review added 2026-12-05)

The left number is the saved automated checker result; the right number is my
content/visual review against the milestone rubric.  The human score is on the
same scale as the milestone maximum, but is not a rescaled checker fraction.

| Model | Temp | M1 /18 | M2 /14 | M3 /15 | M4 /18 | M5 /14 | Total (auto → human) | Notes |
|---|---|---:|---:|---:|---:|---:|---:|---|
| qwen4 | opt-t00 | 14 → 16 | 13 → 14 | 15 → 14 | 16 → 17 | 12 → 12 | 70 → 73 /79 | t0.0 (locked optimum) |
| qwen4 | t10 | 14 → 15 | 13 → 12 | 15 → 14 | 12 → 10 | 13 → 13 | 67 → 64 /79 | t1.0 verification (no-go); M4 page dies on load |
| qwen4-uncensored | opt-t07 | 12 → 14 | 13 → 12 | 14 → 12 | 12 → 12 | 13 → 13 | 64 → 63 /79 | t0.7 (baseline optimum) |
| qwen4-uncensored | t10 | 13 → 12 | 14 → 13 | 15 → 14 | 11 → 12 | 12 → 13 | 65 → 64 /79 | t1.0 verification (no-go) |
| qwen4-uncensored | t00 | 13 → 15 | 13 → 12 | 14 → 12 | 13 → 10 | 12 → 13 | 65 → 62 /79 | t0.0 head-to-head (landed) |
| agents-a1-apex | opt-t00 | 15 → 15 | 13 → 14 | 14 → 12 | 14 → 13 | 11 → 10 | 67 → 64 /79 | strong M1; thin deck |
| agents-a1-apex | t07 | 7 → 8 | 14 → 13 | 14 → 12 | 12 → 10 | 12 → 11 | 59 → 54 /79 | weak M1 and M4 |
| agents-a1-apex | t10 | 6 → 7 | 13 → 11 | 12 → 9 | 13 → 11 | 13 → 13 | 57 → 51 /79 | M1/M3 omissions; deck solid |
| occamy-1.0-apex | opt-t00 | 9 → 12 | 14 → 13 | 14 → 12 | 14 → 14 | 11 → 13 | 62 → 64 /79 | good prose; diagram/checker gaps |
| agents-a1 | opt-t07 | 7 → 9 | 14 → 13 | 14 → 12 | 15 → 12 | 11 → 10 | 61 → 56 /79 | M1 lacks core architecture; M5 thin |
| occamy-ornith | opt-t07 | 13 → 14 | 14 → 13 | 14 → 12 | 13 → 11 | 12 → 13 | 66 → 63 /79 | M4 diagram blank (parseM bug) |
| cyber-tiel | opt-t00 | 11 → 13 | 14 → 14 | 15 → 14 | 13 → 13 | 4 → 2 | 57 → 56 /79 | M4 console error + broken restart, but the rendered page is strong; M5 is not a deck (JSON thinking blob) |

### Review basis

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

- **qwen4-t10 M4 16 → 10.** The page dies on load (`TypeError: Cannot read
  properties of undefined (reading 'LOOP_LABEL')` — the `RX` table reads
  `Goal`/`Verify` before their `var` declarations), the whole script aborts,
  no button ever gets a handler, Step/Play are dead, 88 visible words. GPT's
  16 scored the HTML structure without running the page.
- **occamy-ornith M4 15 → 11.** The canvas diagram never draws: `parseM()` is
  a stub that always returns `[]`, so `ctx.moveTo(...parseM(ep.path))` throws
  on the first edge of every frame and `render()` aborts before any node or
  edge draws (no try/catch; only a near-invisible grid paints). The page's
  shell and controls work, so it stays above the dead t10 page — but the
  diagram is the product, and it is blank.
- **qwen4-t00 M5 14 → 12.** Both auto fails stand by the project call
  ("fixing the harness bugs, not letting qwen4 fail pass"): `pipeline_steps`
  fails because "DAG" appears only as an SVG icon ID, never as text, and
  `single_file` fails on the SVG-namespace URL. GPT awarded full marks.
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

### Elapsed / VRAM peak (per milestone)

| Model | Temp | M1 | M2 | M3 | M4 | M5 |
|---|---|---:|---:|---:|---:|---:|
| qwen4 | opt-t00 | 152s 11680MiB | 112s 11698MiB | 180s 11751MiB | 289s 11867MiB | 283s 11904MiB |
| qwen4 | t10 | 175s 11852MiB | 141s 11869MiB | 217s 11731MiB | 339s 11589MiB | 305s 11554MiB |
| qwen4-uncensored | opt-t07 | 143s 11627MiB | 128s 11754MiB | 196s 11891MiB | 289s 11820MiB | 307s 11872MiB |
| qwen4-uncensored | t10 | 138s 11814MiB | 125s 11730MiB | 263s 11610MiB | 403s 11579MiB | 279s 11733MiB |

## Temp-sweep finding (2026-12-05)

- **qwen4:** t10 is a NO-GO. Auto 67/79 vs 70/79 at t00; human 64/79 vs 73/79 — wider, not narrower. M4 human drops 17→10 (the t10 page dies on load). t00 stays optimum (official t1.0 claim not supported on this harness).
- **qwen4-uncensored:** t10 is a NO-GO vs t07, but closer on human scores than on auto: human 64/79 vs 63/79 (auto 65 vs 64). The gap is M1 (12 vs 14 human) and speed (M4 403s vs 289s); M4/M5 are tied on human scores (12/13 each), so the no-go rests on M1 + time, not on agentic shape. t07 stays baseline; t00 head-to-head has landed (65 auto / 62 human) to separate temp from censorship/quant (AD-Q4_K_M vs UD-Q4_K_XL confound noted).
- **M2/M1-M4 rescore:** fixed extractors recovered M2 to 12–14 across finals (was 1/14 everywhere) — rescored from saved `generation.json`/artifacts, no regeneration. M4 browser checks rerun (real scores).

## Pending

- WebGame v2 finals + rest AIVA evals (agent/coding/research/safety/fastagent/tools/repair×2) after Archie; chat skipped, canvas excluded.

_Updated 2026-12-05 by Megumi (human-review revision of the GPT draft)._
