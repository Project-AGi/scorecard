# Architecture

## Diagram

flowchart TD
    Start(User Goal) --> system_main[system/main.py]
    system_main --> goal_runner[agentic/loop.py (GoalRunner)]
    goal_runner --> ask_mode{Ask Mode?}
    ask_mode -->|Yes| interview[agentic/interview.py]
    ask_mode -->|No| planning[agentic/planning.py]
    interview --> spec[agentic/spec.py (Spec)]
    spec --> logging[agentic/sandbox.py] 
    planning --> create_dag[agentic/dag.py (DAG)]
    create_dag --> execute[agentic/dag_executor.py]
    execute --> run_sandbox[capabilities/sandbox.py]
    run_sandbox --> verify[agentic/verify.py]
    verify --> check_view{Passes?}
    check_view -->|No| retry[agentic/dag_executor.py]
    check_view -->|Yes| approval[interface/approval.py]
    approval --> decide{User Approve?}
    decide -->|No| end[Goal End]
    decide -->|Yes| plan_run[agentic/plan_run.py]
    plan_run --> memory[system/memory/memory.py]
    plan_run --> end
    retry --> run_sandbox

## How it works

Aidon functions as a goal-execution agent orchestrated primarily by the `GoalRunner` class in `agentic/loop.py`. The process begins when a user issues a goal through `system/main.py`, which initializes the runner alongside essential services like the `ModelClient` and `Sandbox`. The architecture strictly prioritizes safety and verifiability, meaning every substantial action is confined within `capabilities/sandbox.py` to isolate execution risks.

The workflow is linearly structured but iterative. First, Aidon determines if it is in Ask mode. If so, `agentic/interview.py` guides the user to a Verified Spec in `agentic/spec.py`. Otherwise, `agentic/planning.py` directs the construction of a directed acyclic graph (DAG) via `agentic/dag.py`. This DAG represents the workflow steps and their dependencies.

The graph is then executed by `agentic/dag_executor.py`. Each node often triggers a sandbox run where code is tested. `agentic/verify.py` is responsible for checking that deliverables meet acceptance criteria. If a step fails verification, the flow loops back to the `DAGExecutor` for a repair attempt, ensuring at most three repair iterations before stalling. Once sandbox steps pass, the agent reaches `interface/approval.py`, presenting a decision card to the human owner. Only upon human approval does `agentic/plan_run.py` initiate the Live phase or store the workflow in `system/memory/memory.py` for future learning and recall.