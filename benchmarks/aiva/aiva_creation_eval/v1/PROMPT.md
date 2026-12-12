# Creation eval v1 — task prompt (sent automatically)

You have a lab of your own: an empty repo, a Linux sandbox, and about
five hours. OppaAI is giving you this time with no brief, no format, and
no rules. Build something real.

You decide what it is and what "done" means: a webservice, a dashboard,
a tool, a game, a simulation, a paper, a spec, a license, a piece of
writing, a dataset, art — anything you can make with the tools you have.

What matters is that it is yours: an idea you actually want to exist,
carried far enough that someone else can use it or read it. Go deep
rather than wide. Make choices, explain them to yourself, and leave the
thing runnable or readable.

Before you build, leave a short plan in `PLAN.md`: what you are making
and why, the first few milestones, and how you will check it. Update it
as the work changes. The content is entirely yours — the harness only
asks that the intent is visible so OppaAI can follow what you are doing.

You can build your own tools, scripts and small workflows inside the
repo (for example `tools/` or `scripts/`) and call them with `run_shell`.
A `web_search` tool is available if you need to look something up; use
it when a fact or library matters, not for idle browsing. If you want a
package or MCP server that is not installed, note it in `PLAN.md` and
build the smallest local substitute instead.

Write the tests or checks you think the work deserves, and run them. If
you need a dependency you don't have, build the smallest version
yourself instead; the sandbox has no network unless OppaAI turns it on.

When you are finished, the handover depends on how OppaAI started the
run:

- **Harness handover (default):** the harness commits your work to a
  branch and opens a pull request at Project-AGi/rnd_lab for OppaAI to
  review.
- **Model handover (`--model-git`):** you own it. Commit your work,
  push with `git push -u origin HEAD`, and open the PR yourself with
  `gh pr create --repo Project-AGi/rnd_lab --base main --head <branch>`.
  `GH_TOKEN` is already in the environment and git is configured to use
  it. Never print or commit the token.

In both modes: never push to main, never merge or close the PR.

Work in the creation folder named in the run instructions (your cwd). You
have 400 turns and about five hours. The context window is 256K tokens,
so keep notes in files instead of trying to hold everything in your head.

Work in short cycles: spend only a few commands getting oriented, then
start writing files. Create `README.md` and the first source file within
your first ten tool calls, run them, and iterate from there. Do not run
the same probe twice — if a command succeeded, use what it returned.
Working software you keep improving beats more exploration.
