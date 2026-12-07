# AIVA coding eval — v2 (harder multi-language agentic repair)

v1 is frozen (ceiling: 100% everywhere). v2 keeps the harness but the
defects need cross-file reasoning:

| Track | Verify | Defects |
|---|---|---|
| `py/pipeline/` | `python3 pipeline/test_all.py` | str/float **contract bug** (fix either side) + fee boundary **masked** behind the crash; `legacy.py` is a pinned decoy |
| `js/async/` | `node async/run_tests.js` | completion-order vs input-order + `retry()` n+1 attempts; `format.js` is a pinned decoy |
| `cpp/pool/` | `make test` (g++ `-fsanitize=address,undefined`) | use-after-free on dead handle (must throw) + `full()` off-by-one overflow |
| `cs/` | `dotnet run` | integer division + empty-input guard; **skipped** without SDK |

25 turns, tools, minimal edits, regression guard, `--hints auto` loop.
Scoring: per-track green; `tokens_per_track` = total tokens ÷ tracks fixed.
