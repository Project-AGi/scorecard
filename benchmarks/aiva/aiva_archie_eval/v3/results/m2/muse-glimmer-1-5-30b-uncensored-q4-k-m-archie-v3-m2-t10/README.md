# Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon takes a goal stated in plain language and carries it through planning, research, sandboxed execution, verification, human approval, and learning. It is designed for people who want an AI agent to do complex work without first having to learn how to write effective prompts or guide the agent step by step: the user states the goal, Aidon figures out a workflow, tests it safely, checks the result, and asks for approval before anything consequential goes live.

Aidon is still experimental and under active development. It was built for the Meta Global AI Developer Hackathon between October 26 and November 4, 2026, and not all planned agentic capabilities are implemented yet.

## How it works

Aidon runs one goal through the following pipeline:

1. **Choose a mode.** Plan mode is the default. In Plan mode, Aidon plans from the user's goal. Ask mode runs a guided interview that turns chat answers into a verified spec before planning. A spec sheet can also provide the requirements. Execute mode runs straight through.

2. **Research and recall.** Aidon uses web search and YouTube, plus hybrid recall over past episodes and knowledge. Facts are taken only if a source excerpt contains them, rather than from model assertion alone.

3. **Plan as a DAG.** Aidon builds a plan as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria, so what depends on what — and what "done" means for each step — is explicit. Trusted skills can enter plan prompts. Eligible past workflows can be recalled and adapted to a similar goal instead of planning from scratch.

4. **Execute in a sandbox.** Work first runs in a sandbox — Modal Sandbox, Docker, subprocess, or on a VM over SSH — rather than live. Results are verified by code, with an optional model second opinion that is off by default. Only failed steps are repaired, at most 3 attempts.

5. **Approve.** Before any live action, the user makes one decision on an approval card. The card fails closed on timeout: if no decision is made, the action does not go live. Approvals can also be given by replying approve or reject on WhatsApp or Slack.

6. **Execute live, verify, and roll back on failure.** Only what was approved is executed live. The result is verified, and rollback is used on failure.

7. **Learn.** Successful workflows are saved as DAGs and new skills are persisted, so the next similar goal can reuse and adapt them, saving repeated planning work, tokens, and calls.

## Installation and setup

Aidon runs on your own computer or server; it has no central Aidon-hosted service. The project targets Python 3.12+ and Ubuntu 22.04. Docker and Modal are used for sandbox and inference hosting where configured.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

Configuration is loaded from the environment and `.env` in the Aidon home. Model, memory, and sandbox choices are made there; keys remain in your local Aidon configuration, outside the repository.

## Usage

Give Aidon a goal in plain language, in any of these ways:

- **WebUI:** `./launch.sh` opens the WebUI at `http://127.0.0.1:8765/`.
- **Command-line chat:** `./launch.sh --cli` starts a conversational command-line chat.
- **Direct goal:** `./launch.sh goal "Plan a dinner for two"`, or `python -m src.system.main goal "..."`.
- **Messaging:** the same conversation works on WhatsApp or Slack.

After giving a goal, Aidon follows the pipeline above: it chooses a mode (Plan by default, Ask for a guided interview to a verified spec, or Execute), researches and recalls relevant past work, builds a DAG plan, runs it in a sandbox, verifies the results, asks for approval before live action, executes only what is approved, and learns from successful runs.

## Key features

### Natural-language goals and interview

Aidon understands goals in plain natural language and can interview the user to fill in missing details, so people without programming or AI experience can drive it by talking to it. Plan mode is the default; Ask mode produces a verified spec before planning. An attached spec sheet can also provide the requirements.

### DAG planning and reuse

Plans are directed acyclic graphs of steps with dependencies, deliverables, and acceptance criteria. Eligible successful workflows are saved and can be recalled and adapted to similar goals, reducing repeated planning work over time.

### Sandboxed, verified execution

Work runs in a sandbox first — Modal Sandbox, Docker, subprocess, or a VM over SSH — and is verified by code, with an optional model second opinion off by default. Only failed steps are repaired, at most 3 attempts.

### Human approval before live action

Every consequential action passes through human review and approval before it goes live, with verification and rollback on failure. The approval card fails closed on timeout, and approvals can be given by replying approve or reject on WhatsApp or Slack.

### Growing its own tools and skills

Aidon can draft, sandbox-test, and adopt tools and skills that plug into its agentic workflows, including niche ones tailored to a user's task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.

### Memory and recall

Memory uses SQLite + FAISS, with Qdrant as an alternative backend. Embeddings are produced with Google EmbeddingGemma 2, loaded locally through Sentence Transformers and PyTorch. Recall is hybrid, over past episodes and knowledge, and the memory backend can be forced with `AIDON_MEMORY_BACKEND`.

### Models and supporting services

- **Agentic reasoning:** Muse Spark Open, served through the Baseten API — goal understanding, interviewing, plan and DAG construction, recalling and adapting past workflows, repairing failed steps, and verifying results.
- **Front-end chat:** Llama 3.2, served locally through Ollama.
- **Decision routing:** Clef 9B, served through Modal, for compact routing and ranking decisions such as intent routing and workflow selection.
- **Images:** Muse Image 1.0, for workflows that need generated or edited images, approval-gated and credit-aware.
- **Speech to text:** Muse Voice Transcribe, so users can speak to the agent in natural language.
- **Speech output:** Fish Audio provides text-to-speech.
- **Segmentation:** SAM, for video editing, via the Meta Model API Responses API.

Optional integrations include Tavily or SearXNG for web search, YouTube Data API, Gmail API, and Slack API, Playwright MCP for browser automation, and FFmpeg and Pillow for video and image processing. Each requires its own local configuration or credentials when used.