# Aidon: A Human-Gated, DAG-Based Autonomous Agent for Safe, Verifiable Goal Execution

## Abstract

Aidon is an autonomous AI agent built during the Meta Global AI Developer Hackathon, from October 26 to November 4, 2026. It accepts a goal in plain natural language through chat, WhatsApp, Slack, or the command line, and then plans, executes, verifies, and learns without requiring the user to write prompts or guide each step. Its default Plan mode produces a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria. Work is first executed in a sandbox — Modal Sandbox, Docker, subprocess, or a VM over SSH — and verified by code, with repair limited to failed steps and at most three attempts. Consequential live actions require human approval through a decision card that fails closed on timeout. Successful workflows are persisted as DAGs and skills, and can be recalled and adapted for similar goals. Aidon also grows its own capabilities by drafting, sandbox-testing, scanning, and adopting tools and plugins, and by moving skills through a candidate, validated, and trusted lifecycle. Meta models power its main agentic reasoning and optional image and speech-to-text features, supported by local chat, decision, embedding, memory, and speech services. Aidon is experimental and under active development; the snapshot provides no benchmark numbers.

## Introduction

Many people want AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon addresses this problem by letting the agent itself figure out the workflow for completing the user's goal, while using as little time and tokens as possible.

Aidon contributes a goal-execution pipeline in which planning is represented as a directed acyclic graph rather than a loose list, execution is separated into sandbox and live phases, verification is evidence-based, and a human remains in the loop for consequential decisions. It also contributes mechanisms for reusing past workflows, growing tools and skills, and recalling episodes and knowledge during planning. The implementation was written from scratch during a ten-day hackathon and remains under development.

## Related Work

Autonomous agents are commonly described as systems that receive a goal, plan actions, use tools, and execute those actions in an environment. Aidon relates to this general approach by combining planning, tool use, memory, and execution in one loop, but it distinguishes itself in the snapshot by making the plan a dependency graph with acceptance criteria, by separating sandbox verification from live execution, and by requiring human approval before live actions.

Other approaches to autonomous agents often emphasize either free-form conversational interaction, tool-based execution, or memory-based reuse. Aidon combines these concerns: natural-language and interview input, sandbox tools and plugins, hybrid recall over episodes and knowledge, and persistence of successful workflows. The snapshot does not present Aidon as a replacement for other agent paradigms, and no comparison with specific published systems is given. Its related-work position is therefore best understood as a practical, human-gated implementation of goal planning, sandboxed execution, verification, and learning, rather than as a claim about a new theoretical agent model.

## Method / Architecture

### Goal intake and mode selection

A user gives Aidon a goal in plain language in chat, on WhatsApp or Slack, or on the command line. Plan mode is the default. Ask mode provides a guided interview that turns chat answers into a verified spec; an attached spec sheet can also provide the requirements. Execute mode runs straight through. The same conversation can work in chat, on WhatsApp or Slack, or on the command line.

### Research and recall

After mode selection, Aidon researches and recalls relevant material. Research uses web search and YouTube, and recall is hybrid over past episodes and knowledge. Facts are used only if a source excerpt contains them, rather than relying on model assertions alone.

### Planning as a DAG

Aidon then plans steps, deliverables, and criteria as a directed acyclic graph, not a loose list. The graph records what depends on what and what "done" means for each step. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

### Sandbox execution and verification

Work is executed in a sandbox first: Modal Sandbox, Docker, subprocess, or on a VM over SSH. Results are verified by code, with an optional model second opinion that is off by default. Only failed steps are repaired, at most three attempts. This keeps unproven work from going live.

### Human approval

Before any live action, one decision card is presented for approval. The approval card fails closed on timeout. Approvals can also be given by replying approve or reject on WhatsApp or Slack. Every consequential action passes through human review and approval before it goes live.

### Live execution

Aidon executes only what was approved. Live execution is followed by verification, with rollback on failure.

### Learning

After completion, Aidon persists the DAG and new skills, so the next similar goal can reuse and adapt them, saving tokens and calls.

### Growing tools and skills

Aidon can draft, sandbox-test, and adopt tools and skills that plug into its agentic workflows, including niche tools tailored to a user's own task. A tool plugin is a directory with a manifest and module files. It is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate, validated, and trusted lifecycle, and only trusted skills enter plan prompts.

### Models and supporting stack

The main agentic model is Muse Spark Open, from the Baseten API. It handles goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier to keep costs down. Muse Image 1.0 generates and edits images and diagrams through the same API key and endpoint as the chat model, with generation approval-gated and credit-aware. Muse Voice Transcribe provides speech-to-text through a transcribe tool backed by Meta's transcription API. Llama 3.2, served through local Ollama, handles the front-end chat experience.

Supporting components include Clef 9B for compact routing and ranking decisions, including intent routing and workflow selection, served by Modal; Google EmbeddingGemma 2 for embeddings; SQLite plus FAISS, with Qdrant as an alternative memory backend; Fish Audio for text-to-speech; and SAM for segmentation in video editing. Modal also runs the configured remote sandbox and Clef inference service. Local execution options include Bubblewrap and Docker, and an SSH connection can target a VM the owner already operates.

### Interfaces and storage

Aidon has no central Aidon-hosted service: the app and WebUI run on the user's own computer or server. Local model, memory, and sandbox options keep their data on that machine. If Modal is selected, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack send the data required for that feature to their providers. Keys remain in local Aidon configuration, outside the repository.

## Evaluation

The snapshot describes what Aidon can do, but provides no benchmark numbers, accuracy figures, or speed claims. No measurement is given for planning quality, verification success, token use, latency, or reuse benefit, and none should be inferred from the description.

From the snapshot alone, Aidon can accept goals in natural language through chat, WhatsApp, Slack, or the command line; interview users to fill in missing details and produce a verified spec; research with web search and YouTube; recall past episodes and knowledge; construct DAG plans with deliverables and acceptance criteria; execute work in Modal Sandbox, Docker, subprocess, or over SSH; verify by code with an optional model second opinion; repair only failed steps up to three attempts; require human approval before live actions; verify live execution and roll back on failure; persist DAGs and skills for later reuse and adaptation; and draft, test, scan, and adopt tools and plugins, with skills progressing through candidate, validated, and trusted states.

The snapshot also lists supporting capabilities such as image generation and editing, speech-to-text, text-to-speech, segmentation, web search, YouTube search and transcripts, email and GitHub integrations, browser automation through Playwright MCP, and optional 3D avatar viewing. These are described as integrations requiring their own local configuration or credentials when used. The demo video is marked as coming soon, and the repository notes that not all planned agentic capabilities are implemented yet.

## Limitations

Aidon is marked experimental and under active development. It was built during a ten-day hackathon, and components continue to be tested as more features are added and deployed. The snapshot gives no benchmark numbers, accuracy figures, or speed claims, so performance and reliability are not quantified in the provided material.

Several future items are explicitly not built yet. Procedural 3D game-asset generation has only cube, sphere, and cylinder primitives; a game maker asking for an arbitrary crate, chair, or sword gets no usable mesh yet. A dedicated live toolset as a subsystem distinct from sandbox tools does not yet exist, although individual live tools exist. A stronger Tier-2 sandbox backend behind the isolation seam is a spike, with Bubblewrap staying default until probes say otherwise. Deterministic plan validation — a canonical plan format plus a cross-file validator so plan, ledger, and deliverables must agree by code before approval — is not yet implemented. A Biological Simulation Layer with a fruit fly connectome is a long-term open research direction, not a current capability.

Other limits follow from the design. Live actions depend on human approval, and the approval card fails closed on timeout, so autonomy is intentionally bounded by consent. Optional integrations require local configuration or credentials. If Modal is selected, sandbox workdir data is sent to Modal; other providers receive data required for their features. The demo video link is marked coming soon, with a placeholder video ID still to be replaced.

## Conclusion

Aidon is a human-gated autonomous agent that turns a plain-language goal into a verified DAG plan, executes it first in a sandbox, verifies it by code, repairs only failed steps, and only then asks a human to approve live actions. It persists successful workflows and skills so similar goals can reuse and adapt prior work, and it grows its own tools and skills through sandbox testing, scanning, approval, and a trusted lifecycle. The contribution is a practical, safe, verifiable goal-execution loop built around Meta models and local supporting services, presented as an experimental ten-day hackathon implementation rather than a fully measured system.

## References

- Aidon README — project description, hackathon capabilities, quickstart, models, supporting stack, layout, and future items.
- Aidon source tree (`src/`) — grouped layout under `src/system/`, `src/memory/`, `src/agentic/`, `src/interface/`, `src/capabilities/`, and `src/social/`.
- Aidon core structure snapshot — signatures for flow-critical files, including `src/system/main.py`, `src/system/model_client.py`, `src/system/config.py`, `src/system/runtime.py`, `src/agentic/loop.py`, `src/agentic/interview.py`, `src/agentic/spec.py`, `src/agentic/research.py`, `src/agentic/planning.py`, `src/agentic/dag.py`, `src/agentic/adapt.py`, `src/agentic/dag_executor.py`, `src/agentic/plan_run.py`, `src/agentic/verify.py`, `src/agentic/dag_store.py`, `src/agentic/learn_cycle.py`, `src/agentic/governor.py`, `src/memory/memory.py`, `src/memory/stores.py`, `src/capabilities/sandbox.py`, `src/capabilities/tools.py`, `src/capabilities/plugins.py`, `src/capabilities/skill_lifecycle.py`, and `src/interface/approval.py`.
- Aidon repository — https://github.com/OppaAI/Aidon