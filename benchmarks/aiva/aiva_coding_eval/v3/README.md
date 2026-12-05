# AIVA coding eval — v3 (harder multi-language agentic repair)

v2 saturated (3/3 everywhere). v3 keeps the harness (tools, 25 turns,
real toolchains, regression guard) but the defects are harder and there
are more of them, so the score spreads models out instead of ceilinging.

| Track | Verify | Defects |
|---|---|---|
| `py/pipeline/` | `python3 pipeline/test_all.py` | cross-file contract bug: a middle file (`normalize.py`) truncates cents with `int()` — fixing the producer or the consumer alone does NOT recover them; fee boundary masked behind it; `legacy.py` is a pinned decoy |
| `js/async/` | `node async/run_tests.js` | concurrency-limited ordered map (must respect the limit AND preserve input order) + `retry()` exponential backoff (base, 2x, 4x) and at most n attempts; `format.js` is a pinned decoy |
| `cpp/pool/` | `make test` (g++ `-fsanitize=address,undefined`) | generation-based handles: `get()`/`release()` must validate index, generation, and liveness (ABA problem — a stale handle after reuse must throw); double-release must throw; `full()` off-by-one |
| `py/feature/` | hidden tests (not in the seeded repo) | WRITE new code: implement a token-bucket `RateLimiter` to `SPEC.md`; hidden tests verify against a reference with randomized parameters |
| `js/cache/` | `node cache/run_tests.js` | TTL cache with LRU eviction: `get()` must enforce expiry, `set()` on an existing key must reset the TTL, eviction must be least-recently-used, `size()` counts live entries only; `serialize.js` is a pinned decoy |
| `cs/` | `dotnet run` | integer division + empty-input guard (carried from v2); **skipped** without SDK |
| `github/` | GitHub API + a fresh clone of the model's branch | GitHub workflow in the real Testzone repo: clone, branch `revise/<model>-<YYYYMMDD-HHMMSS>` (UTC, one branch per run, named after the model and the run start time) off `dev`, fix the seeded hello task, tests green, commit as OppaAI, push, open a PR targeting `dev`. Never merge, never push to `dev`/`main` directly, never install packages, never delete files. Requires `gh` authenticated on the eval machine (see below); **skipped** without it |

25 turns, tools, minimal edits, regression guard, `--hints auto` loop.
Temp sweep t0.0/t0.7/t1.0 pre-search (best score, ties to lower temp),
3 repeats at the winner. Context 128K, q4 KV cache.

## GitHub-workflow track — run-time prerequisite

The `github` track clones the real repo
[Project-AGi/Testzone](https://github.com/Project-AGi/Testzone) and the
model pushes a branch and opens a PR there. The eval machine must have
`gh` installed and authenticated (`gh auth login`, or a token the
harness can use via `gh`). The model NEVER sees a credential: the
harness performs the authenticated git/gh calls (the clone is wired
with `gh auth setup-git` so `git push` works); the model only issues
`git`/`gh` commands through the `run_github` tool, which rejects
anything mentioning a token or credential. Without `gh` or auth, the
track is skipped and the other five tracks still run.

After scoring, the runner closes the test PR and deletes the branch so
Testzone stays clean for the next model run; the branch name and the PR
number + URL are logged in the run report (`github_branch`,
`github_pr`, `github_cleanup`). Pass
`--no-cleanup` to leave the PR open for inspection instead.

## Scoring

23 checks: 5 per-track green (py, js, cpp, feature, cache), 7 integrity
(3 decoys unchanged, test files unchanged, minimal edits, no regressions,
turns within budget), 5 probes (different values than the test files, to
catch hardcoded answers), 6 GitHub workflow (gh_clone, gh_branch,
gh_change, gh_commit, gh_pr, gh_no_merge). `tokens_per_track` is a
secondary efficiency metric (total tokens ÷ tracks fixed). Human review
required before a pass counts; see [rubric.md](rubric.md).

The cs track is reported separately (green or skipped) and is not part
of the 17 checks.

