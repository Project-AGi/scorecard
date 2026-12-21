# Aidon

Aidon is an autonomous AI agent for safe, verifiable goal execution. You give it a goal in plain language, and Aidon works through the steps needed to complete it: it can ask clarifying questions, research the task, build a plan, test the work in a sandbox, ask you for approval before any live action, execute only what you approve, and save what it learned for future similar goals.

It is designed for people who want to accomplish complex tasks with AI but do not want to write detailed prompts or manually orchestrate every step. Aidon aims to let a user describe the desired outcome in natural language while the agent figures out the workflow, builds or uses the capabilities it needs, and validates the result.

Aidon is experimental. It was built during the Meta Global AI Developer Hackathon from October 26 to November 4, 2026, and not all planned agentic capabilities are implemented yet.

## How it works

Aidon runs a goal-execution pipeline that moves from a user’s natural-language goal to a completed, approved result.

1. **Choose a mode.** Plan mode is the default. In Ask mode, Aidon conducts a guided interview in chat to fill in missing details and produce a verified spec before planning. A user can also provide an attached spec sheet. Execute mode runs straight through without the interview.
2. **Research and recall.** Aidon can use web search and YouTube, and it recalls relevant past episodes and knowledge from its memory. Facts are used only when a source excerpt contains them.
3. **Plan.** Aidon builds a plan as a directed acyclic graph, or DAG, of steps with dependencies, deliverables, and acceptance criteria. This is not just a loose list; it expresses what depends on what and what “done” means for each step.
4. **Sandbox.** Aidon executes the plan in an isolated environment such as Modal Sandbox, Docker, a subprocess, or a VM over SSH. It verifies the work by code, with an optional model second opinion that is off by default. Only failed steps are repaired, and repair is limited to at most 3 attempts.
5. **Approve.** Before any live action, Aidon presents a human decision card. The approval gate fails closed on timeout. Approvals can also be given by replying approve or reject on WhatsApp or Slack.
6. **Live execution.** Aidon executes only the actions that were approved. It verifies the live result and rolls back on failure.
7. **Learn.** After a successful run, Aidon persists the DAG and new skills. Future similar goals can recall and adapt that workflow instead of repeating the same planning work.

## Installation and setup

Aidon runs on your own computer or server; there is no central Aidon-hosted service. The project targets Python 3.12 or newer and Ubuntu 22.04.

To start from the repository:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh
```

After setup, you can launch the WebUI at `http://127.0.0.1:8765/`, use the command-line chat, or run a goal directly:

```sh
./launch.sh            # WebUI
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

You can also run the goal entry point directly:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

The `.env` file under `$AIDON_HOME` is where you configure your endpoint, key, and model name. Keys remain in your local Aidon configuration, outside the repository.

## Usage

You can give Aidon a goal through several surfaces:

- **WebUI:** launch the WebUI and interact with Aidon through the browser.
- **Command line:** use `./launch.sh --cli` for conversational chat, or pass a goal directly with `./launch.sh goal "..."`.
- **Messaging:** the same conversation can work on WhatsApp or Slack, including approval replies such as approve or reject.

After you provide a goal, Aidon enters the pipeline described above. Depending on the mode, it may first interview you to produce a verified spec, then research, plan, sandbox-test, request approval, execute live actions, and learn from the result.

If you attach a spec sheet, Aidon can use that as the requirement source instead of building the spec through interview. In Plan mode, Aidon proceeds with planning using the available context. In Ask mode, it guides the conversation toward a verified spec first.

## Key features

- **Natural-language goals and optional interview.** Aidon understands goals in plain language and can interview the user to fill in missing details. This lets people without programming or AI experience drive an autonomous agent by talking to it.
- **DAG-based workflow planning.** Plans are represented as directed acyclic graphs with steps, dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals.
- **Sandbox-first execution.** Work runs in an isolated sandbox before any live action. Aidon verifies results by code, repairs only failed steps, and limits repair attempts to 3.
- **Human-in-the-loop approval.** Every consequential action passes through human review before it goes live. The approval card fails closed on timeout, and approvals can be given through chat or messaging.
- **Safe live execution with rollback.** Only approved actions are executed live. Aidon verifies the live result and rolls back on failure.
- **Memory and recall.** Aidon stores memory points, episodes, knowledge, and experiences. It uses embeddings and vector-store backends such as SQLite with FAISS or Qdrant to recall relevant context for future goals.
- **Tool and skill growth.** Aidon can draft, sandbox-test, scan, and adopt tools and skills. Plugins are tested first, scanned for unsafe patterns, and adopted only on human approval. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Research with sources.** Aidon can perform web search and YouTube research. It treats facts as sourced material rather than model assertions.
- **Multiple execution backends.** Aidon supports Modal Sandbox, Docker, subprocess, and SSH-targeted VM execution, depending on configuration.
- **Local and configurable stack.** Aidon can use local models, memory, and sandbox options on your own machine. If you choose Modal, the configured sandbox workdir is sent to Modal for remote execution.

## Project layout

The code lives in `src/` and is grouped by responsibility:

- `src/system/` — configuration, model client, and the entry point.
- `src/agentic/` — goal loop, DAG planning and execution, interview, validation, research, budgets, and tracing.
- `src/interface/` — WebUI, messaging, API surfaces, triggers, scheduler, approval, and run control.
- `src/capabilities/` — sandbox and execution, tools and plugins, search, voice, image, video, and other capability modules.
- `src/memory/` — memory stores, embeddings, knowledge base, experience, and retention.
- `src/social/` — social publishing and YouTube-related features.
- `docker/` — Dockerfile and related build files.
- `compose.yaml` — Docker Compose file with standard, development, desktop, and clean-home profiles.

## Notes

Aidon is still under active development. Some capabilities are present, while others are incomplete or planned for post-hackathon work. The repository includes guides for features, installation, configuration, usage, security, architecture, and roadmap. When running Aidon, review the security notes and configuration docs, especially if you enable remote sandboxes, messaging integrations, or external APIs.