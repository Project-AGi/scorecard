# 🤖 Aidon

**An autonomous AI agent for safe, verifiable goal execution.**

You give Aidon one goal in plain language. It works out the workflow itself, runs it, proves the work, and asks you before anything goes live.

Aidon was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and addresses a simple problem: plenty of people want to use AI to finish complex tasks, but they don't know how to write effective prompts or how to steer an AI through the necessary steps. So Aidon asks you for the *goal* instead of the *prompt*, and lets the agent plan, build the capabilities it needs, and validate its own work.

There is no central Aidon-hosted service. You run the app and its WebUI on your own computer or server, and the local model, memory, and sandbox options keep their data there. If you pick Modal as the sandbox, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack send whatever those features need to their providers. Keys stay in your local Aidon configuration, outside the repository.

---

## How it works: the goal-execution pipeline

A goal travels through a fixed sequence of phases. Each phase either produces something the next phase needs, or stops the run.

**1. Intake and mode.** Your goal arrives from one of the surfaces (WebUI, command line, WhatsApp, Slack). Aidon chooses a mode:

- **Plan mode** (the default) — plan straight from the goal as you stated it.
- **Ask mode** — a guided interview in chat that fills in missing details and turns your answers into a *verified spec*.
- **Attached spec sheet** — a filled-in spec sheet you supply provides the requirements instead.
- **Execute mode** — run straight through with no planning conversation.

The spec is a real object, not prose: it has placeholders, a Markdown sheet template, a `verify()` check, and a budget that is parsed out of your text.

**2. Recall and research.** Before planning, Aidon looks up what it already knows and what it needs to find out. Hybrid recall searches past episodes and stored knowledge (dense vectors plus keyword/sparse matching, fused with reciprocal rank fusion). Research goes to the web and to YouTube; a fact is only accepted if a fetched source excerpt actually contains it — model assertions don't count. Sources, claims, and the resulting research report are kept with the run.

**3. Planning as a DAG.** The plan is a directed acyclic graph, not a loose list of steps. Each node carries its arguments, its deliverable, its acceptance criteria, and its dependencies. The graph is validated (loosely and strictly), topologically ordered, then flattened into plan steps for execution. Trusted skills from the skill library are injected into the plan prompt, along with relevant memory context and failure lessons from previous runs.

**4. Sandbox execution, verification, and repair.** Nothing unproven goes live immediately. Steps execute in a sandbox — Modal Sandbox, Docker, a local subprocess, or a VM you reach over SSH — inside a confined workdir with resource limits. Independent nodes can run in parallel, and checkpoints let an interrupted run resume instead of starting over. Each step's deliverables are then verified *by code*: files are resolved inside the workdir, text is extracted from PDFs, office documents, and binaries, and criteria such as ledger totals or currency amounts are checked arithmetically. A model can be asked for a second opinion, but that is off by default. Only the failed steps get repaired, at most 3 attempts.

**5. Your approval.** Before any live action, one decision card is presented. It fails closed on timeout — no answer means no go-live. If you are on WhatsApp or Slack, you can reply `approve` or `reject` instead of clicking.

**6. Live execution.** Only the actions you approved run for real. They are verified again afterwards, and if a step fails, the run rolls back rather than leaving a half-finished state behind. Writes can be versioned so previous file contents are recoverable.

**7. Learning.** The completed DAG and any new skills are persisted. The next time a similar goal arrives, Aidon recalls the saved workflow, checks whether its assumptions still hold, generalizes and reinstantiates it for the new goal, and adapts — reusing the work instead of re-planning it, which saves tokens and model calls. Completed DAGs can also be composed and combined when several workflows are relevant to one goal.

Throughout the run, a governor enforces file-based caps on model calls, tokens, and learns per conversation and fails closed if a cap is exceeded; a trace records what happened, and budgets and elapsed-time accounting are tracked per phase.

---

## Installation and setup

**What you need**

- Python 3.12+ on Ubuntu 22.04 (the tested target).
- An API endpoint, key, and model name for the agentic model — Muse Spark Open, served from the Baseten API.
- Optional, depending on what you want to use:
  - **Docker** or a **Modal** account for sandboxed execution (local bubblewrap and plain subprocess also work).
  - **Ollama** serving Llama 3.2 for the local front-end chat turns.
  - **Qdrant** or **FAISS** for memory backends (plain SQLite works on its own).
  - **FFmpeg** and **Pillow** for video and image processing.
  - **Tavily** or **SearXNG** for web search; **YouTube Data API**, **Gmail API**, and **Slack API** for their respective features; **Playwright MCP** for browser automation. Each of these needs its own local configuration or credentials when you enable it.

**Setup**

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
```

Configuration is read from the environment and from a `.env` file in the Aidon home directory (`$AIDON_HOME`). The config also resolves the run workdir and the skill/tool library directory, and creates the home if it doesn't exist. Set `AIDON_MEMORY_BACKEND` to force a memory backend (`sqlite-faiss`, `qdrant`, or `sqlite`); otherwise Aidon preserves an existing or configured Qdrant store, then prefers SQLite+FAISS, and falls back to Qdrant, then plain SQLite.

`compose.yaml` is the single Docker Compose file, with standard, development, desktop, and clean-home profiles; `docker/` holds the Dockerfile, build ignore rules, and the opt-in desktop demo launcher.

---

## Usage

You can talk to Aidon in four ways, and the same conversation works in all of them:

- **WebUI** — `./launch.sh`, then open `http://127.0.0.1:8765/`. It carries the chat, the run views, workflow and DAG views, settings, and messaging configuration.
- **Command-line chat** — `./launch.sh --cli` for a conversational REPL.
- **WhatsApp or Slack** — messages arrive to Aidon, and approvals can be answered by replying `approve` or `reject` in the thread.
- **v1 API and MCP** — Aidon also exposes a v1 HTTP API and an MCP server, so other clients and MCP-aware tools can drive it.

```sh
# Launch the WebUI
./launch.sh

# Have a conversation on the command line
./launch.sh --cli

# Hand it a goal directly
./launch.sh goal "Plan a dinner for two"

# Or skip the launcher script entirely
python -m src.system.main goal "Plan a dinner for two"
```

**What happens next.** Aidon picks a mode and, in Ask mode, asks you the questions it needs answered before it will commit to a plan — you can also attach a spec sheet to supply the requirements up front. It recalls and researches, builds the DAG, and executes it in the sandbox. When verification is done, you get a decision card: approve it and the approved actions run live,