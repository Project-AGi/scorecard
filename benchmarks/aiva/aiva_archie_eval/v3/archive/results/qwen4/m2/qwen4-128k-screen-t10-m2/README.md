# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon (repo `OppaAI/Aidon`, Apache-2.0) takes a goal written in plain language and carries it through to completion: it works out what has to happen, builds the plan, runs the work in a sandbox, checks the result with code, asks a human before anything consequential goes live, and turns the finished workflow into something reusable.

You talk to it. You do not have to prompt-engineer it.

---

## What Aidon is

Aidon is a self-directed agent that you drive conversationally. You state a goal — "plan a dinner for two", "make a short video of X", "collect these facts with sources" — and Aidon turns that into a sequence of concrete steps with named deliverables and acceptance criteria, executes those steps in an isolated working directory, verifies that the deliverables actually satisfy the criteria, and then asks **you** for a single go/no-go decision before any real-world side effect happens. Only what you approved is executed live, verified again, and rolled back if it fails. When a run succeeds, the workflow graph and any new skills it produced are stored so a similar goal next time does not have to be planned from scratch.

Two things it does that are unusual:

- **It builds its own capabilities.** Rather than being limited to a fixed tool list, Aidon can draft a new tool or skill, test it in the sandbox, scan it for unsafe patterns, and ask you to approve adopting it. Approved plugins are usable immediately in the current run and in every later goal.
- **It keeps its autonomy behind your consent.** Nothing unproven goes live. Work happens in a sandbox first, verification is by code rather than by the model asserting success, and the approval card fails *closed*: if a decision does not arrive in time, the action does not happen.

### Why it exists

Aidon started from a simple observation: a lot of people want to use AI to get complex things done, but they do not know how to write an effective prompt or how to walk an AI through the necessary steps. The project's answer is to let the AI work out the workflow itself, using as little time and as few tokens as possible, while the user supplies only the goal and the approvals.

### Status

Aidon was built for the Meta Global AI Developer Hackathon between **October 26 and November 4, 2026**. It is **experimental** and under active development; not every planned agentic capability is implemented yet (see *Not built yet* below). Everything in the repository was written from scratch during that window.

---

## How it works: the goal-execution pipeline

The pipeline lives in `src/agentic/loop.py` (`GoalRunner`) and is reached from the command line in `src/system/main.py`. In order, from your goal to completion:

**1. Entry and wiring.**
`src/system/main.py` parses arguments (`cli_parser.build_parser`), optionally starts the WebUI (`cli_webui.run_webui`), or runs a goal. Before any goal work starts, helpers in `src/system/runtime.py` construct the run's dependencies: the memory object (built lazily via `_LazyMemory`/`_make_memory`), the approval gate (`_cli_gate`), the resource governor (`_make_governor`), a web researcher (`_make_web_researcher`, and `make_deep_researcher`), the sandbox launcher (`_run_sandbox`, `_run_workspace`), and whether the network is actually available for this run (`_network_available`). Configuration is loaded from the environment and a `.env` file by `system/config.py` (`Config.load`, `default_home`, `load_dotenv`).

**2. Model call layer.**
All model traffic goes through one interface, `system/model_client.py`. `ModelClient` exposes `chat`, `chat_stream`, and `chat_response(messages, sampling, tools)`; concrete implementations are `HttpModelClient` (OpenAI-style chat/chat-stream with tool calls), `NativeModelClient` (Ollama's native chat API, used for the front-end conversational turns), `MetaModelAPIClient` (Meta's Model API), and `FakeClient` for testing without a backend. `client_for_config(config)` selects the right one. This is why the agentic model, the local chat model, and the decision model can all be swapped by configuration.

**3. Mode selection, intake, and interview.**
A goal arrives through chat (`interface/webui.py`), WhatsApp (`interface/whatsapp.py`), Slack (`interface/messaging.py`, `slack_inbound.py`), or the CLI. `agentic/intake.py` captures it, and one of three routes is taken:

- **Plan mode (default)** — go straight to planning from the goal.
- **Ask mode** — `agentic/interview.py` (`InterviewRunner`) asks a short guided interview in conversation, not in forms. It can `start_from_message`, `ensure_template` a spec, `_prefill` from earlier answers, `record_exchange`, and finally `_save_spec` a verified specification.
- **Attached spec sheet** — a spec you supply is parsed and adopted directly via `InterviewRunner.load_attached_spec`.
- **Execute mode** — run straight through without an interview.

The spec itself is a real object: `agentic/spec.py` defines `Spec`, with `to_dict`/`from_dict`, a `verify()` step, Markdown rendering (`spec_sheet`, `spec_sheet_md`), a template with placeholders, `parse_spec_sheet` for text coming in, and `_parse_budget` for budget lines.

**4. Recall from memory.**
Before planning, Aidon looks up what it already knows. `memory/memory.py` maintains conversation state, episodic records, promoted long-term memory, a knowledge base, an entity graph, experience records, and failure lessons (`src/memory/`), with `recall`, `recall_both`, `forget`, `forget_search`, `prune`, and `conversation_context`. Storage is pluggable (`memory/stores.py`): `InMemoryStore`, `SQLiteStore`, `SQLiteFaissStore`, or `QdrantStore`, chosen by `make_store` — SQLite plus optional FAISS CPU indexes is preferred, with Qdrant as fallback (or plain SQLite). Embeddings come from Google EmbeddingGemma 2 loaded locally through Sentence Transformers (`memory/embedder.py`), and retrieval is hybrid: dense cosine plus keyword/sparse vectors, fused with reciprocal rank fusion. `AIDON_MEMORY_BACKEND` forces a specific backend. Planning then pulls this context in via `PlanningMixin._memory_context` and `_failure_lessons_note`.

**5. Research.**
If the goal needs external facts, `agentic/research.py` (`Researcher.research(question, urls, claims)`) does real fetching — `fetch(url)` with redirect control — and returns a `ResearchReport` with `Source` entries. Facts are only reported when a source excerpt actually contains them; the researcher works with allowlists, grants, an allow-local flag, parallel tools, and a cache (`research_allow.py`, `research_cache.py`, `research_agents.py`) so model assertions are never passed off as findings. `deep_research.py` drives the longer form of this.

**6. Planning as a DAG.**
`agentic/planning.py` (`PlanningMixin._plan`) turns the goal, spec, research context, recalled experience, trusted skills, and triage notes into a plan. Plans are not loose lists: `agentic/dag.py` models them as directed acyclic graphs of `DAGNode`s, each with arguments, a deliverable, dependencies, and acceptance criteria. The `DAG` class supports `add`, `remove`, `modify`, `reorder`, `validate`, `validate_strict`, `topological_order`, `compute_levels`, and `to_plan_steps`, and can `dag_from_experience`, `adapt_dag` to a new goal, or `compose_dags`/`combine_dags` with a join step. Lightweight routing and ranking decisions — intent routing, workflow selection — are handled with the Clef 9B decision model via the `clef_*` helpers (`clef_client`, `clef_router`, `clef_dag`, `clef_validate`, `clef_recovery`) alongside `router.py`, `semantic_router.py`, and `plan_guard.py`.

**7. Sandbox execution, with checkpoints.**
Execution runs `agentic/plan_run.py` (`PlanRunMixin._execute_plan`) over `agentic/dag_executor.py`. `DAGExecutor` walks nodes in dependency order, caches each completed node with `_set_checkpoint`, exposes `partial_results`, runs `execute()`, `execute_parallel(max_workers)` (worker count resolved by `resolve_parallel_workers`), and `resume()` for interrupted runs — `_is_transient` distinguishes retryable failures from real ones. Every command runs inside `capabilities/sandbox.py` (`Sandbox`), which executes in an isolated working directory under resource limits (memory, process count, file size, CPU seconds, wall-clock timeout), supports the `bubblewrap` backend by default plus Docker, the Modal remote sandbox, plain subprocess, or an SSH target VM, and uses `isolated()` and `require_isolation` so it says loudly when real isolation is not in effect. Tools are reached through `capabilities/tools.py` (`ToolRegistry.call`, `names`) — the only tools the loop executes directly — and through adopted plugins via `PluginRegistry.call` in `capabilities/plugins.py`.

**8. Verification by code, not by assertion.**
`agentic/verify.py` checks the work against the plan's deliverables and criteria: `verify_plan(workdir, deliverables, criteria)`, `check_criterion`, `read_deliverable`, plus purpose-built checks such as `budget_currency_criteria`, `budget` totals in ledgers, `requested_shopping_item_criteria`, and `requested_exact_content_criteria`. Text is extracted from produced artifacts where possible, including PDF literal strings and office document contents. An optional model "second opinion" verifier exists (`agentic/verifier_model.py`, `critic.py`) but is **off by default**.

**9. Repair only what failed.**
If verification fails, only the failing steps are repaired rather than the whole plan re-run — up to **3 attempts** (`MAX_ATTEMPTS`, `MAX_PLAN_REPAIRS` in `agentic/run_types.py`), with repair handled through `capabilities/repair.py` and `clef_recovery`. Plans can be re-planned a bounded number of times (`MAX_REPLANS`), and `plan_is_reversible` feeds into how much repair is safe to attempt.

**10. Human approval — one decision card.**
Before any consequential or live action, `interface/approval.py` (`ApprovalGate.ask(kind, title, body)`) presents a single decision card and returns a `Decision`. It is fail-closed on timeout, and it can be answered from chat, or by replying `approve` or `reject` on WhatsApp or Slack. Related gates sit in front of it: `preapproval.py`, `preapproval_gate.py`, `mode_stops.py`, and the acquisition governor for capability adoption.

**11. Live execution.**
Once approved, only the approved actions run, gated by `interface/run_control.py` and by the run's allowed side-effect tool set (`SIDE_EFFECT_TOOL_WORDS`, `allowed_side_effect_tools`). The live result is verified again, and rollback is performed on failure.

**12. Delivery.**
The finished run is summarized and delivered: `agentic/delivery_summary.py`, `artifact_inventory.py`, `file_versions.py` and `versioned_writes` for produced files, and `interface/report.py`, `result_delivery.py`, `reply_delivery.py` to get the outcome back on the surface you used. `format_run_stats`, `format_duration`, and `elapsed.py` report what the run cost in time and calls.

**13. Learning.**
Successful runs are persisted rather than thrown away. `agentic/dag_store.py` (`DagStore.learn`, `save`, `list_dags`, `get`, `delete`) keeps a file-based DAG library that the WebUI workflow editor reads and writes; `memory/experience.py` records the experience so `adapt_experience` / `adapt_dag` can reuse and *adapt* a saved workflow to a new goal instead of replaying it. New skills enter a `candidate → validated → trusted` lifecycle tracked by `capabilities/skill_lifecycle.py` (`LifecycleStore` with `record_success`, `record_failure`, `record_learn`), and **only trusted skills enter plan prompts**. `agentic/learn_cycle.py` (`run_learn_cycle`) performs an idle self-improvement pass over the skill library, consolidating and retiring entries.

**14. Budgets and trace throughout.**
Every step is bounded and recorded. `agentic/governor.py` (`Governor.check`, `record`; caps for calls, tokens, and deploys-per-day of learning) stores file-based caps per conversation and fails closed. `agentic/budgets.py`, `recall_budget.py`, and `think_effort.py` control spend; `agentic/trace.py` records the run; `autonomy_metrics.py`, `metrics.py`, `benchmark.py`, and `eval.py` measure it.

---

## Installation and setup

### What you need

- **Python 3.12+** (Ubuntu 22.04 is the reference environment; the repo is NVIDIA-accelerated in the deployed setup).
- **An agentic model endpoint, key, and model name.** The default agentic model is Muse Spark Open, served from the Baseten API. You write these into `$AIDON_HOME/.env`.
- **A front-end chat model.** Local [Ollama](https://ollama.com/) serving Llama 3.2 handles lightweight conversational turns through its native chat API, which keeps the more expensive agentic calls focused on planning and tool work. The model choice is configurable.
- **Optional, per feature you want:**
  - **Modal** — remote sandbox execution and the Clef 9B decision/routing endpoint.
  - **Docker**, or **Bubblewrap** — local isolation backends.
  - **SSH** — run against a VM you already operate.
  - **Qdrant** or **FAISS** — other memory backends (SQLite is the baseline).
  - **Tavily or SearXNG** — web search; **YouTube Data API** — video search and transcripts; **Gmail API** — mail; **Slack API** — messaging; **Playwright MCP** — browser automation; **Fish Audio** — text-to-speech; **Meta Model API** — Muse Voice Transcribe (speech-to-text), Muse Image 1.0 (images/diagrams), and SAM (segmentation for video editing).
  - **FFmpeg** and **Pillow** — video and image processing.
  - **Three.js / three-vrm** — the optional 3D avatar viewer.

  Optional integrations need their own local configuration or credentials, and each sends the data its feature requires to its provider.

### Get started

```sh
# 1. Set up the Aidon home and dependencies
./setup.sh

# 2. Put your endpoint, API key, and model name in $AIDON_HOME/.env
$EDITOR "$AIDON_HOME/.env"

# 3. Run it
./launch.sh                                        # WebUI at http://127.0.0.1:8765/
./launch.sh --cli                                  # conversational command-line chat
./launch.sh goal "Plan a dinner for two"           # single-shot goal from the shell
```

The equivalent Python entry point is:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

Configuration is read from the environment and from the `.env` file in the Aidon home (`Config.load`, `Config.ensure_home`, `default_home`). `AIDON_MEMORY_BACKEND` selects the memory backend explicitly.

### Docker

A `Dockerfile` lives in `docker/` and a single `compose.yaml` defines standard, development, desktop, and clean-home profiles. There is also an opt-in desktop demo launcher there.

### There is no Aidon-hosted service

You run the app and the WebUI on your own computer or server — there is no central hosted component. Local model, memory, and sandbox choices keep their data on that machine. If you select Modal, the configured sandbox workdir is sent to Modal for remote execution; integrations such as Fish Audio, Gmail, or Slack likewise send what they need to their providers. Keys stay in your local Aidon configuration and are not committed to this repository.

---

## Usage

### Ways to talk to Aidon

The same conversation is available on four surfaces:

- **WebUI** — `./launch.sh`, then open `http://127.0.0.1:8765/`. Includes settings, capabilities, runs, messaging, and workflow/DAG pages (see `src/interface/webui*.py`, with auth in `webui_auth.py`).
- **CLI** — `./launch.sh --cli` for an interactive conversational shell (`interface/repl.py`).
- **WhatsApp** — chat with the agent there, and approve or reject by replying to it.
- **Slack** — `interface/messaging.py`, `slack_inbound.py`, `slack_inbox.py`, `slack_polling.py`.

Non-interactive and programmatic routes: `python -m src.system.main goal "..."`, a **v1 HTTP API** (`interface/v1.py`) with API keys (`interface/apikeys.py`), and an **MCP** server and client (`interface/mcp_server.py`, `mcp_client.py`, `mcp_http.py`, `mcp_oauth.py`). `interface/triggers.py` and `scheduler_loop.py` let scheduled or triggered goals start runs.

### Choosing a mode

- **Plan mode** is the default: Aidon plans from your goal and shows you the plan.
- **Ask mode** is the guided interview: it asks what it needs, then produces a **verified spec** before any planning.
- An **attached spec sheet** supplies the requirements directly instead of an interview.
- **Execute mode** runs straight through.

### After you send the goal

Aidon recalls from memory, researches if the goal needs sourced facts, builds a DAG of steps with deliverables and acceptance criteria, executes the steps in a sandbox, verifies the artifacts with code, and repairs only failed steps (at most 3 attempts). It then presents **one decision card** before any live action. You approve — by clicking it, or by replying `approve` or `reject` on WhatsApp or Slack — and only the approved actions run live, get re-verified, and roll back if they fail. If you do not answer in time, the card **fails closed**: nothing happens. You then get a delivery summary with the artifacts, and the DAG and any new skills are stored for reuse.

### Growing a new tool

Ask Aidon to do something it cannot do yet. Plugin-generation helpers draft a plugin — a directory containing a manifest and module files — which is then tested in the sandbox (`plugin_generation.py`, `skill_test_backend.py`), scanned for unsafe patterns (`plugin_scan.py`, `security_gate.py`, `security_probe.py`, and the rules in `capabilities/security_rules/`), and preflighted (`plugins.preflight_plugin`, `plugin_acceptance.py`). Adoption happens **only on human approval** (`ask_plugin_approval`, `commit_plugin`), after which its tools are available in the current run and every later goal. Skills progress `candidate → validated → trusted`, and only trusted skills are offered to plan prompts. Daily learning is capped by the governor.

### Keeping an eye on things

`trace.py` records the run; `run_control.py` can govern it while it runs; `report.py` and `result_delivery.py` deliver the outcome; `autonomy_metrics.py` and `metrics.py` report how much autonomy Aidon actually used against `budgets.py`.

---

## Key features

**Natural language and interview as the input.** You describe a goal in ordinary language and, where details are missing, Aidon interviews you in conversation and produces a verified spec. Plan mode is default; Ask mode is the guided route to a spec; an attached spec sheet can supply requirements instead. No programming or AI experience is required, and the same conversation works in the WebUI, WhatsApp, Slack, or the CLI.

**It grows its own capabilities.** Tools and skills are drafted, sandbox-tested, pattern-scanned, and adopted on human approval, including niche ones tailored to your specific task. Adopted plugins are immediately usable, and the skill lifecycle means only validated, trusted capabilities influence planning.

**A human stays in the loop.** Every consequential action passes through review and approval before it goes live, with verification and rollback on failure. Work runs in a sandbox first, is verified by code, and only failed steps are repaired, at most 3 attempts. Approval cards fail closed on timeout, and approvals can be given by replying `approve` or `reject` over WhatsApp or Slack.

**Plans are DAGs, and successful ones are reusable.** Each step has dependencies, a deliverable, and an acceptance criterion, so Aidon knows what depends on what and what "done" means. Eligible successful workflows are saved to a DAG library and can be recalled and adapted to similar goals, reducing repeated planning work, tokens, and model calls over time.

**Sourced research, not model assertion.** Research goes out to real sources and returns facts with citations; a fact is only reported if a source excerpt contains it.

**Pluggable isolation and memory.** Sandboxes run under Bubblewrap, Docker, Modal, plain subprocess, or SSH on your own VM, with resource limits and an explicit "isolation not active" signal. Memory runs on SQLite with optional FAISS, or Qdrant, with EmbeddingGemma 2 embeddings and hybrid dense + sparse retrieval.

**Broad capability set under one loop.** Chat and voice (Muse Voice Transcribe speech-to-text, Fish Audio text-to-speech), image generation and editing, charts, documents and office output, video processing with SAM segmentation, web search, RSS, GitHub tools, Gmail, browser automation via Playwright MCP, Unity, webcam and computer-use helpers, one-way social publishing to Threads and Instagram, and YouTube search, metadata, and transcripts.

**Cost and rate control.** A file-based governor caps model calls, tokens, and learning per conversation and fails closed; budgets, recall budgets, trace, and run statistics are recorded per run.

---

## Where things live in the code

`src/` is grouped rather than flat — there are no modules at the top level, only `__init__.py` and these groups:

| Path | Contents |
| --- | --- |
| `src/system/` | configuration (`config.py`), the model client (`model_client.py`), runtime wiring (`runtime.py`), the CLI (`cli_*.py`), and `main.py`, the entry point |
| `src/agentic/` | the goal loop (`loop.py`), planning, DAGs and their store, adaptation, execution, verification, repair, research, interviews and specs, budgets, trace, metrics |
| `src/interface/` | WebUI, messaging (WhatsApp/Slack), v1 API, MCP, triggers, scheduler, approval gate, run control |
| `src/capabilities/` | sandbox and execution, tools, plugins and skills, search, voice, image, charts, video, SAM, Unity, GitHub, email, office/documents, Playwright MCP, security scanning |
| `src/memory/` | memory stores (SQLite+FAISS, Qdrant), embeddings, entity graph, knowledge base, experience, conversations, redaction |
| `src/social/` | one-way social publishing (Threads, Instagram) plus YouTube search, metadata, and transcripts |
| `docker/`, `compose.yaml` | Dockerfile, build ignore rules, opt-in desktop demo launcher, and the single Compose file with standard/development/desktop/clean-home profiles |

---

## Guides and further reading

- `docs/FEATURES.md` — the four capabilities, with Mermaid workflow diagrams.
- `docs/INSTALLATION.md` — prerequisites, setup, and launch.
- `docs/CONFIGURATION.md` — models, `.env`, and the Aidon home.
- `docs/USAGE.md` — WebUI and messaging, the core loop, spec sheets, tools and plugins, triggers, research and live execution, budgets, trace, the v1 API, and MCP.
- `docs/SECURITY.md` — trust boundaries and safe operation.
- `docs/ARCHITECTURE.md` — run order, components, storage, and security boundaries.
- `docs/ROADMAP.md` — what is built, what is not built yet, and what is post-hackathon.
- `demo/assets/index.html` — the standalone Aidon intro deck.
- DeepWiki — generated Q&A over the repository.

---

## Not built yet

These are directions, not shipped features; small parts of the first two exist today:

1. **Procedural 3D game-asset generation** — cube, sphere, and cylinder primitives exist; an arbitrary crate, chair, or sword does not yet.
2. **A dedicated live toolset** — individual live tools exist (YouTube, webcam), but no dedicated live subsystem distinct from sandbox tools.
3. **A stronger sandbox backend** — a Tier-2 backend behind the isolation seam is a spike only; Bubblewrap remains the default.
4. **Deterministic plan validation** — a canonical plan format plus a cross-file validator so plan, ledger, and deliverables must agree by code before approval.
5. **Biological Simulation Layer** — an open research direction around bio-inspired circuits, reinforcement learning, and emergent behavior.

Aidon is still being actively developed; components are tested as features are added and deployed.