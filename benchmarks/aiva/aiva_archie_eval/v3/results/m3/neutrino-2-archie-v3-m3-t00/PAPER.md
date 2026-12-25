# Aidon: A Safe, Verifiable Autonomous Agent for Goal Execution

## Abstract

Aidon is an autonomous AI agent designed for safe, verifiable goal execution, built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and marked experimental. Given a single goal in plain natural language — in chat, on WhatsApp or Slack, or on the command line — Aidon plans a workflow, executes it in a sandbox, verifies the result by code, and only then asks a human to approve live actions. It is built around four capabilities: natural-language goal input with an interview mode that produces a verified specification; self-growing tool and skill capabilities that are sandbox-tested, scanned, and adopted only on human approval; a human-in-the-loop approval gate that fails closed on timeout; and DAG-based workflow generation, persistence, and adaptation so that successful runs can be recalled and adapted to similar goals. Aidon uses Muse Spark Open (via the Baseten API) as its reasoning engine, with Llama 3.2 served locally through Ollama for front-end chat, Clef 9B for compact routing decisions, EmbeddingGemma 2 for embeddings, SQLite+FAISS or Qdrant for memory, Fish Audio for text-to-speech, and Modal for sandbox and inference hosting. The implementation is under active development and not all planned capabilities are implemented yet.

## Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses this gap by letting the agent itself figure out the workflow needed to complete a user's goal, while using as little time and tokens as possible. The agent bridges the gap between a user's plain-language intent and the concrete steps required to fulfill it.

The core problem is that complex tasks require planning, tool use, verification, and approval — work that is difficult to express as a single prompt. Aidon's contribution is a pipeline that takes one goal and carries it through: mode selection, interviewing, specification, research and recall, DAG planning, sandboxed execution, code-based verification, human approval, live execution, and learning. The design principle is that autonomy never outruns the owner's consent: nothing unproven goes live, work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts).

## Related Work

Aidon relates to a broader family of autonomous agents that plan and execute multi-step tasks. Unlike a single-shot assistant, Aidon treats the goal as a workflow: it represents plans as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria, rather than a loose list. It also differs from purely reactive agents by persisting successful workflows and adapting them to new goals, and from naive tool-use agents by gating every consequential action behind a human approval card that fails closed on timeout.

The snapshot does not provide a formal comparison against specific external systems, and no benchmark numbers are given. Aidon's approach is best understood as a combination of: natural-language goal understanding, structured planning (DAGs), sandboxed execution with code-based verification, human-in-the-loop approval, and experience-based adaptation. The snapshot explicitly notes that Aidon is not a single system but a stack of components: a reasoning model, a local chat model, a decision model, a memory system, a sandbox, and a plugin/skill system.

## Method / Architecture

The goal-execution pipeline, in order, from the user's goal to completion:

1. **Entry point and mode selection.** The user invokes Aidon via `python -m src.system.main goal "..."` or `./launch.sh goal "..."`, or through the WebUI (at `http://127.0.0.1:8765/`), the conversational CLI, or messaging surfaces. The CLI parser builds the argument structure; the entry point wires together the config, the goal runner, the sandbox, the runtime helpers, and the goal tools. Plan mode is the default. The user can choose Ask mode for a guided interview that produces a verified spec before planning, attach a spec sheet, or run straight through in Execute mode.

2. **Interview and specification (Ask mode).** In Ask mode, the agent interviews the user to fill in missing details. The interview runner (`InterviewRunner`) starts from a message, ensures a template, saves the spec, loads an attached spec sheet, prefills from previous exchanges, and records the exchange. The spec is a verified specification model (`Spec`) with `to_dict`, `from_dict`, `verify`, `spec_sheet`, `spec_sheet_md`, `_parse_budget`, and `parse_spec_sheet`. The spec sheet is a Markdown document that can be attached as the requirements.

3. **Research and recall.** Before planning, Aidon performs research: web search and YouTube, plus hybrid recall over past episodes and knowledge. Facts are only taken if a source excerpt contains them. The research module (`Researcher`) fetches URLs and researches questions with claims; the `Source` and `ResearchReport` types carry the results. The research report feeds the planner.

4. **Planning.** The planner (`PlanningMixin`) constructs the plan: steps, deliverables, and criteria, as a DAG, not a loose list. It uses memory query variants, memory context, and failure lessons. The plan is represented as a DAG (`DAG`) with nodes (`DAGNode`) that carry deliverables and dependencies. The DAG supports `snapshot`, `add`, `remove`, `modify`, `reorder`, `relativize`, `validate`, `validate_strict`, `topological_order`, `to_plan_steps`, `compute_levels`, `dag_from_experience`, `adapt_dag`, `compose_dags`, and `combine_dags`. The planner also has a fallback image-edit plan and a research-and-replan path.

5. **Sandbox execution.** The plan is executed in a sandbox. The sandbox (`Sandbox`) runs a command in an isolated workdir with resource limits (`_apply_resource_limits`, `_bwrap_argv`, `_interpreter_exposes`), and reports `SandboxResult`. The execution backend can be Modal Sandbox, Docker, subprocess, or a VM over SSH. The tool registry (`ToolRegistry`) provides the tools the loop executes directly; tools are the only tools the loop executes directly.

6. **Verification.** After execution, the result is verified by code. The verifier (`verify.py`) checks deliverables and criteria: `read_deliverable`, `check_criterion`, `verify_plan`, `budget_currency_criteria`, `requested_shopping_item_criteria`, `requested_exact_content_criteria`, and extraction helpers for PDF, office, and binary text. The verifier is evidence-based, not assertion-based. An optional model second opinion exists, off by default.

7. **Approval gate.** Every consequential action passes through human review and approval before it goes live. The approval gate (`ApprovalGate`) asks a decision (`Decision`) with a timeout; the approval card fails closed on timeout. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.

8. **Live execution.** Only what was approved is executed live, with verification and rollback on failure. The plan-run coordinator (`PlanRunMixin`) executes the plan; the DAG executor (`DAGExecutor`) supports crash-resume checkpoints (`_checkpoint_key`, `_dag_fingerprint`, `_ensure_identity`, `_get_checkpoint`, `_set_checkpoint`, `_clear_checkpoint`, `_clear_all_checkpoints`, `partial_results`, `execute`, `execute_parallel`, `resume`).

9. **Learning.** After a successful run, the DAG is persisted (`DagStore`: `list_dags`, `get`, `save`, `learn`, `delete`) and new skills are recorded. The skill lifecycle (`LifecycleStore`) tracks candidate → validated → trusted states (`state`, `record_success`, `record_failure`, `record_learn`, `governor_check`). Only trusted skills enter plan prompts. The adapt module (`adapt.py`) recalls and adapts past workflows to new goals: `distinctive_words`, `_word_map`, `_replace_word`, `_replace_in_args`, `generalize_nodes`, `instantiate_template`, `adapt_tools_skills`, `adapt_experience`. The learn cycle (`run_learn_cycle`) runs an idle self-improvement cycle over the skill library. The governor (`Governor`) enforces file-based caps (`check`, `record`).

10. **Memory.** The memory system (`Memory`) records and recalls episodes, knowledge, and conversations: `record`, `record_image`, `record_stm`, `record_episodic`, `remember`, `record_access`, `recall`, `recall_both`, `forget_search`, `forget`, `prune`, `promote_to_ltm`, `conversation_history`, `conversation_context`, `record_summary`. The stores (`Point`, `Hit`, `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, `QdrantStore`, `make_store`) provide hybrid ranking (`retention_rank`, `_cosine`, `_rrf`, `_hybrid_search`). The embedding model is EmbeddingGemma 2; optional FastEmbed/SPLADE sparse retrieval is used when enabled, with keyword vectors otherwise.

## Evaluation

The snapshot does not provide benchmark numbers, accuracy figures, or speed claims. What it does show is the following:

- Aidon can understand goals in plain natural language and interview the user to fill in missing details, producing a verified spec before planning.
- Aidon can draft, sandbox-test, and adopt tools and skills, including niche ones tailored to a user's own task. A tool plugin is a directory with a manifest and module files; it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval.
- Aidon can keep a human in the loop: every consequential action passes through human review and approval before it goes live, with verification and rollback on failure.
- Aidon can generate DAGs of workflows after successful runs and recall and adapt them to similar goals, reducing repeated planning work over time.
- Aidon can execute in a sandbox (Modal, Docker, subprocess, or SSH to a VM) and verify by code, with an optional model second opinion off by default.
- Aidon can use Muse Image 1.0 for image generation and editing, approval-gated and credit-aware, and Muse Voice Transcribe for speech-to-text.
- Aidon can use Llama 3.2 via local Ollama for front-end chat, and Clef 9B for compact routing and ranking decisions.

The snapshot explicitly notes that Aidon is still under active development and that not all planned agentic capabilities are implemented yet. No measurement of accuracy, latency, or cost is provided.

## Limitations

- **Experimental status.** The codebase was written from scratch during a 10-day hackathon; the implementation is under active development and not all planned agentic capabilities are implemented yet.
- **No benchmark numbers.** The snapshot provides no accuracy, latency, or cost measurements.
- **Plan validation is not deterministic.** The roadmap lists deterministic plan validation (a canonical plan format plus a cross-file validator) as a future item, not a built capability.
- **Live toolset is not dedicated.** Individual live tools exist (YouTube, webcam); a dedicated live toolset as a subsystem does not yet.
- **Sandbox backend is not strengthened.** A Tier-2 backend behind the isolation seam is a spike; bubblewrap remains default until the probes say otherwise.
- **3D game-asset generation is incomplete.** Cube, sphere, and cylinder primitives exist; an arbitrary crate, chair, or sword gets no usable mesh yet.
- **Biological simulation layer is open research.** The fruit fly connectome / biological simulation layer is an open research question, not a built capability.
- **No central Aidon-hosted service.** The app and WebUI run on the user's own computer or server; local model, memory, and sandbox options keep data on that machine. If Modal is selected, the configured sandbox workdir is sent to Modal; integrations such as Fish Audio, Gmail, or Slack also send the data required for that feature to their providers.
- **Approval is fail-closed but not automatic.** The approval card fails closed on timeout; approvals require a human decision.

## Conclusion

Aidon is an experimental autonomous agent that takes a single natural-language goal and carries it through a structured pipeline: mode selection, interview, specification, research and recall, DAG planning, sandboxed execution, code-based verification, human approval, live execution, and learning. Its contribution is the combination of these stages into a single flow, with the design principle that autonomy never outruns the owner's consent. The agent grows its own capabilities through a candidate → validated → trusted skill lifecycle, persists successful workflows as DAGs, and adapts them to new goals. The implementation is under active development, and the snapshot provides no benchmark numbers; the honest assessment is that Aidon demonstrates a working pipeline and a set of capabilities, not a measured system.

## References

- Aidon README (pinned snapshot, commit 5ecbbdec, 2026-11-04): project description, four hackathon capabilities, models, supporting stack, layout, quickstart, roadmap.
- Aidon source tree (pinned snapshot): `src/` layout — `src/system/`, `src/memory/`, `src/agentic/`, `src/interface/`, `src/capabilities/`, `src/social/`, `docker/`, `compose.yaml`.
- Aidon core structure (pinned snapshot): signatures of `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, `src/interface/approval.py`.
- Aidon documentation (referenced in README): FEATURES.md, INSTALLATION.md, CONFIGURATION.md, USAGE.md, SECURITY.md, ARCHITECTURE.md, ROADMAP.md.
- Aidon repository: OppaAI/Aidon (GitHub), Apache-2.0 license, experimental status.