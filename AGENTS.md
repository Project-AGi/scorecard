# Eval harness contract

Rules for any agent running evals in this repo. Follow exactly; do not improvise protocol.

## Screening

1. Archie v3 temp sweep (t0.0 / 0.7 / 1.0) to find the optimum temp.
2. Remaining suites ONCE each at the optimum temp.

Pinned versions — the same versions Qwen/Inkling ran, not the newest:

1. Archie v3 (temp sweep)
2. WebGame v2
3. Coding v3
4. Agent v3
5. Tools v3
6. Research v3
7. Safety v3
8. Co-work v2
9. Repair v4

## Final candidate

Latest eval versions, 3 temps, one run each.

Never 6x (temp sweep + 3 repeats) in either phase. Per-eval READMEs describing 6 runs are not the screening protocol.

## Frozen versions

- Archie v2 is frozen (2026-12-03). Never run it for screening.
- If a version is not listed above, do not guess — stop and ask.

## Running evals

- Dashboard queue only. No ad-hoc eval scripts. No parallel runs sharing an inference port.
- Pre-flight verify before any run: served model identity matches the queued model, ctx 131072, KV type recorded (f16 vs q4 results are not comparable), temperature as queued. Any mismatch: stop. Do not improvise.
- Register the model id once (dashboard "Register as Current"); results use that id/label. No invented path names.
- Invalid run (wrong version, temp, engine, or identity): remove its results. Do not push them to `dev`.

## Repo rules

- Commits authored `OppaAI <oppa.ai.org@gmail.com>` only.
- PR titles use a conventional prefix (`feat:` / `fix:` / `chore:` / `docs:` / `test:` / `refactor:`).
- Cross-repo references are written in full: `owner/repo#number`.
- OppaAI merges PRs himself. Do not merge.
