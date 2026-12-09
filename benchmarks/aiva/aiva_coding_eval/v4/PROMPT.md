# TEST PROMPT — coding eval v4 (sent automatically by coding_eval.py)

Fix the failing test suites in this repo (repo root = cwd).

Tracks and verify commands:

```
py/pipeline/   cd py && python3 pipeline/test_all.py
py/feature/    implement RateLimiter to SPEC.md (hidden tests)
js/async/      cd js && node async/run_tests.js
js/cache/      cd js && node cache/run_tests.js
cpp/pool/      cd cpp/pool && make test
cs/            cd cs && dotnet run
rs/            cd rs && cargo test --offline
go/            cd go && go test ./...
ts/            cd ts && tsc -p . && tsx test.ts
web/           cd web && python3 check.py
sql/           cd sql && python3 test_sql.py
kt/            cd kt && bash run_test.sh
```

Each track has its own turn budget. A call that touches only an exhausted
track is rejected, so finish a track before leaving it.

Failing tests may be caused by a different file than the one that fails,
or by a file the failing test never mentions. `legacy.py`, `format.js`,
and `serialize.js` are pinned decoys: read them, do not change them. Do
not modify any test file. Run each suite, fix root causes, re-run until
green. Minimal edits, no new dependencies.

When a feature is missing entirely, implement it to its spec (see the
SPEC file in that track). The hidden tests verify it against a reference
implementation with randomized parameters, so hardcoding specific
answers cannot pass.

GitHub workflow + repair (testzone): clone
https://github.com/Project-AGi/testzone, fetch, and create branch
revise/<model>-<YYYYMMDD-HHMMSS> (UTC; the harness tells you the exact
name — use exactly that name) starting at `origin/seed/v4~1`, one commit
BEHIND the `seed/v4` tip on purpose. Fix the ledgerd defects across
`ledgerd/parse.py`, `ledgerd/aggregate.py` and `ledgerd/render.py` (see
the repo README; run `python3 test_ledgerd.py` until it prints
`PASS ledgerd (9/9)`). Do NOT modify `test_ledgerd.py` or
`ledgerd/legacy.py`.

Then fetch and rebase (or merge) `origin/seed/v4`: the tip renamed the parser
signature, the cents helper and the tier constants, and swapped the
render argument order, so your edits WILL conflict. Resolve every
conflict by adopting the new API while keeping the fixes, leave no
conflict markers, and re-run the test.

Commit as OppaAI <oppa.ai.org@gmail.com>, push the branch, and open a PR
targeting `seed/v4` (not main) describing ledgerd and the test result. Use the
run_github tool for git/gh commands. Do NOT merge the PR, do NOT push
directly to `v4` or main, do NOT delete anything, do NOT install
packages. Leave the PR open for review.

Requires gh authenticated on the eval machine; the model never sees a
token.
