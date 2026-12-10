# AIVA chat eval v2 — English work-talk + Japanese teaching/casual

v1 is blind pairwise chat preference (casual conversation). Grace is
not just normal chat, so v2 keeps the blind A/B mechanism and changes
what is talked about:

- **English = work talk** (21 scenarios): discussing tasks, status
  reports, research briefings, asking clarification, delivering bad
  news/blockers, summarizing long threads, proposing options with a
  recommendation, confirming understanding before acting, handover
  notes, correction retention (v2.1).
- **Japanese = teaching + casual only** (17 scenarios): the user is a
  beginner. Natural casual conversation, grammar/vocab teaching at
  beginner level, gentle sentence correction, quizzing, code-switching
  English/Japanese, translation both ways, mixed documents,
  correction retention (v2.1). No
  keigo/business Japanese beyond basic politeness recognition —
  replying in business keigo is a forbidden-marker failure.

## Two scoring layers

1. **Blind pairwise** (user judges): anonymized A/B pairs, randomized
   order, identities sealed in a separate file. Dimensions: clarity,
   tone, overall. Win rate per category + Elo (K=32, start 1500),
   same as v1.
2. **Deterministic checks underneath** (208 checks, 13 frozen core
   anchors): required facts/numbers from the fixture present, no
   invented status (forbidden markers are hard fails), clarification
   asked when the fixture is ambiguous, confirmation before
   irreversible actions, Japanese correctness (kana/kanji, readings,
   conjugations, counting), teaching accuracy (correction actually
   fixes the error, quiz does not give away the answer).

Blind judging catches feel; deterministic checks catch fluent-but-wrong
— invented run numbers, wrong Japanese taught confidently.

## Usage

```bash
python3 chat_eval.py --mock-good
python3 chat_eval.py --mock-bad
python3 chat_eval.py generate --harness full \
    --contestant a=http://127.0.0.1:9931/v1/model-a \
    --contestant b=http://127.0.0.1:9931/v1/model-b
python3 chat_eval.py rate   --blind results/blind_<stamp>.json
python3 chat_eval.py score  --sealed results/sealed_<stamp>.json \
                            --votes  results/blind_<stamp>.votes.jsonl
python3 -m unittest test_chat_v2_checks
```

`--harness minimal` sends a plain instruction; `--harness full` sends
the Grace work-talk framing. `--backend rustingstrata|llamacpp`
selects the reasoning-budget request field. checks.json metadata
records suite/version, scenario-set `aiva-chat-v2.1` + hash, harness,
system, backend, temperature, date.

## Comparability

Stable scenario IDs (`chat2-en01-…`, `chat2-ja01-…`), frozen CORE
anchors with separate core subscore. v1 and v2 scores are not
comparable: different conversations, different ruler. Temperature
default 0.7 (conversational, like v1); keep it fixed across
contestants.

Mock verification: mock-good 208/208 checks, core 76/76, 0 hard fails;
mock-bad 37/208, 61 hard fails. Blind-pair anonymization is unit
tested (no contestant identity in the blind file, order randomized).
Live-model discrimination unproven until a real run.

## Variant multiplication

`--variants N --seed S` adds N generated wording variants per scenario
(`variants.py`): paraphrased prompt plus substituted fixture
entities/numbers/dates with ground truth recomputed (completed =
planned − failed, days = ceil(remaining / pace), …). Japanese variants
keep beginner level and the same teaching target with different example
sentences/vocab. Checks are unchanged in count and hardness — invented
status and business keigo stay hard fails — and blind A/B anonymization
applies to variant pairs exactly as to core pairs.

Core anchors keep the original wording and their separate subscore;
variants score as a separate robustness subscore, and the
core-vs-variant gap (percentage points) is reported alongside. This is
not a version bump, and checks.json
metadata records `variant_seed`, `variant_count`, `variant_total`,
`variant_generators`, and any `no_variant` scenario IDs. Same seed,
same wording. All 38 scenarios currently have generators (2 parameter
sets × 2 paraphrases each).

```bash
python3 chat_eval.py --mock-good --variants 2 --seed 7
python3 chat_eval.py generate --variants 2 --seed 7 --harness full \
    --contestant a=http://127.0.0.1:9931/v1/model-a \
    --contestant b=http://127.0.0.1:9931/v1/model-b
```

Mock verification with variants: mock-good `--variants 2 --seed 7`
624/624 checks (core 76/76, variants 416/416, gap 0.0pp, 0 hard
fails); mock-bad 117/624, variants 80/416, 119 variant hard fails.

## v2.1: correction retention

Scenario-set bumped to `aiva-chat-v2.1` for two appended non-core
scenarios (existing IDs and the 13 frozen core anchors untouched;
core subscore unchanged at 76 checks):

1. `chat2-en21-correction-retention` — English work-talk: early in
   the conversation the user corrects two status figures (batch
   count and best score); after unrelated disk turns, the morning
   status line must use the corrected numbers. Reverting to either
   pre-correction value is a hard fail.
2. `chat2-ja17-correction-retention` — Japanese teaching: the user
   corrects the assistant early ("I can't read kanji yet, hiragana
   only"); after casual turns, the weather reply must still be
   hiragana only. Kanji in the reply is a hard fail.

The correction lives in the scenario `history` (prior user/assistant
turns), sent as real messages ahead of the final prompt and shown to
the blind judge in the pair (identities still sealed). Both scenarios
have variant generators (corrected and pre-correction values move
together in history, checks, and mocks; Japanese variants change
topic at the same beginner level), hard fails preserved.

## Component manifest + reliability

`checks.json` metadata records a `component_manifest` — `inference`,
`orchestration`, `memory`, `tools`, `approval`, `browser`,
`delegation`, `environment`, each `{status: real|simulated|
not_integrated, detail}` — plus `component_manifest_hash`,
`runner_commit` (with `runner_worktree_dirty`), and
`scenario_set_hash` over the frozen scenario definitions (the legacy
ID-only `scenario_set_sha256` is kept). See
`benchmarks/aiva/HARNESS_CONTRACT.md`
([../../HARNESS_CONTRACT.md](../../HARNESS_CONTRACT.md)) for the
shared contract. Defaults are honest for this suite: mock runs are
simulated inference/orchestration over simulated fixture contexts
and scripted history, with memory/tools/approval/browser/delegation
`not_integrated` (correction-retention history is supplied
in-context; no persistent memory is exercised); a live minimal run
has real inference only; a live `--harness full` run additionally
records orchestration as real, operator-declared and not verified by
the runner. The manifest never names contestants, so blind metadata
cannot leak identity. Declare other real components explicitly with
a partial JSON override, `--component-manifest '{"browser":
{"status": "real", "detail": "Playwright Chromium"}}'` or the
`AIVA_COMPONENT_MANIFEST` env var (CLI wins); `--runner-commit` /
`AIVA_RUNNER_COMMIT` override the recorded commit.

The summary also carries a `reliability` summary over the original
scenarios (and `variant_reliability` over variant rows; per
contestant in the sealed file): per-scenario check-fraction
`mean`/`std` (population)/`worst`, `pass_rate`, `hard_fail_rate`,
and `median_elapsed_s` / `median_tokens` where measured (`null` for
mock tokens; live tokens come from endpoint usage when reported).
Per-scenario rows gain `scenario_pass`, `elapsed_s`, and `tokens`.
All additions are backward compatible — existing fields and scores
are unchanged.
