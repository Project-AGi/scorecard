# Architecture

## Diagram

```mermaid
flowchart TD
  U["User goal<br/>chat, WhatsApp, Slack, or CLI"] --> ENTRY["src/system/main.py<br/>main(argv)"]
  ENTRY --> RUN["src/agentic/loop.py<br/>GoalRunner.run(goal, spec, research_report, live_actions)"]
  RUN --> MODE{"Mode"}

  MODE -- "Ask" --> INTERVIEW["src/agentic/interview.py<br/>InterviewRunner.start_from_message()"]
  INTERVIEW --> SPEC["src/agentic/spec.py<br/>Spec verification and spec-sheet parsing"]
  SPEC --> SPECOK{"Spec verified?"}
  SPECOK -- "No: continue interview" --> INTERVIEW
  SPECOK -- "Yes" --> RESEARCH
  MODE -- "Attached spec" --> ATTACH["src/agentic/interview.py<br/>InterviewRunner.load_attached_spec()"]
  ATTACH --> SPECOK
  MODE -- "Plan (default) or Execute" --> RESEARCH

  RESEARCH["src/agentic/research.py<br/>Researcher.research() and Researcher.fetch()"] --> RECALL["src/memory/memory.py<br/>Memory.recall() and Memory.recall_both()"]
  RECALL --> PLAN["src/agentic/planning.py<br/>PlanningMixin._plan()"]
  PLAN --> D-AG{"DAG valid?"}
  D-AG -- "No: replan" --> PLAN
  D-AG -- "Yes" --> EXEC["src/agentic/plan_run.py<br/>PlanRunMixin._execute_plan(goal, plan)"]
  EXEC --> DAG["src/agentic/dag.py<br/>DAG.validate() and DAG.topological_order()"]
  DAG --> SANDBOX["Sandbox and sandbox tools<br/>src/capabilities/sandbox.py; src/capabilities/tools.py"]
  SANDBOX --> CHECK["src/agentic/verify.py<br/>verify_plan(workdir, deliverables, criteria)"]
  CHECK --> FAILED{"Step failed?"}
  FAILED -- "Yes; at most 3 attempts" --> REPAIR["src/agentic/loop.py<br/>GoalRunner repair and replan"]
  REPAIR --> SANDBOX
  FAILED -- "No" --> APPROVE["src/interface/approval.py<br/>ApprovalGate.ask(kind, title, body)"]
  APPROVE --> HUMAN{"Human decision"}
  HUMAN -- "Reject or timeout: fail closed" --> DONE["Run ends without live action"]
  HUMAN -- "Approve" --> LIVE["src/agentic/loop.py<br/>Approved live actions through GoalRunner.run"]
  LIVE --> LIVE_CHECK["src/agentic/verify.py<br/>Verify live deliverables and criteria"]
  LIVE_CHECK --> LIVE_FAILED{"Live failure?"}
  LIVE_FAILED -- "Yes" --> ROLLBACK["Rollback on failure"]
  ROLLBACK --> DONE
  LIVE_FAILED -- "No" --> LEARN["Learn: persist the DAG and new skills"]
  LEARN --> STORE["src/agentic/dag_store.py<br/>DagStore.save() and DagStore.learn()"]
  STORE --> DONE
  STORE --> AGAIN["Later similar goal"]
  AGAIN --> ADAPT["src/agentic/dag.py<br/>DAG.adapt_dag(experience, new_goal, client)"]
  ADAPT --> PLAN
```

## How it works

Aidon’s entry point is `src/system/main.py`. It loads configuration and constructs runtime dependencies, including the model client, memory, researcher, sandbox, approval gate, and governor, before invoking `GoalRunner` in `src/agentic/loop.py`. The runner’s `run()` signature accepts a goal together with an optional spec, research report, and live actions. The README describes three entry paths: Plan mode by default, Ask mode for a guided interview, and Execute mode for direct execution.

Ask mode uses `InterviewRunner` to gather missing details. `src/agentic/spec.py` supplies the `Spec` model, verification, Markdown sheet generation, and spec-sheet parsing. An attached spec sheet can also be loaded through `InterviewRunner.load_attached_spec()`. Thus, a verified specification can be produced before planning rather than requiring the user to write a programming-oriented prompt.

Planning can draw on two kinds of context. `Researcher` fetches URLs and researches claims, while `Memory` provides episodic and knowledge recall through `recall()` and `recall_both()`. `PlanningMixin._plan()` accepts memory context, research context, failure lessons, a spec, and skill text. The resulting workflow is represented by `DAG`, whose validation, topological ordering, modification, and conversion methods expose dependencies, deliverables, and acceptance criteria instead of treating the plan as an unordered tool list.

Execution is coordinated by `PlanRunMixin._execute_plan()`, with commands confined by `Sandbox` and invoked through `ToolRegistry`. `src/agentic/verify.py` checks deliverables and criteria against evidence. Failed steps are repaired rather than allowing the whole workflow to proceed blindly, with the documented limit of three attempts. `DAGExecutor` additionally provides checkpointed execution, parallel execution, and resume support, although the snapshot does not show that every run uses it.

Before a consequential live action, `ApprovalGate.ask()` presents the human decision. The approval card fails closed on timeout, and the README also permits approval or rejection through WhatsApp or Slack replies. Approved actions alone proceed live; they are verified, with rollback on failure. After an eligible successful run, `DagStore.save()` and `DagStore.learn()` persist the workflow. Later similar goals can recall and adapt that experience through `DAG.adapt_dag()` instead of repeating the same planning process unchanged.