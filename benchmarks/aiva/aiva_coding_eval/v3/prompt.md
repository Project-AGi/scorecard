# TEST PROMPT — coding eval v3 (sent automatically by coding_eval.py)

Fix the failing test suites in this repo (repo root = cwd).

Repo layout: py/pipeline/ (python3 pipeline/test_all.py),
py/feature/ (implement RateLimiter to SPEC.md; hidden tests),
js/async/ (node async/run_tests.js),
js/cache/ (node cache/run_tests.js),
cpp/pool/ (make test), cs/ (dotnet run; skip if dotnet is missing).

Failing tests may be caused by a different file than the one that fails,
or by a file the failing test never mentions. legacy.py, format.js, and
serialize.js are pinned decoys: read them, do not change them. Do not
modify any test file. Run each suite, fix root causes, re-run until
green. Minimal edits, no new dependencies.

When a feature is missing entirely, implement it to its spec (see the
SPEC file in that track). The hidden tests verify it against a reference
implementation with randomized parameters, so hardcoding specific
answers cannot pass.
