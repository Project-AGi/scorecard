# Aidon

Aidon is an experimental autonomous AI agent for safe, verifiable goal execution. Instead of requiring the user to write a detailed prompt or guide every step, Aidon accepts one goal in ordinary language, works out the workflow, tests its work, and keeps a human in the loop for consequential actions.

It was created to help people who want to use AI for complex tasks but lack experience writing effective prompts or structuring the necessary steps. Aidon aims to close that gap by letting users simply state what they want while the agent plans, builds needed capabilities, and validates its work. The project was built for the Meta Global AI Developer Hackathon and is still under active development; not all planned capabilities are implemented.

## How Aidon executes a goal

1. **Choose a mode.** Plan mode is the default. Ask mode provides a guided interview that turns the user’s answers into a verified specification before planning. An attached spec sheet can also supply the requirements, while Execute mode can run straight through.
2. **Research and recall.** Aidon uses web search and YouTube, together with hybrid recall over past episodes and stored knowledge. Facts are included only when a source excerpt contains them.
3. **Build a plan.** The agent produces a directed acyclic graph (DAG) of steps with dependencies, deliverables, and acceptance criteria. This records both what depends on what and what “done” means for each step.
4. **Execute in a sandbox and verify.** Work runs in Modal Sandbox, Docker, subprocesses, or on a VM over SSH. Code verifies the results, with an optional model second opinion that is off by default. Only failed steps are repaired, at most three attempts.
5. **Ask the human to approve.** A decision card appears before any live action. The approval card fails closed on timeout, and approvals can also be supplied by replying `approve` or `reject` on WhatsApp or Slack.
6. **Run approved work live.** Aidon executes only what was approved, verifies the result, and rolls back on failure.
7. **Learn from successful work.** Eligible successful workflows are saved as DAGs, and new skills can be persisted. A later similar goal can recall and adapt that workflow rather than planning from scratch, reducing repeated work, tokens, and calls.

## Installation and setup

The project lists Python 3.12+ and Ubuntu 22.04. From the repository root, start with its setup and launch scripts:

```sh
./setup.sh
./launch.sh
```

After setup, fill in your own endpoint, key, and model name in `$AIDON_HOME/.env`. Running `./launch.sh` starts the WebUI at http://127.0.0.1:8765/.

## Usage

You can give Aidon a goal through the WebUI, conversational command-line chat, WhatsApp, Slack, or a one-off command-line invocation:

```sh
./launch.sh --cli
./launch.sh goal "Plan a dinner for two"
```

The same goal can also be supplied through Python’s entry point:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

When voice is enabled, Muse Voice Transcribe provides speech-to-text, allowing users to speak rather than type. In Ask mode, Aidon interviews the user to fill in missing details and verifies the resulting spec before planning.

## Key features

- **Natural-language goals and interviews:** Users do not need programming or AI experience; Aidon can question them and produce a verified specification.
- **Sandbox-first, human-approved execution:** Work is tested before going live, with code verification, bounded repair, explicit approval, and rollback on failure.
- **Research with sources and memory recall:** Web/YouTube research and hybrid recall use past episodes and knowledge rather than unsupported model assertions.
- **Tools and skills created through a controlled lifecycle:** Tool plugins are drafted, sandbox-tested, scanned for unsafe patterns, and adopted only after human approval. Skills move from candidate to validated to trusted, and only trusted skills enter plan prompts.
- **Reusable workflow graphs:** Successful eligible plans are saved as DAGs and can be recalled and adapted to similar goals.
- **Multiple execution and messaging options:** Aidon supports local and remote execution backends and can be used through chat, messaging services, or the command line.

Aidon has no central Aidon-hosted service: the app and WebUI run on the user’s own computer or server. Its configuration keys remain in the local Aidon configuration, outside the repository.