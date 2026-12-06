# Aidon

**Aidon is an autonomous AI agent for safe, verifiable goal execution.**

You give it one goal in plain language. It figures out the workflow needed to reach that goal, builds the capabilities it is missing, does the work in a sandbox, proves the result with code, and stops to ask you before anything goes live.

Aidon exists to close a very ordinary gap: lots of people want AI to finish complex tasks for them, but few people know how to write the prompt or sequence the steps that would get there. Instead of making the human the project manager, Aidon takes the goal as stated and plans, executes, and validates the work itself — while spending as little time and as few tokens as it can. The agent's autonomy is deliberately capped by a human approval step, so nothing the agent does in the world happens without your consent.

Aidon was written from scratch in ten days (October 26 – November 4, 2026) for the Meta Global AI Developer Hackathon. It is experimental and still under active development: not every planned agentic capability is implemented yet.

---

## How it works

A single goal travels through a fixed pipeline. The pipeline is the same whether the goal arrives in the browser, in a chat app, or on the command line.

**1. Modes and intake.** Aidon picks a mode. **Plan mode** is the default. **Ask mode** runs a guided interview in plain conversation (not in forms) that fills in missing details and produces a **verified spec** — a structured specification of the goal, including a budget, which Aidon checks (`Spec.verify()`) before it acts on it. You can also attach a filled-in spec sheet and have Aidon parse it as the requirements (`parse_spec_sheet`), or skip straight into **Execute mode** and run through without an interview. Whatever the mode, the working conversation is recorded, and an attached specification or previous context can pre-fill the next one.

**2. Recall.** Before planning, Aidon looks at what it already knows. A `Memory` object holds short-term conversation state, episodic records, knowledge-base points, and past run experiences; retrieval is hybrid, combining dense embedding vectors (EmbeddingGemma 2, computed locally) with sparse/keyword signals, in SQLite+FAISS or Qdrant. Past episodes can be promoted to long-term memory, and old points decay and get pruned by retention rules. Planning prompts only ever see *trusted* skills.

**3. Research.** If the goal needs facts from outside, Aidon researches them properly rather than trusting the model's memory: a `Researcher` fetches real pages and returns `Source`-backed findings, and a claim is only kept if a source excerpt actually contains it. Web search (Tavily or SearXNG) and YouTube are the research surfaces; a deep-research pass and a research-then-replan loop are available.

**4. Plan.** The model produces steps with deliverables and acceptance criteria. Aidon does not treat this as a loose to-do list: the plan is a **DAG** — a graph of nodes with dependencies, deliverables, and per-step acceptance criteria — which means Aidon (and you) can see what depends on what and what "done" means for each node. DAGs are validated (there is a strict mode), topologically ordered, and turned into plan steps for execution. Saved DAGs can be re-used for a similar new goal instead of re-planned from scratch: past experience is generalized into a template and then re-instantiated for the new goal, word-mapping arguments and paths to the new wording, and several DAGs can be composed or joined.

**5. Sandbox.** Execution happens in an isolated work directory, never directly on your machine. Backends include a local bubblewrap-isolated subprocess run, Docker, a Modal Sandbox, or a VM you reach over SSH. The `Sandbox` object applies resource limits (memory, processes, file size, CPU seconds), can deny network access, and can demand real isolation (`require_isolation`) — if it cannot isolate, it says so loudly instead of running unprotected. Only the tools in the `ToolRegistry` (confined to the workdir) are executed directly by the loop. Results are verified **by code**, not by assertion: the verifier reads the actual deliverables from the run directory (including text extracted from PDFs, office documents, and binaries), checks ledger totals and currency criteria, and evaluates each acceptance criterion. An optional model-verifier and critic pass can give a second opinion; the model verifier is off by default. When a step fails, Aidon repairs **only that step**, and attempts are bounded (`MAX_ATTEMPTS`, plan repairs and replans are capped in `run_types.py`). DAG execution is checkpointed as it goes, so a crashed run can resume instead of starting over.

**6. Approve — you.** Before any live action, a single decision card is presented through an `ApprovalGate`. You decide; if you do not answer before the timeout, the gate **fails closed** and the action does not happen. The same approvals can be given by replying `approve` or `reject` over WhatsApp or Slack.

**7. Live.** Only what you approved executes. The live run is verified afterwards as well, and if it fails it is rolled back.

**8. Learn.** Eligible successful workflows are persisted as DAGs (`DagStore`, viewable and editable in the WebUI DAG editor) together with newly created skills, so the next similar goal can recall and adapt them instead of paying for planning, tool discovery, and calls all over again. There is also an idle **learn cycle** that consolidates the skill library under a governor check. An idle learn/run governor (`Governor`) keeps file-based caps on model calls, tokens, and learns per conversation and fails closed — Aidon is expected to stay inside a budget, not discover one.

Throughout, a run trace is recorded, token/elapsed/time accounting is tracked, and the run finishes with a run report and a delivery summary of what was produced and verified.

---

## Installation and setup

**Requirements**

- Python 3.12+ (Ubuntu 22.04 is the documented target; NVIDIA acceleration is supported)
- A model endpoint and API key for the agentic model (Muse Spark Open via the Baseten API)
- A sandbox: local bubblewrap subprocess, Docker, Modal Sandbox, or a VM over SSH
- Optional, only if you use them: Ollama (local Llama 3.2 front-end chat), Qdrant, FAISS, Tavily/SearXNG, YouTube Data API, Gmail API, Slack API, Fish Audio, Playwright MCP, FFmpeg, Pillow

**Setup**

```sh
# 1. install dependencies and create the Aidon home
./setup.sh

# 2. put YOUR endpoint, API key, and model name into $AIDON_HOME/.env
$EDITOR "$AIDON_HOME/.env"

# 3. start it
./launch.sh                    # WebUI on http://127.0.0.1:8765/
./launch.sh --cli              # conversational command-line chat
./launch.sh goal "Plan a dinner for two"

# or run the entry point directly
python -m src.system.main goal "Plan a dinner for two"
```

Configuration is loaded from the environment and from `.env` in the Aidon home (`Config.load`), which also resolves the run workdir, the skill/tool library directory, and where ingestion data lives, and creates whatever it needs on first run. `AIDON_MEMORY_BACKEND` lets you force a memory backend (SQLite+FAISS, Qdrant, or plain SQLite) instead of letting Aidon pick. See `docs/INSTALLATION.md` and `docs/CONFIGURATION.md` for the full list.

A `docker/Dockerfile` and a single `compose.yaml` exist, with `standard`, `development`, `desktop`, and `clean-home` profiles; see `docs/INSTALLATION.md`.

---

## Usage

You give Aidon a goal the same way you would say it to a person:

- **WebUI** — `./launch.sh`, then open `http://127.0.0.1:8765/`. Chat, watch runs, review approvals, edit saved DAGs, and change settings from the browser.
- **Command line** — `./launch.sh --cli` for a back-and-forth chat, or `./launch.sh goal "your goal"` / `python -m src.system.main goal "..."` for a single goal.
- **WhatsApp or Slack** — the same conversation runs there; you can also grant or deny an approval by replying `approve` or `reject`.
- **Attached spec sheet** — supply the requirements as a document instead of answering interview questions.