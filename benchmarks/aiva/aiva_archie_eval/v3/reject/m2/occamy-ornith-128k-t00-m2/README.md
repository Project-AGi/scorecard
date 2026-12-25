# Aidon

## Overview

Aidon is an autonomous AI agent for safe, verifiable goal execution. In plain terms: you give it a goal in everyday language, and it figures out how to accomplish it — planning the steps, building any tools it needs, testing its work in a sandbox, checking with you before doing anything irreversible, and learning from the experience so future goals go more smoothly.

It exists to bridge a gap: many people want to use AI to accomplish complex tasks but don't know how to write effective prompts or guide an agent step by step. Aidon lets you express a goal naturally while the agent handles the planning, capability-building, and validation. It was built from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and remains under active development.

Aidon runs on your own machine or server — there is no central Aidon-hosted service. Local models, memory, and sandbox options keep your data on your machine; when you choose Modal for remote execution, only the configured sandbox workdir is sent there.

## How it works

The goal-execution pipeline runs through seven stages, from the moment you state a goal to the point where the result is delivered and (when successful) stored for later reuse.

**1. Mode selection.** Once you provide a goal, Aidon picks a mode. *Plan mode* is the default and runs the full pipeline described below. *Ask mode* launches a guided interview: the agent asks you questions to fill in missing details, then produces a verified specification before planning. You can also attach a spec sheet to supply requirements directly, or run straight through in *Execute mode*.

**2. Research and recall.** Before planning, Aidon gathers information. It runs web search (via Tavily or SearXNG) and YouTube search, collecting facts together with their sources rather than relying on model assertions. At the same time it performs hybrid recall over its own memory — past conversations and stored knowledge — using dense vectors (from the locally loaded EmbeddingGemma 2 model) plus keyword retrieval, ranked together to surface relevant facts only when a source excerpt actually contains them.

**3. Planning.** The agent constructs a plan represented as a directed acyclic graph (DAG) — a set of steps with dependencies, deliverables, and acceptance criteria, rather than a loose to-do list. The plan is built from the goal, the research context, and any recalled experience. If research turns up information that changes the approach, the plan is replanned.

**4. Sandbox execution.** The DAG is executed inside a sandbox — an isolated working directory. Aidon supports several backends: Modal Sandbox, Docker, a local subprocess (with Bubblewrap for isolation), or a VM reached over SSH. Tools run inside this sandbox first; only failed steps are repaired, with a cap of three attempts. Verification happens by code — deliverables are checked against acceptance criteria — and an optional model-based second opinion (off by default) can be requested. Checkpoints let a run resume after a crash.

**5. Human approval.** Before anything goes live, you see a single decision card summarizing the planned live actions. The card fails closed on timeout — if you don't respond, the action does not proceed. When running through WhatsApp or Slack, you can approve or reject by replying `approve` or `reject`.

**6. Live execution.** Only the actions you approved are executed in the live environment. Each outcome is verified, and on failure Aidon rolls back the failed step.

**7. Learning.** After a successful run, the DAG and any new tools or skills are persisted. The next time you give a similar goal, Aidon recalls the stored workflow, adapts it to the new goal instead of replaying it blindly, and reuses what worked — saving tokens and API calls. An idle self-improvement cycle also runs over the skill library over time.

Throughout the run, a *Governor* enforces file-based caps on API calls, tokens, and skill-learn attempts, failing closed if those limits are exceeded.

## Installation and setup

Aidon requires Python 3.12+ and runs on Ubuntu 22.04. It supports Docker, Modal Sandboxes, and NVIDIA-accelerated local compute. The Meta models (Muse Spark Open, Muse Image 1.0, Muse Voice Transcribe) are accessed through the Baseten API; local conversational chat runs through a local Ollama instance serving Llama 3.2.

To get started:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Configuration — models, API keys, and the Aidon home directory — lives in `$AIDON_HOME/.env`, which is outside the repository. Keys stay in your local configuration.

## Usage

You can talk to Aidon in several ways:

- **WebUI** — a chat interface at `http://127.0.0.1:8765/` after launching.
- **Command line** — `./launch.sh --cli` for a conversational CLI, or pass a goal directly with `./launch.sh goal "Plan a dinner for two"`.
- **WhatsApp or Slack** — the same conversation continues on those messaging platforms.

Once you give a goal, Aidon runs the pipeline above: it selects a mode, researches, plans as a DAG, executes in a sandbox, shows you an approval card, runs the approved actions live, and finally learns from the outcome. In *Ask mode* it first interviews you to produce a verified spec. You can also attach a spec sheet to provide requirements directly.

## Key features

- **Natural language and interview as input.** Understands goals in plain language and can interview you to fill in missing details, so anyone can drive the agent by talking to it. Plan mode is the default; Ask mode produces a verified spec before planning. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

- **Self-growing capabilities.** Drafts, sandbox-tests, and adopts tools and skills that plug into its workflows, including niche ones tailored to your task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on your approval. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

- **Human in the loop for decision.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts). The approval card fails closed on timeout, and approvals can be given by replying `approve` or `reject` on WhatsApp or Slack.

- **DAG workflow generation and reuse.** Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

- **Multi-channel conversation.** The same conversation continues across the WebUI, WhatsApp, Slack, and the command line.

- **Hybrid memory and recall.** SQLite stores memory points and metadata, with optional FAISS CPU indexes for dense vectors and optional Qdrant as a store; dense vectors come from the locally loaded EmbeddingGemma 2 model, with keyword vectors used when sparse retrieval is not enabled.

- **Multiple sandbox backends.** Run work in Modal Sandbox, Docker, a local subprocess, or a VM over SSH, with Bubblewrap available for local isolation.