# 🤖 Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an experimental autonomous agent built during the Meta Global AI Developer Hackathon (October 26–November 4, 2026). It takes a goal written in plain natural language and sees it through to completion, so users without programming or AI experience can direct complex workflows simply by talking to it.

## Overview

At its core, Aidon is a goal-to-completion assistant. You tell it what you want to accomplish, and it figures out the steps, builds any capabilities it's missing, tests its work in isolation, verifies the results with code, checks in with you before going live, and then executes and learns from the outcome. It exists to close the gap between wanting to use AI for complex tasks and not knowing how to guide an AI through them, while using as little time and tokens as possible. Nothing runs unverified, and nothing goes live without your consent.

## How It Works

The goal-execution pipeline moves from your initial request through to a verified, live result in seven consecutive stages.

First, **you provide a goal and a mode is chosen.** Plan mode is the default and runs the full pipeline automatically. Ask mode launches a guided interview that turns your chat answers into a verified specification before any planning begins, which is useful when details are missing. You can also attach a spec sheet or choose to run straight through in Execute mode.

Second, **research and recall.** The agent searches the web and YouTube, then performs hybrid recall over your past conversations, knowledge base, and stored episodes. Facts are only accepted when a source excerpt actually contains them, so the plan is grounded in evidence rather than model assertions.

Third, **planning.** Aidon constructs a directed acyclic graph (DAG) instead of a loose task list. Each node in the graph carries dependencies, a concrete deliverable, and acceptance criteria, so the agent always knows what depends on what and what "done" means for every step.

Fourth, **sandbox execution and verification.** The plan runs inside an isolated sandbox, which can be a Modal sandbox, a Docker container, a local subprocess, or a remote VM over SSH. Work is verified by code first, with an optional model-based second opinion that is off by default. Only failed steps are repaired, and repairs are limited to three attempts.

第五, **human approval.** Before any live action, a single decision card is presented to you. The approval gate fails closed on timeout, meaning nothing proceeds to the live environment without explicit consent. Approvals can be given by replying `approve` or `reject` on WhatsApp or Slack.

Sixth, **live execution.** Only the steps you approved execute in the live environment. The run verifies the results and rolls back on failure, so autonomy never outruns your consent.

Seventh, **learning.** Successful workflows and any newly created tools or skills are persisted. The DAG and skills are stored so that a similar future goal can recall and adapt the workflow, reusing what worked and saving tokens and API calls.

## Installation and Setup

Aidon runs on your own machine or server. There is no central hosted service; all configuration, keys, and memory stay local unless you opt into remote inference or sandbox backends.

**Requirements**
- Python 3.12+
- Ubuntu 22.04 (recommended)
- Docker (for local sandbox execution)
- NVIDIA GPU (optional, for accelerated local model and vision workloads)
- Ollama (for the local front-end chat model)
- An active Baseten account (for the main agentic model) or Modal (for remote sandbox and decision-model inference)

**Setup commands**

```sh
# Clone the repository, then run the setup script
./setup.sh

# Fill in your endpoint, API key, and model name in the local environment file
# $AIDON_HOME/.env
```

Once configured, start Aidon with:

```sh
./launch.sh              # WebUI at http://127.0.0.1:8765/
./launch.sh --cli        # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

You can also run directly from the source tree:

```sh
python -m src.system.main goal "..."
```

Memory defaults to SQLite with FAISS for dense vector search, with Qdrant available as an alternative backend. The embedding model (EmbeddingGemma 2) loads locally via Sentence Transformers and PyTorch.

## Usage

**How to talk to Aidon**
You can give Aidon a goal through four interfaces: the built-in WebUI chat, WhatsApp, Slack, or the command line. Goals are written in plain natural language. In Ask mode, you answer a short interview instead, and Aidon drafts a verified spec from your responses. You can also provide a spec sheet directly.

**What happens after you send a goal**
Aidon researches your request, recalls relevant past work, and builds a DAG plan with deliverables and acceptance criteria. It then tests the plan in an isolated sandbox, verifying each step by code and repairing failures up to three times. Once the plan is solid, it presents you with a single approval card. After you approve, the workflow executes live, verifies the outcome, and rolls back on failure. Any new tools or skills created during the run are scanned for safety, adopted only with your approval, and immediately available for the current run and all future goals.

```sh
# Give a goal directly from the terminal
./launch.sh goal "Research the best local coffee roasters and draft a comparison sheet"
```

## Key Features

- **Natural-language goals with adaptive interviews.** Understands plain-language requests and can interview you to fill in missing details, producing a verified spec before planning. Plan mode automates the full flow; Ask mode adds the guided interview layer.
- **Structured DAG planning.** Workflows are dependency graphs with explicit deliverables and acceptance criteria, giving the agent a clear map of what depends on what and what "done" means.
- **Isolated sandbox testing with code verification.** Every plan is tested in an isolated environment (Docker, Modal, subprocess, or SSH VM). Verification runs by code first, with an optional model second opinion, and only repairs failed steps (up to three attempts).
- **Human-gated live execution.** A single approval card stands between planning and live action. It fails closed on timeout, and live runs verify results and roll back on failure. Approvals work directly from WhatsApp or Slack replies.
- **Self-growing tool and skill system.** The agent can draft, sandbox-test, and adopt new tools and skills. Plugins are tested first and scanned for unsafe patterns, adopted only after your approval, and skills follow a candidate → validated → trusted lifecycle so only trusted skills enter plan prompts.
- **Persistent memory and workflow recall.** Local memory (SQLite + FAISS, or Qdrant) stores conversations, knowledge, and past DAGs. Successful workflows are recalled and adapted for similar future goals, reducing repeated planning.
- **Multi-model routing with local chat.** Heavy agentic reasoning runs on Muse Spark Open via Baseten, while lightweight front-end conversation runs locally through Ollama (Llama 3.2). Optional Muse Image, Muse Voice Transcribe, and segmentation models are routed as needed, and a local decision model handles compact routing and ranking.