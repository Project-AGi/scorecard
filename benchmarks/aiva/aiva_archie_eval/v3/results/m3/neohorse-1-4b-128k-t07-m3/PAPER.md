# Aidon: Autonomous AI Agent for Safe, Verifiable Goal Execution

## Title

# Aidon: Autonomous AI Agent for Safe, Verifiable Goal Execution

---

## Abstract

Aidon is an autonomous artificial intelligence agent designed to execute user goals in plain natural language while maintaining human oversight, verifiability, and adaptability. Built as a 10-day hackathon prototype during October–November 2026, Aidon bridges the gap between users who desire AI-driven task completion and those unfamiliar with prompt engineering or agentic workflow design. The system operates through a structured goal-execution pipeline: after the user provides a goal, Aidon chooses between Plan mode (default) and Ask mode (guided interview producing a verified specification), conducts web research and hybrid knowledge recall, constructs a directed acyclic graph (DAG) of steps with dependencies and acceptance criteria, executes operations in an isolated sandbox with code-based verification, and subjects consequential actions to a human-in-the-loop approval gate before live deployment. The agent's autonomy is bounded by a fail-closed approval mechanism, timeout-based rejection, and a maximum of three repair attempts per failed step. Beyond execution, Aidon persists successful workflows as learnable DAGs, adapts them to similar future goals, and manages a skill/library system with a candidate→validated→trusted lifecycle. The architecture leverages Meta's Muse Spark Open model for agentic reasoning, supplemented by Muse Image 1.0 for image generation, Muse Voice Transcribe for speech-to-text, Llama 3.2 via Ollama for front-end chat, Clef 9B for decision routing, and a hybrid memory layer combining SQLite, FAISS, and Qdrant. Evaluation of the system is limited to its documented capabilities as of the snapshot; no benchmark numbers or accuracy figures are available in the repository. Limitations include unimplemented procedural 3D asset generation, absence of a dedicated live toolset subsystem, and incomplete sandbox backend development. This paper describes Aidon's architecture, methodology, and current capabilities based solely on the published codebase snapshot.

---

## Introduction

Autonomous AI agents promise to reduce the labor of task execution by letting machines handle workflows from conception to completion. In practice, however, many users—particularly those without programming or AI expertise—struggle to provide the structured specifications, tool configurations, and prompt guidance that agentic systems require. The result is a gap: users who want AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. This friction represents a meaningful barrier to widespread adoption of agentic AI.

Aidon addresses this problem by letting the agent itself figure out the workflow needed to complete a user's goal, while consuming as few tokens and API calls as possible. Rather than requiring the user to define every step, Aidon accepts a natural-language goal and proceeds through a defined pipeline: mode selection (Plan or Ask), research and recall, DAG-based planning, sandboxed execution, human approval before live action, and learning from successful runs. The system is designed so that people without AI or programming experience can drive an autonomous agent simply by talking to it.

This paper describes Aidon as a research contribution. Its primary claims are architectural and procedural: Aidon implements a verifiable, human-supervised agentic loop that grows its own capabilities through tool and skill creation, keeps a human in the loop for consequential decisions, and preserves successful workflows for adaptation to future goals. The system was built entirely from scratch during the Meta Global AI Developer Hackathon (October 26–November 4, 2026) and is still under active development. The following sections detail the related work context, method, evaluation, limitations, and conclusion.

---

## Related Work

Agentic AI systems have emerged over the past decade through several distinct research and product lines. Early work in program synthesis and task automation—including tools like GitHub Copilot, Devin, and OpenAI's GPTs—focused on coding assistance or narrow agent behaviors. More recent approaches, such as Claude Code, Cursor, and OpenAI's Agent, extend these capabilities toward full task execution with tool use, web search, and multi-step planning.

A common pattern across agentic systems is the use of a reasoning model (often a large language model) to decompose a goal into a sequence of actions, which are then executed via tool calls. Many implementations rely on a linear or chain-of-thought plan rather than a structured graph, and few incorporate explicit human approval gates before live action. Aidon differs from these approaches in several ways: it represents plans as directed acyclic graphs with formal deliverables and acceptance criteria; it enforces a human-in-the-loop approval gate that fails closed on timeout; it requires sandboxed execution and code-based verification before any live action; and it grows its own capabilities through a validated skill lifecycle.

Other systems emphasize human oversight through different mechanisms. Some provide "dry run" modes where actions are simulated before execution, while others rely on the user to review and approve each step. Aidon's approach combines a sandbox execution layer with a decision card that presents the user with a single approval decision before any live action occurs. The system also differs in its emphasis on learning: successful workflows are saved as DAGs and adapted to future similar goals, reducing repeated planning effort.

Aidon does not claim to be the first or most capable agentic system. Its architecture and capabilities are the product of a 10-day hackathon, and several components remain experimental. The system's design draws on general patterns in agentic AI—goal decomposition, tool use, memory, and human oversight—without inventing new theoretical frameworks. This paper presents Aidon as an implementation-level contribution that demonstrates a complete, verifiable, human-supervised agentic loop with built-in learning and capability growth.

---

## Method / Architecture

Aidon's architecture is organized around a single goal-execution pipeline that runs from the user's initial goal statement to task completion or failure. The following describes each step in order.

### 1. Mode Selection

The pipeline begins with mode selection. Plan mode is the default: the user provides a natural-language goal, and Aidon proceeds directly to research and planning. Ask mode is available for users who need a guided interview to fill in missing details; this converts chat answers into a verified specification. Users may also provide an attached spec sheet directly. A third option, Execute mode, runs straight through without planning or interviewing.

### 2. Research and Recall

Aidon conducts web research and YouTube searches to gather factual information relevant to the goal. Research results are stored with sources, and facts are included only when a source excerpt contains them. The system also performs hybrid recall over past episodes and stored knowledge, retrieving relevant memory points via vector similarity search.

### 3. Planning as a DAG

Aidon constructs a plan as a directed acyclic graph (DAG) rather than a loose linear list. Each node in the DAG represents a step with:
- A description of the step
- Expected deliverables
- Acceptance criteria
- Dependencies on other steps

The DAG structure allows the agent to understand what depends on what and what "done" means for each step. Planning may involve research-and-replan cycles if the initial plan is insufficient.

### 4. Sandbox Execution

Each step of the plan executes in an isolated sandbox. Execution backends include Modal Sandbox, Docker, subprocess, or SSH-connected VMs. Sandbox execution is verified by code, with an optional model-based second opinion (verifier) that is off by default. Failed steps are repaired through at most three attempts.

### 5. Human Approval Gate

Before any consequential live action, Aidon presents a single decision card to the user. The card describes the action, its purpose, and expected outcome. The approval gate is fail-closed on timeout: if the user does not respond within the configured timeout, the action is rejected. Users may approve or reject by replying on the WebUI, WhatsApp, or Slack.

### 6. Live Execution

Only actions that pass the approval gate execute in the live environment. Each live action is verified against its acceptance criteria, and failures trigger rollback.

### 7. Learning and Adaptation

Successful workflows are persisted as DAGs in the system's experience store. When a new similar goal is encountered, the system adapts the saved DAG to the new context rather than replaying it blindly. This adaptation uses goal similarity matching, keyword replacement, and skill adaptation. New tools and skills follow a candidate→validated→trusted lifecycle, with only trusted skills entering plan prompts.

### Core Components

The codebase is organized into seven source groups:

- **`src/system/`**: Configuration, model client, and `main.py` entry point.
- **`src/memory/`**: SQLite + FAISS and Qdrant memory stores, embedding generation, application records, entity graph, knowledge base, and experience storage.
- **`src/agentic/`**: The goal loop, DAG construction, adaptation, swarm coordination, interviewing, validation, budgets, tracing, and research.
- **`src/interface/`**: WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control.
- **`src/capabilities/`**: Sandbox and execution, tools and plugins, search, voice, email, image, charts, Unity, Playwright MCP, SAM, video, and social publishing.
- **`src/social/`**: One-way social publishing to Threads and Instagram, plus YouTube search, metadata, and transcripts.
- **`docker/`** and **`compose.yaml`**: Docker deployment and orchestration.

The model stack consists of Muse Spark Open (agentic reasoning), Muse Image 1.0 (image generation), Muse Voice Transcribe (speech-to-text), Llama 3.2 via Ollama (front-end chat), Clef 9B (decision routing), EmbeddingGemma 2 (embeddings), and SAM (segmentation for video editing).

---

## Evaluation

Aidon's capabilities are documented in the repository's README and source tree. The following describes what the system can do, based solely on the snapshot.

### Natural Language Goal Input

Aidon accepts goals in plain natural language through chat interfaces, WhatsApp, Slack, or the command line. It can also conduct an interactive interview (Ask mode) to clarify missing details before planning.

### Research and Knowledge Recall

The system performs web search (via Tavily or SearXNG, configurable), YouTube search, and hybrid recall over stored memory. Research results include source citations, and facts are included only when verifiable by a source excerpt.

### DAG-Based Planning

Plans are represented as directed acyclic graphs with dependencies, deliverables, and acceptance criteria. Planning supports research-and-replan cycles and failure-lesson incorporation.

### Sandbox Execution

Execution occurs in isolated environments: Modal Sandbox, Docker, subprocess, or SSH-connected VMs. Code-based verification is performed after each step, with an optional model-verifier second opinion.

### Human Approval

A decision card presents each consequential action to the user before live execution. The approval gate fails closed on timeout, and approvals can be given via WhatsApp or Slack.

### Tool and Skill Creation

Aidon drafts, sandbox-tests, and adopts tools and skills. A tool plugin is a directory with a manifest and module files, scanned for unsafe patterns, and adopted only after human approval. Skills follow a candidate→validated→trusted lifecycle.

### Learning and Adaptation

Successful DAGs are saved to the experience store and can be recalled and adapted to similar future goals. This reduces repeated planning work and token consumption.

### Social Publishing

Aidon supports one-way social publishing to Threads and Instagram, plus YouTube search, metadata extraction, and transcript retrieval.

### Image and Voice Features

Muse Image 1.0 can generate and edit images and diagrams for workflows that require them, with generation approval-gated. Muse Voice Transcribe enables speech-to-text input; Fish Audio provides text-to-speech output.

### Limitations of Evaluation Data

The snapshot does not provide benchmark numbers, accuracy figures, completion rates, latency measurements, or throughput data. No quantitative evaluation metrics are present in the repository. The system was built during a 10-day hackathon, and the README explicitly states that not all planned agentic capabilities are implemented yet.

---

## Limitations

The following limitations are grounded in the repository snapshot:

- **Incomplete Implementation**: Aidon was built during a 10-day hackathon and is still under active development. Not all planned capabilities are implemented.
- **No Benchmark Data**: The repository contains no benchmark numbers, accuracy figures, speed claims, or quantitative performance metrics.
- **Unimplemented Procedural 3D Generation**: Cube, sphere, and cylinder primitives exist, but a game maker asking for an arbitrary mesh (e.g., a crate, chair, or sword) gets no usable output.
- **No Dedicated Live Toolset**: Individual live tools exist (YouTube, webcam), but a dedicated live toolset subsystem distinct from sandbox tools has not been implemented.
- **Sandbox Backend Incomplete**: A Tier-2 backend behind the isolation seam (spike) has not been fully implemented; Bubblewrap remains the default until further development.
- **No Deterministic Plan Validation**: A canonical plan format with cross-file validation (plan, ledger, deliverables agreeing by code) has not been built.
- **No Machine Sentience Research**: While the README mentions a long-term open research question about machine sentience emerging from bio-inspired neural circuits, this is an idea-only item with no implementation.
- **No Central Hosted Service**: Aidon runs locally on the user's own machine; there is no central Aidon-hosted service.
- **No YouTube Video Demo**: The demo video placeholder on YouTube is not yet uploaded.

---

## Conclusion

Aidon is an autonomous AI agent that executes user goals through a verifiable, human-supervised pipeline. It accepts natural-language goals, researches and recalls relevant knowledge, plans as a directed acyclic graph, executes in an isolated sandbox with code-based verification, and subjects consequential actions to human approval before live deployment. The system grows its own capabilities through tool and skill creation, and preserves successful workflows for adaptation to future goals. Built entirely from scratch during a 10-day hackathon, Aidon demonstrates a complete agentic loop with built-in learning and safety mechanisms. Its architecture—DAG-based planning, sandboxed execution, human-in-the-loop approval, and skill lifecycle management—offers a concrete approach to agentic systems that keep autonomy bounded by human consent. The repository snapshot provides sufficient detail to describe the system's method and capabilities, though quantitative evaluation remains unavailable. Aidon remains under active development, with additional capabilities planned for post-hackathon implementation.

---

## References

1. **Aidon Repository**. OppaAI/Aidon. GitHub. https://github.com/OppaAI/Aidon. Commit 5ecbbdec, 2026-11-04. Source code, README, and pinned snapshot used for this paper.
2. **Aidon README**. OppaAI/Aidon. https://github.com/OppaAI/Aidon. Documentation of model stack, capabilities, quickstart, and guides.
3. **Aidon Source Tree**. `src/` directory layout, 24 flow-critical files, signatures only. Grouped structure: `system/`, `agentic/`, `memory/`, `interface/`, `capabilities/`, `social/`, `docker/`.
4. **Meta Global AI Developer Hackathon**. October 26–November 4, 2026. Context for the 10-day build period and four showcased capabilities.
5. **Model Stack**. Muse Spark Open (Baseten API), Muse Image 1.0, Muse Voice Transcribe, Llama 3.2 (Ollama), Clef 9B, EmbeddingGemma 2, SAM. Meta AI models and services.
6. **Infrastructure**. Modal (sandbox and inference hosting), Docker, SQLite + FAISS + Qdrant (memory), Fish Audio (TTS), Tavily/SearXNG (search), YouTube/Gmail/Slack APIs, Playwright MCP, three.js/vrm (3D avatar viewer), FFmpeg/Pillow (media processing).
7. **Aidon Guides**. `docs/` directory: FEATURES.md, INSTALLATION.md, CONFIGURATION.md, USAGE.md, SECURITY.md, ARCHITECTURE.md, ROADMAP.md. Descriptive references to the repository's documentation.