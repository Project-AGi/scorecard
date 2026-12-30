# Architecture

Aidon is a single-process agent whose job is to take one goal in plain language and carry it through to a verified, human-approved result. The architecture is a pipeline with three loops in it: an interview loop that turns vague intent into a verified spec, a repair loop that retries only the failed steps of a plan, and a learning loop that writes the finished workflow back to memory so the next similar goal can be adapted instead of re-planned.

## Diagram

```mermaid
flowchart TD
    U["User goal: chat, WhatsApp, Slack, or CLI"] --> MAIN["src/system/main.py - main(argv)"]
    MAIN --> CFG["src/system/config.py - Config.load"]
    MAIN --> RT["src/system/runtime.py - _make_memory, _make_governor, _run_sandbox, _cli_gate"]
    RT --> MEM["src/memory/memory.py - Memory"]
    MEM --> STORE["src/memory/stores.py - make_store"]
    RT --> GOV["src/agentic/governor.py - Governor.check / record"]
    MAIN --> MODE{"Mode: Plan, Ask, or Execute"}
    MODE -->|"Ask"| IV["src/agentic/interview.py - InterviewRunner.start_from_message"]
    IV --> SPEC["src/agentic/spec.py - Spec.verify / parse_spec_sheet"]
    SPEC --> OKSPEC{"Spec verified?"}
    OKSPEC -->|"no - ask again"| IV
    OKSPEC -->|"yes"| RUN
    MODE -->|"Execute"| RUN["src/agentic/loop.py - GoalRunner.run"]
    MODE -->|"Plan - default"| RUN
    GOV --> RUN
    RUN --> RECALL["src/memory/memory.py - Memory.recall_both / conversation_context"]
    RECALL --> ADAPT["src/agentic/adapt.py - adapt_experience"]
    ADAPT --> PLAN["src/agentic/planning.py - PlanningMixin._plan"]
    PLAN --> RESEARCH["src/agentic/research.py - Researcher.research"]
    RESEARCH --> REPLAN{"Research forces a replan?"}
    REPLAN -->|"yes"| PLAN
    REPLAN -->|"no"| DAG["src/agentic/dag.py - DAG / DAGNode"]
    DAG --> EXEC["src/agentic/plan_run.py - PlanRunMixin._execute_plan"]
    EXEC --> DAGEX["src/agentic/dag_executor.py - DAGExecutor.execute / resume"]
    DAGEX --> SANDBOX["src/capabilities/sandbox.py - Sandbox.run"]
    SANDBOX --> TOOLS["src/capabilities/tools.py - ToolRegistry.call"]
    TOOLS --> NEED{"Capability missing?"}
    NEED -->|"yes"| PLUG["src/capabilities/plugins.py - PluginRegistry.adopt"]
    PLUG --> SCAN["src/capabilities/plugins.py - preflight_plugin / scan_plugin"]
    SCAN --> APPROVEP{"Human approves the plugin?"}
    APPROVEP -->|"yes"| COMMIT["src/capabilities/plugins.py - commit_plugin"]
    COMMIT --> TOOLS
    APPROVEP -->|"no"| TOOLS
    NEED -->|"no"| VERIFY["src/agentic/verify.py - verify_plan"]
    VERIFY --> OPTV{"Critic or model verifier wanted?"}
    OPTV -->|"yes"| CRITIC["src/agentic/critic.py - critic"]
    CRITIC --> OKSTEP
    OPTV -->|"no"| OKSTEP{"All steps verified?"}
    OKSTEP -->|"failed step"| RETRY["src/agentic/run_types.py - MAX_ATTEMPTS / MAX_PLAN_REPAIRS"]
    RETRY --> SANDBOX
    OKSTEP -->|"all ok"| GATE["src/interface/approval.py - ApprovalGate.ask"]
    GATE --> DEC{"Decision"}
    DEC -->|"reject - fail closed on timeout"| FIN
    DEC -->|"approve"| LIVE["Live execution of approved actions only"]
    LIVE --> VERIFYLIVE["src/agentic/verify.py - verify_plan"]
    VERIFYLIVE --> OKLIVE{"Verified?"}
    OKLIVE -->|"no"| ROLLBACK["Rollback"]
    ROLLBACK --> FIN
    OKLIVE -->|"yes"| LEARN["src/agentic/dag_store.py - DagStore.learn"]
    LEARN --> MEMWRITE["src/memory/memory.py - Memory.record_episodic / promote_to_ltm"]
    MEMWRITE --> LC["src/agentic/learn_cycle.py - run_learn_cycle"]
    RUN --> TRACE["src/agentic/trace.py - trace"]
    TRACE --> FIN["src/agentic/run_finalization.py - RunFinalizationMixin"]
    FIN --> REPORT["src/interface/report.py - report"]
```

## How it works

Everything starts in `src/system/main.py`, which parses arguments, loads `Config`, and builds the runtime objects through `src/system/runtime.py`: the memory store, the governor, the sandbox, and the approval gate. The mode decision is the first branch. Plan mode is the default and goes straight to `GoalRunner.run`. Ask mode runs `InterviewRunner`, which asks questions in chat until `Spec.verify` accepts the specification, and loops back to the interview whenever the spec is still incomplete. An attached spec sheet can be parsed instead of interviewed, and Execute mode skips planning entirely.

Inside the goal loop, Aidon recalls past episodes and knowledge from `src/memory/memory.py`, adapts any recalled workflow with `src/agentic/adapt.py`, and then builds a plan through `PlanningMixin._plan`. The plan is a DAG of steps with dependencies, deliverables, and acceptance criteria, not a loose list. Research runs against real sources, and if the findings contradict the plan, the flow loops back to planning rather than executing a stale plan.

Execution happens in the sandbox via `Sandbox.run` and `ToolRegistry.call`, which are the only tools the loop executes directly. Missing capabilities can be drafted, scanned, and adopted through `PluginRegistry`, but only after a human approves them. Verification is by code in `src/agentic/verify.py`, with an optional critic or model second opinion that is off by default. Failed steps are repaired and retried up to the attempt caps in `run_types.py`, which is the repair cycle.

Only after every step verifies does the run reach `ApprovalGate.ask`, one decision card before any live action, failing closed on timeout. Approved actions run live, are verified again, and roll back on failure. Finally the DAG is persisted with `DagStore.learn`, the episode is written to memory, and the idle learn cycle can consolidate the skill library, so the next similar goal reuses and adapts instead of starting over.