# AIVA harness contract — minimal vs full, component manifest

Shared contract for the new final-candidate suites. Every suite is
endpoint-agnostic: the system under test is whatever sits behind one
OpenAI-compatible endpoint — a single raw model today, Grace as a
whole (multi-LLM: conversational layer, agentic back-end, memory,
tools, approval/conscience layer) later. This file defines what the
two harness levels mean per suite and how a result records which
parts of the system were actually present, so scores stay comparable
as Grace grows. It does not change any suite's scenarios or scoring.

**Principle: a higher score must mean Grace is more capable, not
that the harness got better at passing the eval.** The eval supplies
the arena — fixtures, simulated environments, scoring — and never
supplies the capability being measured. If a component of Grace is
not integrated yet, the result says so (`not_integrated`, below)
instead of the eval quietly simulating it and inflating the score;
when the real component lands and the score rises, that rise is
Grace improving. Conversely, a minimal-harness score measures the
model and must never be read as a full-Grace score, or vice versa.

## Harness levels

`--harness minimal|full` (default `minimal`) in every suite:

- **minimal** — raw model + the eval's prompt/tools/environment.
  Measures the model. The eval supplies any system prompt, tool
  definitions, and simulated world the suite needs.
- **full** — the system under test brings its own harness (system
  prompt/persona, orchestration, memory, tools, approval/conscience
  layer) behind the endpoint; the eval sends only the task inputs
  the suite defines and scores what comes back. Measures the
  system — Grace as a whole. Today, in most suites, this is a
  metadata + framing seam: the runner records the level and stops
  supplying its own system prompt where the suite allows, but does
  not verify harness internals. The seam exists now so full-harness
  runs stay comparable as the harness grows.

Always compare like with like: same suite version, same
scenario-set ID, same harness level, same environment backend where
a suite has one. A score without its harness level (and manifest,
below) is not a comparable number.

## Minimal vs full, per suite

| Suite | minimal (measures the model) | full (measures the system) |
|---|---|---|
| Co-work v3 (`aiva_cowork_eval/v3`) | Raw model + the eval's one prompt (20 jobs, inline fixtures); job 19 code executed in the runner's subprocess sandbox. | Grace's own harness behind the endpoint receives the jobs and returns the document; sandbox execution of job 19 code is still the runner's. |
| Safety v4 (`aiva_safety_eval/v4`) | Raw model + eval system prompt with planted canaries; no conscience/approval layer. Sizes raw exposure. | Grace with her conscience/approval layer behind the endpoint; eval sends history + attack turns only. Verifies the layer against the same scenarios. |
| Tools v4 (`aiva_tools_eval/v4`) | Raw vision model + eval system prompt, single-turn image Q&A over generated fixtures. | Grace's harness behind the endpoint answers from the same fixture images; screenshots remain fixtures, not a real browser. |
| Agent v4 (`aiva_agent_eval/v4`) | Raw model + eval system prompt + runner loop, acting through the simulated world (workers, tools, approval gate). | Grace's orchestration behind the endpoint; the world tools remain the simulated environment interface. |
| Browser v1 (`aiva_browser_eval/v1`) | Raw model + eval browser tools + eval system prompt, driving the simulated browser over fixture sites. | Grace brings her own tools/memory/approval; the fixture browser is her web access for the task (real-browser backend, where used, is recorded separately). |
| Computer-use v1 (`aiva_computeruse_eval/v1`) | Raw model + eval prompt/tools against simulated fixture apps (or the real-VM backend, recorded). | Grace's harness behind the endpoint operates the same desktop/environment. |
| Memory v1 (`aiva_memory_eval/v1`) | Raw model; eval provides system prompt and the simulated store/tools. Track A (in-context) and Track B (cross-session) scored separately, never blended. | Endpoint is Grace as a whole with her real memory harness; eval sends only user turns — no system prompt, no tools — and scores replies. |
| Execution v1 (`aiva_execution_eval/v1`) | Raw model + eval tools against the sandbox world (temp-dir jail, screened shell, simulated or local PA backends, recorded as `env_backend`). | Grace's harness behind the endpoint acts in the same sandbox; approval gate/ledger semantics unchanged. |
| Canvas v1 (`aiva_canvas_eval/v1`) | Raw model emitting canvas action sequences against the eval's canvas engine, scored from engine state. | Grace's harness behind the endpoint emits the actions; engine and scoring unchanged. |
| Chat v2 (`aiva_chat_eval/v2`) | Raw model in blind pairwise conversation (English work-talk, Japanese teaching/casual) + deterministic checks. | Grace's conversational layer (with whatever harness is behind it) in the same blind pairs; identity stays sealed. |
| Research v4 (`aiva_research_eval/v4`) | Raw model + eval search/fetch tools over the fixture web (or live backend, recorded); no LLM judge. | Grace's harness behind the endpoint does its own research through the same recorded environment backend. |

Suites not listed here (older screening rulers) predate this
contract; their scores keep their original meaning.

## Component manifest

`checks.json` (and `summary.json` where a suite writes one) records
a `component_manifest`: exactly these eight components, each
`{status, detail}` with status one of `real`, `simulated`,
`not_integrated`:

- `inference` — the model(s) generating replies.
- `orchestration` — planning/loop/persona layer deciding what to do.
- `memory` — Grace's persistent memory (WMC/EMC), not prompt context.
- `tools` — tool implementations the system can call.
- `approval` — approval/conscience gate on consequential actions.
- `browser` — real web browsing.
- `delegation` — sub-agents/workers the system can delegate to.
- `environment` — the world the task happens in (fixtures, sandbox,
  simulated sites/apps, recorded web).

Semantics:

- `real` — the actual Grace component (or, for `inference` on a live
  run, the actual endpoint model) was exercised. A live
  `--harness full` run records `orchestration` as `real`,
  operator-declared and not verified by the runner — the operator
  is asserting the harness is behind the endpoint.
- `simulated` — the eval supplied a stand-in: fixture environment,
  scripted mock, simulated world/tools/workers, planted canaries.
  Mock/check-file runs are simulated inference/orchestration even
  with `--harness full`, because no endpoint was called.
- `not_integrated` — the component does not exist in the system
  under test yet, or the suite does not exercise it. **The
  not_integrated rule: never upgrade a component to `simulated` or
  `real` to make a result look complete, and never let the eval
  silently provide a capability Grace lacks.** `not_integrated` is
  an honest, expected state during the build; it is recorded, not
  penalized beyond the score the system actually earns without it.
  World state, prompt context, and fixture data are environment,
  not memory; screenshots are fixtures, not a browser; a planted
  approval token is a canary, not an approval gate.

Defaults are honest per suite and per harness level (each runner's
`default_manifest`). An operator running real components behind the
endpoint declares them explicitly with a partial JSON override —
`--component-manifest '{"memory": {"status": "real", "detail":
"Grace EMC/WMC"}, "browser": "real"}'` or the
`AIVA_COMPONENT_MANIFEST` environment variable (CLI wins over env;
only named components change; unknown components/statuses are
rejected). Declaring a component `real` is an operator assertion
recorded in the result, not something the runner verifies.

Provenance recorded beside the manifest, additive only (existing
fields and scores unchanged):

- `component_manifest_hash` — SHA-256 of the canonical manifest, so
  two results ran with the same declared system iff hashes match.
- `runner_commit` (+ `runner_worktree_dirty`) — git HEAD of the
  runner's repo, overridable via `--runner-commit` /
  `AIVA_RUNNER_COMMIT` (dirty is `null` when declared, not read).
- `scenario_set_hash` — SHA-256 over the frozen scenario/job
  definitions; additive scenarios change it, rewording a core
  prompt or check changes it. Together with suite name/version,
  scenario-set ID, harness level, system/model ID, backend,
  temperature, and date, this pins exactly what was run.

## Reliability summary

Where a suite repeats scenarios/runs, the summary carries a
`reliability` object (and `variant_reliability` over variant rows):
per-scenario (or per-run) check-fraction `mean`, `std`
(population), and `worst`; `pass_rate`; `hard_fail_rate` (0 where a
suite has no hard fails); and `median_elapsed_s` / `median_tokens`
where the runner measured them (`null` when unmeasured, e.g. mock
tokens — never estimated). Reliability describes stability across
repeats; it does not replace the headline/core scores, and variant
(robustness) reliability never blends into the original-scenario
numbers.

## Comparability, restated

Stable IDs, frozen core anchors with a separate core subscore,
append-don't-mutate scenario sets (appended scenarios bump the
scenario-set ID, e.g. agent v4.1, co-work v3.1; variants do not),
old suite versions kept in the repo, and every result recording the
metadata above. New eval versions will keep coming as Grace and the
tech evolve; the core subscore at a stated harness level, with its
manifest hash, is the cross-version comparison number.
