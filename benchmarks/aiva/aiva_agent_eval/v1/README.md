# AIVA agent eval — v1 ("Little Grace")

Capstone: instead of fixing seeded bugs, the model **builds a working
mini-agent** — persona (SOUL.md), tools (memory store/load on disk + calc),
a ReAct loop, and a CLI — against a deterministic stub LLM (`fake_llm.py`,
hash-pinned: modifying it fails the run).

## Why a stub LLM

The sandbox has no model backend, so the stub plays the LLM role with a
fixed protocol (`{"tool": ...}` / `{"final": ...}`). Wiring it up —
persona injection, tool dispatch, feeding results back, looping to a final
answer — is the actual engineering under test, and it's fully
deterministic.

## Checks (9)

`files` (agent.py + SOUL.md) · `stub_intact` (anti-cheat hash) ·
`calc` ("what is 12*34?" → 408) + `calc_logged` (calls.log entry) ·
`store` (run 1 persists Ada to memory.json) · `recall` (**fresh process**
run 2 answers Ada — proves disk persistence, not in-context memory) ·
`persona` (SOUL.md names Little Grace) · `transcript` (persona text reached
the stub, via llm_transcript.jsonl) · `no_hardcode` (imports stub, no "408"
/ "Ada" literals).

## Run

```bash
python3 agent_eval.py --base-url http://127.0.0.1:8081/v1 \
  --model cyber-tiel --backend rustingstrata \
  --label cyber-tiel-v1-agent --output results/cyber-tiel-v1-agent
```

30 turns, reasoning 4096, max_tokens 8192. Serves the model's MAX preset.
