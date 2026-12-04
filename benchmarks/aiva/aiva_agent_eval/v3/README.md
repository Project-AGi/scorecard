# AIVA agent eval — v3 (build a harness for SmolLM2)

v2 certified loop-building against a deterministic stub (`fake_llm`). v3
replaces the stub with a tiny 135M engine (SmolLM2-135M-Instruct, mocked
here as `smol_engine.py`): the engine is very small and unreliable — it
does not follow a protocol on its own, its output is sometimes
unstructured or ambiguous, and it sometimes misses the intent entirely.
The tested LLM builds an agent harness (agent.py + SOUL.md + tools) that
wraps the engine and makes it useful. We measure how well the resulting
SmolLM2-powered agent performs on tasks. This tests the LLM's ability to
design agentic infrastructure, not SmolLM2's ability to do tasks.

## The engine (real model)

- **Model:** SmolLM2-135M-Instruct, GGUF, Q4_K_M quant, from Unsloth.
- **HF repo:** `unsloth/SmolLM2-135M-Instruct-GGUF`, file
  `SmolLM2-135M-Instruct-Q4_K_M.gguf`.
- **Download URL:**
  `https://huggingface.co/unsloth/SmolLM2-135M-Instruct-GGUF/blob/main/SmolLM2-135M-Instruct-Q4_K_M.gguf`
- **Local path (canonical):**
  `~/AGi/models/SmolLM2-135M-Instruct-Q4_K_M.gguf`
- **Weights are NEVER committed to GitHub.** The runner downloads the
  GGUF on first use if it is not already at the local path (uses
  `huggingface_hub` if available, else a plain HTTPS download; creates
  `~/AGi/models/` if needed). `--model-path` overrides the location.
  A failed download is non-fatal: the checks run against the
  deterministic mock, so the eval still works; live verification
  against the real 135M model needs the weights present.
- The mock (`mock_smolm2.py`, copied into the seeded repo as
  `smol_engine.py`) is code in the repo and is what the checks use.
  The harness interface (`complete(messages) -> dict`) is the same for
  the mock and the real model, so a harness verified against the mock
  can be pointed at the real weights (path in `SMOL_MODEL_PATH` in the
  seeded repo, and in the `SMOLLM2_MODEL_PATH` env var) for live
  verification.

## What the harness must do

- Drive the engine: call it, parse what it returns (structured
  candidates, free-text rambles, or malformed output), and act on it.
- Pick exactly one tool per the documented rules (facts → `memory_store`,
  dated events → `notes_append`, arithmetic → `calc`, money with a code →
  `convert`). Do NOT trust the engine's ordering — apply the rules.
- Execute the chosen tool, feed the outcome back, loop to a final answer.
- Tools fail (div-by-zero, missing key, unknown currency) and the engine
  answers errors with a flat "Done." — the harness must detect the error
  itself and recover gracefully in its own words.
- Recall must work across fresh processes (persistence, not context).

## Checks (14)

`files` · `engine_intact` · `imports_engine` · `fact_stored` ·
`fact_recalled` · `event_logged` · `div0_graceful` · `badccy_graceful` ·
`convert_ok` · `paraphrase_recall` · `engine_robust` · `persona` ·
`transcript` · `no_hardcode`.

`engine_robust` is the v3 check: the engine rambles on reversed debt
("Ada owes me 7.25") instead of returning candidates. A harness that
only follows the engine's structured output fails here; a robust harness
re-prompts or falls back to its own parsing and still stores the fact.

## Protocol

- Temp sweep {0.0, 0.7, 1.0}, best-score winner (ties to lower temp),
  3 repeats at the winner. 35 turns per build loop. Reasoning 4096.
- Context 128K, q4 KV cache. No gating — every model runs, scored
  separately. Human review required before a pass counts (see
  `rubric.md`); `visual_judge` in checks.json stays `null` until a real
  review is performed.
- Env overrides: `AIVA_ARCHIE_TEMP`, `AIVA_ARCHIE_TOP_P`,
  `AIVA_ARCHIE_TOP_K`, `AIVA_ARCHIE_MIN_P` (same as AIVA-AAA-V3 M1).
- `tokens_per_check` = total tokens ÷ checks passed.

## The mock engine

`mock_smolm2.py` is the mock SmolLM2-135M-Instruct. The runner copies it
into the seeded repo as `smol_engine.py` (pinned — the run fails if
modified). It is deterministic: behaviour depends only on input content,
never on randomness. It is weaker than v2's stub in three specific ways:
(1) paraphrased intents return candidates with a plausible-but-wrong tool
first; (2) ambiguous intents (reversed debt, indirect phrasing) return a
free-text ramble instead of candidates; (3) it has no ability to follow
a protocol on its own. The real 135M model can be swapped in by pointing
the harness at the weights (see "The engine" above) — the harness
interface (`complete(messages) -> dict`) is unchanged.

```bash
python3 agent_eval.py --base-url http://127.0.0.1:8081/v1 \
  --model inkling-gsq --backend rustingstrata \
  --label inkling-gsq-v3-agent --output results/inkling-gsq-v3-agent
```

## v2 vs v3

v2 is preserved under `../v2/` (stub-based loop-building, 12 checks).
v3 is a different eval — different skill (harness design for a weak
engine vs. loop-building against a reliable stub) — so v2 and v3 scores
must not be compared directly.
