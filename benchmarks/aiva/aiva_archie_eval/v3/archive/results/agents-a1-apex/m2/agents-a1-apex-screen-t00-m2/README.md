# 🤖 Aidon

**Autonomous AI agent for safe, verifiable goal execution.**

[![Repo](https://img.shields.io/badge/Repo-OppaAI%2FAidon-D9578C)](https://github.com/OppaAI/Aidon)
[![License](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
![Status](https://img.shields.io/badge/Status-experimental-orange.svg)
<img src="https://img.shields.io/badge/Start%20date-October%2026%2C%202026-E95420" alt="Start date: October 26, 2026">

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Ubuntu](https://img.shields.io/badge/Ubuntu-22.04-E95420?logo=ubuntu&logoColor=white)](https://ubuntu.com/)
[![NVIDIA](https://img.shields.io/badge/NVIDIA-accelerated-76B900?logo=nvidia&logoColor=white)](https://www.nvidia.com/)
[![Sandbox](https://img.shields.io/badge/Sandbox-Modal%20%7C%20Docker-2496ED?logo=docker&logoColor=white)](https://modal.com/products/sandboxes)
[![Docker](https://img.shields.io/badge/Docker-supported-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![Memory](https://img.shields.io/badge/Memory-SQLite%20%2B%20FAISS%20%E2%86%92%20Qdrant-8E75B2)](https://github.com/facebookresearch/faiss)

[![Baseten](https://img.shields.io/badge/Inference-Baseten-6366F1)](https://www.baseten.co/)
[![Modal](https://img.shields.io/badge/Cloud%20Compute-Modal-16A34A)](https://modal.com/)

[![Chat Model](https://img.shields.io/badge/Chat%20Model-Llama%203.2-0467DF?logo=meta&logoColor=white)](https://ai.meta.com/)
[![Agentic Model](https://img.shields.io/badge/Agentic%20Model-Muse%20Spark%20Open-0467DF?logo=meta&logoColor=white)](https://ai.meta.com/)
[![Image Model](https://img.shields.io/badge/Image%20Model-Muse%20Image%201.0-0467DF?logo=meta&logoColor=white)](https://ai.meta.com/)
[![ASR Model](https://img.shields.io/badge/ASR%20Model-Muse%20Voice%20Transcribe-0467DF?logo=meta&logoColor=white)](https://ai.meta.com/)
[![Segmentation Model](https://img.shields.io/badge/Segmentation%20Model-SAM-0467DF?logo=meta&logoColor=white)](https://ai.meta.com/)
[![TTS Provider](https://img.shields.io/badge/TTS%20Provider-Fish%20Audio-00A6A6)](https://fish.audio/)
[![Decision Model](https://img.shields.io/badge/Decision%20Model-Clef%209B-7C3AED)](https://modal.com/)
[![Embedding Model](https://img.shields.io/badge/Embedding%20Model-EmbeddingGemma%202-4285F4?logo=google&logoColor=white)](https://huggingface.co/google/embeddinggemma-2)

---

> # What this project wants to showcase for the Meta Global AI Developer Hackathon
>
> Built for the Meta Global AI Developer Hackathon (The entire codebase was made between October 26 – November 4, 2026).  
This project showcases four capabilities. Meta models power its main agentic reasoning and optional image and speech to text features, alongside the supporting models and services described below:
>
>- **Human Natural Language and Interview as source input** — Understands goals in plain natural language and can interview the user to fill in missing details, so people without programming or AI experience can drive an autonomous agent simply by talking to it. Plan mode is the default; users can choose Ask mode for a guided interview that produces a verified spec before planning. The same conversation works in chat, on WhatsApp or Slack, or on the command line.
>- **Grows its own capabilities with tools/skills creation** — drafting, sandbox-testing, and adopting tools and skills that plug into its agentic workflows, including niche ones tailored to a user's own task. A tool plugin is a directory with a manifest and module files: it is tested in the sandbox first, scanned for unsafe patterns, and adopted only on human approval, after which its tools are usable immediately in the current run and every later goal. Skills follow a candidate → validated → trusted lifecycle, and only trusted skills enter plan prompts.
>- **Keeps a human in the loop for decision** — every consequential action passes through human review and approval before it goes live, with verification and rollback on failure, so the agent's autonomy never outruns its owner's consent. Nothing unproven goes live: work runs in a sandbox first, is verified by code, and only failed steps are repaired (at most 3 attempts); the approval card itself fails closed on timeout, and approvals can also be given by replying approve or reject on WhatsApp or Slack.
>- **DAG graph generation of workflows after successful runs** — plans are represented as directed acyclic graphs of steps with