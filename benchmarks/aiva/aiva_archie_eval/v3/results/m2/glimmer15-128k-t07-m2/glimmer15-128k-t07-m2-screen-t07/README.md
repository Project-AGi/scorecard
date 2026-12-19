# Aidon

Aidon is an autonomous AI agent for safe, verifiable goal execution. You give it a goal in plain language, and Aidon plans the work, carries it out in a sandbox, verifies the results, and asks for your approval before anything goes live.

Aidon is designed for people who want an AI agent to accomplish complex tasks without having to write effective prompts or guide the agent step by step. Instead, the agent figures out a workflow for the goal, builds or reuses the capabilities it needs, and validates its work before reporting back.

Aidon is experimental and under active development. It was built between October 26 and November 4, 2026, for the Meta Global AI Developer Hackathon.

## How it works

Aidon follows the same core flow for a goal, from first input to completion:

1. **Choose a mode.** Plan mode is the default. In Ask mode, Aidon interviews you in chat to fill in missing details and turns the answers into a verified spec before planning. You can also attach a spec sheet to provide the requirements, or run straight through in Execute mode.
2. **Research and recall.** Aidon searches the web and YouTube and recalls relevant past episodes and knowledge from memory. Facts are kept only when a source excerpt contains them, rather than relying on model assertions.
3. **Plan.** Aidon turns the goal into a plan represented as a directed acyclic graph (DAG) of steps. Each step has dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what “done” means for each step.
4. **Sandbox.** Aidon executes the plan first in an isolated environment — a Modal Sandbox, Docker, a subprocess, or a VM over SSH. Results are verified by code, with an optional model second opinion that is off by default. Only failed steps are repaired, at most 3 attempts.
5. **Approve.** Before any live action, Aidon presents one decision card for your approval. The approval fails closed on timeout, so nothing goes live without a decision. Approvals can also be given by replying approve or reject on WhatsApp or Slack.
6. **Live.** Aidon executes only what was approved, verifies the result, and rolls back on failure.
7. **Learn.** Successful workflows are persisted as DAGs and skills, so the next similar goal can recall and adapt them instead of planning from scratch, saving tokens and calls.

The main components behind this flow include the goal loop (`GoalRunner`), the DAG and its executor with crash-resume checkpoints, the sandbox, the approval gate, the verifier, and the memory system. The goal loop coordinates planning, sandbox execution, verification, approval, and learning.

## Installation and setup

Aidon requires Python 3.12 or later. The project is set up and launched from the repository root.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

After `./setup.sh`, fill in your own endpoint, key, and model name in `$AIDON_HOME/.env`. Then launch Aidon with `./launch.sh` for the WebUI, `./launch.sh --cli` for the command-line chat, or `./launch.sh goal "..."` to run a goal directly. You can also run a goal with:

```sh
python -m src.system.main goal "..."
```

Aidon has no central Aidon-hosted service: run the app and WebUI on your own computer or server. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; other integrations such as Fish Audio, Gmail, or Slack send the data required for that feature to their providers. Keys remain in your local Aidon configuration, outside this repository.

## Usage

Give Aidon a goal in plain language. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

Ways to talk to Aidon:

- **WebUI** — launch with `./launch.sh` and use the WebUI at `http://127.0.0.1:8765/`.
- **Command-line chat** — launch with `./launch.sh --cli`.
- **Direct goal** — run `./launch.sh goal "Your goal here"` or `python -m src.system.main goal "..."`.
- **Messaging** — use the WebUI and messaging surfaces on WhatsApp or Slack, including replying approve or reject to an approval card.

What happens after you give a goal:

- In **Plan mode** (the default), Aidon researches, recalls past work, builds a DAG plan, and executes it in the sandbox.
- In **Ask mode**, Aidon first interviews you to produce a verified spec, then plans from that spec.
- In **Execute mode**, Aidon runs straight through.
- You can also attach a spec sheet to provide the requirements.
- Before any live action, Aidon asks for approval on a decision card. Only approved work goes live, and the result is verified, with rollback on failure.

## Key features

### Natural language and interview input

Aidon understands goals in plain natural language and can interview the user to fill in missing details, so people without programming or AI experience can drive an autonomous agent simply by talking to it. Ask mode produces a verified spec before planning, and the same conversation works in chat, on WhatsApp or Slack, or on the command line.

### Grows its own capabilities

Aidon can draft, sandbox-test, and adopt tools and skills that plug into its agentic workflows, including niche ones tailored to a user's own task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

### Human in the loop for decisions

Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure, so the agent's autonomy never outruns its owner's consent. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts); the approval card itself fails closed on timeout.

### DAG workflows that are learned and reused

Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time. The DAG executor also supports crash-resume checkpoints.

### Research with sources

Aidon performs real research: facts with sources, not model assertions. It uses web search and YouTube, plus hybrid recall over past episodes and knowledge, keeping facts only if a source excerpt contains them.

### Models and supporting stack

- **Main agentic model:** Muse Spark Open, from the Baseten API — the reasoning engine for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Lightweight phases can use a fast model tier to keep costs down.
- **Front-end chat:** Local Ollama serving Llama 3.2 handles lightweight conversational turns, keeping more expensive Muse Spark calls focused on agentic planning and tool work.
- **Decision model:** Clef 9B handles compact routing and ranking decisions, including intent routing and workflow selection. Modal serves the Clef inference endpoint.
- **Images:** Muse Image 1.0 generates and edits images and diagrams for workflows that need them, through the same API key and endpoint as the chat model, with generation approval-gated and credit-aware.
- **Speech:** Muse Voice Transcribe provides speech-to-text, and Fish Audio provides text-to-speech.
- **Segmentation:** SAM, via the Meta Model API Responses API, for video editing.
- **Memory:** EmbeddingGemma 2 turns text and images into dense embedding vectors. Memory uses SQLite + FAISS, with Qdrant as an alternative backend, selected automatically or forced with `AIDON_MEMORY_BACKEND`.
- **Sandbox and hosting:** Modal runs the configured remote sandbox and Clef inference service. For local execution, Aidon also supports Bubblewrap and Docker; an SSH connection can target a VM the owner already operates.

## Project layout

Code lives in `src/`, grouped by responsibility:

- `src/system/` — config, model client, and `main.py`, the entry point.
- `src/agentic/` — goal loop, DAG, adaptation, interview, validation, budgets, trace, and research.
- `src/interface/` — WebUI, messaging, v1 API, MCP, triggers, scheduler, approval, and run control.
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, GitHub, email, image, charts, Unity, Playwright MCP, SAM, and video.
- `src/memory/` — SQLite + FAISS and Qdrant memory stores, EmbeddingGemma embeddings, application records, entity graph, knowledge base, experience, and redaction.
- `src/social/` — one-way social publishing (Threads and Instagram), plus YouTube search, metadata, and transcripts.

## License

Aidon is licensed under Apache-2.0.