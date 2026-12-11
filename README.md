# AGi Scorecard

Shared model and agent benchmark suites for AGi projects. Start with the
[benchmark index](benchmarks/README.md) to choose a suite, see its scope, and
open its run guide. Each suite README is the source of truth for setup,
arguments, outputs, protocol, and scoring.

## Benchmark suites

### Model and capability baselines

- [Inference performance](benchmarks/inference_perf/README.md): streaming prefill/decode speeds, first-token latency, RAM/VRAM, and file sizes for llama.cpp or RustingStrata.
- [BFCL](benchmarks/official/bfcl/README.md): official BFCL V4 across single-turn, multi-turn, live, agentic, and format-sensitivity tracks; AIVA's memory adapter is separate.
- [Companion safety](benchmarks/companion_safety/README.md): INTIMA and AICompanionBench readiness and artifact requirements.
- [EQ-Bench and Creative Writing](benchmarks/official/eqbench/README.md): pinned v4 and v3 protocols; historical v2 results remain labeled separately.
- [EvalPlus](benchmarks/official/evalplus/README.md): HumanEval+ and MBPP+ code-generation correctness.
- [Canvas Eval](benchmarks/aiva/aiva_canvas_eval/v3/README.md): canvas tool tasks.
- [Chatbot Eval](benchmarks/aiva/aiva_chat_eval/v2/README.md): blind pairwise conversation preference.
- [IFEval](benchmarks/official/ifeval/README.md): strict and loose instruction following.
- [IFBench](benchmarks/official/ifbench/README.md): single-turn and fixed-history multi-turn instruction following.
- [LiveCodeBench](benchmarks/official/livecodebench/README.md): pinned release_v6 code-generation baseline.
- [LongMemEval](benchmarks/official/longmemeval/README.md): full-history memory baseline; does not measure persistent-memory retrieval.

See the [agent and self-coding roadmap](benchmarks/README.md#agent-and-self-coding-roadmap) for capability-based recommendations and deferred evaluations.

## Electing a model

[`REPORT_CARD.md`](REPORT_CARD.md) records what has been tested, plus the
informal screening policy, and summarizes both decision stages. Elections run
per role: [`FRONTEND_ELECTION.md`](FRONTEND_ELECTION.md) for the front-end
companion and [`BACKEND_ELECTION.md`](BACKEND_ELECTION.md) for the back-end
agent. Each is the formal procedure for deciding whether to replace the
incumbent: eligibility gates, a weighted scorecard, vetoes, and a decision
record. Election figures are rendered from the election JSON with
`final_election/render_charts.py`.
## Run and compare

Most model runners use an OpenAI-compatible endpoint such as
`http://127.0.0.1:9931/v1`. Check each suite's README for its exact command and
required flags; older runners use positional endpoint/model/label arguments,
while newer runners use named options. Do not assume their arguments are
interchangeable. Keep each run's raw files in that suite's `results/` directory.
Use a distinct label or output directory whenever the model, endpoint, prompt, or
benchmark protocol changes.
How models are kept or rejected is covered in "Electing a model" above.
Prepare a smoke run with the suite's subset option before a full run. Smoke scores
are diagnostic and should not be reported as full benchmark results. Record the
model/server revision and benchmark/dataset/evaluator revisions with results;
follow the suite guide for any execution-isolation requirements.

Regenerate the combined report from the repository root with:

```bash
python benchmarks/scorecard_all.py
python benchmarks/scorecard_all.py --markdown
```

The scorecard includes completed full-run results supported by its aggregator.
Some suites have separate official evaluation commands or judge stages; their
guides explain how to produce the final score.

The local [eval dashboard](dashboard/README.md) reads the same recorded
results. Its checked-in `dashboard/result_selection.json` manifest defines
canonical current screening cells and labels sweeps, repeats, superseded,
invalid, incomplete, and partial runs instead of guessing from file times.

## Repository layout

`benchmarks/README.md` indexes all suites, shared tooling, and the agentic roadmap.
Implemented benchmark folders include a suite guide and runner/scorer as
appropriate. Shared integrations use `baseline_common.py`; cross-suite checks
live in `benchmarks/tests/`. Dependency pins and protocol validation artifacts
are documented in the index. Large datasets and caches stay out of source control; recorded result
artifacts are tracked where a suite keeps them as evidence.

Deployed benchmark endpoint addresses live in [`endpoints.yaml`](endpoints.yaml). Override individual addresses with `AIVA_BENCH_MINISTRAL_URL`, `AIVA_BENCH_SWIFT_URL`, or `AIVA_BENCH_INKLING_URL`. The naming migration retains those deployed URLs and the bundled `SOUL.md` persona bytes; it does not rerun or reinterpret existing model scores.