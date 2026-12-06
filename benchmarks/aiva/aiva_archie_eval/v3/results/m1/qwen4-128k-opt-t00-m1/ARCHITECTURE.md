# Architecture

Aidon runs a single goal from plain language to a verified, approved result. The path is short and mostly linear, with three loops: the interview loop that keeps asking until the spec verifies, the plan-repair loop that re-plans while repairs remain, and the step-attempt loop that retries only failed steps up to `MAX_ATTEMPTS`. Everything else is scaffolding built once at startup and handed to the run.

## Diagram

```mermaid
flowchart TD
    USER["User goal in chat, WhatsApp, Slack, or CLI"] --> MAIN["src/system/main.py - main"]
    MAIN --> PARSER["src/system/cli_parser.py - build_parser"]
    MAIN --> WEBUI["src/system/cli_webui.py - run_webui"]
    MAIN --> CFG["src/system/config.py - Config.load"]
    MAIN --> RT["src/system/runtime.py - _make_memory, _make_governor, _cli_gate, _run_sandbox, _make_web_researcher"]
    RT --> MEM["src/memory/memory.py - Memory"]
    MEM --> STORES["src/memory/stores.py - make_store, SQLite+FAISS or Qdrant"]
    MEM --> EMB["src/memory/embedder.py - Embedder"]
    RT --> GOV["src/agentic/governor.py - Governor.check and record"]
    RT --> GATE["src/interface/approval.py - ApprovalGate"]
    RT --> SBX["src/capabilities/sandbox.py - Sandbox"]
    MAIN --> CLIENT["src/system/model_client.py - MetaModelAPIClient.client_for_config"]
    MAIN --> RUNNER["src/agentic/loop.py - GoalRunner"]
    CLIENT --> RUNNER
    MEM --> RUNNER
    GATE --> RUNNER
    SBX --> RUNNER
    RUNNER --> MODE{"Mode chosen for the goal"}
    MODE -->|"Ask"| IV["src/agentic/interview.py - InterviewRunner.start_from_message"]
    MODE -->|"attached spec sheet"| LOAD["src/agentic/interview.py - InterviewRunner.load_attached_spec"]
    IV --> SPEC["src/agentic/spec.py - Spec.verify"]
    LOAD --> SPEC
    SPEC --> SPECOK{"Spec verified"}
    SPECOK -->|"no, keep interviewing"| IV
    SPECOK -->|"yes"| RECALL
    MODE -->|"Plan, the default"| RECALL
    MODE -->|"Execute"| EXEC
    RECALL["src/agentic/planning.py - PlanningMixin._memory_context"] --> RECALLMEM["src/memory/memory.py - Memory.recall_both"]
    RECALL --> PLAN["src/agentic/planning.py - PlanningMixin._plan"]
    PLAN --> RESEARCH["src/agentic/planning.py - PlanningMixin._research_and_replan"]
    RESEARCH --> RES["src/agentic/research.py - Researcher.research"]
    RES --> REPORT["src/agentic/research.py - ResearchReport"]
    REPORT --> VALID["src/agentic/dag.py - DAG.validate"]
    VALID --> VALIDOK{"DAG valid"}
    VALIDOK -->|"no"| REPAIR{"Plan repairs left, MAX_PLAN_REPAIRS"}
    REPAIR -->|"yes"| PLAN
    REPAIR -->|"no"| FAIL["RunReport failure"]
    VALIDOK -->|"yes"| STEPS["src/agentic/dag.py - DAG.to_plan_steps"]
    STEPS --> EXEC["src/agentic/plan_run.py - PlanRunMixin._execute_plan"]
    EXEC --> DISPATCH["src/agentic/tool_dispatch.py - ToolDispatchMixin"]
    DISPATCH --> TOOLS["src/capabilities/tools.py - ToolRegistry.call"]
    DISPATCH --> PLUGINS["src/capabilities/plugins.py - PluginRegistry.call"]
    TOOLS --> SBX
    PLUGINS --> SBX
    SBX --> RESULT["src/capabilities/sandbox.py - SandboxResult"]
    RESULT --> ATTEMPT{"Step passed and attempts left, MAX_ATTEMPTS"}
    ATTEMPT -->|"failed step, retry"| EXEC
    ATTEMPT -->|"attempts exhausted"| FAIL
    ATTEMPT -->|"all steps done"| VERIFY["src/agentic/verify.py - verify_plan"]
    VERIFY --> CRIT{"Every criterion met"}
    CRIT -->|"no"| EXEC
    CRIT -->|"yes"| APPROVE["src/interface/approval.py - ApprovalGate.ask"]
    APPROVE --> DECISION{"Decision"}
    DECISION -->|"reject or timeout, fail closed"| STOP["Run stops, nothing goes live"]
    DECISION -->|"approve"| LIVE["GoalRunner live execution of approved actions only"]
    LIVE --> LIVEVERIFY["src/agentic/verify.py - verify_plan"]
    LIVEVERIFY --> LIVEOK{"Live verification passed"}
    LIVEOK -->|"no"| ROLLBACK["Rollback the live action"]
    ROLLBACK --> FAIL
    LIVEOK -->|"yes"| LEARN["src/agentic/run_finalization.py - RunFinalizationMixin"]
    LEARN --> DAGSTORE["src/agentic/dag_store.py - DagStore.learn"]
    LEARN --> MEMREC["src/memory/memory.py - Memory.record_episodic"]
    LEARN --> SKILL["src/capabilities/skill_lifecycle.py - LifecycleStore.record_success"]
    DAGSTORE --> LEARNED["Saved DAG available to recall and adapt"]
    LEARNED --> ADAPT["src/agentic/adapt.py - adapt_experience"]
    ADAPT --> PLAN
```

## How it works

Startup is concentrated in `src/system/main.py`. It parses arguments with `cli_parser.build_parser`, optionally hands off to `cli_webui.run_webui`, and otherwise builds the run: `Config.load` supplies settings, `runtime.py` constructs the `Memory` (backed by `stores.make_store`, SQLite+FAISS or Qdrant, with `embedder.Embedder` producing vectors), a `Governor` for file-based caps on calls, tokens, and learns, an `ApprovalGate` via `_cli_gate`, and a `Sandbox` via `_run_sandbox`. `model_client.MetaModelAPIClient.client_for_config` yields the model client. All of these are passed into `GoalRunner`.

`GoalRunner.run` then branches on mode. Ask mode runs `InterviewRunner.start_from_message` until `Spec.verify` passes, looping back for more questions; an attached spec sheet enters through `load_attached_spec`. Plan mode is the default and goes straight to planning; Execute mode runs through.

Planning mixes recall and research. `PlanningMixin._memory_context` pulls past episodes and knowledge through `Memory.recall_both`, `_plan` builds the plan, and `_research_and_replan` grounds it with `Researcher.research`, producing a `ResearchReport`. The result is validated as a DAG (`DAG.validate`); invalid plans re-enter `_plan` while `MAX_PLAN_REPAIRS` allows.

Execution goes through `PlanRunMixin._execute_plan` and `ToolDispatchMixin` into `ToolRegistry.call` or `PluginRegistry.call`, both of which run commands in the `Sandbox` and return a `SandboxResult`. Only failed steps are retried, up to `MAX_ATTEMPTS`. When steps finish, `verify_plan` checks deliverables and criteria by code; unmet criteria send the run back to execution.

Nothing consequential happens without a human. `ApprovalGate.ask` presents one decision card and fails closed on timeout or rejection. On approval, only the approved actions run live, are verified again with `verify_plan`, and roll back if verification fails.

Finally, `RunFinalizationMixin` learns: `DagStore.learn` saves the DAG for later recall, `Memory.record_episodic` stores the episode, and `LifecycleStore.record_success` advances the skill. A saved DAG can be adapted to a similar new goal by `adapt.adapt_experience`, which feeds a new plan. Alongside this path, `learn_cycle.run_learn_cycle` performs idle self-improvement over the skill library, gated by `LifecycleStore.governor_check`.