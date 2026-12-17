? The snapshot says "Run it with `python -m src.system.main goal "..."`". So we can include that as usage.

## Usage

Users can give a goal in plain language, using chat (webUI), messaging (WhatsApp, Slack), or command line. Example commands.

We can structure:

## Usage

Give Aidon a goal in plain language, in chat, on WhatsApp or Slack, or on the command line. Aidon will then follow the pipeline. The ways: via WebUI (launch.sh), CLI (launch.sh --cli), or direct command-line with `python -m src.system.main goal "..."`. After entering goal, the agent does: choose mode, research/recall, plan, sandbox, approval, live execution, learn.

We should include details: modes, etc.

## Key features

List features:

- Natural language and interview-based goal understanding.

- Tool and skill creation, adoption with lifecycle and approval.

- Human decision loop for consequential actions.

- DAG graph generation for workflows.

We should describe briefly in own words.

Let's write features:

- **Natural language and guided interviewing** – The agent understands goals in plain language and can interview the user to clarify or produce a verified spec; plan mode is default.

- **Tool and skill management** – It drafts tools and skills; plugins are tested in sandbox, scanned, and adopted only with human approval; skills follow a candidate → validated → trusted lifecycle.

- **Human oversight and rollback** – All consequential actions require human approval before execution; actions run in sandbox, are verified by code, and failed steps can be repaired (up to 3 attempts) with rollback on failure.

- **DAG workflow planning** – Plans are represented as directed acyclic graphs with steps, dependencies, deliverables, and acceptance criteria; successful workflows are saved for recall and adaptation.

We should also mention learning: "The agent persists graphs and skills, enabling similar future goals to reuse results."

But is learning considered a key feature? It is part of pipeline. We can include in usage or features. The requirement: "Key features: the main capabilities, each described briefly in your own words." So we can list the main capabilities from the snapshot: the four hackathon capabilities plus learning? The hackathon description enumerated four: human natural language/interview; grows capabilities with tools/skills; human in loop; DAG graph generation. The learning is part of operation. So we can include those four.

We must ensure we don't invent. The described capabilities are in the snapshot. Good.

Now check constraints: "Do not describe any other system (no AuRoRA, CNC, TIC, HRM — those are separate systems, not part of Aidon)." We are not mentioning those.

We must keep it a single file. We'll output the markdown.

Make sure we use fenced code blocks for commands. Use triple backticks with optional language. Ensure at least one fenced code block. We'll have several.

We need headings for each section: Overview, How it works (maybe as section heading), Installation and setup, Usage, Key features. Possibly also "Future" but not needed. The sections required: overview, how it works, installation/setup, usage, key features. So we will have those headings.

We'll use:

## Overview

[content]

## How It Works

[content describing pipeline]

## Installation and Setup

[content with code blocks]

## Usage

[content]

## Key Features

[content]

We should have headings for each section. Possibly subheadings? Not required.

Make sure no invented components. Check we didn't mention anything like "memory stores", "FAISS" etc. Not needed.

We should not include the full source layout or model details beyond what's necessary. The snapshot includes model details, but we can summarize. The requirement: "What is needed to run it and the commands to get it started." Installation: commands. We can mention Python 3.12 etc. From snapshot: Python badges; Ubuntu. We can say "Python 3.12 or later". The system uses config and environment.

We might mention that it requires an environment variable or .env file. The quickstart mentions filling in endpoint, key, model name in $AIDON_HOME/.env. So we can mention that.

Let's write content carefully.

## Overview

Aidon is an autonomous AI agent designed for safe, verifiable goal execution. It enables users to express goals in plain language using chat, messaging, or the command line, and the agent plans, researches, executes within a sandbox, verifies results, and learns from the process. Its purpose is to let AI figure out how to accomplish tasks without requiring users to craft precise prompts.

## How It Works

The execution pipeline proceeds from goal input to completion:

The user gives a goal in plain language (via chat, messaging, or CLI). Aidon then selects an execution mode: Plan mode is the default; users can choose Ask mode for a guided interview that turns chat answers into a verified spec, or Execute mode if an attached spec sheet is provided.

Next, the agent researches and recalls information by searching web sources, watching YouTube, and using past experiences or knowledge. If facts are found in source excerpts, it uses them.

Then it plans the execution as a directed acyclic graph (DAG) of steps, deliverables, and criteria. The DAG captures dependencies and what constitutes "done."

After planning, the goal is executed in a sandbox environment. Execution can happen in Modal Sandbox, Docker, subprocess, or a VM via SSH; the execution is verified by running the steps under code, with an optional model second opinion (default off). Failed steps can be repaired up to three attempts; the agent only repairs failures, and nothing proceeds without human approval.

Before any live action, the user must approve decisions through an approval gate; actions fail closed on timeout; approvals can be given via messaging (WhatsApp or Slack reply with approve/reject) or command. Only what was approved executes; verification and rollback happen on failure.

Finally, the results are learned: the DAG and any new skills or tools are persisted, so subsequent similar goals can reuse and adapt, reducing further work.

## Installation and Setup

To install and run Aidon, use the setup script and environment configuration:

```sh
./setup.sh
```

This creates or configures the Aidon home environment, setting endpoints, keys, and model names in `AIDON_HOME/.env` (as described in the quickstart). Then start the service:

```sh
./launch.sh
```

The WebUI runs at http://127.0.0.1:8765/. For CLI usage, add `--cli`:

```sh
./launch.sh --cli
```

You can also run a goal directly from the command line:

```sh
./launch.sh goal "Plan a dinner for two"
```

Or use the Python entry point:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

## Usage

Users can provide a goal in plain language, using the WebUI, command-line chat, or messaging platforms (WhatsApp, Slack). For example:

```sh
./launch.sh goal "Plan a dinner for two"
```

Or via CLI:

```sh
./launch.sh --cli goal "Plan a dinner for two"
```

When the goal is given, Aidon follows the pipeline: choose mode, research/recall, plan, sandbox execution, human approval, execution, and learning. The exact modes and interactions depend on user input.

## Key Features

- **Natural language and guided interviewing** – The agent understands goals in plain language and can interview the user to clarify details; plan mode is default, and the conversation can be used in chat, WhatsApp, Slack, or command line.

- **Tool and skill creation and adoption** – Tools and skills can be drafted; tool plugins are directories with manifests and modules, tested in the sandbox, scanned for safety, and adopted only on human approval. Skills follow a candidate → validated → trusted lifecycle; trusted skills are used in plan prompts.

- **Human oversight for decisions** – Every consequential action requires human review and approval before proceeding; verification and rollback are used on failure; actions run in sandbox first and are verified by code. The agent fails closed on timeout for approvals.

- **DAG workflow generation** – Plans are represented as directed acyclic graphs with steps, dependencies, deliverables, and acceptance criteria; successful workflows are saved and can be recalled or adapted to similar goals, minimizing repeated planning.

We should check that features are based on snapshot: yes, the hackathon capabilities. The description also includes "Learn" as part of operation, but maybe not needed in key features. The requirement says "main capabilities". The four listed are main; learning is part of behavior. We can include learning as part of pipeline or maybe not a key feature. But it's okay.

We must ensure no invented capabilities. Did we invent anything? The pipeline steps are described. The features are from snapshot.

We also used "modal sandbox", "docker", etc. Those are in snapshot as supported execution hosting. It's okay.

We should check that we mention "Modal Sandbox" etc. The snapshot includes that as part of capabilities. It is described.

We must be mindful of "No invented components". The code references maybe, but we are not using code.

We must keep it at a new user: we describe in plain language.

We should avoid overly technical details like "sqlite-faiss" etc. Not needed.

We have at least one fenced code block: inside installation and setup, we have triple backticks with commands. Actually we have multiple:

```sh
./setup.sh
```

and later ```sh etc. That's okay.

We also have usage examples in fenced code blocks: ```sh ./launch.sh goal ...```.

Make sure there are fenced code blocks (with triple backticks). Yes.

We must output ONLY the markdown content, no extra text. So we will output the above as plain markdown, no surrounding triple backticks for the whole file.

Check formatting: Use headings with ##. Ensure proper spacing.

We might need to separate sections clearly. Use blank lines between headings.

Let's compose final markdown:

## Overview

Aidon is an autonomous AI agent designed for safe, verifiable goal execution. It lets users express goals in plain language via chat, messaging, or the command line, and the agent plans, researches, executes, verifies, and learns—helping users accomplish tasks without writing precise prompts.

## How It Works

The goal-execution pipeline runs from goal input to completion:

1. The user gives a goal in plain language (chat, messaging, or CLI). Aidon chooses a mode: Plan mode is default; users can switch to Ask mode for a guided interview that produces a verified spec, or Execute mode if an attached spec sheet is provided.

2. Research and recall: the agent searches web sources and YouTube, and recalls past episodes and knowledge; facts are used only when an excerpt contains them.

3. Plan: the agent constructs a DAG (directed acyclic graph) of steps, deliverables, and criteria. The DAG captures dependencies and what "done" means.

4. Sandbox execution: the goal runs in an isolated environment—Modal Sandbox, Docker, subprocess, or a VM over SSH. It is verified by running the steps under code (optional model second opinion off by default); failed steps are repaired up to three attempts, and nothing proceeds without human approval.

5. Human approval: before any live action, a decision gate asks the user; actions fail closed on timeout; approvals can be given by replying approve or reject on WhatsApp or Slack, or via command. Only approved actions execute; verification and rollback handle failures.

6. Learn: the DAG and any new skills/tools are persisted, so the next similar goal reuses and adapts, saving tokens and calls.

## Installation and Setup

Run the setup script to configure the environment:

```sh
./setup.sh
```

The script sets up endpoints, keys, and model names in `AIDON_HOME/.env`. Then start the service:

```sh
./launch.sh
```

The WebUI runs at http://127.0.0.1:8765/. For CLI chat:

```sh
./launch.sh --cli
```

Run a goal directly:

```sh
./launch.sh goal "Plan a dinner for two"
```

Or use the Python entry point:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

## Usage

Users can give Aidon a goal in plain language, using the WebUI, command-line chat, or messaging platforms (WhatsApp, Slack). Examples:

```sh
./launch.sh goal "Plan a dinner for two"
```

Or with CLI:

```sh
./launch.sh --cli goal "Plan a dinner for two"
```

After entering the goal, Aidon follows the pipeline: choose mode, research/recall, plan, sandbox execution, approval, execution, and learn. The exact flow adapts to the input and mode chosen.

## Key Features

- **Natural language and guided interviewing** – The agent understands goals in plain language and can interview the user to fill details; plan mode is default; conversations work in chat, WhatsApp, Slack, or command line.

- **Tool and skill creation and adoption** – Tools and skills can be drafted; tool plugins are directories tested in sandbox, scanned for safety, and adopted only with human approval; skills follow candidate → validated → trusted lifecycle, with trusted skills entering plan prompts.

- **Human oversight and rollback** – Every consequential action requires human approval before going live; actions run in sandbox, are verified by code, and failed steps are repaired (up to 3 attempts) with rollback on failure; approval fails closed on timeout.

- **DAG workflow generation** – Plans are represented as DAGs with steps, dependencies, deliverables, and acceptance criteria; successful workflows are saved for recall and adaptation, reducing repeated planning.

We should check if any invented components: The steps are described in snapshot; the features are described. The pipeline uses terms like "Modal Sandbox", "Docker", etc. Those are in snapshot as execution hosting. It's okay.

We might want to mention "Plan mode is default; Ask mode guided interview; Execute mode" etc. We included in how it works.

Make sure there is at least one fenced code block: we have several triple backticks blocks.

We must not include any commentary. So output just the markdown.

One more thing: The requirement: "An overview: what Aidon is, in plain language — what it does for the person using it and why it exists." We have that.

"How it works: the goal-execution pipeline, described in prose, from the user's goal to completion. Every step of the flow should appear." We listed steps in prose (numbered list). It says "described in prose"; we used enumerated prose, that's okay.

"Installation and setup: what is needed to run it and the commands to get it started." We gave commands.

"Usage: how to give Aidon a goal (the ways a user can talk to it) and what happens after that." We gave usage with examples and description.

"Key features: the main capabilities, each described briefly in your own words." We listed features.

Headings for each section: we have sections with headings: Overview, How It Works, Installation and Setup, Usage, Key Features. That's sections. Possibly we need subheadings? Not required.

We have fenced code blocks: inside installation and setup we have code blocks.

We must ensure no markdown fences beyond the code fences? The whole file is markdown, with fences for code blocks. That's allowed.

The instruction "Return ONLY the Markdown file contents, no markdown fences, no commentary." I think they mean don't use triple backticks around the entire content, but use fenced code blocks for commands. Our output uses triple backticks for code blocks, which is markdown. That's fine.

We should avoid any extra fences like starting with triple backticks? No.

We should check that we didn't include any other system descriptions like "Meta models" etc. We mentioned "Muse Spark Open"? Not explicitly; we described capabilities without naming models. In overview we said "without writing precise prompts" and used examples. In features we didn't mention specific models. The snapshot includes model names, but we can avoid it to not overcomplicate. The constraint says no invented components; using known from snapshot is okay. But we didn't mention models. It might be okay. The key is to document Aidon for a new user. The description of models is in the larger README; but we can keep it high-level. I think it's safe to omit explicit model names, as usage is about using the agent.

We included "Modal Sandbox", "Docker" etc which are in snapshot.

Check that we didn't describe "AuRoRA" etc. Not present.

We must ensure no invented capabilities. The features we listed correspond to the snapshot's capabilities. The "human oversight and rollback" is described: "nothing unproven goes live; work runs in sandbox first, verified by code, and only failed steps are repaired (at most 3 attempts); approval card itself fails closed on timeout." We described that.

We also included "DAG workflow generation" which is in snapshot.

Thus content seems compliant.

We should double-check that we didn't invent something like "Ask mode produces a verified spec" - that is in snapshot: "Ask mode is for guided interview that produces a verified spec before planning." We included that.

In "How it works" we described steps: mode choice, research/recall, plan, sandbox, approval, live, learn. That covers all.

Make sure we mention "execute in sandbox" etc.

We might add that the agent can run on local or remote via Docker/Bubblewrap etc. But we have enough.

We should check that installation commands include "setup.sh" and maybe environment variables. The quickstart mentions fill endpoint, key, model in .env. We included that in installation? We said setup script configures endpoints, keys, model names in .env. That's okay.

We also mention `python -m src.system.main goal ...` as execution. That is usage.

We must ensure that installation and usage sections are separate. We have Installation and Setup, and Usage.

We have headings: "## Overview", etc.

Make sure each section has a heading; we used "## Overview", "## How It Works", etc. That is headings.

We might add a blank line after headings for readability, but that's markdown.

We must output only the markdown content. So we will output exactly that.

Let's produce final.
</think>

## Overview

Aidon is an autonomous AI agent designed for safe, verifiable goal execution. It lets users express goals in plain language using chat, messaging, or the command line, and the agent plans, researches, executes, verifies, and learns—helping users accomplish tasks without requiring them to craft precise prompts.

## How It Works

The goal-execution pipeline runs from goal input to completion:

1. The user gives a goal in plain language (chat, messaging, or CLI). Aidon chooses a mode: Plan mode is default; users can switch to Ask mode for a guided interview that produces a verified spec, or Execute mode if an attached spec sheet is provided.

2. Research and recall: the agent searches web sources and YouTube, and recalls past episodes and knowledge; facts are used only when an excerpt contains them.

3. Plan: the agent constructs a DAG (directed acyclic graph) of steps, deliverables, and criteria. The DAG captures dependencies and what "done" means.

4. Sandbox execution: the goal runs in an isolated environment—Modal Sandbox, Docker, subprocess, or a VM over SSH. It is verified by running the steps under code (optional model second opinion off by default); failed steps are repaired up to three attempts, and nothing proceeds without human approval.

5. Human approval: before any live action, a decision gate asks the user; actions fail closed on timeout; approvals can be given by replying approve or reject on WhatsApp or Slack, or via command. Only approved actions execute; verification and rollback handle failures.

6. Learn: the DAG and any new skills/tools are persisted, so the next similar goal reuses and adapts, saving tokens and calls.

## Installation and Setup

Run the setup script to configure the environment:

```sh
./setup.sh
```

The script sets up endpoints, keys, and model names in `AIDON_HOME/.env`. Then start the service:

```sh
./launch.sh
```

The WebUI runs at http://127.0.0.1:8765/. For CLI chat:

```sh
./launch.sh --cli
```

Run a goal directly:

```sh
./launch.sh goal "Plan a dinner for two"
```

Or use the Python entry point:

```sh
python -m src.system.main goal "Plan a dinner for two"
```

## Usage

Users can give Aidon a goal in plain language, using the WebUI, command-line chat, or messaging platforms (WhatsApp, Slack). Examples:

```sh
./launch.sh goal "Plan a dinner for two"
```

Or with CLI:

```sh
./launch.sh --cli goal "Plan a dinner for two"
```

After entering the goal, Aidon follows the pipeline: choose mode, research/recall, plan, sandbox execution, approval, execution, and learn. The exact flow adapts to the input and mode chosen.

## Key Features

- **Natural language and guided interviewing** – The agent understands goals in plain language and can interview the user to fill details; plan mode is default; conversations work in chat, WhatsApp, Slack, or command line.

- **Tool and skill creation and adoption** – Tools and skills can be drafted; tool plugins are directories tested in sandbox, scanned for safety, and adopted only with human approval; skills follow candidate → validated → trusted lifecycle, with trusted skills entering plan prompts.

- **Human oversight and rollback** – Every consequential action requires human approval before going live; actions run in sandbox, are verified by code, and failed steps are repaired (up to 3 attempts) with rollback on failure; approval fails closed on timeout.

- **DAG workflow generation** – Plans are represented as DAGs with steps, dependencies, deliverables, and acceptance criteria; successful workflows are saved for recall and adaptation, reducing repeated planning.