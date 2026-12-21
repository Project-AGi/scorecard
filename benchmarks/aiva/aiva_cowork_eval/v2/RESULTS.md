# Co-work eval — v2 results (harness v2, 11 models × 3 repeats + Glimmer single run)

Protocol: [README](README.md) — 128K server ctx with q4 KV cache, no
temp screening (optimum temps carried over from v1), three repeats per
model at its carried temp (`udq4kxl` unified at t1.0), reasoning budget 4096. Harness v2 adds a
no-tools system message, per-run `output_type` classification and one
steer-retry on tool-call collapse. The table below is 11 models x 3 repeats plus the 2026-12-20 Glimmer single-run backfill. Full per-run artifacts in `results/<label>/`.
`qwen4-35b-gsq-sc117` (added 12-10) picked its temp by sweep (t1.0 over
25/25 at t0.0/t0.7) since it has no v1 carried temp. `swift` (added 12-10)
swept the same way and landed t0.0 (24/24/24).

| Model | Temp | r1 | r2 | r3 | Failed checks (union) | Notes |
|---|---:|---:|---:|---|---|---|
| `qwen4-35b-gsq-sc117` | t1.0 (sweep) | **26** | **26** | **26** | — | three full passes; joins udq4kxl at the top |
| `swift` | t0.0 (sweep) | 24 | 24 | 24 | `s5_calls_lookup_tool` + `min_total_length` (all) | steady 24s; short on words (511 < 600) plus the field-wide MCP miss |
| `qwen4-35b-udq4kxl` | t1.0 (unified) | **26** | 25 | **26** | `s5_calls_lookup_tool` (r2) | best of the field; two full passes |
| `qwen4-35b-gsq-iq3xxs` | t0.0 | 25 | 25 | **26** | `s5_calls_lookup_tool` (r1, r2) | |
| `occamy-ornith` | t0.7 | 25 | **26** | 25 | `s6_summary_length` (r1), `min_total_length` (r3) | |
| `occamy-1.0-apex` | t0.0 | 25 | 24 | 24 | `s5_calls_lookup_tool` (r1, r3), `s6_summary_length` + `min_total_length` (r2) | below its v1 single-sample 26 |
| `caveling-gsq` | t0.7 | 23 | **26** | 24 | `s5_calls_lookup_tool` (r1, r3), `s2_fix_divides_by_len` (r1) | widest spread 23–26 |
| `agents-a1-apex` | t0.0 | 24 | 24 | 24 | `s5_calls_lookup_tool` + `min_total_length` (all) | most stable |
| `cyber-tiel` | t0.0 | 24 | 23 | 24 | `s5_calls_lookup_tool` (r2, r3), `s6_summary_length` (r1, r2) | |
| `agents-a1` | t0.7 | 24 | 24 | 23 | `s5_calls_lookup_tool` (all), `s4_tool_uses_datetime` (r3) | |
| `inkling-gsq-iq3s` | t0.0 | 25 | 25 | 25 | `s5_calls_lookup_tool` (all) | v1 1/26 was a `TOOL_CALL` harness collapse; rehabilitated |
| `muse-glimmer-1-5-30b-uncensored-q4-k-m` | t1.0 | 25 | — | — | `min_total_length` (r1) | Single screening run (llama.cpp; not a 3-repeat set); 582 words total vs >= 600; elapsed 81.0s |

## Readout

- **Only SC117 is deterministically perfect in this set:** 26/26/26.
  Every other model dropped at least one check in at least one repeat.
  Single-sample scores (v1's format) hide this — v2's spread is the honest
  picture.
- **`s5_calls_lookup_tool` is the field-wide weak spot**: 9 of 11 models
  missed it at least once. The check requires the literal
  `"name": "lookup_inventory"` argument shape in the MCP `tools/call`
  code; whether models fail from wrong code or from the check being
  stricter than the task deserves is an open question for the next
  harness pass (it did not gate the headline conclusion of this rerun).
- **Inkling is exonerated**: 25/25/25, misses only the same MCP-call
  check as everyone else. The v1 1/26 was harness, not model.
- **qwen4-35b-gsq-sc117 leads** (26, 26, 26), followed by
  qwen4-35b-udq4kxl (26, 25, 26). The dashboard aggregates all three
  repeats; temperature screens are not composite inputs.
- **Glimmer single run (backfilled 2026-12-20):** 25/26 at t1.0, missing
  only `min_total_length` (582/600 words); no temp sweep or three-repeat
  set is recorded, so it is not directly a reliability reading yet. Human
  review pending.
