# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

## Overview

Aidon is an autonomous AI agent designed for safe, verifiable goal execution. It allows users to drive complex workflows using plain natural language, without requiring programming or AI expertise. The system bridges the gap between wanting to use AI for complex tasks and knowing how to prompt or guide it through the necessary steps. By planning its own workflows, validating its actions, and sitting in a sandbox where nothing unproven goes live, Aidon minimizes tokens and time while maximizing confidence in the result.

Aidon was built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). It relies on Meta’s model API for reasoning and optional vision/audio features, alongside supporting infrastructure for memory, sandbox execution, and local conversation.

## How it Works

The execution loop moves a user goal from setup to completion through seven distinct stages:

1. **Choose a mode**: Depending on preferences, users select **Plan mode** (default), **Ask mode** (which conducts a guided interview to build a verified spec), or **Execute mode**.
2. **Research and recall**: Aidon performs web searches and YouTube lookups, plus hybrid recall over past episodes and knowledge, ensuring factual grounding only where source excerpts exist.
3. **Plan**: The agent constructs steps, deliverables, and criteria as a directed acyclic graph (DAG). Unlike loose lists, the DAG maps dependencies, what counts as done, and what dependencies exist between steps.
4. **Sandbox**: Work executes in an isolated environment such as a Modal Sandbox, Docker container, subprocess, or an SSH-attached VM. The code verifies actions, and failed steps are repaired automatically for up to 3 attempts.
5. **Approve**: Before any live action occurs, the user receives a decision card. The approval gate fails closed on timeout; decisions can be made via the UI, command line, or by replying directly on connected services like WhatsApp or Slack.
6. **Live**: Only what was approved executes in the live network. The system verifies outcomes and rolls back on failure.
7. **Learn**: The finalized DAG and any newly created skills are persisted. This allows the next similar goal to reuse and adapt the workflow, reducing token usage and planning overhead in the future.

Under the hood, the **Muse Spark Open** model drives the core reasoning, while **Llama 3.2** via local Ollama handles lightweight conversational turns. **Meta’s Muse Image** and **Voice Transcribe** models are available optionally for specific workflow needs.

## Installation and Setup

Aidon runs locally on your machine. Installation is handled by provided shell scripts.

1. Clone the repository.
2. Run the setup script:
```sh
./setup.sh
```
3. Edit your environment variables to configure endpoints and keys:
```sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
```
4. Launch the application:
```sh
./launch.sh
```
This starts the WebUI at `http://127.0.0.1:8765/`. You can also run direct command-line goals via `./launch.sh goal "..."`.

## Usage

Aidon accepts goals in plain language through multiple interfaces:
* **WebUI**: A chat interface for conversational interaction.
* **Command Line**: Direct entry via `./launch.sh goal "Plan a dinner for two"`.
* **Messaging**: Conversation in chat, on WhatsApp, or Slack.

Users can choose interaction modes:
* **Plan mode** (default): The agent plans and executes based on the initial goal.
* **Ask mode**: The agent interviews the user to clarify missing details and builds a verified spec before planning.
* **Execute mode**: Runs straight through.

All conversation modes work in the same interface. Users can attach spec sheets, build tools, or modify budget constraints as the run progresses.

## Key Features

* **Human Natural Language and Interview as source input**
  Understands goals in plain language and can interview the user to fill in missing details. The same conversation works in chat, on WhatsApp or Slack, or on the command line. Plan mode is the default, but Ask mode produces a verified spec before planning starts.

* **Grows its own capabilities with tools/skills creation**
  Aidon drafts, sandbox-tests, and adopts tools and skills that plug into its agentic workflows. A tool plugin is a directory with a manifest and module files; it is scanned for unsafe patterns and adopted only on human approval. Skills follow a candidate → validated → trusted lifecycle.

* **Keeps a human in the loop for decision**
  Every consequential action passes through human review and approval before it goes live. Verification and rollback occur on failure. The approval card itself fails closed on timeout, and approvals can be given by replying `approve` or `reject` on WhatsApp or Slack.

* **DAG graph generation of workflows after successful runs**
  Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

All code in this repository is written from scratch during the hackathon timeframe. Aidon remains under active development.