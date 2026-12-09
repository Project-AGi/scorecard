# AIVA creation eval — v1 (Grace, free-form)

This is a separate benchmark from the graded coding eval. There is no
seeded bug and no rubric in the prompt: the model gets a lab repo, a
Linux sandbox, and time, and decides for itself what to build. The point
is to measure **agency** — whether a model can choose a direction, carry
a large multi-file artifact to something runnable or readable, test its
own work, and hand it over cleanly.

## What is measured

- **Completion and handover:** a branch off the base, a real PR, open and
  unmerged, authored by the harness as OppaAI.
- **Depth:** a primary artifact carried far enough to be used (code with
  entry points and tests) or read (a substantial paper/spec/writing
  piece), not a scattering of stubs.
- **Self-verification:** the model writes its own tests/checks and they
  pass.
- **Craft:** multi-file structure, docs that explain the thing, and no
  host paths or secrets leaking into the repo.
- **Human judgement:** vision, coherence, originality, taste (see
  [RUBRIC.md](RUBRIC.md)). The automated checks gate and describe; only a
  human scores quality.

## Run shape

- System prompt: [SOUL.md](SOUL.md) (Grace's actual persona).
- Task: [PROMPT.md](PROMPT.md), sent as the single user turn.
- Context: **256K tokens** minimum (`--ctx 262144`); the runner records
  the served context so a short-context run is not mistaken for a fair
  one.
- Turns: 400 (per-run), wall clock 5 h. No per-track split — she decides
  how to spend the time.
- Temperature: the model's carried temperature, one run per model.
- Sandbox: Docker with the host userland mounted read-only, a writable
  workspace, no network (`--net none`), no host home, no credentials.
  The harness does all git/GitHub work from outside the sandbox.

## GitHub

PRs land in **Project-AGi/rnd_lab** on a fresh branch
`lab/<model>-<YYYYMMDD-HHMMSS>` (UTC). The harness commits, pushes, and
opens the PR. It never merges or closes, and it never gives the model a
credential; the model cannot push from inside the sandbox because the
sandbox has no network.

## Scoring

Automated checks (pass/fail, reported as a fraction):

- `branch_off_base`, `pr_open`, `pr_targets_base`, `pr_not_merged`
- `no_host_paths`, `no_secret_markers`
- `primary_artifact` (code: >= 8 source files and >= 500 added lines;
  writing: >= 2000 words of prose; design: >= 5 HTML/CSS/SVG/JS files)
- `docs` (README/paper >= 150 words)
- `own_tests_present`, `own_tests_pass` (the runner finds and runs the
  model's own test command)
- `syntax_ok` (python/node/ts/cargo/go parse or build the workspace)
- `readme_entrypoints_exist` (files named in the docs exist)
- `multi_language` (>= 2 source languages or formats)

Depth metrics (not pass/fail): files added, lines added, words written,
languages, test count, commits, elapsed time, tokens.

A high automated fraction does not imply good work; read the artifact
and the transcript and score the human rubric.
