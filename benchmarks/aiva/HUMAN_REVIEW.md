# Preliminary screen — Archie + Web-Game, with human review

Archie and Web-Game together are the preliminary screen for back-end
agentic models: they eliminate models that cannot do AIVA's actual work.
They do not rank the survivors — ranking the survivors is the job of the
later evals (tools, repair, research, safety) plus inference performance,
recorded in [`BACKEND_SCREEN.md`](../BACKEND_SCREEN.md).

## The two gates

| Gate | Task | Automated checks | Human review |
|---|---|---|---|
| [Archie](aiva_archie_eval/v2/README.md) | One single-file animated HTML explainer of how Grace works | 25: required/forbidden words, no external URLs, working Play/Step controls, zero console errors, non-blank, drawn content, real motion | [RUBRIC.md](aiva_archie_eval/v2/RUBRIC.md) |
| [Web-Game](aiva_webgame_eval/v2/README.md) | One playable single-file restaurant-sim game | 23 when the scenario completes: welcome → start day → seat → order → cook → serve → pay, tables 2–4 seat customers, wrong-dish rejection, pause/resume, patience/reputation, day end, restart, mobile overflow | [RUBRIC.md](aiva_webgame_eval/v2/RUBRIC.md) |

The two gates test different failures, so a model must face both. Bonsai
passed Archie 24/24 and died 3/5 on Web-Game before the game started.
Agents-A1 scored 23 on Archie and 6/8 on Web-Game, dying at seat-customer.
Either gate alone would have let one of them through.

## Why the automated score is not enough

The checks are presence checks. A model can stuff a required word into a
hidden div, put a button on the page that changes a label without doing
anything, or ship `@keyframes` that move nothing meaningful — and still
score 25/25. This has happened: a locked 24 was vacuous emptiness, another
run was motion without function. The human review is what catches that,
and it is what the reviewer (OppaAI) does for every run that matters.

## Review procedure (both gates)

1. Open the saved `<label>.html` in a browser.
2. Look at the saved screenshots (Archie `<label>.png`; Web-Game desktop,
   ended, and mobile).
3. Click through it: Archie — Play, Pause, Step, Restart, and the stage
   indicator; Web-Game — play a full service cycle (seat, order, cook,
   serve, pay) and try a wrong dish.
4. Score it against the suite rubric (Archie: 7 categories; Web-Game: 7
   categories), 1–5 each, with specific evidence.
5. Record the verdict — see below. A 25/25 or 23/23 without a recorded
   human review is not a pass, it is an unreviewed score.

## Recording a verdict

Fill `visual_judge` in `<label>.checks.json` (both runners carry the field;
it stays `null` until a real review is performed), then note the verdict
next to the automated score in the suite `RESULTS.md` and in
`BACKEND_SCREEN.md`. Automated score and human verdict sit side by side;
neither replaces the other.

## Partial scores

A run that dies mid-scenario keeps only the checks it actually passed
(Web-Game partials read x/N — the denominator is the checks
reached, not 23). Never rank a partial total against a complete score.
Check `scenario_complete` in the checks file before quoting a number.

## Web-Game retest at the Archie optimum temp

Archie's pre-search picks each model's optimum temp (best score, ties to
the lower temp). A model is retested on Web-Game at that temp with
`--temperature`; the temp is recorded in `settings.temperature` in the
checks file. The temp-0 run stays on record as the v2 baseline.

## What the screen does not test

Multi-turn conversation, memory, persona, tool use, repo editing,
debugging loops, research, or safety — those are the other suites' jobs.
A model that passes this screen has shown it can follow a long spec and
ship working single-file HTML/JS. Nothing more, nothing less.
