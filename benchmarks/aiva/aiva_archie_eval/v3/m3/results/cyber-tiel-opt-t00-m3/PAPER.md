# Aidon: An Autonomous Agent for Safe, Verifiable Goal Execution from Natural Language

## Abstract

Aidon is an autonomous AI agent that executes user goals expressed in natural language while keeping a human in the loop for consequential decisions. Built from scratch during the Meta Global AI Developer Hackathon (October 26–November 4, 2026), Aidon takes a single goal as input and plans, executes, verifies, and learns from it. The agent supports three modes — Plan (default), Ask (a guided interview that produces a verified specification), and Execute — and can be driven through a WebUI, messaging platforms such as WhatsApp or Slack, or a command line. Its pipeline proceeds from goal intake through research and hybrid memory recall, DAG-based planning with dependencies and acceptance criteria, sandboxed execution with code-based verification, a single human approval gate that fails closed on timeout, live execution with rollback, and finally persistence of the workflow and any newly adopted tools or skills. Tools and skills are created by drafting, sandbox-testing, scanning for unsafe patterns, and adopting only on human approval; skills follow a candidate → validated → trusted lifecycle. Aidon runs entirely on the user's own machine or server with no central hosted service, and combines Meta models (Muse Spark Open, Muse Image 1.0, Muse Voice Transcribe, Llama 3.2, Clef 9B, EmbeddingGemma 2, SAM) with supporting services (Modal, Bubblewrap, Docker, Fish Audio, and others). This paper describes Aidon's architecture and goal-execution flow from the codebase snapshot, noting that it remains experimental and under active development.

## 1. Introduction

Many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses this gap by letting a user express a goal in plain natural language while the agent plans the workflow, builds the capabilities it needs, and validates its own work. The design goal, as stated in the project's own documentation, is to let the agent figure out the workflow required to complete the user's goal while using as little time and tokens as possible.

Aidon contributes a goal-execution pipeline that is structured around three ideas. First, it represents plans as directed acyclic graphs (DAGs) of steps with explicit dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. Second, it keeps a human in the loop for decision: every consequential action passes through a single human approval gate before it goes live, work runs in a sandbox first, it is verified by code rather than asserted, and only failed steps are repaired, at most three attempts. Third, it grows its own capabilities: tools and skills can be drafted, sandbox-tested, scanned for unsafe patterns, and adopted only on human approval, and successful workflows are persisted and later recalled and adapted to similar goals.

Aidon was written entirely from scratch during a ten-day hackathon and is explicitly experimental and under active development; not all planned agentic capabilities are implemented. This paper describes the system as it appears in the pinned codebase snapshot, and where the snapshot gives no measurement, we say so rather than inventing one.

## 2. Related Work

Aidon sits within the broad area of autonomous language-model agents that plan, use tools, and act in the world. Earlier agentic systems typically decompose a goal into a sequence of tool calls and execute them, often without strong verification or human oversight between planning and live action. Aidon's approach differs in emphasis rather than in the individual building blocks it uses: it combines DAG-structured planning, sandboxed execution, code-based verification, a fail-closed human approval gate, and a capability-acquisition loop in which the agent can create and adopt its own tools and skills.

Related threads include retrieval-augmented generation, which Aidon resembles in its hybrid memory recall over episodic and knowledge stores; tool-use and plugin architectures, which it resembles in its sandbox-tested, approval-gated tool and skill adoption; and verification-oriented agents that check results against acceptance criteria before considering a step complete. Aidon also relates to work on human-in-the-loop and approval-gated autonomy, where the agent's autonomy is deliberately kept within the owner's consent. We note that these are general directions rather than specific cited systems, and that Aidon was built as a single-author hackathon project rather than as a direct extension of any particular prior system.

## 3. Method / Architecture

Aidon's flow runs from a user's goal to completion through a sequence of phases. The following describes the pipeline in order, as reflected in the codebase.

### 3.1 Intake and mode selection

The entry point (`src/system/main.py`) launches the agent through a command-line interface, a WebUI, or messaging surfaces, and constructs the runtime components (`src/system/runtime.py`) — the model client, memory, sandbox, governor, and researcher. The user supplies a goal in natural language, which may be typed, spoken (via speech-to-text), or supplied as an attached spec sheet.

The agent then chooses a mode of operation. Plan mode is the default. Ask mode runs a guided interview that turns chat answers into a verified specification. Execute mode runs straight through. An attached spec sheet can also supply the requirements directly.

### 3.2 Interview to a verified spec (Ask mode)

In Ask mode, the `InterviewRunner` (`src/agentic/interview.py`) conducts a conversation to fill in missing details. It can load an attached spec sheet and prefill a `Spec` (`src/agentic/spec.py`) from it. The `Spec` model carries a budget and other fields, can be verified, and can be rendered as a Markdown spec sheet. The interview is designed to happen in chat rather than through structured cards, and the resulting spec is what planning proceeds from.

### 3.3 Research and recall

Before planning, the agent can research the goal. The `Researcher` (`src/agentic/research.py`) performs web search and YouTube research and returns a `ResearchReport` built from `Source` entries. The design emphasizes facts with sources rather than model assertions: facts are included only when a source excerpt contains them. Recall is hybrid over past episodes and knowledge stored in memory, using dense and sparse retrieval.

### 3.4 DAG-based planning

The plan is constructed as a directed acyclic graph rather than a loose list. The `DAG` and `DAGNode` classes (`src/agentic/dag.py`) support adding, removing, modifying, and reordering nodes, validating the graph (including a strict validator), computing a topological order and dependency levels, and relativizing paths for a run directory. Each step carries dependencies, a deliverable, and acceptance criteria. The `PlanningMixin` (`src/agentic/planning.py`) builds the plan and can replan after research. Only trusted skills enter the plan prompts, and the plan can incorporate recalled and adapted past workflows.

### 3.5 Sandbox execution

Execution happens inside a `Sandbox` (`src/capabilities/sandbox.py`), which runs a command in an isolated workdir and can report failure loudly. The sandbox supports several backends: Modal Sandbox, Docker, subprocess, and a VM over SSH. For local isolation it can use Bubblewrap, and it applies resource limits (memory, CPU, file size, time) and optional network control. The only tools the loop executes directly are sandbox tools exposed through a `ToolRegistry` (`src/capabilities/tools.py`). The `DAGExecutor` (`src/agentic/dag_executor.py`) executes the graph with crash-resume checkpoints and can run independent nodes in parallel.

### 3.6 Verification by code

After execution, results are verified by code rather than by assertion. The verifier (`src/agentic/verify.py`) implements criteria such as budget/currency checks, requested-content checks, and shopping-item checks, and a `verify_plan` function checks deliverables against their criteria. An optional model second opinion is available but off by default. Only failed steps are repaired, at most three attempts (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS` in `src/agentic/run_types.py`). The `PlanRunMixin` (`src/agentic/plan_run.py`) coordinates plan-wide validation, repair, and execution.

### 3.7 Human approval before live action

Before any live action, the agent presents a single decision card through the `ApprovalGate` (`src/interface/approval.py`). The gate fails closed on timeout, meaning that if no decision is received, the action does not proceed. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack. Nothing unproven goes live: work runs in the sandbox first, is verified by code, and only approved actions proceed to the live stage.

### 3.8 Live execution and rollback

In the live stage, the agent executes only what was approved, verifies the outcome, and rolls back on failure. The governor (`src/agentic/governor.py`) enforces file-based caps on calls, tokens, and learns and fails closed when limits are reached.

### 3.9 Learning and capability growth

After a run, the agent persists the DAG and any new skills so that a later similar goal can reuse and adapt them. Successful workflows are saved in a file-based `DagStore` (`src/agentic/dag_store.py`) and can be recalled and adapted to similar goals via `adapt_experience` and `adapt_dag` (`src/agentic/adapt.py`), which generalize nodes and instantiate templates rather than replaying a saved workflow blindly. Tools and skills are acquired through a plugin and skill system: a tool plugin is a directory with a manifest and module files, tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts. An idle `learn_cycle` (`src/agentic/learn_cycle.py`) performs self-improvement work over the skill library.

### 3.10 Models and supporting stack

Aidon's reasoning engine is Muse Spark Open, served through the Baseten API; it handles goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier to keep costs down. Supporting models and services include Muse Image 1.0 (image generation and editing, approval-gated and credit-aware), Muse Voice Transcribe (speech-to-text), Llama 3.2 served locally through Ollama for the front-end chat experience, Clef 9B for compact routing and ranking decisions, EmbeddingGemma 2 for dense embeddings, and SAM for segmentation. Speech output is provided by Fish Audio. Execution and inference hosting use Modal, with Bubblewrap and Docker for local execution and SSH for a VM. Memory uses SQLite plus FAISS with a Qdrant fallback, and optional FastEmbed/SPLADE adds learned sparse retrieval. Aidon has no central Aidon-hosted service: the app and WebUI run on the user's own computer or server, and keys remain in local configuration outside the repository.

## 4. Evaluation

Because the snapshot is a codebase with signatures and documentation rather than a published evaluation, we describe what Aidon can do from the snapshot only, without inventing benchmark numbers, accuracy figures, or speed claims.

**What the snapshot shows.** The codebase implements the full goal-execution pipeline described in Section 3: mode selection, an interview-to-spec flow, research with sources, DAG planning, sandboxed execution across multiple backends, code-based verification, a fail-closed human approval gate, live execution with rollback, and a learning/capability-acquisition loop. The memory layer implements hybrid dense and sparse retrieval with SQLite, SQLite+FAISS, and Qdrant backends. The capability layer implements sandbox-tested, approval-gated tool and skill adoption with a candidate → validated → trusted skill lifecycle. The interface layer implements a WebUI, messaging (WhatsApp, Slack), a command-line chat, a v1 API, and MCP.

**What the snapshot does not show.** The snapshot contains no reported benchmark results, no accuracy or success-rate figures, no latency or throughput measurements, and no token-cost evaluations. The README explicitly notes that the project was built during a ten-day hackathon and that not all planned agentic capabilities are implemented yet. Therefore, any quantitative claims about Aidon's performance would be invented; we refrain from making them. The one concrete, verifiable fact is the development window (October 26–November 4, 2026) and the experimental status.

## 5. Limitations

The limitations below are grounded in the snapshot.

- **Experimental and incomplete.** The project was built during a ten-day hackathon and is explicitly under active development; not all planned agentic capabilities are implemented. The roadmap documents items that are not built and not demoed.
- **No reported measurements.** The snapshot provides no benchmark numbers, accuracy figures, or speed claims, so the agent's real-world effectiveness is not quantified here.
- **Bounded autonomy by design.** Only failed steps are repaired, at most three attempts; the approval gate fails closed on timeout; and the governor enforces caps on calls, tokens, and learns. These are deliberate limits rather than open-ended autonomy.
- **Capability acquisition is approval-gated.** Tools are adopted only on human approval, and only trusted skills enter plan prompts. This keeps the agent safe but means new capabilities are not adopted autonomously.
- **Model and service dependencies.** The system depends on a number of external models and services (Baseten, Modal, Fish Audio, and others) that require their own credentials and configuration, and some integrations (YouTube, Gmail, Slack, Playwright, etc.) are optional and must be configured separately.
- **Narrow implemented capabilities.** Some planned capabilities exist only in part or not at all in the snapshot (for example, procedural 3D game-asset generation is described as an idea with only primitives present).

## 6. Conclusion

Aidon is an autonomous AI agent that turns a single natural-language goal into a planned, sandboxed, verified, and human-approved workflow, and that learns from each run by persisting and adapting workflows and by adopting new tools and skills. Its contribution is the combination of DAG-based planning, code-based verification, a fail-closed human approval gate, sandboxed execution across multiple backends, and an approval-gated capability-acquisition loop, all running on the user's own machine with no central hosted service. Built from scratch during a ten-day hackathon, Aidon is experimental and under active development, and the snapshot reports its architecture and flow rather than quantitative performance.

## References

1. **Aidon repository.** `OppaAI/Aidon`, GitHub. https://github.com/OppaAI/Aidon. The pinned snapshot (commit 5ecbbdec, 2026-11-04) is the basis of this paper. Apache-2.0 licensed; experimental status; built October 26–November 4, 2026.
2. **Aidon README.** The repository root `README.md`, describing the project's purpose, the four hackathon capabilities, the seven-step pipeline (choose a mode, research and recall, plan, sandbox, approve, live, learn), the models and supporting stack, the `src/` layout, and the