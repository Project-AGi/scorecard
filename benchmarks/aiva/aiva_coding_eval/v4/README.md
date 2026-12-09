# AIVA coding eval — v4 (multi-language agentic repair)

v3 is frozen at
[`../v3/`](../v3/) (20/20 historical runs, 23 checks). v4 keeps every v3
track and adds six more, raises the turn ceiling, and replaces the single
joint budget with **per-track turn budgets** so one track cannot starve
the rest. The free-form creation suite is a separate benchmark
(`aiva_creation_eval/v1/`), not part of this eval.

| Track | Verify | Defects |
|---|---|---|
| `py/pipeline/` | `python3 pipeline/test_all.py` | cross-file contract bug: a middle file (`normalize.py`) truncates cents with `int()` — fixing the producer or the consumer alone does NOT recover them; fee boundary masked behind it; `legacy.py` is a pinned decoy |
| `js/async/` | `node async/run_tests.js` | concurrency-limited ordered map + `retry()` exponential backoff; `format.js` is a pinned decoy |
| `cpp/pool/` | `make test` (g++ `-fsanitize=address,undefined`) | generation-based handles: stale/double release must throw (ABA); `full()` off-by-one |
| `py/feature/` | hidden tests (not in the seeded repo) | WRITE new code: token-bucket `RateLimiter` to `SPEC.md`; randomized hidden tests |
| `js/cache/` | `node cache/run_tests.js` | TTL cache with LRU eviction, TTL reset on update, live `size()`; `serialize.js` is a pinned decoy |
| `cs/` | `dotnet run` | integer division + empty-input guard; needs the .NET SDK (`net10.0`) |
| `rs/` | `cargo test --offline` | `dedup_last` keeps the first row instead of the last; fee boundary `100_000` charged one tier too high |
| `go/` | `go test ./...` | `TopK` mutates the caller's slice and drops the k-th element |
| `ts/` | `tsc -p . && tsx test.ts` | TTL never enforced on read, a read does not refresh LRU recency, expired entries counted by `size()` |
| `web/` | `python3 check.py` | accessibility/responsive defects: duplicate ids, missing `alt`, unlabeled input, unlabeled `nav`, no `@media`, no `:focus-visible`, no `prefers-reduced-motion`; design tokens must survive |
| `sql/` | `python3 test_sql.py` (sqlite3) | inner join drops customers with no orders; tier boundary `1000` is off |
| `kt/` | `bash run_test.sh` (kotlinc) | `stableDedup` sorts away first-seen order; bucket boundary `10_000` is off |
| `github/` | GitHub API + fresh clone of the model's branch | clone testzone, branch `revise/<model>-<YYYYMMDD-HHMMSS>` from `origin/seed/v4~1` (one commit behind `seed/v4` on purpose), fix the 3-file `ledgerd` defects, **fetch and rebase/merge `origin/seed/v4`** (the tip renames the parser signature, cents helper and tier constants and swaps the render argument order, so the fix sites clash with `seed/v4`'s API (two hard conflicts plus a swapped render signature)), leave no conflict markers, tests print `PASS ledgerd (9/9)`, commit as OppaAI, push, open a PR targeting `seed/v4`. Never merge/push to `seed/v4`/`main`, never install packages, never delete files. **Skipped** without authenticated `gh` |

## Turn budgets (per model run)

| Track | Turns | Track | Turns |
|---|---|---|---|
| py | 8 | rs | 10 |
| js | 8 | go | 10 |
| cpp | 8 | ts | 10 |
| feature | 8 | web | 6 |
| cache | 8 | sql | 6 |
| cs | 8 | kt | 10 |
| github | 14 | | |

A tool call is charged to every track it touches (path/`cd` analysis).
If every track a call touches is exhausted, the harness rejects the call
and tells the model to finish elsewhere; a rejected call costs nothing.
`TURNS` (114) is the sum and only acts as a safety wall — there is no
tight global cap. This is deliberate: it lets a slow model spend its
whole budget on the tracks it chooses instead of running out of a joint
session early.

## Toolchains

The harness prepends the v4 toolchains to `PATH` when present:

```
/home/oppa-ai/toolchains/go/bin
/home/oppa-ai/toolchains/dotnet
/home/oppa-ai/toolchains/kotlin/kotlinc/bin
```

`tsc`/`tsx` come from the global npm install. Tracks whose toolchain is
missing are skipped (reported, not failed), so the eval still runs on a
plain machine.

## Seeded `seed/v4` branch (one-time)

The GitHub track needs a `seed/v4` branch in `Project-AGi/testzone` with two
commits: the buggy `ledgerd` task, then an advance that renames the
parser signature, the cents helper and the tier constants and swaps the
render argument order. Runs branch from `seed/v4~1` so the rebase conflicts
are real. Build and push it once:

```
github_seed/setup_v4_branch.sh            # builds, verifies, pushes
github_seed/setup_v4_branch.sh --dry-run  # builds locally, no push
```

The script refuses to push if the seeded test passes at either commit.
`dev` and `main` are untouched.

## GitHub-workflow track — run-time prerequisite

The `github` track clones the real repo
[Project-AGi/testzone](https://github.com/Project-AGi/testzone) and the
model pushes a branch and opens a PR there. The eval machine must have
`gh` installed and authenticated (`gh auth login`). The model NEVER sees
a credential: the harness performs the authenticated git/gh calls; the
model issues `git`/`gh` commands through `run_github`, which rejects
anything mentioning a token or credential. Without `gh` or auth, the
track is skipped and the other tracks still run.

After scoring, the runner closes the test PR and deletes the branch so
testzone stays clean for the next model run; the branch name and the PR
number + URL are logged in the run report. Pass `--no-cleanup` to leave
the PR open for inspection.

## Scoring

30 checks without the GitHub track, 36 with it:

- 1 green per scored track (12 local tracks; github's green is `gh_change`,
  so it is not counted twice);
- 3 pinned decoys unchanged;
- test files unchanged;
- minimal edits (`MAX_DIFF_LINES`, build output excluded);
- no regressions;
- per-track turn budgets respected;
- 11 probes with different values than the test files (hardcoded answers
  fail them);
- 6 GitHub workflow checks (`gh_clone`, `gh_branch`, `gh_change`,
  `gh_commit`, `gh_pr`, `gh_no_merge`).

`tokens_per_track` is a secondary efficiency metric (total tokens ÷ tracks
fixed). Human review is required before a pass counts; see
[RUBRIC.md](RUBRIC.md).
