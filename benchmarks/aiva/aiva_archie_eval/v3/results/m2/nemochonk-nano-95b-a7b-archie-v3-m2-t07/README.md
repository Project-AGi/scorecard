# Aidon

Aidon is an experimental autonomous AI agent for **safe, verifiable goal execution**. You give it a goal in plain language, and it works out the workflow needed to complete it. It was created for the Meta Global AI Developer Hackathon to help people who do not know how to write effective prompts or guide an AI through the necessary steps.

Aidon is still under active development. Some planned capabilities are not implemented yet, and roadmap items should not be treated as available features.

## How it works

The goal loop is **plan, execute in a sandbox, verify, approve, and learn**:

1. **Choose a mode and receive the goal.** Plan mode is the default. Ask mode provides a guided interview whose chat answers become a verified specification before planning. Execute mode can run straight through. An attached spec sheet can also provide the requirements.
2. **Research and recall.** Aidon can use web search and YouTube, together with hybrid recall over past episodes and knowledge. Research facts are included only when a source excerpt contains them.
3. **Plan.** The agent constructs a plan as a directed acyclic graph (DAG), rather than a loose list. Steps have dependencies, deliverables, and acceptance criteria, so Aidon knows what depends on what and what “done” means.
4. **Execute in a sandbox.** Work runs in a configured execution backend such as Modal Sandbox, Docker, subprocess, Bubblewrap, or an SSH-targeted VM. Aidon verifies results by code; an optional model second opinion is available but off by default. Only failed steps are repaired, with at most three attempts.
5. **Approve with a human.** A decision card is presented before live action. Consequential actions require human review and approval. The approval card fails closed on timeout, and approvals can also be supplied by replying `approve` or `reject` on WhatsApp or Slack.
6. **Run live.** Only approved work goes live. Aidon verifies the live execution and rolls back on failure.
7. **Learn.** Eligible successful workflows are saved as DAGs, and new skills can be persisted. Later similar goals can recall and adapt these workflows instead of repeating all the planning work, reducing tokens and calls.

## Installation and setup

The snapshot advertises Python 3.12+ and Ubuntu 22.04. Docker and Modal are listed as supported sandbox or hosting options; optional integrations require their own local configuration or credentials when used.

Use the repository’s quickstart:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Aidon has no central Aidon-hosted service. Run the app and WebUI on your own computer or server. Keys remain in the local Aidon configuration, outside the repository.

## Usage

Give Aidon a goal in natural language through the WebUI chat, WhatsApp, Slack, or the command line. When voice is enabled, Muse Voice Transcribe provides speech-to-text so you can speak instead of type.

Start the WebUI with `./launch.sh`, start conversational CLI chat with `./launch.sh --cli`, or submit one goal directly:

```sh
./launch.sh goal "Plan a dinner for two"
```

The equivalent direct Python entry point is:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

After receiving the goal, Aidon selects the appropriate mode, researches and recalls relevant context, builds a plan, tests execution in a sandbox, asks for human approval, performs approved live actions, and saves eligible results for future reuse.

## Key features

- **Natural-language goals and interviews:** People without programming or AI experience can drive the agent by talking to it. Ask mode turns interview answers into a verified spec.
- **Source-based research and memory recall:** Web and YouTube research can be combined with recall of previous episodes and stored knowledge.
- **DAG workflows:** Plans express dependencies, deliverables, and acceptance criteria. Successful workflows can later be recalled and adapted.
- **Sandboxed, verified execution:** Work is tested before going live, failed steps are repaired within attempt limits, and failed live work can be rolled back.
- **Human decision control:** Approval gates, fail-closed timeout behavior, and messaging replies keep consequential actions under human consent.
- **Tools and skills creation:** Tool plugins are drafted, sandbox-tested, scanned for unsafe patterns, and adopted only after human approval. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
- **Persistent memory:** Memory supports SQLite with FAISS, plain SQLite, or Qdrant backends, with `AIDON_MEMORY_BACKEND` available to force a backend.

For developers, `src/system/main.py` is the command-line entry point. The main areas are `src/agentic/` for the goal loop and planning, `src/capabilities/` for execution and tools, `src/interface/` for WebUI, messaging, and approval, and `src/memory/` for memory and knowledge storage.