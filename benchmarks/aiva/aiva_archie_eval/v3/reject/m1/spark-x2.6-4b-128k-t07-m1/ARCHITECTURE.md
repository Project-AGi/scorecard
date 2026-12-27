<response>
# Architecture

## Diagram

```mermaid
flowchart TD
    User[User goal in chat, WhatsApp, Slack, or CLI] --> Mode[Mode selection: Plan is default, Ask for guided interview, Execute for direct spec]
    Mode --> Interview[InterviewRunner: guided interview to produce a verified Spec, or load an attached spec sheet]
    Interview --> Research[Research: web search, YouTube, hybrid recall over past episodes and knowledge, facts only if a source excerpt contains them]
    Research --> Plan[Planner: build steps, deliverables, and criteria as a DAG with dependencies and acceptance criteria]
    Plan --> PlanValidate[Plan validation: DAG validation, budget and criterion checks]
    PlanValidate --> Approval[ApprovalGate: one decision card before any live action, fail closed on timeout]
    Approval --> DAGExec[DAGExecutor: execute plan in sandbox, with crash-resume checkpoints, at most 3 repair attempts for failed steps]
    DAGExec --> Verify[Verifier: verify by code, optional model second opinion off by default]
    Verify -->|Failed| Repair[Repair failed steps, at most 3 attempts]
    Repair --> Verify
    Verify -->|Passed| Live[Live execution of only approved actions, verify and rollback on failure]
    Live --> Learn[Learn cycle: persist DAG and new skills so similar goals reuse and adapt]
    Learn --> Adapt[Adapt: adapt saved workflows to similar goals instead of replaying blindly]
    Adapt --> Plan
    PlanValidate -->|Eligible| DagStore[DagStore: save successful workflows for recall and adaptation]
    DagStore --> Learn
    Mode --> GoalRunner[GoalRunner: goal loop coordinating research, planning, sandbox execution, verification, approval, live execution and learning]
    GoalRunner --> Goal
    Goal --> GoalRunner
```

## How it works

Aidon is an autonomous AI agent built to execute a user's goal with minimal wasted time and tokens while keeping the user in control of consequential decisions. The architecture is organized around a clear goal-execution loop: the user supplies a goal in plain natural language, either through the web UI, messaging channels, or the command line. The runner first selects a mode — Plan mode is the default, while Ask mode runs a guided interview that turns chat answers into a verified specification, and an attached spec sheet can also provide the requirements directly. Once the specification is established, the agent performs real research rather than relying on model assertions: it searches the web and YouTube, recalls past episodes and knowledge, and only attaches facts when a source excerpt contains them. The research output feeds the planner, which constructs the plan as a directed acyclic graph of steps with dependencies, deliverables, and acceptance criteria. That DAG is validated before approval, so the plan is structurally sound and meets the specified criteria.

Before any live action takes place, the agent presents a single decision card to the user through the approval gate. The gate fails closed on timeout, so the agent never proceeds with unapproved work. Only after explicit approval does the plan execute in a sandbox, where commands run in isolated work directories with resource limits and optional network restrictions. The DAG executor supports crash-resume checkpoints so a run can resume after interruption, and it limits repair attempts for failed steps to at most three. Each executed step is verified by code, with an optional model second opinion that is off by default. If verification fails, the failed step is repaired within the attempt limit before proceeding to live execution. Live execution only runs actions that were explicitly approved, and it verifies the result, rolling back on failure.

After a successful run, the agent enters a learn cycle that persists the DAG and any new skills, storing them in a file-based DAG library for the web UI. In the future, eligible successful workflows can be recalled and adapted to similar goals, generalizing the workflow rather than replaying it blindly, which reduces repeated planning work and token usage over time. The supporting stack includes local Llama 3.2 for lightweight front-end chat, a Clef 9B decision model for routing, Google EmbeddingGemma 2 with SQLite-FAISS or Qdrant for memory and RAG, and Meta models for reasoning, image generation, speech transcription, and segmentation. All components run locally or in the configured sandbox and Modal hosting, with keys kept outside the repository, keeping the agent's data on the user's machine.