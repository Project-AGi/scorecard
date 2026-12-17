# 🤖 Aidon — Overview and User/Developer Guide

> **Status:** Aidon is an autonomous AI agent for safe, verifiable goal execution. It is still under active development; not all planned agentic capabilities are implemented yet.

---

## Overview

**Aidon is an autonomous AI agent built for safe, verifiable goal execution.** In plain language: you describe what you want in ordinary natural language, and Aidon figures out how to accomplish it—planning, executing, verifying, seeking human approval where needed, and learning from the result.

**What it does for the person using it:**  
Many people want AI assistance for complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon removes that barrier by letting users drive an autonomous agent simply by talking to it, in chat, on WhatsApp or Slack, or from the command line. It plans, builds the capabilities it needs, validates its work, and keeps the owner informed and involved at consequential decision points.

**Why Aidon exists:**  
It bridges the gap between human intent and effective AI execution. Instead of requiring users to manually design workflows or prompts, Aidon enables users without programming or AI experience to accomplish complex goals while minimizing time and token cost through adaptive planning and reuse of successful workflows.

---

## How It Works: Goal-Execution Pipeline

Every goal flow follows the pipeline below. Each step is part of Aidon’s core execution design.

1. **Choose a mode**  
   - **Plan mode** is the default: Aidon interprets the goal and builds a plan.  
   - **Ask mode** provides a guided interview that turns conversation answers into a verified goal specification.  
   - **Execute mode** can run straight through when an attached spec sheet supplies the requirements.

2. **Research and recall**  
   Aidon researches relevant information using web search and YouTube, plus hybrid recall over past episodes and stored knowledge. Facts are used only when supported by a source excerpt rather than model assertion.

3. **Plan with a DAG**  
   Aidon constructs the workflow as a **directed acyclic graph (DAG)** of steps, each with dependencies, deliverables, and acceptance criteria. This makes the relationship between steps explicit and defines what “done” means for each step. Successful workflows can be saved, recalled, and adapted for similar future goals.

4. **Sandbox execution and verification**  
   Work is first executed inside a sandbox—Modal Sandbox, Docker, subprocess execution, or an SSH VM—with resource limits and isolation. Results are verified by code; an optional model second opinion is off by default. Only failed steps are repaired, with at most **3 attempts**.

5. **Human approval gate**  
   Every consequential action passes through a **human decision card before going live**. Approvals can be given by replying `approve` or `reject` on WhatsApp or Slack. The approval gate fails closed on timeout. Nothing unproven goes live.

6. **Live execution**  
   Only what was approved is executed live. Verification continues, and **rollback on failure** restores safety. The approval card remains central to Aidon’s human-in-the-loop design.

7. **Learn and adapt**  
   Successful runs persist their DAG and new skills/capabilities into memory. Subsequent similar goals reuse and adapt prior workflows, reducing repeated planning work and token/call costs.

**Capability growth integrated into this flow:** Aidon can grow its own capabilities through tools and skills. A tool plugin is tested in the sandbox first, scanned for unsafe patterns, and adopted only after human approval. Skills follow a candidate → validated → trusted lifecycle; only trusted skills enter plan prompts.

---

## Installation and Setup

### What is needed to run Aidon

- **Python 3.12+** and **Ubuntu 22.04** are the documented target environments in the pinned snapshot.
- Dependencies and local model/memory/sandbox components are prepared via the repository’s setup script.
- Configuration for model endpoints, API keys, model names, memory backend, and execution backend must be provided through the local `.env` configuration. Keys remain in your local Aidon configuration, outside the repository.
- Optional integrations (web search, YouTube, email, Slack, image generation, speech, etc.) require their own local configuration or credentials when used.

### Commands to get started

Run the setup script first, then configure your own endpoint, key, and model name in `$AIDON_HOME/.env`.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env

# Launch the WebUI at http://127.0.0.1:8765/
./launch.sh

# Launch conversational command-line chat
./launch.sh --cli

# Give Aidon a goal through the launcher
./launch.sh goal "Plan a dinner for two"
```

The same goal can also be invoked directly through the entry point:

```sh
python -m src.system.main goal "..."
```

Run Aidon on your own computer or server. Local model, memory, and sandbox options keep data on that machine. If you select Modal for remote execution, the configured sandbox workdir is sent to Modal; integrations such as Fish Audio, Gmail, or Slack send only the required data to their respective providers.

---

## Usage: How to Give Aidon a Goal and What Happens After

### Ways a user can talk to Aidon

You can provide a goal through:

- **WebUI / chat interface**
- **WhatsApp**
- **Slack**
- **Command line**

### Modes and specification input

- **Plan mode (default):** Give Aidon a plain-language goal and it plans and executes in the safe workflow pipeline.
- **Ask mode:** Use a guided interview conversation to fill in missing details and produce a **verified spec**. This is useful when requirements are not fully known upfront.
- **Execute mode:** Provide an attached spec sheet or run straight through when the requirements are already established.

### What happens after you give a goal

After the goal is submitted, Aidon proceeds through the following flow:

1. **Mode selection** — Plan, Ask, or Execute mode is chosen based on how much detail and verification the user requests.
2. **Research and recall** — Relevant facts and knowledge are gathered from allowed sources and stored memory.
3. **DAG planning** — Steps, deliverables, dependencies, and acceptance criteria are generated as an adaptive DAG.
4. **Sandbox testing** — The workflow is executed in an isolated environment and verified by code; failed steps are repaired within the allowed attempt limit.
5. **Human approval** — A decision card appears before any live action. Approvals are accepted by replying `approve` or `reject` on WhatsApp or Slack; the gate fails closed on timeout.
6. **Live execution** — Only approved work is executed live, with verification and rollback on failure.
7. **Learning** — The completed DAG and new skills are persisted, so later similar goals can reuse and adapt them more efficiently.

Example usage command:

```sh
./launch.sh goal "Plan a dinner for two"
```

For conversational CLI chat:

```sh
./launch.sh --cli
```

---

## Key Features

### Main Capabilities

- **Natural-language goal intake and interview support**  
  Aidon understands goals in plain language and can interview users to fill missing details. It works in chat, WhatsApp, Slack, and the command line. Plan mode is default; Ask mode produces a verified specification before planning.

- **Capability growth with tools and skills creation**  
  Aidon can draft, sandbox-test, and adopt tools and skills that plug into agentic workflows, including task-specific integrations. Tool plugins are tested first, scanned for unsafe patterns, and adopted only on human approval. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

- **Human-in-the-loop decision control**  
  Every consequential action requires human review and approval before going live. Verification and rollback are enforced on failure. The approval system fails closed on timeout, ensuring the agent’s autonomy never outruns the owner’s consent.

- **DAG graph generation and workflow learning**  
  Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Successful workflows are saved and recalled, then adapted to similar goals, reducing repeated planning work over time.

### Optional Model-Backed Features Listed in the Snapshot

- **Image generation and editing** — optional image/diagram generation via Muse Image 1.0, approval-gated and credit-aware.
- **Speech-to-text** — users can speak to Aidon in natural language instead of typing, using Muse Voice Transcribe.
- **Segmentation for video editing** — SAM supports segmentation tasks through the Meta Model API Responses API.
- **Voice output** — Fish Audio provides text-to-speech.

These optional capabilities are active only when the workflow requires them and their respective integrations and configuration are available.

---

*End of Aidon README documentation.*