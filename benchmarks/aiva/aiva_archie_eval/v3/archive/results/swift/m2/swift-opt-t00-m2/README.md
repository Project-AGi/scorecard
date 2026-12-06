# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is an experimental AI agent that takes a goal in plain language and carries it through research, planning, sandboxed testing, human approval, live execution, verification, and learning. It is designed so a person without programming or AI experience can drive an autonomous agent by talking to it, while keeping consequential actions under human review.

Aidon runs on your own computer or server. It has no central Aidon-hosted service. Local model, memory, and sandbox options keep data on that machine; optional remote sandbox and provider integrations send only the data needed for the selected feature.

## How it works

Aidon’s goal-execution pipeline moves from a user goal to a completed, verified result through the following steps:

1. **Give a goal**  
   You can give Aidon a goal in plain language through the WebUI, command line, WhatsApp, or Slack.

2. **Choose a mode**  
   Plan mode is the default. You can choose Ask mode for a guided interview that turns chat answers into a verified spec. An attached spec sheet can also provide the requirements, or you can run straight through in Execute mode.

3. **Research and recall**  
   Aidon can use web search and YouTube, plus hybrid recall over past episodes and knowledge. Facts are treated as sourced: they are used only if a source excerpt contains them.

4. **Plan**  
   Aidon builds a plan as a directed acyclic graph, or DAG, with steps, dependencies, deliverables, and acceptance criteria. This gives the agent a structured view of what depends on what and what “done” means for each step.

5. **Sandbox**  
   The plan is executed in a sandbox before any live action. Supported execution backends include Modal Sandbox, Docker, subprocess, or a VM over SSH. Results are verified by code, with an optional model second opinion that is off by default. Only failed steps are repaired, with at most 3 attempts.

6. **Approve**  
   Before any live action, Aidon presents a human approval decision. The approval card fails closed on timeout. Approvals can also be given by replying approve or reject on WhatsApp or Slack.

7. **Live execution**  
   Aidon executes only what was approved. It verifies the live result and rolls back on failure.

8. **Learn**  
   After a successful run, Aidon can persist the DAG and new skills. Eligible successful workflows are saved and can later be recalled and adapted to similar goals, reducing repeated planning work.

The DAG executor also supports crash-resume checkpoints, so execution state can be preserved and resumed.

## Installation and setup

Aidon is badged for Python 3.12+, Ubuntu 22.04, and NVIDIA acceleration. The repository is experimental and under active development.

To get started:

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh
```

After setup, the WebUI is available at:

```text
http://127.0.0.1:8765/
```

You can also start the command-line interface:

```sh
./launch.sh --cli
```

Or run a goal directly from the command line:

```sh
./launch.sh goal "Plan a dinner for two"
```

The module entry point is also available:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

A single Docker Compose file is provided in `compose.yaml`, with standard, development, desktop, and clean-home profiles.

Optional integrations may require their own local configuration or credentials when used. These can include web search providers, YouTube, Gmail, Slack, browser automation, image and video processing tools, and other capability-specific services.

## Usage

You can talk to Aidon in several ways:

- **WebUI:** open the local WebUI after running `./launch.sh`.
- **Command line:** use `./launch.sh --cli` for conversational command-line chat.
- **Goal command:** pass a goal directly with `./launch.sh goal "..."`.
- **Messaging:** use the same conversation style on WhatsApp or Slack where configured.

After you give Aidon a goal, it follows the goal-execution pipeline described above: it selects or uses a mode, researches and recalls relevant information, plans a DAG, tests the plan in a sandbox, asks for approval before live actions, executes the approved work, verifies the result, and learns from the run.

In Ask mode, Aidon can interview you to fill in missing details and produce a verified spec before planning. In Plan mode, it proceeds with planning from the goal and available context. In Execute mode, it runs straight through the execution flow.

## Key features

- **Natural language goals**  
  Give Aidon a goal in plain language. It is designed for people who may not know how to write detailed prompts or guide an AI through a multi-step task.

- **Interview to a verified spec**  
  Ask mode can interview the user in chat to fill in missing details and produce a verified spec before planning.

- **DAG-based planning**  
  Plans are represented as directed acyclic graphs with steps, dependencies, deliverables, and acceptance criteria.

- **Workflow recall and adaptation**  
  Successful workflows can be saved and later recalled and adapted to similar goals, so Aidon can reuse prior work instead of planning everything from scratch.

- **Sandboxed execution**  
  Work runs in a sandbox first. Supported backends include Modal Sandbox, Docker, subprocess, or a VM over SSH.

- **Code-based verification**  
  Aidon verifies results by code. An optional model second opinion is available but off by default.

- **Repair with limits**  
  Only failed steps are repaired, with at most 3 attempts.

- **Human approval**  
  Consequential live actions pass through human review and approval. The approval card fails closed on timeout.

- **Rollback on failure**  
  Live execution is verified, and Aidon can roll back on failure.

- **Self-growing tools and skills**  
  Aidon can draft, sandbox-test, and adopt tools and skills. A tool plugin is a directory with a manifest and module files. It is