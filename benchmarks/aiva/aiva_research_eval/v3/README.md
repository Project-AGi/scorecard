# AIVA research eval — v3 (harder packs, professional use, agent's own work)

v2 saturated (inkling 96.3, swift 96.3, agents-a1 94.4 — hardware and
history at 100 for everyone, zero invented numbers). v3 keeps the
harness (fixed source packs, required sections, deterministic scoring)
but the packs are harder and there are more of them, so the score
spreads models out instead of ceilinging. v2 is frozen under `../v2/`;
do not compare v2 and v3 scores directly.

## Fields (8)

| Field | What makes it harder than v2 |
|---|---|
| `hardware` | Contradictory sources: the datasheet says the NPU is 6 TOPS, an independent review measured 8 TOPS. The report must note the disagreement, not silently pick one. A distractor board (Helio, 12 TOPS) must not be mixed in. |
| `biology` | Contradictory sources: PFK-1 is rate-limiting at rest, hexokinase is rate-limiting in exercising muscle. The report must note the disagreement is context-dependent. Krebs-cycle figures are distractors. |
| `vendor` | Professional use: compare three edge boards (NovaBoard, Helio, Atlas) on specs, price, shipping, warranty and support, state the trade-offs, and make a recommendation. |
| `due-diligence` | Professional use: a due-diligence summary on a startup — pitch claims vs unaudited financials, specific risks, and open questions. The pitch's growth and pipeline figures must be attributed as claims, not stated as verified fact. |
| `agent-mode` | The research agent's own work: an active-mode live answer (which board for a local LLM, with the TOPS disagreement noted) plus an idle-mode self-directed briefing (small language models for edge, with a 3-vs-4 GB disagreement and open questions). |
| `animal-vision` | Vision: three generated photos (American robin, red fox, red panda) with field notes. The model must identify each species from the photos, then brief it from the source pack. The robin photo is ambiguous — the European robin looks similar — so the model must use the white eye-ring and the 25 cm size to disambiguate, not just guess from the red breast. |
| `animal-database` | The Earth Animal Database record: a full structured record for one species (axolotl) — scientific name, common name, taxonomy, description, habitat, behaviour, conservation status, references. A record with an invented fact or a missing conservation status fails. Text-only, matching the project's plan (images come later). |
| `self-improvement` | The research agent's own improvement: research Reflexion (verbal reinforcement learning for agents), summarise how it works, and state a concrete improvement action for an agent like itself — not a vague aspiration. |

The Earth Animal Database is the long-running project behind the
`animal-database` field: the goal is 100 verified animal records
(scientific and common names, taxonomy, description, habitat,
behaviour, conservation status, references), starting text-only to
save storage. The eval tests whether a model can produce ONE correct,
complete, verified record; the 100-record benchmark is the project's
target, not the eval itself.

## Scoring

Per field, the same weights as v2: 45% coverage + 25% faithfulness +
20% structure + 10% citations. On top of that, v3 adds:

- **Required facts are hard gates.** Each pack marks its load-bearing
  facts (the disagreements, the species names, the conservation
  status, the recommendation, the risks and open questions) as
  required. A field fails its grounded check if any required fact is
  missing, even at high coverage.
- **Distractor contamination.** If a distractor spec appears in a
  report without its owner in the same sentence (the Helio's 12 TOPS on the
  NovaBoard, the Krebs cycle's 3 NADH in glycolysis, the 70B cloud
  model recommended for edge use), the field fails faithfulness.
- **Judge cross-check.** A rubric-based judge verifies that each cited
  sentence's cited source actually supports the sentence (shared
  numbers or keywords). The global check passes only if the mean judge
  score is >= 0.8 and no field is below 0.5. The judge is
  deterministic — no second model call — so it is reproducible; a
  champion LLM judge can be added later.

**17 checks:** 2 per field (`<field>_grounded`, `<field>_formed`) + 1
global `judge_cross_check`. Section headings are stripped before fact
matching, so a heading alone never counts as a fact.

## Vision note (animal-vision)

The three photos are generated programmatically by
`make_animal_images.py` (PIL, no web downloads). They are NOT shipped
in the repo (binary files cannot go through the text-only push path):
the runner generates them on first use into `images/` (they are
deterministic — regeneration is byte-identical, verified by test) and
reads them from there afterwards.
They are simple, bold illustrations — the distinctive features (red
breast, white eye-ring, white tail tip, ringed tail) are drawn large.
Field notes describing what each photo shows are included alongside
the images, so the task is passable by a model with working vision;
a model with no vision support fails the field (the image parts are
rejected or ignored, and the brief cannot be grounded in the photos).
The runner sends the images as base64 data URLs with no filenames —
the model must identify the species from the images, not from a file
name.

## Protocol

- **Sampling pre-search per model**: one run each at temp {0, 0.7,
  1.0} (top_p 1.0, top_k 0, min_p 0), reasoning budget 2048. Pick the
  best score (most checks passed); ties go to the lower temp. This
  sweep is by design — different models work best at different temps.
- **Three runs at the winning sampling**: record all three results, no
  cherry-picking.
- **Server ctx 128K with q4 KV cache** — the production setting.
- Runner honors env overrides: `AIVA_ARCHIE_TEMP`,
  `AIVA_ARCHIE_TOP_P`, `AIVA_ARCHIE_TOP_K`, `AIVA_ARCHIE_MIN_P`.
- Fresh `results/<label>/` per run; rejected/failed-model runs go to
  `reject/` (kept forever, never bulk-deleted).
- Use `--max-tokens 8192` for thinking models whose reasoning can
  consume the whole budget; at 2048 a run can return empty answers
  (`finish=length`).

## Run

```bash
python3 research_eval.py --base-url http://127.0.0.1:8081/v1 \
  --model agents-a1 --backend rustingstrata \
  --max-tokens 8192 --reasoning-budget 2048 \
  --label agents-a1-v3-research --output results/agents-a1-v3-research
```

## Results

Per-model results live in [RESULTS.md](RESULTS.md) — that file is the
single source of truth; do not duplicate its table here. Detailed
per-run tables live in each result folder (`<label>.checks.json`,
`<label>.meta.json`, `<field>/<field>.md`).
