# Aidon

## Overview
Aidon is an autonomous AI agent for safe, verifiable goal execution. It allows users to express complex tasks in plain natural language (via chat, WhatsApp, Slack, or the command line) and then handles the entire workflow automatically: researching facts with sources, constructing a directed acyclic graph (DAG) of steps with deliverables and criteria, executing those steps in an isolated sandbox, requiring human approval for consequential actions, verifying results, and learning from successful runs to adapt to similar goals. The agent is designed for people without programming or AI experience.

## How it works
1. **User input**: The user provides a goal in natural language through any interface (chat, command line, WebUI).
2. **Mode selection**: By default, Aidon uses *Plan mode*. Users can choose *Ask mode* for a guided interview that produces a verified specification, or attach a spec sheet to skip the interview.
3. **Research and recall**: Aidon performs web search and YouTube search, and recalls relevant facts from past episodes and knowledge—only including facts when a source excerpt contains them.
4. **Plan creation**: Aidon constructs a DAG (directed acyclic graph) of workflow steps with dependencies, deliverables, and acceptance criteria. This replaces a simple list of steps.
5. **Sandbox execution**: Steps are executed in an isolated sandbox (using Docker, subprocess, SSH, or Modal). The sandbox verifies results by code (with an optional model second opinion, off by default). Failed steps are repaired automatically—up to three attempts.
6. **Human approval**: Before any live action, Aidon presents a decision card for approval. The system fails closed on timeout. Approvals can be given by replying "approve" or "reject" in chat or the WebUI.
7. **Live execution**: Only approved actions are executed live. Verification occurs, and failures trigger rollback.
8. **Learning**: Successful DAGs and new skills are persisted. On a similar future goal, Aidon adapts saved workflows, saving tokens and calls.

## Installation and setup
1. Run `./setup.sh` to set up the environment.
2. Fill in your own endpoint, API key, and model name in `$AIDON_HOME/.env`.
3. Launch the WebUI with `./launch.sh` (default port 8765), or the CLI with `./launch.sh --cli`.

Example usage commands:
```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

## Usage
- **Give a goal**: Type your goal in natural language in the chat interface, WhatsApp, Slack, or via the command line (e.g., `./launch.sh goal "Plan a dinner for two"`).
- **Modes**: 
  - *Plan mode* (default): Aidon plans directly without interview.
  - *Ask mode*: Aidon guides you through questions to fill in missing details, producing a verified specification.
- **Spec sheets**: Attach a specification sheet containing requirements to skip the interview.
- **Process flow**: After the goal, Aidon researches facts, creates a DAG plan, executes in sandbox, presents an approval card, waits for your approval, then executes approved actions live. Results are verified and failures are rolled back.
- **Feedback**: Approve or reject actions shown in the decision card. Approved workflows are saved and reused for similar goals.

## Key features
- **Natural language + interview**: Understands goals in plain language and conducts a guided interview (Ask mode) to produce a verified spec, making it usable without programming knowledge.
- **Tool and skill creation**: Drafts, sandbox-tests, and adopts tools and skills. Plugins are tested in the sandbox first, scanned for unsafe patterns, and adopted only after human approval. Skills follow candidate → validated → trusted lifecycle; only trusted skills enter plan prompts.
- **Human-in-the-loop decisions**: Every consequential action requires human review via a decision card before live execution. The system fails closed on timeout. Approvals can be given by replying "approve" or "reject" in chat.
- **DAG workflow graphs**: Plans are represented as directed acyclic graphs with steps, dependencies, deliverables, and acceptance criteria. Successful workflows are saved and can be recalled/adapted for similar goals, reducing repeated planning work.