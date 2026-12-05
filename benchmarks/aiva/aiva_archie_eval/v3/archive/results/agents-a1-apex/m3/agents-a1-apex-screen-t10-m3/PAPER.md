# Aidon: A Verifiable Autonomous Agent with Human-in-the-Loop Workflow Planning

## Abstract
Aidon is an autonomous AI agent designed for safe, verifiable goal execution in complex tasks. It bridges the gap between high-level natural language goals and reliable completion by translating user intent into Directed Acyclic Graph (DAG) workflows. The system supports two primary interaction modes: "Plan mode," where the agent autonomously constructs a workflow, and "Ask mode," which utilizes an interview protocol to produce a verified specification before planning. Execution is conducted within isolated sandboxes (including Modal, Docker, and Bubblewrap) with a strict human-in-the-loop approval gate preceding any live action. Aidon incorporates a capability growth mechanism that allows tools and skills to be drafted, tested, and adopted via a governance scan. This paper describes the architecture, component interactions, and operational flow of Aidon, drawing from its source structure and configurations as developed during the Meta Global AI Developer Hackathon in 2026.

## 1. Introduction
Many users seek to utilize artificial intelligence for complex, multi-step tasks but lack the expertise to write effective prompts or guide a model through necessary procedural steps. Aidon addresses this by acting as an autonomous agent that manages the workflow from goal ingestion to completion. It operates by planning steps, deliverables, and acceptance criteria, executing them safely, and learning from successful runs.

Aidon's primary contributions are fourfold, based on its initial design goals:
1.  ** Natural Language Interface:** The agent accepts goals via plain speech or text, supports在白语 chat, and can interview the user to clarify missing requirements (Ask mode).
2.  **Dynamic Capability Growth:** It can draft, sandbox-test, and adopt new tools and skills, including niche ones tailored to specific users, subject to human approval.
3.  **Human-in-the-Loop Safety:** Every consequential action passes through a human review card before executing live. Verification and rollback mechanisms are in place to ensure safety.
4.  **Workflow Persistence:** Successful plans are represented as Directed Acyclic Graphs (DAGs) and saved. They can be recalled and adapted for similar future goals.

## 2. Related Work
The development of Aidon sits within the broader domain of autonomous agent systems. Prior approaches have largely focused on either high-level plan generation with limited execution verification or sandboxed environments without integrated capability evolution. Workflow agents often rely on static scripts or rigid state machines. Contemporary research in agentic systems emphasizes the need for verification of intermediate outcomes and the ability of agents to expand their own toolkits. Aidon aims to integrate these concepts, specifically by representing plans as DAGs rather than linear lists and enforcing an approval gateway before execution.

## 3. Method / Architecture

### 3.1 System Overview
Aidon is configured as a Python package with code organized under `src/`. The main entry point is `src/system/main.py`, which invokes `GoalRunner` from `src/agentic/loop.py`. The architecture is modular, separating inference from execution logic.

### 3.2 Goal Intake and Mode Selection
The user provides a goal through the CLI, WebUI, or messaging interface. `GoalRunner` initializes with a conversation ID and configuration. The system supports "Plan mode" (default) where the agent proceeds to planning immediately, or "Ask mode" (interview) where it asks questions to construct a `Spec` object defined in `src/agentic/spec.py`.

### 3.3 Research and Recall
Before planning, Aidon can perform research. The `Researcher` class in `src/agentic/research.py` handles web and YouTube queries. To reduce hallucination, facts must be cited from source excerpts. Memory retrieval is handled by `src/memory/memory.py`, which supports SQLite, FAISS, or Qdrant backends. This allows the agent to recall past episodes and knowledge relevant to the current goal.

### 3.4 DAG Planning
Plans are constructed by `src/agentic/planning.py` using the `Muse Spark Open` model for reasoning. The plan is structured not as a loose list, but as a `DAG` object defined in `src/agentic/dag.py`. Each node in the DAG contains dependencies, deliverables, and acceptance criteria. The `Grid` module allows for parallel execution where dependencies are satisfied.

### 3.5 Sandbox Execution and Verification
Execution occurs within `src/capabilities/sandbox.py`. The `Sandbox` class manages isolated workdirs using Modal, Docker, Bubblewrap, or SSH. Before running the steps live, the agent attempts to execute in the sandbox. Failed steps are repaired automatically for a maximum of three attempts (`MAX_ATTEMPTS`) as part of the `PlanRunMixin` in `src/agentic/plan_run.py`. Verification of deliverables is performed by `src/agentic/verify.py`, which checks criteria such as budget currency or exact content. If a step fails verification, the `verify_plan` function flags it for repair or rollback.

### 3.6 Human Approval Gate
Safety is enforced via `src/interface/approval.py`. The `ApprovalGate` class presents a card to the user for any live action. The default policy is "fail closed" on timeout. Approvals can be given by replying "approve" or "reject" on connected channels like WhatsApp or Slack.

### 3.7 Learning and Workflow Storage
After successful completion, `src/agentic/learn_cycle.py` triggers a consolidation process over the skill library. Complete DAGs are persisted in `src/agentic/dag_store.py`. The `DagStore` allows the system to save, load, and adapt workflows for later goals using `src/agentic/adapt.py`, which calculates similarity between new and old goals to modify existing nodes.

## 4. Evaluation
Aidon is an experimental system built during a hackathon. Evaluation is therefore descriptive based on capabilities rather than statistical benchmarks.
*   **Environment Support:** The system runs on Ubuntu 22.04 with Python 3.12+. It supports both local hardware and remote hosting via Modal.
*   **Model Stack:** The reasoning engine is Muse Spark Open from Baseten. Front-end chat is handled by Llama 3.2 via Ollama. The decision model is Clef 9B via Modal. Memory embeddings use Google EmbeddingGemma 2.
*   **Functional Scope:** Aidon successfully accepts plain language goals, constructs DAGs, executes steps in sandboxes, enforces human approval, and returns a `RunReport` in `src/agentic/run_types.py`.
*   **Capability Expansion:** New tools are implemented as plugin directories with manifests. They undergo a security scan (`src/capabilities/plugin_scan.py`) before adoption.
*   **Limitation of Current Metrics:** There are no currently published statistics regarding task completion rates, token usage averages, or latency metrics within the provided snapshot.

## 5. Limitations
The snapshot explicitly lists several areas that are not yet implemented or are under development.
1.  **Procedural 3D Generation:** The system does not yet generate arbitrary game assets (e.g., crates, swords); only primitives exist.
2.  **Dedicated Live Toolset:** While individual live tools exist, a dedicated live toolset subsystem distinct from sandbox tools is not built.
3.  **Sandbox Backend:** A Tier-2 sandbox backend is a spike, with Bubblewrap staying default.
4.  **Deterministic Plan Validation:** A cross-file validator to ensure plan, ledger, and deliverables agree by code is future work.
5.  **Biological Simulation Layer:** Concepts regarding bio-inspired neural circuits and machine sentience are long-term research questions and not present in the system.
6.  **Model Convergence:** The demo video is noted as "coming soon," indicating that the demonstration state is fluid.

## 6. Conclusion
Aidon presents a framework for autonomous goal execution that prioritizes safety and verifiability. By combining DAG-based planning with sandbox execution and human-in-the-loop approval, it allows users without technical expertise to drive complex tasks. The system's design allows for capacity growth through validated tool creation. While built as a hackathon prototype in October 2026, the architecture establishes a foundation for trustworthy agent autonomy, with clear limitations acknowledged regarding feature completeness and statistical performance.

## References
1.  **Aidon Repository:** GitHub repository `OppaAI/Aidon`, snapshot commit 5ecbbdec, 2026-11-04.
2.  **README.md:** Project overview, feature list, and hackathon context (October 26 – November 4, 2026).
3.  **`src/system/main.py`:** Command line entry point and CLI parsing.
4.  **`src/system/model_client.py`:** Interface for interacting with external model APIs.
5.  **`src/system/config.py`:** Configuration loading from environment and `.env` files.
6.  **`src/system/runtime.py`:** Runtime construction helpers for sandbox and memory initialization.
7.  **`src/agentic/loop.py`:** The `GoalRunner` class coordinating the goal loop.
8.  **`src/agentic/interview.py`:** `InterviewRunner` for guided specification acquisition.
9.  **`src/agentic/planning.py`:** `PlanningMixin` for DAG construction and research replanning.
10. **`src/agentic/dag.py`:** `DAG` and `DAGNode` structures representing workflows.
11. **`src/agentic/dag_executor.py`:** `DAGExecutor` with crash-resume checkpoints.
12. **`src/agentic/verify.py`:** Evidence-based verification logic (`budget_currency_criteria`, etc.).
13. **`src/agentic/dag_store.py`:** `DagStore` for persisting and loading DAGs.
14. **`src/capabilities/sandbox.py`:** `Sandbox` class for isolated command execution.
15. **`src/interface/approval.py`:** `ApprovalGate` for human-in-the-loop decision making.
16. **`src/memory/memory.py`:** Memory framework using SQLite, FAISS, and Qdrant.
17. **`src/capabilities/plugins.py`:** `PluginRegistry` and `Plugin` management system.
18. **`docs/FEATURES.md`:** Documentation of hackathon capabilities.
19. **README: Explore Bio-inspired Neural Circuits:** Reference to the "Biological Simulation Layer" concept in the Future Roadmap section.