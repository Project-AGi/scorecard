# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon is a self-contained AI agent you run on your own machine. You tell it what you want in plain English—over chat, WhatsApp, Slack, or the command line—and it figures out the steps, builds any tools it needs, executes them inside a sandbox, asks you to approve anything that touches the real world, and remembers what it learned so the next similar goal goes faster. It was built during the Meta Global AI Developer Hackathon (October 26 – November 4, 2026) and is still experimental.

There is no Aidon-hosted cloud service. The app, its memory, and its sandbox all live on your computer or server. You supply the API keys and model endpoints; everything else stays local unless you explicitly opt into a remote sandbox or a third-party integration.

---

## How It Works

The whole run follows one pipeline, from your sentence to a verified result:

1. **Intake and mode selection.** You hand Aidon a goal. It picks a mode: **Plan** (the default—straight to planning), **Ask** (a guided interview that asks you clarifying questions and produces a verified spec sheet before any planning starts), or **Execute** (run straight through with minimal back-and-forth). You can also attach a pre-written spec sheet to skip the interview entirely.

2. **Research and recall.** Before planning, Aidon searches the web (Tavily or SearXNG) and YouTube for relevant facts, and it queries its own memory—episodic records of past conversations, a knowledge base, and saved workflow experiences—using hybrid dense-and-sparse vector search. Only facts that appear in a fetched source excerpt are treated as verified; the model does not assert unverified claims.

3. **Planning as a DAG.** The agentic model (Muse Spark Open) builds a plan as a directed acyclic graph: each node is a step with its own deliverable, acceptance criteria, and dependencies on other steps. This is not a flat to-do list; Aidon knows which steps can run in parallel and which must wait. If a similar workflow was saved from a previous successful run, Aidon recalls it and adapts the DAG to the new goal rather than planning from scratch.

4. **Sandbox execution.** Every step runs inside an isolated sandbox—Modal Sandbox, Docker, a local subprocess with resource limits, or a VM over SSH. The sandbox enforces memory, CPU, file-size, and network restrictions. Tools that the agent calls (file writes, calculations, shell commands) are confined to the sandbox workdir.

5. **Verification by code.** After each step (or the whole plan), a verifier checks the actual deliverables on disk—reading files, checking budgets, confirming requested content—rather than trusting the model's word. An optional model second-opinion verifier is available but off by default. If a step fails, Aidon repairs only that step, up to three attempts.

6. **Human approval gate.** Before anything that has a real-world side effect goes live, Aidon presents a single decision card. You approve or reject. The gate is fail-closed: if you do not respond within the timeout, the action is blocked. You can also approve or reject by replying on WhatsApp or Slack.

7. **Live execution and rollback.** Only the steps you approved are executed outside the sandbox. Results are verified again; if something goes wrong, Aidon rolls back.

8. **Learn and persist.** Successful DAGs are saved to a file-based DAG library. New skills and tools that were created and validated during the run are recorded in the skill lifecycle (candidate → validated → trusted). On the next similar goal, Aidon recalls and adapts the saved workflow, saving tokens and API calls.

Throughout the run, a **governor** enforces file-based caps on API calls, token usage, and learning events per conversation, failing closed if a cap is hit.

---

## Installation and Setup

**Prerequisites**

- Python 3.12 or later
- Ubuntu 22.04 (or compatible Linux)
- An NVIDIA GPU is recommended for local model inference (Ollama / Llama 3.2)
- API keys for the models and services you want to use (Baseten for Muse Spark, Modal for remote sandbox and Clef inference, etc.)

**Quickstart**

```sh
# Clone the repo, then:
./setup.sh

# Fill in your endpoint, API key, and model name in $AIDON_HOME/.env

# Launch the WebUI (available at http://127.0.0.1:8765/)
./launch.sh

# Or launch a conversational command-line chat
./launch.sh --cli

# Or run a single goal directly
./launch.sh goal "Plan a dinner for two"
```

You can also invoke the entry point directly:

```sh
python -m src.system.main goal "Write a project proposal"
```

A single `compose.yaml` file provides Docker Compose profiles for standard, development, desktop, and clean-home setups.

---

## Usage

**Giving Aidon a goal**

You can talk to Aidon through any of these surfaces:

- **WebUI** – open `http://127.0.0.1:8765/` in a browser after `./launch.sh`.
- **Command line** – `./launch.sh --cli` for an interactive chat, or `./launch.sh goal "..."` for a one-shot goal.
- **WhatsApp or Slack** – send a message to the configured bot; Aidon replies in the same thread. Approvals can also be given here by replying `approve` or `reject`.
- **v1 API / MCP** – programmatic access for integration with other tools.

**What happens after you send a goal**

Aidon acknowledges the goal, selects or confirms the mode, and begins the pipeline described above. In **Ask** mode you will see a series of clarifying questions in the chat; your answers are assembled into a verified spec sheet that you can review before planning starts. In **Plan** mode the agent goes straight to research and DAG construction. You will see progress updates, and when the plan is ready for live execution you will receive the approval card.

**Spec sheets**

If you prefer to write requirements yourself, you can attach a Markdown spec sheet. Aidon parses it into a structured `Spec` (goal, deliverables, criteria, budget) and verifies it before planning.

**Triggers and scheduler**

Aidon includes a trigger system and a scheduler loop so goals can be started on a schedule or in response to external events, not only by direct chat.

---

## Key Features

- **Natural-language goals with an interview mode.** You do not need to write prompts or know the agent's internals. In Ask mode, Aidon interviews you to fill in missing details and produces a verified spec before it plans. The same conversation works in the WebUI, on WhatsApp, on Slack, or in the terminal.

- **Self-growing tools and skills.** Aidon can draft a new tool or skill, test it inside the sandbox, scan it for unsafe patterns, and—only after you approve—adopt it into its registry. Once adopted, the tool is available immediately in the current run and in every future goal. Skills follow a candidate → validated → trusted lifecycle; only trusted skills are injected into plan prompts.

- **Human-in-the-loop approval.** Every consequential action passes through an approval gate before it goes live. The gate is fail-closed on timeout. Work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most three attempts). You can approve or reject from WhatsApp or Slack.

- **DAG workflows with recall and adaptation.** Plans are directed acyclic graphs with explicit dependencies, deliverables, and acceptance criteria. Successful workflows are saved to a file-based DAG library. When a new goal is similar to a saved one, Aidon recalls the DAG, adapts its nodes and tool calls to the new context, and reuses the structure—reducing repeated planning work.

- **Isolated sandbox execution.** Commands run inside Modal Sandbox, Docker, a resource-limited subprocess, or a remote VM over SSH. The sandbox enforces memory, CPU, file-size, and network limits. Tools are confined to the sandbox workdir.

- **Evidence-based verification.** A code-level verifier reads actual deliverables (files, PDFs, office documents, ledgers) and checks them against the plan's acceptance criteria. It does not rely on the model's self-report.

- **Hybrid memory and recall.** Memory uses SQLite with optional FAISS CPU indexes (or Qdrant) for dense vector search, combined with keyword/sparse retrieval. Embeddings are produced locally by Google EmbeddingGemma 2 via Sentence Transformers. Episodic, knowledge-base, and experience collections are retained with decay-based pruning.

- **Multi-model stack.** Muse Spark Open handles the heavy agentic reasoning; Llama 3.2 (local Ollama) handles lightweight conversational turns; Clef 9B (Modal) handles compact routing and ranking decisions; Muse Image 1.0 generates images on demand; Muse Voice Transcribe handles speech-to-text; Fish Audio provides text-to-speech output.

- **Governor and budgets.** File-based caps on API calls, tokens, and learning events per conversation prevent runaway usage. The governor fails closed—if a cap is exceeded, the run stops rather than continuing.

- **Crash-resume checkpoints.** The DAG executor writes checkpoints per node. If a run is interrupted, it can resume from the last completed node rather than starting over.

---

## Source Layout

Code lives in `src/`, grouped by concern:

| Directory | Purpose |
|---|---|
| `src/system/` | Entry point (`main.py`), configuration, model client, runtime helpers |
| `src/agentic/` | Goal loop, DAG construction and execution, planning, interview, research, verification, adaptation, learning cycle, governor, trace |
| `src/memory/` | Memory stores (SQLite+FAISS, Qdrant), embeddings, entity graph, knowledge base, experience, redaction, retention |
| `src/interface/` | WebUI, WhatsApp/Slack messaging, v1 API, MCP server/client, approval gate, triggers, scheduler, run control |
| `src/capabilities/` | Sandbox, tools, plugins, skills, search, voice, image generation, video, GitHub, email, Playwright MCP, SAM, security scanning |
| `src/social/` | One-way social publishing (Threads, Instagram), YouTube search and transcripts |

There are no top-level Python modules in `src/`—only `__init__.py` and the group directories.

---

## Models and Supporting Stack

| Role | Model / Service |
|---|---|
| Main agentic reasoning | Muse Spark Open (Baseten API) |
| Front-end chat (lightweight turns) | Llama 3.2 via local Ollama |
| Decision routing and ranking | Clef 9B (Modal) |
| Image generation (on demand) | Muse Image 1.0 |
| Speech-to-text | Muse Voice Transcribe |
| Text-to-speech | Fish Audio |
| Segmentation (video editing) | SAM (Meta Model API) |
| Embeddings | Google EmbeddingGemma 2 (local, Sentence Transformers) |
| Vector store | SQLite + FAISS (default) or Qdrant |
| Sandbox / remote compute | Modal, Docker, Bubblewrap, or SSH to a VM |
| Web search | Tavily or SearXNG |
| Browser automation | Playwright MCP |

Aidon has no central hosted service. Run the app and WebUI on your own machine. Local model, memory, and sandbox options keep data on that machine. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution. Keys remain in your local Aidon configuration, outside this repository.

---

## Project Status

Aidon was built from scratch during a 10-day hackathon. It is marked **experimental**. Not all planned agentic capabilities are implemented yet, and components are still being tested as features are added. See `docs/ROADMAP.md` for what is built, what is not, and what is post-hackathon.