# Aidon

Aidon is an experimental autonomous AI agent for **safe, verifiable goal execution**. You give it one goal in plain language, and it researches, plans, tests, asks for approval, executes approved work, verifies the result, and learns from successful workflows.

It was created to help people who want to accomplish complex tasks with AI but do not know how to write effective prompts or guide an AI through the necessary steps. Aidon lets the agent figure out the workflow while using as little time and tokens as possible. It was built during the Meta Global AI Developer Hackathon and is still under active development; not all planned capabilities are implemented yet.

## How it works

1. **Choose a mode and understand the goal.**  
   Plan mode is the default. Ask mode provides a guided interview that turns your answers into a verified specification before planning. An attached spec sheet can also supply the requirements, and Execute mode can run straight through.

2. **Research and recall.**  
   Aidon can use web search and YouTube, and recall past episodes and knowledge through hybrid memory search. Research facts are grounded in source excerpts rather than unsupported model assertions.

3. **Plan the workflow.**  
   The agent constructs a directed acyclic graph (DAG), not just a loose list. Its steps have dependencies, deliverables, and acceptance criteria, so Aidon knows what depends on what and what “done” means.

4. **Execute and verify in a sandbox.**  
   Work runs first in an isolated environment. Depending on configuration, execution can use Modal Sandbox, Docker, subprocess, Bubblewrap, or a VM over SSH. Aidon verifies results by code, with an optional model second opinion that is off by default. Only failed steps are repaired, with at most three attempts.

5. **Ask you to approve.**  
   A human decision card appears before any live action. The approval gate fails closed on timeout, so a missing or expired decision does not silently allow the action. On WhatsApp or Slack, you can also reply `approve` or `reject`.

6. **Execute live.**  
   Only approved work goes live. Aidon verifies the result and rolls back on failure.

7. **Learn for later goals.**  
   Aidon persists eligible successful DAG workflows and new skills. Similar goals can reuse and adapt those workflows, reducing repeated planning work, tokens, and calls.

## Installation and setup

The snapshot identifies Python 3.12+ and Ubuntu 22.04. Aidon runs on your own computer or server rather than requiring a central Aidon-hosted service. Optional integrations require their own local configuration or credentials.

From the repository, run the supplied setup script and fill in your own endpoint, key, and model name in `$AIDON_HOME/.env`:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
```

You can then start conversational CLI chat or give Aidon a goal directly:

```sh
./launch.sh --cli
./launch.sh goal "Plan a dinner for two"
```

The direct Python entry point is also available:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

## Usage

You can give Aidon a goal in plain natural language through the WebUI chat, WhatsApp, Slack, or the command line. When voice is enabled, speech-to-text through Muse Voice Transcribe lets you speak instead of typing.

Choose Ask mode when you want a guided interview to fill in missing details and produce a verified spec. Plan mode is the default, while Execute mode can run straight through. After you submit a goal, Aidon performs the research, planning, sandbox execution, verification, approval, live execution, and learning steps described above.

## Key features

- **Natural-language goals and interviews:** People without programming or AI experience can drive the agent by talking to it, with Ask mode filling in missing details.
- **DAG-based planning and reuse:** Workflows are represented as dependent steps with deliverables and acceptance criteria, and successful workflows can be adapted to similar goals.
- **Sandbox-first, verifiable execution:** Work is tested before going live, verified by code, repaired only when needed, and subject to human approval and rollback.
- **Tool and skill creation:** Aidon can draft, sandbox-test, scan, and adopt tools and skills. A tool plugin is a directory containing a manifest and module files; adoption requires human approval. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Memory and recall:** Memory can use SQLite with FAISS or Qdrant, with local EmbeddingGemma embeddings and optional sparse retrieval.
- **Optional media and integrations:** The snapshot includes optional image generation, speech transcription, video and image processing, browser automation, email, GitHub, YouTube, and messaging integrations, each requiring configuration when used.

The main agentic reasoning uses Muse Spark Open through the Baseten API. Llama 3.2 served through local Ollama handles lightweight front-end chat in the configured setup, while Clef 9B handles compact routing and ranking decisions in the deployed setup. Fish Audio provides optional speech output.

For developers, code is grouped under `src/`: `system/` contains configuration, model clients, and the entry point; `agentic/` contains the goal loop, DAG, interview, planning, and verification; `capabilities/` contains sandbox, tools, plugins, and integrations; `memory/` contains memory stores; and `interface/` contains the WebUI, messaging, API, and approval components. Additional guides are in `docs/`.