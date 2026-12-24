# Aidon: A Human-in-the-Loop Autonomous Agent for Safe, Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026. A user gives Aidon a goal in plain natural language through chat, WhatsApp, Slack, or the command line, and Aidon plans, executes, verifies, and learns from the work. Plan mode is the default; Ask mode conducts a guided interview that produces a verified specification before planning, and Execute mode runs directly. Aidon researches with web search and YouTube and recalls past episodes and knowledge through hybrid memory. It represents work as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria. Execution first occurs in a sandbox, is verified by code, and repairs only failed steps, with at most three attempts. Consequential live actions require human approval through a decision card that fails closed on timeout. Successful workflows are persisted as DAGs and skills, so similar later goals can reuse and adapt them. Meta models power agentic reasoning, optional image generation, and speech transcription, supported by local and hosted models and services for chat, routing, embeddings, memory, speech output, and execution. The snapshot reports no benchmark measurements.

## 1. Introduction

Many people want AI assistance for complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses this gap by letting users express goals in natural language while the agent plans, builds capabilities it needs, and validates its work.

Aidon contributes a goal-execution pipeline in which planning is represented as a DAG rather than a loose list, execution is separated into sandbox and live phases, verification is performed by code, and a human approves consequential actions before they go live. It also contributes mechanisms for growing capabilities through tools and skills, and for learning from successful runs by persisting DAGs and skills for reuse on similar goals.

The pinned snapshot is commit `5ecbbdec`, dated 2026-11-04. Aidon is described as experimental and under active development, built from scratch during a ten-day hackathon.

## 2. Related Work

Autonomous agents commonly combine a language model, tools, memory, and a planning loop. Aidon relates to this general pattern by using a main agentic model for goal understanding, planning, repair, and verification, while delegating lightweight chat, routing, embedding, and speech tasks to other models and services.

Other approaches often execute model-proposed actions directly. Aidon distinguishes itself in the snapshot by separating sandbox execution from live execution, requiring code-based verification before approval, and representing plans as DAGs with dependencies, deliverables, and acceptance criteria. It also distinguishes itself by creating and adopting tools and skills during operation, rather than relying only on a fixed tool set.

This paper makes no claims about specific prior systems or published results, because the snapshot does not provide citations to real papers. The comparison above is therefore general and descriptive only.

## 3. Method

### 3.1 Entry and Mode Selection

A user gives Aidon a goal in plain language in chat, on WhatsApp or Slack, or on the command line. The WebUI is available at `http://127.0.0.1:8765/` after `./launch.sh`, and the command-line form is `./launch.sh goal "..."`.

Plan mode is the default. In Ask mode, Aidon conducts a guided interview that turns chat answers into a verified spec before planning. An attached spec sheet can also provide the requirements. Execute mode runs straight through.

### 3.2 Research and Recall

After mode selection, Aidon performs research and recall. Research uses web search and YouTube. Recall is hybrid, over past episodes and knowledge. Facts are used only if a source excerpt contains them.

The supporting stack includes Tavily or SearXNG for web search, the YouTube Data API for YouTube features, and Gmail and Slack APIs for their respective features. These integrations require their own local configuration or credentials when used.

### 3.3 Planning as a DAG

Aidon then plans steps, deliverables, and acceptance criteria as a directed acyclic graph, not a loose list. The DAG records what depends on what and what "done" means for each step.

The main agentic model, Muse Spark Open served through the Baseten API, is responsible for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier to keep costs down.

### 3.4 Sandbox Execution and Verification

Plans are executed first in a sandbox. The snapshot lists Modal Sandbox, Docker, subprocess, or a VM over SSH as execution options. Local execution also supports Bubblewrap and Docker.

Work in the sandbox is verified by code, with an optional model second opinion that is off by default. Only failed steps are repaired, at most three attempts. Nothing unproven goes live.

### 3.5 Human Approval

Before any live action, one decision card presents the work for human review and approval. The approval card fails closed on timeout. Approvals can also be given by replying approve or reject on WhatsApp or Slack.

Tool and plugin adoption follows a similar human gate. A tool plugin is a directory with a manifest and module files. It is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval. After adoption, its tools are usable immediately in the current run and every later goal.

Skills follow a candidate, validated, trusted lifecycle. Only trusted skills enter plan prompts.

### 3.6 Live Execution

Only approved work is executed live. Live execution is then verified, with rollback on failure. This keeps autonomy bounded by the owner's consent.

### 3.7 Learning and Reuse

After successful runs, Aidon persists the DAG and new skills. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time. The snapshot describes this as saving tokens and calls, but gives no measured savings.

### 3.8 Models and Supporting Services

Muse Spark Open is the reasoning engine. Muse Image 1.0 generates and edits images and diagrams for workflows that need them, through the same API key and endpoint as the chat model, with generation approval-gated and credit-aware. Muse Voice Transcribe provides speech-to-text through a transcribe tool backed by Meta's transcription API. Llama 3.2, served through local Ollama, handles the front-end chat experience. SAM supports segmentation for video editing.

Non-Meta supporting components include Clef 9B for compact routing and ranking decisions, including intent routing and workflow selection, served by Modal. Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch, turns text and images into dense embedding vectors. Fish Audio provides text-to-speech. Modal also runs the configured remote sandbox and Clef inference service.

Memory uses SQLite with FAISS, or Qdrant. Automatic selection preserves an existing or configured Qdrant store, otherwise prefers SQLite plus FAISS and falls back to Qdrant, then plain SQLite. `AIDON_MEMORY_BACKEND` can force a backend. Optional FastEmbed/SPLADE adds learned sparse retrieval; keyword vectors are used when it is not enabled.

Aidon has no central Aidon-hosted service. The app and WebUI run on the user's own computer or server. If Modal is selected, the configured sandbox workdir is sent to Modal. Integrations such as Fish Audio, Gmail, or Slack send the data required for that feature to their providers. Keys remain in local Aidon configuration, outside the repository.

## 4. Evaluation

The snapshot describes what Aidon can do, but provides no benchmark numbers, accuracy figures, or speed claims. No measurement is reported for planning quality, verification success, repair success, token use, latency, or reuse benefit. This paper therefore makes no quantitative performance claims.

Qualitatively, the snapshot states that Aidon can:

- Understand goals in plain natural language and interview users to fill in missing details, so people without programming or AI experience can drive an autonomous agent by talking to it.
- Draft, sandbox-test, and adopt tools and skills that plug into agentic workflows, including niche tools tailored to a user's task.
- Keep a human in the loop for every consequential action, with verification and rollback on failure.
- Generate DAG workflows after successful runs and recall and adapt them to similar goals.
- Use web search and YouTube research, hybrid recall over past episodes and knowledge, and source-excerpt-grounded facts.
- Execute in Modal Sandbox, Docker, subprocess, or over SSH to a VM, verify by code, and repair only failed steps, at most three attempts.
- Generate or edit images when a workflow requires them, transcribe speech when voice is used, and segment video with SAM.
- Operate through chat, WhatsApp, Slack, the command line, and the WebUI.

The demo video is described as coming soon, and the snapshot notes that not all planned agentic capabilities are implemented yet.

## 5. Limitations

Aidon is experimental and was built during a ten-day hackathon, with components still being tested as more features are added and deployed.

The snapshot lists several future, post-hackathon items that are not fully built:

- Procedural 3D game-asset generation: cube, sphere, and cylinder primitives exist, but a game maker asking for an arbitrary crate, chair, or sword gets no usable mesh yet.
- A dedicated live toolset: individual live tools exist, such as YouTube and webcam, but a dedicated live toolset as a subsystem distinct from sandbox tools does not yet exist.
- A stronger sandbox backend: a Tier-2 backend behind the isolation seam is a spike, with Bubblewrap staying default until probes say otherwise.
- Deterministic plan validation: a canonical plan format plus a cross-file validator, so plan, ledger, and deliverables must agree by code before approval, is not yet implemented.
- A Biological Simulation Layer with a fruit fly connectome, exploring bio-inspired neural circuits, reinforcement learning, adaptive neural processes, and emergent decision-making, is a long-term open research direction.

Other limitations follow from the design described in the snapshot. Live actions depend on human approval, so autonomy is intentionally bounded. Verification in the sandbox uses code, with a model second opinion off by default. Optional integrations require their own configuration or credentials. The snapshot gives no measurements, so effectiveness, reliability, and efficiency remain unquantified in this snapshot.

## 6. Conclusion

Aidon is a human-in-the-loop autonomous agent for safe, verifiable goal execution. Users state goals in natural language; Aidon interviews when needed, researches and recalls, plans as a DAG, executes in a sandbox, verifies by code, repairs failed steps, obtains human approval, executes live with rollback on failure, and learns by persisting DAGs and skills. Its main agentic reasoning uses Muse Spark Open, supported by optional Meta image and transcription models and by local and hosted services for chat, routing, embeddings, memory, speech, and execution. The snapshot presents Aidon as an experimental ten-day hackathon system whose capabilities are described qualitatively, without benchmark numbers.

## References

- Aidon README, pinned snapshot commit `5ecbbdec`, 2026-11-04: project description, hackathon capabilities, quickstart, models, supporting stack, layout, and future items.
- Aidon source tree (`src/`): `system/`, `memory/`, `agentic/`, `interface/`, `capabilities/`, and `social/` groups.
- Aidon core structure (v1 snapshot, signatures only): `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.
- Aidon documentation listed in the README: `docs/FEATURES.md`, `docs/INSTALLATION.md`, `docs/CONFIGURATION.md`, `docs/USAGE.md`, `docs/SECURITY.md`, `docs/ARCHITECTURE.md`, and `docs/ROADMAP.md`.
- Aidon repository: https://github.com/OppaAI/Aidon