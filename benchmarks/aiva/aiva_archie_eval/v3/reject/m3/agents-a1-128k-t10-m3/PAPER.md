# Aidon: An Autonomous Agent Framework for Safe, Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent designed to execute complex user goals through a safe, verifiable, and human-in-the-loop workflow. Unlike traditional autonomous agents that rely on opaque prompting or unverified code execution, Aidon transforms natural language instructions into a directed acyclic graph (DAG) of executable steps. The system integrates a sandboxed execution environment, a modular tooling framework, and a memory store that allows the agent to learn from past experiences. Key contributions include a goal-specification interview mode, capability discovery via plugin adoption, and a strict approval gate that requires human consent before live actions. By combining iterative planning with sandbox-first execution, Aidon bridges the gap between high-level user intent and concrete technical implementation while maintaining operational safety.

## 1. Introduction

The increasing complexity of computational tasks requires users to bridge the gap between intent and implementation. Many individuals wish to leverage artificial intelligence for productivity but lack the expertise to construct effective prompts or manage the necessary workflow steps. Autonomous agents offer a solution by executing tasks without constant re-prompting; however, balancing autonomy with safety remains a significant challenge.

Aidon addresses this problem by conceptualizing goal execution as a verified workflow rather than a linear sequence of model calls. The system accepts a goal in plain natural language, optionally interviews the user to clarify specifications, and generates a DAG that defines steps, dependencies, and acceptance criteria. Execution occurs in a sandboxed environment, ensuring that new code does not compromise the host system. Every consequential action passes through a human review gate before being carried out. Thus, Aidon enables users to express goals in natural language while the agent autonomously plans, builds the capabilities it needs, and validates its work.

## 2. Related Work

Recent work in agent systems has focused on leveraging large language models (LLMs) for planning and tool usage. Systems that utilize model APIs for generative reasoning, such as the Meta models employed in this snapshot, emphasize the need for structured output to improve reliability. Parallel efforts in tool-use frameworks, such as those supporting plugin registration and sandboxing, demonstrate the importance of isolating execution contexts to prevent security vulnerabilities. Existing agent architectures often debate the trade-offs between fully autonomous loops and constrained human-in-the-loop workflows. Aidon positions itself at the intersection of these streams, favoring a hybrid approach where planning is automated but execution requires verification, and new skills must pass through a formal adoption lifecycle before being trusted.

## 3. Method / Architecture

The core of Aidon is a goal loop implemented in `src/agentic/loop.py`. The pipeline proceeds through distinct phases:

1.  **Input and Mode Selection:** The system accepts goals via WebUI, command line, or messaging. It operates in Plan mode (default), Ask mode (guided interview to clarify goals), or Execute mode (skipping planning). The `interview.py` module handles the interview flow to produce a verified specification sheet.
2.  **Research and Context:** Before planning, the system queries a memory store for past experiences. It uses an embedding model (`EmbeddingGemma 2`) to retrieve relevant knowledge. This research phase informs the planning step.
3.  **Planning:** The `PlanningMixin` class generates a workflow as a DAG (`dag.py`). Nodes in this DAG represent steps with defined deliverables and acceptance criteria. This structure allows the agent to track dependencies and determine what "done" means.
4.  **Sandboxing:** Steps are executed in an isolated environment managed by the `Sandbox` class (`capabilities/sandbox.py`). The sandbox supports remote execution via Modal, local execution via Docker, or subprocess isolation. Code is executed in a confined workdir with resource limits.
5.  **Verification:** After execution, the `verify.py` module checks if deliverables meet acceptance criteria. Verification can be code-based (parsing files) or use an optional secondary model opinion. Failed steps are repaired with a configured maximum of attempts.
6.  **Human Approval:** Before any live action, an `ApprovalGate` (`interface/approval.py`) presents a decision card to the user. The system fails closed on timeout. Approvals can be given via the interface or by replying on integrated platforms (e.g., WhatsApp).
7.  **Learning:** Upon completion, the DAG and any successful skills are persisted in memory (`memory/memory.py`). New plugins follow a lifecycle from candidate to trusted, ensuring only validated tools enter future plan prompts.

### Key Components

*   **Model Client:** `system/model_client.py` provides a uniform interface for different models, including Muse Spark Open (Baseten) for reasoning and local Llama 3.2 for front-end chat.
*   **Governor:** `system/governor.py` tracks usage limits, such as API calls and tokens, to enforce operational budgets.
*   **Plugin Registry:** `capabilities/plugins.py` manages the loading, scanning, and adoption of external tool plugins.

## 4. Evaluation

Aidon was developed during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and demonstrates four primary capabilities as described in the project README:

1.  **Human Natural Language and Interview as Source Input:** The agent understands goals in plain language and can interview the user to fill in missing details via `interview.py`. This allows users without programming experience to drive the autonomous agent.
2.  **Capability Growth:** The framework supports drafting, sandbox-testing, and adopting tools and skills. The `plugin_scan.py` and `plugin_acceptance.py` modules enforce safety checks before a tool is adopted.
3.  **Human-in-the-Loop Decision:** The system requires human approval through the `ApprovalGate` for live actions, ensuring the agent never acts outside the user's consent.
4.  **DAG Workflow Generation:** Successful past workflows are saved as DAGs, allowing future similar goals to reuse and adapt established plans.

The system includes interfaces for command-line usage, WebUI, and messaging platforms (WhatsApp/Slack). It utilizes `Exec.env` for configuration of API keys and model endpoints, ensuring that data processing remains local where possible.

## 5. Limitations

The snapshot represents an experimental, early-stage implementation. Several limitations are noted in the development status and roadmap:

*   **Procedural 3D Generation:** Basic primitives (cubes, spheres) exist, but the system cannot yet generate arbitrary game assets like crates or chairs.
*   **Live Toolset Subsystem:** A dedicated live toolset distinct from the sandbox is not yet implemented; existing tools (webcam, YouTube) are used within the general framework.
*   **Sandbox Backend:** The Tier-2 sandbox backend behind the isolation seam is currently a spike. Bubblewrap remains the default until further probes confirm otherwise.
*   **Deterministic Plan Validation:** A canonical plan format plus a cross-file validator to ensure plans, ledgers, and deliverables agree by code is not yet fully implemented.
*   **Status:** The system is under active development; not all planned agentic capabilities are implemented in this snapshot.

## 6. Conclusion

Aidon presents a framework for autonomous agents that prioritizes safety, verifiability, and user understanding. By generating execution plans as DAGs, isolating new code in sandboxes, and enforcing a human-in-the-loop approval gate, Aidon mitigates the risks often associated with fully autonomous systems. Its ability to grow capabilities through a validated plugin lifecycle further extends its utility over time. While still experimental, the architecture demonstrates a viable path toward complex goal execution that aligns with the user's intent and safety constraints.

## 7. References

1.  **Aidon Repository.** OppaAI/Aidon. GitHub. Available at: https://github.com/OppaAI/Aidon
2.  **Aidon Documentation.** DeepWiki. Available at: https://deepwiki.com/OppaAI/Aidon
3.  **Aidon Features.** `docs/FEATURES.md`. Describes the hackathon capabilities, Mermaid diagrams, and workflow modes.
4.  **Aidon Architecture.** `docs/ARCHITECTURE.md`. Details the run order, components, storage, and security boundaries.
5.  **Aidon Roadmap.** `docs/ROADMAP.md`. Lists items built, not yet built, and post-hackathon directions.
6.  **Meta Global AI Developer Hackathon.** Context for the development period (October 26 – November 4, 2026).