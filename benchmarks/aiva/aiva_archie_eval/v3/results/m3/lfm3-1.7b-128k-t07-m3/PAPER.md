# Aidon: An Autonomous AI Agent for Safe, Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent created during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). It enables users to state a goal in plain natural language and lets the agent plan, research, build tools and skills, verify results, obtain human approval, and execute. The system uses Meta’s model APIs (Muse Spark Open for reasoning, Muse Voice Transcribe for speech, Muse Image 1.0 for images) and a local stack (Ollama for Llama 3.2, Modal for sandbox execution, Clef 9B for routing, and SQLite/FAISS/Qdrant for memory). Aidon runs each step in an isolated sandbox, verifies code, and allows at most three repair attempts; every consequential action passes through a human approval gate that can be given via chat, Slack, or WhatsApp. After a successful run, successful workflows are saved as directed acyclic graphs (DAGs) and new skills are persisted for future reuse. The codebase is experimental and still under active development. It aims to reduce the effort of prompting and workflow design by letting the agent discover steps and tools itself while preserving human control.

## Introduction

Many users wish to accomplish complex tasks but lack the expertise to craft effective prompts or orchestrate the necessary steps. Aidon addresses this by letting users express their goal in natural language and delegating the planning, capability acquisition, and execution to an autonomous agent. The agent:

- **Interprets** the goal and, optionally, conducts a guided interview to obtain a verified specification.
- **Researchs** the web, YouTube, and hybrid knowledge from past episodes and external sources.
- **Constructs** a DAG of steps, deliverables, and acceptance criteria.
- **Creates** tools and skills, testing them in a sandbox and adopting them only after human approval.
- **Runs** the steps in a sandbox (Modal, Docker, subprocess, or SSH VM), verifies each action, and rolls back on failure (up to three attempts).
- **Passes** every consequential action through a human‑in‑the‑loop approval decision card that fails closed on timeout.
- **Learns** by persisting the DAG and any newly created skills, so similar goals can be reused in later sessions.

Aidon is still under active development; not all planned features are implemented yet.

## Related Work

Existing autonomous systems typically focus on single‑step tasks or rely on external planning tools. Aidon’s contribution is the integration of tool/plugin creation, skill lifecycle, human approval, and DAG representation within a single sandboxed execution environment. It also combines web search and interview to fill missing details. The project leverages Meta’s model APIs for reasoning and multimodal capabilities and employs a local memory stack (SQLite/FAISS/Qdrant) for recall. While prior work explores goal planning and agentic tool use, Aidon’s emphasis on sandbox execution, verification, and automatic DAG generation for workflow reuse is novel for this hackathon context.

## Method / Architecture

Aidon implements a **goal loop** orchestrated by `src/agentic/loop.py` (`GoalRunner`). The pipeline proceeds in the following order:

1. **Input Phase** – User provides a goal via CLI (`./launch.sh goal "..."`), WebUI, chat, WhatsApp, or Slack. The system selects mode: **Plan** (default) or **Ask** (guided interview). An attached spec sheet can also supply requirements, or execution can start directly.
2. **Research & Recall** – Calls `make_deep_researcher` and hybrid memory recall over past episodes and external sources (YouTube, web search). Extracts facts only when source excerpts contain them.
3. **Plan Construction** – Invokes planning logic (`PlanningMixin._plan`) to build a **DAG** (`src/agentic/dag.py`, `dag_from_experience`, `adapt_dag`). The DAG contains nodes (steps), dependencies, deliverables, and acceptance criteria.
4. **Tool & Skill Creation** – The plan may invoke tools from the capability system (`src/capabilities/tools.py`, `plugins.py`, `skill_lifecycle.py`). Tool plugins are scanned in a sandbox and adopted only after human approval. Skills follow a candidate → validated → trusted lifecycle; only trusted skills enter plan prompts.
5. **Sandbox Execution** – Executes each step in a sandbox (`Sandbox` from `src/capabilities/sandbox.py`). The sandbox can be Modal (remote), Docker, subprocess, or SSH to a local VM. Execution is verified by code; an optional model second opinion is enabled off by default. Failed steps are repaired, up to three attempts.
6. **Human Approval Gate** – Before any live action, the `ApprovalGate` presents a decision card. The user can **approve**, **reject**, or **timeout** (fails closed). Approval may be given via chat, Slack, or WhatsApp.
7. **Live Execution** – After approval, only approved actions run. Results are verified (`verify_plan` in `src/agentic/verify.py`). On failure, the system rolls back.
8. **Learning** – After a successful run, the DAG and any new skills are persisted via `DagStore` (`src/agentic/dag_store.py`) and the memory system (`Memory` in `src/memory/memory.py`). This enables adaptation of similar goals in future sessions.

**Supporting components** include:

- **Models**: Muse Spark Open (reasoning), Muse Voice Transcribe (speech), Muse Image 1.0 (images), Llama 3.2 via Ollama for front‑end chat.
- **Memory**: SQLite/FAISS/Qdrant stores, embedding (`Google EmbeddingGemma 2`), entity graph, experience logs, and redaction.
- **Capabilities**: Sandbox (`Sandbox`), tool registry, plugin adoption, skill lifecycle, governor, memory governor.
- **Interfaces**: WebUI (`webui.py`), messaging (Slack, WhatsApp), API v1, MCP.
- **Security**: Decision model (Clef 9B), fail‑closed timeout on approval, memory redaction.

## Evaluation

The snapshot provides no quantitative metrics (e.g., latency, token usage, accuracy). Aidon demonstrably supports:

- Natural‑language goal acceptance.
- Guided interview (Ask mode) and spec sheet input.
- Web and YouTube research.
- Creation and testing of tools/plugins, with sandbox verification.
- Adaptive DAG generation and workflow reuse.
- Human‑in‑the‑loop approval before live actions.
- Persistence of DAGs and skills for future adaptation.

Because the codebase is experimental, performance relative to human planners or other agents is not measured. The system can run locally (Docker, Bubblewrap, SSH) or remotely via Modal; it supports both CLI and interactive chat.

## Limitations

- The project is still under active development; many planned features (e.g., procedural 3D asset generation, a dedicated live toolset, stronger sandbox backend) are not yet implemented.
- Memory backends may be SQLite, FAISS, Qdrant, or plain SQLite; automatic selection does not guarantee the user’s preference.
- Speech‑to‑text relies on Muse Voice Transcribe; image generation is optional via Muse Image 1.0.
- Human approval is required for each consequential action; the approval card times out and fails closed.
- Verification is code‑based; optional model second opinion is off by default.
- The system does not yet offer deterministic plan validation beyond code cross‑file checks.

## Conclusion

Aidon provides an end‑to‑end autonomous pipeline that bridges the gap between human natural language goals and the mechanics of planning, tool acquisition, research, sandbox execution, verification, and human approval. By persisting DAGs and skills, it enables reuse of successful workflows and reduces the need for prompt engineering. While still experimental, it demonstrates core capabilities for safe, verifiable goal execution and a clear path toward richer agentic behaviors in future releases.

## References

- **Aidon repository** – https://github.com/OppaAI/Aidon (commit `5ecbbdec`, 2026‑11‑04).  
- README and quickstart scripts (`./setup.sh`, `./launch.sh`).  
- Source tree layout (`src/`, `src/interface/`, `src/capabilities/`, etc.).  
- Documentation files referenced in the repo: `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, `docs/USAGE.md`, `docs/SECURITY.md`, etc.  
- Badges and images listed in the README (repo, license, status, Python, Ubuntu, NVIDIA, Sandbox, Docker, Memory, Baseten, Modal, Chat Model, Agentic Model, etc.).  
- DeepWiki badge: `https://deepwiki.com/OppaAI/Aidon`.