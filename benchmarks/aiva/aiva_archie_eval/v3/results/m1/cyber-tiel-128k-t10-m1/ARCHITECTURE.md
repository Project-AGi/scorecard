# Architecture

Aidon executes autonomously from a single user goal. The core is the goal loop (`loop.py`), whose `GoalRunner.run(goal, spec, research_report, live_actions)` orchestrates the phases; `main.py` is the CLI entry point that builds the runtime (config, model client, governor, lazy memory, sandbox, researcher, extra tools) and hands control to `GoalRunner`. The design enforces verification-by-code and a human decision card before anything goes live, and it recycles past DAG workflows and skills to save tokens over repeated goals.

The phases, in order: a mode is chosen; in Ask mode an `InterviewRunner` (`interview.py`) fills in missing details to produce a verified `Spec` (`spec.py`); otherwise the goal is researched and recalled; a Plan is built as a DAG; the DAG is executed in a sandbox with retry/repair; a single approval gate stands before live execution; approved actions run and verify/rollback; on success the workflow and skills are learned.

## Diagram

```mermaid
flowchart TD
    start(["Goal / CLI entry<br/>system.main.main"]) --> setup["Runtime construction helpers<br/>system.runtime"]
    setup --> build["GoalRunner<br/>agentic.loop GoalRunner.run"]

    mode{"Choose mode"}
    build --> mode

    mode -- "Exec directly" --> research
    mode -- "Guided interview" --> interview["InterviewRunner<br/>agentic.interview.start_from_message"]
    interview --> spec("Spec model + verify<br/>agentic.spec")
    spec --> research
    mode -- "Required spec sheet" --> loadspec["Agreed spec sheet<br/>agentic.spec.parse_spec_sheet"]
    loadspec --> research

    research["Research + recall"]
    research -->|sources| researcher["Researcher<br/>agentic.research.research"]
    research -->|recurrence| memory["Memory<br/>memory.memory.recall_both/remember"]

    research --> plan["Plan construction<br/>agentic.planning.PlanningMixin._plan"]
    plan --> plan_dag["DAG plan<br/>agentic.dag DAG"]
    plan_dag --> adapt{"Recall past workflows"}
    adapt -- "similar goal" --&gt; adapt_use["Adapt old workflow<br/>agentic.adapt.adapt_experience"]
    adapt_use --&gt; plan_dag

    plan_dag ----&gt; verify_plan("Plan verifier / criteria<br/>agentic.verify.verify_plan")
    verify_plan ----&gt; repair{"Failed steps?</br/>limiat MAX_ATTEMPTS"}
    verify_plan ----&gt; repair
    repair -- "try again" ----&gt; verify_plan

   repair ---&gt; executor{Execute DAG}
    executor ----&gt; dagexec["DAGExecutor<br/>agentic.dag_executor"]
    dagexec ---&gt; sandbox["Sandbox<br/>capabilities.sandbox"]
    dagexec ---&gt; tools["ToolRegistry / plugins/tools<br/>capabilities.tools + capabilities.plugins"]
    executor ---&gt; coordinator["Plan execution coordinator<br/>agentic.plan_run._execute_plan"]

    coordinator ---&gt; approve{"One approval card"}
    approve ---&gt; gate["ApprovalGate<br/>interface.approval.ask"]
    gate ---&gt; decision{"Approve?"}
    decision -- "yes" ---&gt; live{"Live actions"}
    decision -- "no / timeout" ---&gt; dead["Fail closed"]
    live ---&gt; verifier{"Verify"}
    verifier ---&gt; cycle

    live ---&gt; learn["Learn / persist durable work<br/>agentic.run_finalization + learn_cycle"]
    cycle["Lean cycle (idle self-improvement)<br/>agentic.learn_cycle"] ---&gt; store["DAG + skill persistence<br/>agentic.dag_store.learn + capabilities.skill_lifecycle"]
    store ---&gt; mem2["State-and-episode memory<br/>memory.memory.record"]
    mem2 ---&gt; gov{"Governor caps<br/>agentic.governor"}
    gov ---&gt; end_end(["Done"])
```

## How it works

Execution begins at the CLI entry point, which assembles the runtime: configuration, the model-client abstraction (`model_client.py` provides a uniform `client.chat/response` interface over any model), a governor for caps, a lazily-constructed memory, a sandbox, and the researcher. Control then passes to `GoalRunner`. The first branch is mode selection. In Ask mode, `InterviewRunner` conducts a guided interview and produces a verified `Spec`; on a plan default or when a required spec sheet is supplied, the goal is directly researched.

In the research and recall phase, `Researcher` gathers sourced facts while `Memory` recouples episodic and knowledge context. That context feeds `PlanningMixin._plan`, which constructs the plan as a DAG step graph. When a similar goal exists, `adapt.adapt_experience` adapts it rather than replanning from scratch. The resulting DAG is checked by the verifier, executed in the sandbox by `DAGExecutor` (with crash-resume checkpoints) through a plan coordinator, using the sandbox and tool plugin system. Failed steps are repaired, up to an attempt cap.

Before anything confirms against the user, `ApprovalGate.ask` shows a single decision card that fails closed on timeout; on approval the corresponding actions go live and re-verify. On success, durable work persists: `dag_store` records the workflow, the skill lifecycle records the outcome, and the idle `learn_cycle` refines skills under the governor's caps, after which the memory records the episode for future reminders. This makes repeated goals cheaper by reusing and adapting prior planning and tool adoption.