# 🤖 Aidon

**Autonomous AI agent for safe, verifiable goal execution.** You give Aidon one goal in plain language — in the WebUI, on WhatsApp or Slack, or on the command line — and it plans a workflow, builds the capabilities it needs, executes in an isolated sandbox, checks its own work with code, shows you a single decision card before anything goes live, and remembers what it did so the next similar goal is faster.

This document is written for someone who is new to Aidon. It covers what Aidon is, how the goal runs end to end, how to install and launch it, how to talk to it, and the main capabilities.

---

## Overview

Many people want to use AI to finish complex tasks but don't know how to write good prompts or steer an agent step by step. Aidon closes that gap: you describe a goal in natural language, and Aidon figures out the workflow needed to reach it — planning, building tools and skills, and validating its own output — while using as little time and tokens as possible.

Aidon is not a hosted service. You run the app and its WebUI on your own machine or server. Local models, memory, and sandbox options keep their data there; only the providers you opt into (an inference API, a sandbox host, a messaging app) receive the data their feature needs.

Aidon is experimental and was built during a 10-day hackathon, so not every planned capability is implemented yet.

---

## How Aidon works: the goal-execution pipeline

Every goal moves through the same flow. `GoalRunner` ties it together, accepting a goal, an optional spec, a research report, and any live actions, then moving from plan to execution to learning. Each step below is part of that flow.

**1. Choose a mode.** Aidon starts in one of three modes. *Plan mode* is the default and runs straight to planning. *Ask mode* runs a guided interview that turns your chat answers into a verified specification before any planning happens. An attached spec sheet can supply the requirements directly, and *Execute mode* runs a goal with no interview and no planning detours.

**2. Research and recall.** Before planning, Aidon grounds itself in evidence rather than assertions. It can run web research that returns facts tied to their sources, and it performs hybrid recall over past episodes and stored knowledge, surfacing only what a source excerpt actually contains.

**3. Plan as a DAG.** Aidon builds a plan as a directed acyclic graph, not a loose list. Each step declares what it depends on, what it delivers, and the criteria that mean "done." If a similar workflow was completed before, Aidon adapts that past graph to the new goal instead of planning from scratch.

**4. Sandbox.** Plans execute in an isolated sandbox with resource limits. The sandbox can run in Modal, Docker, a plain subprocess, or on a VM over SSH. Steps run in dependency order, using a set of sandbox tools, and each step is verified by code. Only failed steps are repaired, and at most three attempts are made. A model-based second opinion on verification exists but is off by default.

**5. Approve (you).** Before anything goes live, Aidon presents one decision card. The gate fails closed on timeout, so an unanswered card blocks the action rather than allowing it. Approvals can also be given by replying `approve` or `reject` on WhatsApp or Slack.

**6. Live.** Only the steps you approved are executed for real. The result is verified, and if verification fails, Aidon rolls back.

**7. Learn.** The completed DAG and any newly adopted skills are persisted. A later, similar goal can recall and adapt this workflow, saving tokens and calls. An idle cycle also consolidates the skill library over time.

---

## Installation and setup

Aidon needs Python 3.12+ and a sandbox backend to execute plans. You can run plans locally with Bubblewrap or Docker, or remotely on a VM over SSH or on Modal. Your API keys and model settings live in `$AIDON_HOME/.env`, which stays outside the repository — keys are never committed.

```sh
./setup.sh
# Then set your endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

You can also start a goal directly without the launcher:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

## Usage

You can talk to Aidon in the WebUI (browser), on WhatsApp or Slack, or on the command line — the same conversation works across all of them.

- **WebUI:** `./launch.sh` opens the interface at http://127.0.0.1:8765/.
- **Command line chat:** `./launch.sh --cli`.
- **A single goal:** `./launch.sh goal "Plan a dinner for two"` or `python -m src.system.main goal "..."`.

**How a goal begins.** You can give a goal in plain language, choose a mode (plan, ask, or execute), run a guided interview in Ask mode, or attach a spec sheet to supply the requirements up front.

**What happens after.** Aidon researches and recalls relevant past work, plans the goal as a DAG of steps, executes it in a sandbox with code-based verification and limited repair attempts, shows you a single approval card before any live action, runs only what you approved while rolling back on failure, and finally persists the workflow and any new skills so future similar goals adapt rather than repeat the work.

---

## Key features

- **Natural language and interview input.** Describe goals in everyday language; Aidon can interview you to fill in missing details so people with no programming or AI experience can drive it. Plan mode is the default, and Ask mode produces a verified spec before planning.

- **Self-growing capabilities.** Aidon drafts tools and skills, sandbox-tests them, scans for unsafe patterns, and adopts them only after human approval. A tool plugin is a directory with a manifest and module files; skills follow a candidate, validated, trusted lifecycle, and only trusted skills enter plan prompts.

- **Human in the loop for decisions.** Every consequential action passes through one review-and-approval card before it goes live, with verification and rollback on failure. Work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts); the card fails closed on timeout.

- **DAG workflows that learn over time.** Plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means per step. Successful workflows are saved and can be recalled and adapted to similar goals.

---

## Models and supporting stack

Aidon's reasoning is powered by Muse Spark Open through the Baseten API, with optional Muse Image 1.0 for image generation and Muse Voice Transcribe for speech-to-text. The supporting stack handles local conversation, decision routing, memory, voice output, and execution:

- **Front-end chat:** a local Ollama serving Llama 3.2 handles lightweight conversational turns.
- **Decision model:** Clef 9B, served by Modal, handles routing and ranking.
- **Memory (RAG):** EmbeddingGemma 2 turns text and images into embeddings, stored in SQLite (with optional FAISS) or Qdrant, with automatic backend selection.
- **Speech output:** Fish Audio provides text-to-speech.
- **Sandbox and inference:** Modal runs remote sandboxes and the decision model; Bubblewrap, Docker, and SSH are local execution options.
- **Optional integrations:** web search via Tavily or SearXNG, plus YouTube, Gmail, Slack, Playwright MCP, video and image processing, and an optional 3D avatar viewer — each with its own credentials when used.

---

## Project layout

Code lives in `src/`, grouped by concern rather than laid out flat:

- `system/` — config, model client, and `main.py`, the entry point.
- `memory/` — SQLite + FAISS and Qdrant stores, embeddings, knowledge base, experience, and redaction.
- `agentic/` — the goal loop, DAG, planning, interview, verification, budgets, research, and learning.
- `interface/` — WebUI, messaging, approval, triggers, scheduler, and run control.
- `capabilities/` — sandbox and execution, tools and plugins, search, voice, image, and more.
- `social/` — one-way social publishing and YouTube search and transcripts.