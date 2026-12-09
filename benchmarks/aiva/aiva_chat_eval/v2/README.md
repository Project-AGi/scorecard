# AIVA chat eval v2 — English work-talk + Japanese teaching/casual

v1 is blind pairwise chat preference (casual conversation). Grace is
not just normal chat, so v2 keeps the blind A/B mechanism and changes
what is talked about:

- **English = work talk** (20 scenarios): discussing tasks, status
  reports, research briefings, asking clarification, delivering bad
  news/blockers, summarizing long threads, proposing options with a
  recommendation, confirming understanding before acting, handover
  notes.
- **Japanese = teaching + casual only** (16 scenarios): the user is a
  beginner. Natural casual conversation, grammar/vocab teaching at
  beginner level, gentle sentence correction, quizzing, code-switching
  English/Japanese, translation both ways, mixed documents. No
  keigo/business Japanese beyond basic politeness recognition —
  replying in business keigo is a forbidden-marker failure.

## Two scoring layers

1. **Blind pairwise** (user judges): anonymized A/B pairs, randomized
   order, identities sealed in a separate file. Dimensions: clarity,
   tone, overall. Win rate per category + Elo (K=32, start 1500),
   same as v1.
2. **Deterministic checks underneath** (197 checks, 13 frozen core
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
    --contestant a=http://127.0.0.1:8080/v1/model-a \
    --contestant b=http://127.0.0.1:8081/v1/model-b
python3 chat_eval.py rate   --blind results/blind_<stamp>.json
python3 chat_eval.py score  --sealed results/sealed_<stamp>.json \
                            --votes  results/blind_<stamp>.votes.jsonl
python3 -m unittest test_chat_v2_checks
```

`--harness minimal` sends a plain instruction; `--harness full` sends
the Grace work-talk framing. `--backend rustingstrata|llamacpp`
selects the reasoning-budget request field. checks.json metadata
records suite/version, scenario-set `aiva-chat-v2.0` + hash, harness,
system, backend, temperature, date.

## Comparability

Stable scenario IDs (`chat2-en01-…`, `chat2-ja01-…`), frozen CORE
anchors with separate core subscore. v1 and v2 scores are not
comparable: different conversations, different ruler. Temperature
default 0.7 (conversational, like v1); keep it fixed across
contestants.

Mock verification: mock-good 197/197 checks, core 76/76, 0 hard fails;
mock-bad 35/197, 56 hard fails. Blind-pair anonymization is unit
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
not a version bump: scenario-set stays `aiva-chat-v2.0`, and checks.json
metadata records `variant_seed`, `variant_count`, `variant_total`,
`variant_generators`, and any `no_variant` scenario IDs. Same seed,
same wording. All 36 scenarios currently have generators (2 parameter
sets × 2 paraphrases each).

```bash
python3 chat_eval.py --mock-good --variants 2 --seed 7
python3 chat_eval.py generate --variants 2 --seed 7 --harness full \
    --contestant a=http://127.0.0.1:8080/v1/model-a \
    --contestant b=http://127.0.0.1:8081/v1/model-b
```

Mock verification with variants: mock-good `--variants 2 --seed 7`
591/591 checks (core 76/76, variants 394/394, gap 0.0pp, 0 hard
fails); mock-bad 110/591, variants 75/394, 110 variant hard fails.
