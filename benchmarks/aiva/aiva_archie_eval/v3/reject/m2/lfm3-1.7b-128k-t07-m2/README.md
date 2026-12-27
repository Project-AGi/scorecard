# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

---

## What is Aidon?

Aidon is an autonomous AI agent that takes a goal expressed in plain natural language and figures out the whole workflow — from understanding the goal to planning, sandbox‑testing, approving, executing, and learning. It exists to let non‑technical people drive an AI‑powered task simply by talking to it, without writing detailed prompts or steps. The project was built during the **Meta Global AI Developer Hackathon** (Oct 26 – Nov 4 2026) and is still experimental.

---

## How it works (the goal‑execution pipeline)

1. **Choose a mode** – By default Aidon runs in **Plan mode**. You can switch to **Ask mode** for a guided interview that turns chat answers into a verified spec. An attached spec sheet can also supply the requirements, or you can run straight through in Execute mode.  
2. **Research & recall** – It performs web searches, YouTube look‑ups, and hybrid recall of past episodes and knowledge (only facts from source excerpts).  
3. **Plan** – It builds a **DAG** (directed acyclic graph) of steps, deliverables, and acceptance criteria.  
4. **Sandbox** – The plan is executed in an isolated environment (Modal Sandbox, Docker, subprocess, or an SSH‑connected VM). The code is verified; an optional model second opinion is offered, and only failed steps are repaired (up to three attempts).  
5. **Approve** – A decision card appears; you must approve or reject before any live action. The gate fails closed on timeout, and approvals can be given by replying **approve** or **reject** on WhatsApp, Slack, or the WebUI.  
6. **Live** – Only the approved steps run, results are verified, and on failure the run is rolled back.  
7. **Learn** – After a successful run the DAG and any new skills are persisted, so similar future goals can reuse and adapt the workflow, saving tokens and calls.  

---

## Installation and Setup

Aidon runs locally on your machine. The repository contains a `setup.sh` script that configures the environment.

```sh
./setup.sh
# Fill in your own endpoint, API key, and model name in $AIDON_HOME/.env
```

After the script finishes, start the web UI:

```sh
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command‑line chat
```

To give a goal directly (the quickest way) you can use the launch script with the `goal` argument:

```sh
./launch.sh goal "Plan a dinner for two"
```

Alternatively, run it from the command line:

```python
python -m src.system.main goal "..."
```

Make sure the environment variables `AIDON_HOME`, `AIDON_ENDPOINT`, `AIDON_KEY`, and `AIDON_MODEL` (or the model name) are set in `$AIDON_HOME/.env`.

---

## Usage

You can interact with Aidon in any of the supported channels:

- **Chat** (WebUI, Slack, WhatsApp, etc.)
- **Command line** (as shown above)

Give a goal in plain language. Aidon will:

- Offer to start in **Plan mode** (default) or ask **Ask mode** for a guided interview.
- Run research, build the plan, sandbox‑test it, and present a decision card for your approval.
- After you approve, the steps are executed, verified, and any failures are reverted.

**Example**

```sh
./launch.sh goal "Plan a dinner for two"
```

The WebUI will ask you questions, and once you confirm the plan you can launch it:

```sh
./launch.sh --cli "Plan a dinner for two"
```

---

## Key Features

- **Natural‑language input & guided interview** – Understands goals in everyday language, can ask follow‑up questions, and can accept an attached spec sheet.
- **Tool & skill creation** – You can draft, sandbox‑test, and adopt custom tools/skills (tool plugins) and learn them through a candidate → validated → trusted lifecycle. They become usable immediately after human approval.
- **Human‑in‑the‑loop decisions** – Every consequential action passes a decision gate that requires your explicit approval. Failures trigger rollback and the agent never goes live without your consent.
- **DAG workflow generation** – Successful runs are saved as a directed acyclic graph of steps, dependencies, deliverables, and acceptance criteria. You can recall and adapt similar workflows, reducing repeated planning.
- **Research & web lookup** – Automatic web search and YouTube look‑ups (via Tavily/SearXNG, YouTube Data API) to gather facts and sources.
- **Memory & vector store** – Uses SQLite+FAISS (or Qdrant) for embeddings, and can store conversations, experiences, and knowledge.
- **Speech output** – Text‑to‑speech via Fish Audio; speech‑to‑text via Muse Voice Transcribe.

---

## Architecture (high‑level)

- **Front‑end chat** – Local Ollama serving **Llama 3.2** handles lightweight conversational turns.
- **Decision model** – **Clef 9B** runs via Modal for compact routing and ranking.
- **Embedding & vector store** – **Google EmbeddingGemma2** (`google/embeddinggemma-2`) is loaded locally; storage uses SQLite+FAISS, with optional Qdrant (`qdrant`) or plain SQLite.
- **Sandbox & inference** – Modal runs the configured remote sandbox and Clef inference; local Docker or Bubblewrap also work.
- **Memory** – SQLite‑based stores (`memory/memory.py`, `stores.py`) for points, embeddings, and experience graphs.

---

## Quickstart

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

---

## What Aidon Does for You

- **No coding required** for basic goals: just talk to the agent and it figures out the steps.
- **Safety first**: every live action is approved by a human before it runs; failures are rolled back.
- **Learning over time**: after each successful run, the workflow (DAG) and any new tools/skills are saved and can be reused for similar goals.  

---

*All components mentioned are part of the current snapshot; the project is under active development and experimental.*