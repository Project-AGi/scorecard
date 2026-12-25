# Aidon — Autonomous AI Agent for Safe, Verifiable Goal Execution

Aidon is an autonomous agent you drive with a **single goal in natural language**. You tell it what you want — in chat, on WhatsApp or Slack, or on the command line — and it figures out the workflow, builds any capabilities it is missing, does the work inside isolation, checks that the work is actually correct, stops for your approval before anything consequential goes live, and remembers what it learned. No prompt engineering, no guessing how to guide an AI: you state an outcome and Aidon plans and validates the path to it.

It was written from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) as an entry for the Meta Global AI Developer Hackathon. It has no central Aidon-hosted service — you run it on your own computer or server, and local model, memory, and sandbox data stay on that machine.

> **Status:** experimentally under active development. Not all planned agentic capabilities are implemented yet.

## How it works — the goal-execution pipeline

There are no separate "systems" glued together here. Aidon is one goal loop that runs end to end for every goal you give it: it chooses a mode, then researches, plans as a dependency graph, drafts and tests capabilities, executes and verifies in a sandbox, stops for one human approval card before live work, and finally persists the workflow and skills for later reuse. Cost is kept in check by a governor that caps calls and tokens and fails closed.

**1. Capture and mode.** You give a goal. The loop then works in one of three modes: **Plan** (the default, which researches and plans), **Ask** (a guided interview in chat that turns your answers into a verified spec), or **Execute** (a plain run, optionally starting from an attached spec sheet).

**2. Research and recall.** Before planning, Aidon gathers external facts from web search and YouTube — always with source excerpts rather than model assertions. It also recalls from memory facts from past episodes and stored knowledge. A research phase reshapes the plan when it uncovers something important enough to change it.

**3. Planning as a DAG.** The plan is not a loose list. It is a directed acyclic graph of steps with dependencies, responsibilities, deliverables, and acceptance criteria per step, so the agent knows what depends on what and what "done" means for each step. On a fresh goal the plan is generated; when a past workflow is a strong match, it is recalled and adapted to the new goal.

**4. Growing capabilities.** If a task needs a niche tool Aidon does not yet have, it can draft a tool/plugin (a directory with a manifest and module files) plus a skill. Each candidate is first run in the sandbox, then scanned for unsafe patterns, and is adopted only on human approval — after which it is usable immediately and in every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

**5. Sandbox, verify, repair.** Actual work executes in an isolated sandbox (Modal Sandbox, Docker, a subprocess, or a VM over SSH). A step run is verified by code; only failed steps are repaired, at most N attempts. Model verification runs by ask-then-act and can be disabled (default on).

**6. Approve, then go live.** Exactly one decision card is presented before any consequential live action, and it fails closed on timeout. You approve or reject, optionally by replying on WhatsApp or Slack. Only what was approved runs live; live execution is then verified, and it rolls back on failure.

**7. Learn.** Every successful workflow's DAG (with its dependencies and acceptance criteria) is persisted and can be recalled and adapted to later similar goals, saving tokens and calls. A learn cycle over the skill library can also run when idle.

## Installation and setup

Aidon is a Python 3.12+ project (an Ubuntu 22.04 base is referenced) and requires no central service. Configure your model endpoints, API keys, and model names in `$AIDON_HOME/.env`, which the app reads alongside the environment.

```sh
./setup.sh            # install dependencies and prepare $AIDON_HOME/.env
# then fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh           # start the WebUI at http://127.0.0.1:8765/
./launch.sh --cli     # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
# or, directly:
python -m src.system.main goal "..."
```

The configuration (home directory, model settings, memory backend, and Model API endpoint/key) is governed by `Config`, which supports a local Model API endpoint. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution.

## Usage — how to talk to Aidon

There are several ways to give Aidon a goal: the text WebUI, chat on WhatsApp or Slack, and the command line. When you give it a goal, Aidon decides how to run it.

```sh
./launch.sh goal "Research how cold brewing affects coffee acidity, then generate an image of the process"
```

After receiving your goal, the next steps depend on how you start it:

- **Default (Plan):** Aidon researches and plans the goal as a DAG. You can review and edit the plan and criteria in text before it executes.
- **Guided (Ask):** If you choose a guided section, Aidon interviews you in chat to fill in missing details and turns your answers into a verified spec. Leaning such as cost/cpageNumber are surfaced during that phase.
- **Execute:** You can run straight through in Execute mode, optionally from a spec sheet to drive the requirements.

Either way the plan is presented before live step execution, one approval card gates consequential actions, and verified results are delivered in the interface you used. Assistant-run languages and other task-specific options are interleaved with plan, repair, and verification as needed.

## Key features

- **Natural language and interview as input.** You express a goal in plain language, and Aidon can interview you to fill in required details — so people without programming and AI experience can drive it. This works in chat, on WhatsApp or Slack, or on the command line. The default is Plan mode; Ask mode produces a verified spec through a guided interview.

- **Grows its own capabilities.** Aidon drafts, sandbox-tests, and adopts tools and skills that plug into its agentic workflows, including niche ones tailored to your task. A tool/plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and later goals. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

- **A human in the loop for decision.** Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. Work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most N attempts). The approval card itself fails closed on timeout, and approvals can also be given by replying approve or reject on WhatsApp or Slack.

- **DAG workflows after successful runs.** Plans are represented as directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria, so the agent knows what depends on what and what "done" means for each step. Eligible successful workflows are saved and can be recalled and adapted to similar goals, saving tokens and calls over time.

- **Evidence-based research.** Research pulls in facts with source excerpts rather than model assertions, reshaping plans only when findings matter.

- **Sandboxed execution with inline verification.** Work runs in Modal Sandbox, Docker, a subprocess, or a VM over SSH, with a verifier checking step results by code. Model verification runs on request and can be disabled, keeping costs down.

- **Cost and consent governance.** A governor caps calls/tokens and fails closed. Memory doubles as knowledge for later recall, and a learn cycle can run over the skill library when the agent is idle.

## The pieces that make up the loop

Aidon is laid out under `src/`, grouped into a few roles. The flow-critical pieces, described from their signatures, are the ones above.

- **The goal loop** (`agentic.loop.Runner.__init__`, `.run(...)`): the coordinator. It takes a goal, an optional spec, a research report, and live-action settings, then orchestrates chat, planning, sandbox execution, verification, and learning for a conversation.
- **Interviewing** (`agentic.interview.InterviewRunner`, `agentic.spec.Spec`, `Spec.verify`, `parse_spec_sheet`): the chat interview that produces a verified goal specification and spec sheet.
- **Research** (`agentic.research.Researcher`, `research`, `Source`): fact-gathering with sources, answering only from source excerpts.
- **Planning** (`agentic.planning.PlanningMixin._plan`, `_research_and_replan`, `agentic.dag.DAG/STEP_AXIS`): plan generation, replanning after research, and the DAG of steps, responsibilities, deliverables, and criteria.
- **Workflow adaptation** (`agentic.adapt.adapt_tools_skills`, `dag_nodes`, `dag_responses_from_experience_adapt_tag`): a past workflow matched to a new goal.
- **Capability growth** (`capabilities.plugins.PluginRegistry.adopt/commit_plugin`, `capabilities.skill_lifecycle`): sandbox-testing, scanning, adopting tool/plugins (pending human approval), and the skill candidate → validated → trusted lifecycle.
- **Execution sandbox** (`capabilities.sandbox.Sandbox`, `RunResult`, `capabilities.tools.ToolRegistry`): isolated-command execution with resource limits and network flags, and the tools the loop executes.
- **Plan run and repair** (`agentic.plan_run.RunPlanMixin._execute_plan`): full, bounded plan execution, repair, and delivery.
- **Verification** (`agentic.verify.verify`, `_ledger_total`, `_currency_cents`): code-level checking of deliverables in the run directory.
- **Approval gate** (`interface.approval.ApprovalGate.ask(kind, title, body)`, `Decision`): the decision card presented before any live action, closed on timeout.
- **Memory** (`memory.memory.Memory.remember/remember_help`, `memory.MemoryFormat`, `memory.stores.SQLiteFaissStore`): short-term and episodic memory plus retrieval, with a SQLite+FAISS store (Qdrant fallback).
- **Governor** (`system.governor.Governor`): file-based, fail-closed locks on calls/tokens/learns per conversation.

Aidon contains no central hosted service, so run the app and WebUI on your own machine or server. Keys remain in your local configuration, outside this repository.