# Aidon: Safe, Verifiable Goal Execution by an Autonomous Agent with Human Approval and DAG Memory

*A system-description paper written from a pinned source snapshot (README, source tree, and 24 flow-critical file signatures), commit `5ecbbdec`, 2026-11-04.*

---

## Abstract

Aidon is an experimental autonomous AI agent for *safe, verifiable goal execution*. A user states a goal in plain natural language — in a WebUI, a conversational command-line client, or on WhatsApp or Slack — and the agent performs the rest: it can resolve the goal into a verified specification, research it against real sources, plan the work as a directed acyclic graph of steps with deliverables and acceptance criteria, execute the plan inside a sandbox, verify each deliverable by code rather than by model assertion, pause for a single human approval decision before anything goes live, execute the approved portion, roll back on failure, and persist the resulting graph so that a similar future goal can be recalled and adapted instead of replanned. Aidon is written from scratch in Python over ten hackathon days. Its stack is deliberately split: a hosted reasoning model (Muse Spark Open, served through Baseten) for agentic planning, tool work, and verification, a local model (Llama 3.2 via Ollama) for lightweight conversational turns, a small decision model (Clef 9B on Modal) for compact routing and ranking, and locally loaded EmbeddingGemma 2 embeddings over a SQLite+FAISS or Qdrant store for hybrid recall. Execution backends are Modal sandboxes, Docker, subprocess, or a remote VM over SSH, with bubblewrap-style isolation applied where available. Capabilities grow through a plugin and skill subsystem whose candidates are sandbox-tested and pattern-scanned before a human adopts them. This paper describes the architecture and pipeline as evidenced by the snapshot. The snapshot contains no benchmark numbers; the evaluation section instead characterises the mechanisms that can or cannot produce evidence, and states where the snapshot is silent.

---

## 1. Introduction

Autonomous agent frameworks increasingly assume that the caller can write a good prompt. A user who wants a complex artifact — a researched report, a video edit, a set of generated 3D primitives baked into a scene, a dinner plan — still has to decompose the request, supply context, anticipate the tools that will be needed, and check the output. Aidon's README states the motivating claim directly: many people want AI to accomplish complex tasks without knowing how to write effective prompts or to guide an agent through the necessary steps, so the agent should work out the workflow itself, while spending as little time and as few tokens as possible.

The README also names the failure modes that such a design invites. An agent that plans on its own may plan badly. An agent that executes on its own may execute destructively. An agent that verifies on its own may verify by asking another model, which produces assertions. An agent that learns on its own may accumulate junk. Aidon's answer to each is structural rather than rhetorical: a grounded and checked specification, a DAG with per-step acceptance criteria, containment in a sandbox with resource limits and an isolation flag, code-level verification with an optional model second opinion disabled by default, one fail-closed human decision card before any live action, and an explicit candidate → validated → trusted lifecycle for adopted capabilities.

The contributions of this paper, all of which are descriptions of the snapshot rather than claims of measured performance, are:

- A single goal-execution pipeline, stated end to end in §5, from CLI or messaging intake through spec, research, planning, sandbox execution, verification, approval, live execution with rollback, and learning.
- A decomposition of that pipeline into the components that implement it, traced to named modules in five source groups (`agentic/`, `capabilities/`, `interface/`, `memory/`, `social/`, with `system/` as wiring).
- A capability accounting organized around the four properties the README showcases: natural-language and interview input, self-growth of tools and skills, human-in-the-loop approval, and DAG generation after successful runs.
- An honest evaluation. The snapshot ships no scores. Section 7 enumerates the verification machinery that *can* produce evidence, notes that modules named `benchmark.py`, `eval.py`, `metrics.py`, `autonomy_metrics.py`, and `counting.py` exist without bodies in the snapshot, and states plainly which properties of Aidon are therefore unmeasured.

---

## 2. Related Work

Aidon has no literature in the snapshot; the comparison is between design shapes that recur across agent systems, described generally.

**Prompt-driven chat assistants.** The default shape is one context window, one model, and one turn at a time. The goal is whatever the user happened to type well. Aidon differs by inserting a specification layer (`spec.py`) with placeholders, verification, and a Markdown sheet, plus a mode selector, so that intent is settled before execution begins. The front-end does not have to change: chat, WhatsApp, Slack, and CLI all converge on the same pipeline.

**ReAct-style tool loops.** The pattern of interleaving model output with tool dispatch is present in Aidon directly, as the module-level function `run_react(client, messages, tools)` in `loop.py`, and as `ToolDispatchMixin` and `ToolRegistry`. Aidon's difference is that the loop is a phase inside a longer pipeline rather than the whole unit of work: plan, sandbox, verify, approve, and live are separate stages with separate gates.

**Declarative workflow engines and DAG orchestration.** Workflow systems represent work as a graph of nodes with dependencies and schedule them. Aidon takes that shape (`dag.py`, `dag_executor.py`, `dag_store.py`) but keeps two properties the engines typically lack: the graph is authored by the agent at run time,