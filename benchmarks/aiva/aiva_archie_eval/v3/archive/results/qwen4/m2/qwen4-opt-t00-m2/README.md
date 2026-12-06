# Aidon

**An autonomous AI agent for safe, verifiable goal execution.**

Aidon is a self-hosted agent you talk to in plain language. You give it one goal — "plan a dinner for two", "build me a chart of these numbers" — and it works out the steps itself, does the work in a sandbox, checks its own output, asks you before anything goes live, and remembers what it did so the next similar goal is cheaper and faster.

It exists because most people who want AI to handle a complex task don't know how to write the prompts or sequence the steps. Aidon takes the goal as input and produces the workflow, the capabilities it needs, and the verified result as output.

Aidon was built from scratch during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026). It is experimental and still under active development; not every planned agentic capability is implemented yet.

There is no Aidon-hosted service. You run the app and the WebUI on your own computer or server, and your keys stay in your local Aidon configuration, outside this repository.

---

## How it works: from goal to completion

The core loop lives in `src/agentic/loop.py` (`GoalRunner`). A run moves through the following stages.

**1. Choose a mode.** Aidon starts by deciding how to handle your goal. **Plan mode** is the default: it goes straight to planning. **Ask mode** runs a guided interview in chat — Aidon asks questions, fills in what is missing, and turns your answers into a *verified spec* before it plans anything. You can also attach a spec sheet, which supplies the requirements directly, or run straight through in **Execute mode**. The spec is a real object (`src/agentic/spec.py`): it has placeholders, a Markdown sheet form, a budget field, and a `verify()` step, so requirements are checked rather than assumed.

**2. Research and recall.** Before planning, Aidon gathers context. It can do real web research and YouTube lookups, and it does hybrid recall over past episodes and stored knowledge. Research is evidence-based: a fact is only carried forward if a source excerpt actually contains it, not because the model asserted it. The researcher (`src/agentic/research.py`) works with an allowlist, grants, and a cache, and returns a `ResearchReport` built from `Source` objects.

**3. Plan.** The goal becomes a plan of steps, each with a deliverable and acceptance criteria — expressed as a **directed acyclic graph**, not a loose list. The DAG (`src/agentic/dag.py`) knows what depends on what, can be validated (`validate`, `validate_strict`), ordered topologically, and converted into plan steps. Planning can be re-run against research findings (`_research_and_replan`), and replanning is bounded.

**4. Sandbox.** Work is executed in an isolated workdir before anything is real. The sandbox (`src/capabilities/sandbox.py`) supports Modal Sandbox, Docker, subprocess, or a VM you reach over SSH, applies resource limits (memory, processes, file size, CPU seconds), and can be told to refuse to run without isolation. Results are **verified by code** (`src/agentic/verify.py`): deliverables are read back, criteria are checked against the actual files, including text extracted from PDFs and office documents. An optional model second opinion exists but is off by default. Only failed steps are repaired, and each gets at most 3 attempts.

**5. Approve (you).** Before any live action, Aidon presents a single decision card through the approval gate (`src/interface/approval.py`). You decide. If you don't answer, the gate **fails closed** — no approval means no live action.

**6. Live.** Only what you approved is executed live. The result is verified again, and if it fails, Aidon rolls back.

**7. Learn.** The DAG and any new skills are persisted. The next similar goal recalls and adapts the saved workflow instead of re-planning from scratch, which saves tokens and model calls. Adaptation (`src/agentic/adapt.py`) generalizes the old nodes and re-instantiates them for the new goal rather than replaying the old one blindly, and `DagStore` keeps the library of saved workflows.

Around this loop sit a few supporting pieces. A **model client** (`src/system/model_client.py`) gives one interface to any model behind it — HTTP, Ollama's native chat API, or the Meta Model API. A **memory** layer (`src/memory/`) records conversation, episodes, and knowledge, and recalls them with hybrid dense/sparse retrieval. A **governor** (`src/agentic/governor.py`) enforces file-based caps on model calls, tokens, and learns per conversation, and fails closed.

---

## Installation and setup

### Prerequisites

- **Python 3.12+** (the project targets Ubuntu 22.04)
- A **sandbox backend**: Docker, or Modal for remote sandbox execution
- **Ollama** running locally if you want the Llama 3.2 chat front-end
- API credentials for the models and integrations you intend to use (Meta Model API for Muse Spark reasoning, and optionally image, transcription, search, messaging, and voice providers)

See `docs/INSTALLATION.md` for the full prerequisite list.

### Setup

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

### Configuration

Configuration is loaded from the environment and from a `.env` file in your Aidon home (`src/system/config.py`). `Config.load(home)` builds the configuration, `default_home()` resolves the home directory, and `ensure_home()` creates the directories Aidon needs, including the workdir and the library directory. `AIDON_MEMORY_BACKEND` lets you force a memory backend instead of letting Aidon choose.

The repository also ships a `docker/` directory (Dockerfile, build ignore rules, and an opt-in desktop demo launcher) and a single `compose.yaml` with standard, development, desktop, and clean-home profiles.

---

## Usage

### Ways to talk to Aidon

You can give Aidon a goal in four places, all using the same conversation:

- **WebUI** — start it with `./launch.sh` and open `http://127.0.0.1:8765/`
- **Command line** — `./launch.sh --cli` for a conversational chat, or `./launch.sh goal "..."` for a one-shot goal. The equivalent direct invocation is:

  ```sh
  python -m src.system.main goal "Plan a dinner for two"
  ```

- **WhatsApp** and **Slack** — the same conversation, including approvals: reply `approve` or `reject` to a decision card.
- **Voice** — when voice is on, you can speak instead of typing; speech-to-text is handled by Muse Voice Transcribe, and text-to-speech output by Fish Audio.

You can also attach a spec sheet to supply requirements up front.

### What happens after you give a goal

Aidon picks a mode, interviews you if needed (Ask mode) or plans directly (Plan mode), researches and recalls relevant context, builds a DAG of steps with deliverables and acceptance criteria, and executes it in the sandbox. It verifies the output by code, repairs only the steps that failed, and then stops at an approval card before anything live. Once you approve, it runs the approved actions, verifies again, and rolls back on failure. Finally it saves the workflow and any new skills so a similar goal later can reuse and adapt them.

---

## Key features

- **Natural language and interview as input.** Goals are expressed in plain language; Ask mode interviews you to produce a verified spec, so no programming or AI experience is required.
- **DAG workflows.** Plans are graphs of steps with dependencies, deliverables, and acceptance criteria, so Aidon knows what depends on what and what "done" means for each step.
- **Workflow reuse and adaptation.** Eligible successful workflows are saved and can be recalled and adapted to similar goals instead of re-planned.
- **Sandbox-first execution.** Modal Sandbox, Docker, subprocess, or an SSH-reachable VM, with resource limits and an isolation requirement you can enforce.
- **Verification by code.** Deliverables are read back and criteria are checked against real files; an optional model verifier is available but off by default.
- **Bounded repair.** Only failed steps are retried, at most 3 attempts each.
- **Human approval, fail-closed.** One decision card before any live action; a timeout means no approval.
- **Rollback on live failure.** Live execution is verified, and failures are rolled back.
- **Tool and skill creation.** Aidon can draft a tool plugin — a directory with a manifest and module files — test it in the sandbox, scan it for unsafe patterns, and adopt it only on human approval. Adopted tools are usable immediately in the