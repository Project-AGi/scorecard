# Aidon

**An autonomous AI agent for safe, verifiable goal execution.**

```
   intent / mode selection
            │
            ▼
   hybrid recall + research (web, YouTube)
            │
            ▼
        DAG plan (steps, deliverables, criteria)
            │
            ▼
     sandbox execution ──► code verification ──► repair failed steps (≤ 3)
                                                       │
            ┌──────────────────────────────────────────┘
            ▼
   human approval card (fails closed)
            │
            ▼
   live execution of approved actions ──► verify ──► rollback on failure
            │
            ▼
   learn: persist DAG + new skills, usage and trace
```

---

## Table of contents

- [What Aidon is](#what-aidon-is)
- [How it works — the goal pipeline](#how-it-works--the-goal-pipeline)
- [Installation and setup](#installation-and-setup)
- [Usage](#usage)
- [Key features](#key-features)
- [Models and supporting stack](#models-and-supporting-stack)
- [Repository layout](#repository-layout)
- [Configuration reference](#configuration-reference)
- [Guides](#guides)
- [Project status](#project-status)

---

## What Aidon is

Aidon is a self-hosted agent you talk to. You give it **one goal in plain language** — "plan a dinner for two", "put together a market report on X", "rename and organize these assets" — and it works out the rest: it asks you about whatever it is missing, researches, writes a plan, runs that plan in an isolated sandbox, checks the result by code, asks you to approve anything consequential, then does the approved part for real and remembers what it learned.

It exists for a simple gap. Plenty of people want AI to do complex, multi-step work for them, but they do not know how to write a good prompt or how to sequence the steps a task actually requires. Aidon takes that burden off the user: **the agent figures out the workflow itself**, using as few calls and as few tokens as it can get away with. The user's job is to state the goal, answer a few questions, and approve.

Two properties shape almost everything in the design:

- **Nothing unproven goes live.** Work runs in a sandbox first and is verified by code. A human approval card sits in front of any consequential action, and it *fails closed* if nobody answers. If a live action fails, Aidon rolls back.
- **Work is remembered.** Plans are directed acyclic graphs (DAGs) of steps with dependencies and acceptance criteria. After a successful run, the DAG and any new skills are persisted, so the next similar goal is recalled and adapted instead of planned from scratch.

Aidon has **no central Aidon-hosted service**: you run the app and the WebUI on your own computer or server. Keys and configuration live in your local Aidon home. If you choose the Modal sandbox, the configured sandbox workdir is sent to Modal for remote execution, and integrations you enable (Fish Audio, Gmail, Slack, and so on) send the data that feature needs to their own providers.

Aidon was written from scratch during a 10-day hackathon (October 26 – November 4, 2026) and is explicitly **experimental** — see [Project status](#project-status).

---

## How it works — the goal pipeline

The whole system is built around one loop, in `src/agentic/loop.py`: **plan, execute in sandbox, verify, approve, learn**. `GoalRunner` is the object that runs it. Below is that loop, end to end.

### 0. The goal arrives

A goal can come in through any of Aidon's surfaces: the **WebUI**, **command-line chat**, **WhatsApp**, or **Slack**. It can also start from a one-shot command (`./launch.sh goal "Plan a dinner for two"` or `python -m src.system.main goal "..."`), from a trigger, from the scheduler loop, from the v1 API, or from an MCP session.

Runtime construction is shared by these entry points (helpers in `src/system/runtime.py` build the memory, governor, sandbox, web researcher, and approval gate for whichever surface is starting the run). Conversation history and context for the current conversation are supplied from memory.

### 1. Intent and mode selection

Before anything is planned, Aidon decides **how much talking it needs to do**. Plan mode is the default; **Ask mode** is a guided interview; a **spec sheet** can be attached instead; **Execute mode** runs straight through with no planning ceremony.

Routing calls are kept cheap on purpose. A compact decision model — Clef 9B in the deployed setup — handles routing and ranking, including intent routing and workflow selection. The heavier agentic model is reserved for goal understanding, planning, and tool work.

### 2. Interview and spec

In Ask mode, an `InterviewRunner` conducts a conversation whose output is not a vibe but a **verified specification**: a `Spec` object with placeholders that the interview fills in, saved to disk and renderable as both a structured sheet and a Markdown spec sheet (`spec_sheet`, `spec_sheet_md`). The spec is **verified** (`Spec.verify()`) before it is trusted, and budget text is parsed into structured budget (`_parse_budget`). Exchanges are recorded so the interview is legible afterwards, and a spec can be **prefilled from a previous goal** when the new one is related.

You can skip the interview entirely by attaching a spec sheet: `load_attached_spec()` parses one and takes its requirements as given.

### 3. Recall and research

With a goal (and possibly a spec) in hand, Aidon gathers context from two directions.

- **Recall.** A hybrid store searches past episodes and stored knowledge and combines dense and sparse ranking with reciprocal rank fusion, then applies retention ranking so stale points fall away. Recalled material feeds plan construction. Only facts that a **source excerpt actually contains** count — not model assertion.
- **Research.** A `Researcher` fetches URLs through a policy: a timeout, an