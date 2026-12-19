# Aidon

Aidon is an autonomous AI agent for safe, verifiable goal execution. You give it a goal in plain language — in a web interface, on the command line, or by chat on WhatsApp or Slack — and it plans the work, executes it first in a sandbox, verifies the results, asks a human to approve anything live, and learns from successful runs so similar goals can be handled faster next time.

Aidon is aimed at people who want an AI to complete multi-step tasks but do not want to write effective prompts or guide an AI step by step. Instead of the user managing each step, Aidon figures out the workflow, builds the capabilities it needs, and validates its work. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired, at most 3 attempts. The approval card itself fails closed on timeout, so autonomy never outruns the owner's consent.

Aidon is still under active development and experimental. It was built during the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and not all planned agentic capabilities are implemented yet.

## How it works

Aidon follows the same goal-execution pipeline for every run, from the first message to completion:

1. **Choose a mode.** Plan mode is the default. In Plan mode, Aidon goes straight to planning after research and recall. Choose Ask mode for a guided interview that turns chat answers into a verified spec before planning. An attached spec sheet can also provide the requirements, or a goal can run straight through in Execute mode.

2. **Research and recall.** Before planning, Aidon can research the goal using web search and YouTube, and recall relevant past episodes and knowledge from memory. Research is meant to be facts with sources, not model assertions: a fact is used only if a source excerpt contains it. Hybrid recall combines stored episodes and knowledge to inform the plan.

3. **Plan.** Aidon turns the goal, spec, research, and recalled experience into a plan represented as a directed acyclic graph (DAG) of steps, with dependencies, deliverables, and acceptance criteria. The DAG shows what depends on what and what "done" means for each step, rather than being a loose list. A plan can also be adapted from a previously successful workflow when one is similar enough.

4. **Sandbox.** The plan is executed first in a sandbox — Modal Sandbox, Docker, subprocess, or on a VM over SSH — in an isolated workdir. Results are verified by code, with an optional model second opinion that is off by default. Only failed steps are repaired, at most 3 attempts.

5. **Approve.** Before any live action, the human sees one decision card and approves or rejects. Approvals can also be given by replying approve or reject on WhatsApp or Slack. The approval gate fails closed on timeout: if there is no decision, nothing live happens.

6. **Live.** Only what was approved is executed live. The live result is verified, and on failure the run rolls back.

7. **Learn.** Successful workflows are persisted as DAGs, and new skills can be recorded. Eligible successful workflows can be recalled and adapted to similar goals, reducing repeated planning work and saving tokens and calls.

The same loop also covers growing capabilities. A tool plugin is a directory with a manifest and module files. It is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

## Installation and setup

Aidon requires Python 3.12 or later. The project targets Ubuntu 22.04 and uses NVIDIA-accelerated setups where applicable.

From the repository root, run the setup script, fill in your own endpoint, key, and model name in `$AIDON_HOME/.env`, then launch:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

The WebUI runs at `http://127.0.0.1:8765/`. Keys stay in your local Aidon configuration, outside this repository. Aidon has no central Aidon-hosted service: run the app and WebUI on your own computer or server. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack also send the data required for that feature to their providers.

## Usage

Give Aidon a goal in plain natural language. The same conversation works in the WebUI, on WhatsApp or Slack, or on the command line:

- **WebUI:** start with `./launch.sh` and open `http://127.0.0.1:8765/`.
- **Command-line chat:** start with `./launch.sh --cli`.
- **One goal from the shell:** `./launch.sh goal "Plan a dinner for two"` — or equivalently `python -m src.system.main goal "..."`.

After you give a goal, Aidon chooses the mode (Plan by default), researches and recalls, builds a DAG plan, executes it in the sandbox, verifies it by code, and presents a decision card before any live action. You approve or reject; only approved work goes live, is verified, and rolls back on failure. Successful runs are then persisted so similar goals can reuse and adapt them.

In Ask mode, Aidon interviews you in chat to fill in missing details and produces a verified spec before planning. You can also attach a spec sheet to provide the requirements directly. Speech input is supported when voice is on, via speech-to-text transcription.

## Key features

- **Natural-language goals and interviews.** Aidon understands goals in plain language and can interview the user to fill in missing details, so people without programming or AI experience can drive an autonomous agent simply by talking to it. Plan mode is the default; Ask mode produces a verified spec before planning. The same conversation works in chat, on WhatsApp or Slack, or on the command line.

- **DAG planning.** Plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. Eligible successful workflows are saved and can be recalled and adapted to similar goals.

- **Sandbox-first, verified execution.** Work runs in a sandbox first — Modal Sandbox, Docker, subprocess, or a VM over SSH — and is verified by code, with an optional model second opinion off by default. Only failed steps are repaired, at most 3 attempts.

- **Human in the loop.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. The approval card fails closed on timeout, and approvals can also be given by replying approve or reject on WhatsApp or Slack.

- **Growing its own capabilities.** Aidon can draft, sandbox-test, and adopt tools and skills that plug into its agentic workflows, including niche ones tailored to a user's own task. Tool plugins are tested in the sandbox, scanned for unsafe patterns, and adopted only on human approval. Skills move through a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

- **Research with sources.** Web search and YouTube research, plus hybrid recall over past episodes and knowledge, with facts used only if a source excerpt contains them.

- **Memory.** Aidon keeps memory in SQLite with FAISS vector indexes, with Qdrant as an alternative backend, and uses EmbeddingGemma 2 to turn text and images into embedding vectors for recall.

- **Models and supporting stack.** Muse Spark Open, served through the Baseten API, is the reasoning engine for goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results. Llama 3.2, served through local Ollama, handles lightweight front-end chat. Muse Image 1.0 generates and edits images and diagrams when a workflow requires them, and Muse Voice Transcribe provides speech-to-text. Clef 9B handles compact routing and ranking decisions. Fish Audio provides text-to-speech, and SAM supports segmentation for video editing.