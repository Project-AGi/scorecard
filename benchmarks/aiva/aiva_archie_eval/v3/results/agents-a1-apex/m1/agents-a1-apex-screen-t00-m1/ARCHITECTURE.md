# Architecture

## Diagram

```mermaid
flowchart TD
    UserGoal[User Goal] --> Main[src/system/main.py]
    Main --> Runner[src/agentic/loop.py]
    Runner --> Mode{Mode Selection}
    Mode -->|Ask| Interview[src/agentic/interview.py]
    Interview --> Spec[src/agentic/spec.py]
    Spec --> Runner
    Mode -->|Plan| Planning[src/agentic/planning.py]
    Planning --> Research[src/agentic/research.py]
    Planning --> Memory[src/memory/memory.py]
    Planning --> DAG[src/agentic/dag.py]
    DAG --> Executor[src/agentic/dag_executor.py]
    Executor --> Sandbox[src/capabilities/sandbox.py]
    Sandbox --> Verify[src/agentic/verify.py]
    Verify --> Pass{Verification Pass?}
    Pass -->|No| Executor
    Pass -->|Yes| Approval[src/interface/approval.py]
    Approval --> Human{Human Approve?}
    Human -->|No| End[End]
    Human -->|Yes| Live[Live Execution]
    Live --> Learn[src/agentic/learn_cycle.py]
    Learn --> Store[src/agentic/dag_store.py]
    Store --> End
```

## How it works

Aidon operates as a goal-execution agent that bridges natural language input with safe, verifiable actions. The architecture centers on `src/agentic/loop.py`, which coordinates the entire lifecycle from receiving a goal to finalizing the run. Upon startup, `src/system/main.py` initializes the environment and hands control to the `GoalRunner`. The system first determines the operational mode. If the user selects Ask mode, `src/agentic/interview.py` conducts a guided interview to produce a verified specification in `src/agentic/spec.py`. In Plan mode, `src/agentic/planning.py` constructs a Directed Acyclic Graph (DAG) of steps, leveraging `src/agentic/research.py` for factual grounding and `src/memory/memory.py` for recalling past experiences.

Once the DAG is defined in `src/agentic/dag.py`, `src/agentic/dag_executor.py` drives the execution. It runs tasks within `src/capabilities/sandbox.py` to ensure isolation. Every step is validated by `src/agentic/verify.py`, which checks deliverables against acceptance criteria. Failed steps enter a repair loop, retrying up to three times before failing. Before any live action occurs, `src/interface/approval.py` presents a decision card to the human operator, ensuring a fail-closed safety model. If approved, the agent executes live actions. Finally, `src/agentic/learn_cycle.py` and `src/agentic/dag_store.py` persist the workflow and new skills, enabling the agent to adapt and reuse successful patterns for future goals. This design prioritizes safety through sandboxing, verification, and human oversight while maintaining autonomy in planning and execution.