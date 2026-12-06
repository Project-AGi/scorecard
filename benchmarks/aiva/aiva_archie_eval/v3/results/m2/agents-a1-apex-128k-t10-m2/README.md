# 🤖 Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

Aidon bridges the gap between users with a complex goal and the technical expertise required to execute it. Instead of writing prompts or scripts, you simply describe a task in natural language. Aidon figures out the workflow, builds the necessary capabilities, executes safely in an isolated environment, and verifies the results. It keeps a human in the loop for every decision that leads to a live action, ensuring autonomy never outruns consent.

## What is new here

Aidon was created to address a simple problem: many people want to use AI to accomplish complex tasks but don't know how to write effective prompts or guide an AI through the necessary steps. Aidon aims to bridge that gap by enabling users to express their goals in natural language while the agent plans, builds the capabilities it needs, and validates its work.

## How it works

The goal-execution pipeline flows from user input to verified completion through the following steps:

1.  **Goal Input**
    You provide the goal in plain language via the WebUI, command line, or messaging apps (WhatsApp/Slack). The system supports text and voice input.

2.  **Mode Selection**
    **Plan mode** is the default, where Aidon constructs a workflow and executes it. **Ask mode** runs a guided interview to turn your answers into a verified specification before repeating planning. **Execute mode** runs a goal straight through without a spec interview.

3.  **Research and Recall**
    The agent searches the web and YouTube for facts, while querying its memory (_vectore store) for past episodes and knowledge. Facts are only included if a source excerpt contains them.

4.  **DAG Planning**
    Aidon constructs a plan as a **Directed Acyclic Graph (DAG)** of steps, dependencies, deliverables, and acceptance criteria. This is not a loose list; the agent knows what depends on what and what "done" means for each step.

5.  **Sandbox Execution**
    Steps run in an isolated workdir. The system supports **Modal**, **Docker**, subprocess, or VM over SSH. At most 3 repair attempts are made for failed steps.

6.  **Verification**
    Code verifies the deliverable against the criteria. An optional model second opinion (off by default) can provide extra confidence.

7.  **Human Approval**
    One **decision card** is shown before any live action. If the timeout expires, the default is to fail closed (reject). Approvals can also be given by replying "approve" or "reject" to a notification.

8.  **Live Execution**
    Only the approved actions are executed on the live environment. If the live run fails, the system rolls back.

9.  **Learning**
    Successful workflows are saved as DAGs in the file system. New skills or tools are added to a library. The next similar goal can recall and adapt these, reducing tokens and calls.

## Installation and Setup

**Prerequisites**
- Python 3.12+
- Ubuntu 22.04 (compatible runtime environment)
- Docker (for local sandbox) or Modal account (for remote compute)
- Bash shell

**Get Started**

1.  Clone the repository and run the setup script to install dependencies.
2.  Create your environment configuration for API keys and endpoints.

```sh
./setup.sh
# Fill in your own endpoint, key, and model name in $AIDON_HOME/.env
./launch.sh            # Start WebUI at http://127.0.0.1:8765/
./launch.sh --cli      # Start conversational command-line chat
./launch.sh goal "Plan a dinner for two"
```

**Configuration**
The system loads configuration from the environment and `AIDON_HOME/.env`. Keys for Meta models (Muse Spark Open, Muse Image 1.0, etc.) and infrastructure (Modal, Baseten) remain in your local configuration outside the repository.

## Usage

Aidon can be controlled through several interfaces, all accepting natural language goals.

### WebUI
Point your browser to `http://127.0.0.1:8765/`. You can type goals, upload files, and review the DAG and approval cards interactively.

### Command Line Interface (CLI)
For scripting or shell integration:

```sh
./launch.sh --cli
# Or run a single goal directly:
./launch.sh goal "Research Python async patterns and write a summary"
```

### Messaging
Aid supports optional integration with WhatsApp or Slack, allowing the same conversation loop to happen in chat clients.

### Core Loop
1.  **Input:** State your goal.
2.  **Auto-Plan:** Aidon generates the DAG and shows it for you to confirm.
3.  **Wait:** Aidon runs the steps in the sandbox.
4.  **Approve:** Review the approval card if a live action is required or if a step needs verification.
5.  **Finish:** You receive the deliverables.

## Key Features

**Human Natural Language and Interview**
Understand goals in plain natural language. If details are missing, Aidon interviews you via chat to create a verified spec before planning.

**Grows Its Own Capabilities**
Aidon drafts, sandbox-tests, and adopts tools and skills as needed. Tools and skills pass through a lifecycle (candidate → validated → trusted). New creations are tested in the sandbox and updated to the library immediately after approval.

**Keeps a Human in the Loop**
Every consequential action passes through a human review card. Nothing unproven goes live. If you do not respond to an approval card, the system fails closed.

**DAG Graph Generation**
Plans are represented as directed acyclic graphs. This structure allows Aidon to know dependencies, save successful workflows, and adapt them to future similar goals.

**Model Stack**
- **Main Reasoning:** Muse Spark Open (Baseten API).
- **Chat/Front-end:** Local Ollama serving Llama 3.2.
- **Speech:** Muse Voice Transcribe (Meta) and Fish Audio (TTS).
- **Memory:** Google EmbeddingGemma 2 with SQLite + FAISS or Qdrant.
- **Sandbox Hosting:** Modal or Docker.

> *Note: Aidon is still under active development — it was built during a 10-day hackathon, and not all planned agentic capabilities are implemented yet.*