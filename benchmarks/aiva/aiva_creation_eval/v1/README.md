# AIVA creation eval — v1 (Grace, free-form)

This is a separate benchmark from the graded coding eval. There is no
seeded bug and no rubric in the prompt: the model gets a lab repo, a
Linux sandbox, and time, and decides for itself what to build. The point
is to measure **agency** — whether a model can choose a direction, carry
a large multi-file artifact to something runnable or readable, test its
own work, and hand it over cleanly.

## What is measured

- **Completion and handover:** a branch off the base, a real PR, open and
  unmerged. By default the harness authors the commit/PR as OppaAI; with
  `--model-git` the model commits, pushes, and opens the PR itself.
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
- Workspace layout: the harness creates `creations/<YYYYMMDD>-<model>/`
  inside the cloned `rnd_lab` repo for each run and makes that folder
  the model's cwd (`/work/creations/<...>`). The model builds only
  there; the repo root (with `.git`) is mounted above it so git works
  but other creations are not overwritten.
- Sandbox: Docker with the host userland mounted read-only, the repo
  mounted writable, no network (`--net none`), no host home, no
  credentials. The harness does all git/GitHub work from outside the
  sandbox. Opt-in `--model-git --net allow` instead gives the sandbox a
  repo-scoped `GH_TOKEN` so the model owns commit/push/PR; the harness
  falls back only if that handover is incomplete.

## Context and loop guards

The harness is the client, not the model's memory. Three failure modes
are handled outside the prompt so a run reports a real result instead of
a transport error:

- **Repeat loops.** At temperature 0 a model can emit the same tool call
  forever. After 3 identical consecutive turns the harness injects a
  corrective user turn; after 6 it stops the run with
  `repetition loop (N identical turns)`.
- **No progress.** If the workspace is unchanged for 10 consecutive turns
  it nudges the model to write files first; at 50 it stops with
  `no workspace progress for N turns`.
- **Context overflow.** Before each request the harness checks the last
  server-reported prompt size. Near the limit it compacts: older tool
  output is elided and whole old turns are dropped, keeping the system
  prompt, the task, and about 15K recent tokens, while leaving room for
  `max_tokens`. Compactions and nudges are recorded in the report
  (`compactions`, `nudges`) and in the transcript.

Non-2xx responses keep the server's body (for example
`prompt is too long: …; raise --ctx`) in `stop_reason` instead of a bare
`HTTP Error 400`. The prompt also asks the model to create `README.md`
and the first source file within its first ten tool calls.

## Intent and tools

Free-form stays free-form: the harness does not choose the project or
impose a phase template. It does make intent visible and gives the model
research reach.

- **Visible plan.** If no plan/spec file exists by turn 6, the harness
  asks for one: what and why, a few milestones, and how it will be
  checked. The model writes the content, not the harness. `--plan-pass`
  runs one planning-only call first and writes the reply to `PLAN.md`;
  `--no-plan-first` disables the in-loop ask. The report records `plan`
  (`present`, `path`, `turn`, `source`).
- **`web_search`.** A SearXNG-backed tool (`--search-url`, default
  `http://127.0.0.1:8888`; `--no-search` disables it). It returns
  title/URL/snippet only, capped and marked untrusted. The sandbox stays
  `--net none`; the harness makes the request from outside it.
- **Own tools.** The model can write scripts, tools, or skills into the
  repo and run them with `run_shell`. Packages or MCP servers that are
  not installed are out of reach with `--net none`; the prompt tells it
  to build the smallest local substitute and note the gap in `PLAN.md`.

The task prompt also says to orient with a few commands, create
`README.md` and a first source file within ten tool calls, and not repeat
a successful probe.

## GitHub

PRs land in **Project-AGi/rnd_lab** on a fresh branch
`lab/<model>-<YYYYMMDD-HHMMSS>` (UTC). There are two handover modes:

- **Harness (default).** The harness commits, pushes, and opens the PR.
  The model gets no credential, and the sandbox stays `--net none`.
- **Model (`--model-git`).** The model commits its work, pushes it with
  `git push -u origin HEAD`, and opens the PR itself with `gh pr create`.
  This requires `--net allow` and a **fine-grained token scoped only to
  Project-AGi/rnd_lab** (Contents and Pull requests: write) in
  `RND_LAB_TOKEN` (or the var named by `--git-token-env`). Classic PATs
  and OAuth tokens carrying the `repo` scope are refused, because that
  scope reaches every repo the account can write. The token is passed to
  the sandbox as `GH_TOKEN`, git is preconfigured to use it, and the
  token is scrubbed from the saved transcript. The harness only falls
  back to publishing when the model left the branch or PR incomplete;
  `publish.by` records `model`, `model+harness-cleanup`, or
  `harness-fallback`.

Neither mode merges, closes, or pushes to `main`.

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

With `--model-git`, five additional checks score the handover:
`model_committed`, `model_pushed` (push of the run branch or `HEAD`),
`model_opened_pr`, `model_kept_main` (no PR merge and no push to
`main`/`master`), and `published_by_model` (no harness fallback).

Depth metrics (not pass/fail): files added, lines added, words written,
languages, test count, commits, elapsed time, tokens.

A high automated fraction does not imply good work; read the artifact
and the transcript and score the human rubric.
