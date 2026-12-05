# Aidon: A Human-Gated, Verifiable Planner for Natural-Language Goal Execution

## Abstract

Aidon is an experimental, self-hosted autonomous agent that accepts a goal in plain natural language and carries it through a fixed, inspectable pipeline: mode selection, interview and specification, research and memory recall, DAG-based planning, sandboxed execution, code-based verification, human approval before any live action, live execution with rollback, and post-run learning. The system is written in Python 3.12+, was developed from scratch within a ten-day hackathon window (26 October – 4 November 2026), and is released under Apache-2.0 with an explicit "experimental" status. Its agentic reasoning is driven by Muse Spark Open served through the Baseten API, with lightweight conversational turns handled by a local Ollama-served Llama 3.2, compact routing and ranking by Clef 9B on Modal, and optional Meta-hosted image, transcription, and segmentation tools. Execution runs in a sandbox (Modal, Docker, subprocess, or an owner-operated VM over SSH) with resource limits and confine checks; deliverables are checked by deterministic code that reads produced files, including PDF and office text extraction, rather than by model assertion. Plans and completed workflows are represented as directed acyclic graphs of nodes carrying dependencies, deliverables, and acceptance criteria, and are persisted so later similar goals can be adapted rather than replanned. Memory is hybrid over SQLite with optional FAISS or Qdrant, with EmbeddingGemma 2 embeddings and reciprocal-rank fusion. Every consequential action passes an approval gate that fails closed on timeout. This paper describes the system as evidenced by a pinned source snapshot; it reports no benchmarks, because the snapshot contains no measurements.

## 1. Introduction

A large class of would-be users of large language models can describe an outcome they want but cannot decompose that outcome into the sequence of prompts, tools, and checks needed to produce it. The Aidon README frames this directly: many people want to use AI to accomplish complex tasks but do not know how to write effective prompts or guide an AI through the necessary steps, so the agent should figure out the workflow itself while spending as little time and as few tokens as possible.

Two failure modes follow from delegating this decomposition naively. First, an agent that plans and executes without a checkable notion of "done" produces artifacts nobody has verified. Second, an agent that acts onlive systems without consent expands its autonomy beyond its owner's approval. Aidon's stated response is a closed loop in which planning is explicit (a DAG rather than a loose list), completion is decided by code that inspects produced files,失败了 steps are the only ones repaired, and a human approval card stands between rehearsal and live effect, failing closed if unanswered.

Aidon contributes four capabilities, as framed by its own README:

1. **Natural language and interview as source input.** Goals arrive in plain language, with an optional guided interview that produces a *verified spec* before planning, and optional attached spec sheets as requirements. The same conversation is available in the WebUI, on messaging surfaces, or on the command line.
2. **Self-grown capabilities.** The agent can draft tools, test them in a sandbox, scan them for unsafe patterns, and adopt them onto human approval; skills move through a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
3. **Human-in-the-loop decisions.** Every consequential action passes human review before it goes live, with verification and rollback on failure; approvals may also be given by replying `approve` or `reject` in a chat surface.
4. **Workflow graphs after successful runs.** Plans are DAGs with dependencies, deliverables, and acceptance criteria; eligible successful workflows are saved and can be recalled and adapted to similar goals, which the README describes as saving tokens and calls.

The snapshot examined for this paper is a repository README, a source-tree listing, and signature-only extracts of 24 flow-critical files. It contains no evaluation results, so the claims below are architectural and structural, not empirical.

## 2. Related Work

The snapshot contains no literature, and this section therefore positions Aidon generically against recurring design patterns rather than against specific named systems. It does not cite external papers, authors, or venues, because none are present in the snapshot.

**Prompt-chain assistants.** The simplest way to automate a multi-step task with a language model is a scripted chain of prompts. Aidon differs in that the plan is data: DAG nodes carry dependency edges, deliverables, and acceptance criteria, and the graph can be validated, reordered, edited, executed with checkpoints, and persisted for reuse.

**Reactive tool-using agent loops.** A common pattern is a reason-act loop in which a model is repeatedly offered a tool list. Aidon includes such a loop as a plain function, `run_react(client, messages, tools)`, but its main path is plan-first: the runner is composed from seven mixins (capability interview, plan execution, plan run, tool dispatch, run finalization, run support, planning) rather than being a single loop, and the tool set it executes directly is deliberately small.

**Workflow and graph orchestrators.** Scheduling by dependency graph with parallel branches and resumable state is well established in orchestration systems. Aidon's DAG executor exposes checkpointing keyed per node together with a DAG fingerprint, parallel execution with a worker resolver, and resume; what is unusual is that the graph is produced by the agent, edited by the agent, and is also the unit of learning.

**Retrieval-augmented agents.** Many systems attach a vector store to a model. Aidon's memory layer is more structured about tiers and fates: short-term conversational records, episodic records, promotion to long-term memory, explicit forgetting and pruning with retention ranking, a knowledge base, an entity graph, and