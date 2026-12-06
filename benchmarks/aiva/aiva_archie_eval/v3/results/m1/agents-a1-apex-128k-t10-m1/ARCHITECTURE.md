# Architecture

## Diagram

```mermaid
flowchart TD
    Start([system/main.py]) --> loop[agentic/loop.py]
    
    subgraph Goal Processing [Input & Planning]
        loop --> interview{Ask Mode?}
        interview -->|Yes| interview_runner[src/agentic/interview.py]
        interview_runner --> spec[src/agentic/spec.py]
        interview -->|No| spec(spec)
        spec --> research[src/agentic/research.py]
        research --> plan[agentic/planning.py]
        plan --> dag[agentic/dag.py]
    end

    subgraph Execution [Sandbox & Logic]
        dag --> adapt[agentic/adapt.py]
        loop -=- adapt
        plan --> loop
        dag --> exec[agentic/dag_executor.py]
        exec --> sandbox[capabilities/sandbox.py]
    end

    subgraph Verification [Validation]
        sandbox --> verify[agentic/verify.py]
        verify --> valid{Verified?}
        valid -->|False| plan
        valid -->|True| approval[interface/approval.py]
    end

    subgraph Action [Live & Learning]
        approval --> execute{Approve?}
        execute -->|Yes| live[Live Execution]
        execute -->|No| end([Completed])
        live --> learning[/agentic/learn_cycle.py/]
        learning --> end
    end
    
    loop -.-> learning
    end -.-> loop
    
    style loop fill:#e1f5fe
    style sandbox fill:#f3e5f5
    style verify fill:#fff3e0
    style approval fill:#ffebee
```

## How it works

Aidon’s architecture is built around a centralized goal loop managed by `src/agentic/loop.py`. The system begins when the user specifies an objective, processed by the entry point in `system/main.py` and initially handled by `agentic/loop.py`. Depending on the requested mode, the agent either proceeds directly to or utilizes `agentic/interview.py` to refine the goal into a verified `agentic/spec.py` sheet. If an interview is used, it extracts the goal requirements formally.

The core reasoning engine then triggers `agentic/planning.py`, which synthesizes a Directed Acyclic Graph (DAG) using `agentic/dag.py`. This DAG structure ensures steps have defined dependencies and deliverables, rather than being a loose list of tasks. Before execution, the system may query `agentic/adapt.py` to recall and modify past successful workflows stored in `memory/memory.py` to save tokens and improve efficiency.

Execution happens inside `capabilities/sandbox.py`, where commands run in isolated environments (e.g., Docker, Bash, WebSandbox) to prevent code from affecting the host system. After running, `agentic/verify.py` checks the output against the original criteria to ensure the goal was truly met. If verification fails, the flow loops back to `agentic/planning.py` for repair, capped at a maximum number of attempts.

Human oversight is mandatory for live actions via `interface/approval.py`. The system pauses here, presenting a decision card until the user approves or rejects. If approved, the action proceeds; if rejected, the step fails. Finally, upon success, `agentic/learn_cycle.py` records the new workflow or updated skills, ensuring future goals benefit from the applied experience stored in the memory layer.