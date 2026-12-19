# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an autonomous AI agent you drive by giving it a goal in plain language. Instead of asking you to write effective prompts or guide an AI step by step, Aidon plans the workflow itself, executes it in a sandbox, verifies the results by code, asks for your approval before anything goes live, and learns from successful runs so similar goals can reuse and adapt what worked before.

It is designed for people who want an AI agent to accomplish complex tasks without programming or AI experience, using natural language in chat, on WhatsApp or Slack, or on the command line.

Aidon is experimental and still under active development. It was built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and not all planned capabilities are implemented yet.

## How It Works

Aidon runs a goal through a pipeline from the user's goal to completion:

1. **Choose a mode.** Plan mode is the default. In Plan mode, Aidon plans from the goal and then executes through the sandbox, approval, and live stages. Ask mode is a guided interview that turns chat answers into a verified spec before planning. An attached spec sheet can also provide the requirements. Execute mode runs straight through.

2. **Research and recall.** Aidon gathers facts with sources rather than relying on model assertions alone. Research uses web search and YouTube, and recall searches past episodes and knowledge in memory. Facts are kept only when a source excerpt contains them.

3. **Plan as a DAG.** The plan is a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria, not a loose list. Each step states what it produces and what "done" means for it. The planning code can research and replan, and can adapt a saved workflow to a new goal instead of replaying it blindly.

4. **Sandbox execution and verification.** Steps run in a sandbox — Modal Sandbox, Docker, subprocess, or on a VM over SSH — in an isolated workdir. Results are verified by code against the plan's criteria. Only failed steps are repaired, at most 3 attempts. An optional model second opinion for verification is off by default.

5. **Human approval.** Before any live action, one decision card asks for approval. The approval gate fails closed on timeout, so unapproved work does not go live. Approvals can also be given by replying approve or reject on WhatsApp or Slack.

6. **Live execution.** Only what was approved is executed live, then verified again, with rollback on failure.

7. **Learn.** Successful workflows are persisted as DAGs and skills, so the next similar goal can recall and adapt them, reducing repeated planning work, tokens, and calls.

Under the hood, this flow is driven by the goal loop in `src/agentic/loop.py` (`GoalRunner`), the interview code in `src/agentic/interview.py` and `src/agentic/spec.py`, research in `src/agentic/research.py`, planning in `src/agentic/planning.py`, the DAG model in `src/agentic/dag.py` and executor in `src/agentic/dag_executor.py`, verification in `src/agentic/verify.py`, sandbox execution in `src/capabilities/sandbox.py`, tools in `src/capabilities/tools.py`, approval in `src/interface/approval.py`, and memory in `src/memory/memory.py`.

## Installation and Setup

Aidon requires Python 3.12 or later and is shown for Ubuntu 22.04. It runs on your own computer or server; there is no central Aidon-hosted service.

To set it up and start it:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

`./setup.sh` prepares the installation, and `./launch.sh` starts Aidon. Configuration is loaded from the environment and `.env` in the Aidon home (`$AIDON_HOME`), including the model endpoint, key, and model name you choose. Keys remain in your local Aidon configuration, outside this repository.

The entry point is `src/system/main.py`, and a goal can also be run directly with:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

## Usage

Give Aidon a goal in plain language, in any of these ways:

- **WebUI** — start with `./launch.sh` and use the WebUI at `http://127.0.0.1:8765/`.
- **Command-line chat** — start with `./launch.sh --cli` for conversational command-line chat.
- **One goal from the command line** — use `./launch.sh goal "Your goal here"` or `python -m src.system.main goal "Your goal here"`.
- **WhatsApp or Slack** — the same conversation works on WhatsApp or Slack, including approvals by replying approve or reject.

After you give a goal, Aidon follows the pipeline above: it chooses a mode (Plan by default, Ask for a guided interview to a verified spec, or Execute), researches and recalls past work, builds a DAG plan, executes it in a sandbox and verifies it by code, asks for approval before any live action, executes only what was approved live, and persists successful DAGs and skills for reuse.

For a guided start, use Ask mode: Aidon interviews you in chat to fill in missing details and produces a verified spec before planning. You can also attach a spec sheet to provide the requirements directly.

## Key Features

### Natural language and interview input

Aidon understands goals in plain natural language and can interview the user to fill in missing details. Plan mode is the default; Ask mode produces a verified spec before planning, and an attached spec sheet can provide the requirements. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

### DAG workflows with dependencies and acceptance criteria

Plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

### Sandbox-first execution with code verification

Work runs in a sandbox first — Modal Sandbox, Docker, subprocess, or a VM over SSH — and is verified by code. Only failed steps are repaired, at most 3 attempts. The approval card fails closed on timeout, and live execution is limited to what was approved, with rollback on failure.

### Human in the loop for decisions

Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure, so the agent's autonomy does not outrun its owner's consent. Nothing unproven goes live.

### Grows its own capabilities with tools and skills

Aidon can draft, sandbox-test, and adopt tools and skills that plug into its agentic workflows, including niche ones tailored to a user's task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

### Research with sources

Research returns facts with sources, not model assertions. Web search and YouTube research, plus hybrid recall over past episodes and knowledge, keep facts only when a source excerpt contains them.

### Memory and recall

Memory stores episodes and knowledge locally, using SQLite + FAISS by default with Qdrant as an option, and embeddings from EmbeddingGemma 2. Successful runs persist their DAGs so similar goals can reuse and adapt them.

### Models and supporting stack

- **Main agentic model:** Muse Spark Open, from the Baseten API — goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier to keep costs down.
- **Front-end chat:** Local Ollama serving Llama 3.2 handles lightweight conversational turns, keeping the more expensive Muse Spark calls focused on agentic planning and tool work.
- **Decision model:** Clef 9B handles compact routing and ranking decisions, including intent routing and workflow selection. Modal serves the Clef inference endpoint.
- **Images, when a workflow requires one:** Muse Image 1.0 generates and edits images and diagrams, generation approval-gated and credit-aware.
- **Speech to text, when voice is on:** Muse Voice Transcribe transcribes spoken input into natural language.
- **Speech output:** Fish Audio provides text-to-speech.
- **Segmentation, for video editing:** SAM, via the Meta Model API Responses API.
- **Other optional integrations:** Tavily or SearXNG for web search; YouTube Data API, Gmail API, and Slack API for their respective features; Playwright MCP for browser automation; FFmpeg and Pillow for video and image processing. These require their own local configuration or credentials when used.

## Project Layout

Code lives in `src/`, grouped by role:

- `src/system/` — config, model client, and `main.py`, the entry point.
- `src/agentic/` — goal loop, DAG, adapt, swarm, interview, validation, budgets, trace, and research.
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control.
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, and video.
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, EmbeddingGemma embeddings, application records, entity graph, knowledge base, experience, and redaction.
- `src/social/` — one-way social publishing, Threads and Instagram, plus YouTube search, metadata, and transcripts.

Aidon has no central Aidon-hosted service: run the app and WebUI on your own computer or server. Local model, memory, and sandbox options keep their data on that machine. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack also send the data required for that feature to their providers.