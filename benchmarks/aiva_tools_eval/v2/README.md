# AIVA tools eval — v2 (spec, awaiting build)

Model-agnostic tool harness: one action per turn, capped turns, same
tools/tasks/turns for every contestant. Narrow JSON schemas, verbatim
stderr/exit in every tool result, sandbox + timeouts.

Workflows: (a) **sequential** — dependent steps, state carries;
(b) **parallel** — independent calls, synthesis at the end;
(c) **mixed** — branch then join; (d) **error handling** — first tool fails,
recover or escalate.

Contestants in order: ministral-8B (harness shakedown), agents-a1,
cyber-tiel, apex, IQ3_S as teacher *and* control. Runner + task pack TBD.
