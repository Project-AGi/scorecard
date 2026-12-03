# Aidon core structure (v1 snapshot — signatures, no bodies)


## src/system/main.py

_Command line for Aidon._

- from __future__ import annotations
- import json
- import os
- import re
- import sys
- import threading
- from datetime import datetime
- from pathlib import Path
- from config import Config
- from cli_parser import build_parser
- from cli_webui import run_webui
- from agentic.loop import GoalRunner, format_run_stats
- from model_client import FakeClient
- from capabilities.sandbox import Sandbox
- from goal_tools import _goal_extra_tools
- from runtime import _LazyMemory, _cli_gate, _make_governor, _make_memory, _make_web_researcher, _network_available, _run_sandbox, _run_workspace, _scheduled_gate, _startup_style, make_deep_researcher
- def main(argv)

## src/system/model_client.py

_Model client: one interface, any model behind it._

- from __future__ import annotations
- import http.client
- import io
- import json
- import ssl
- import threading
- import uuid
- import urllib.error
- import urllib.parse
- import urllib.request
- from dataclasses import dataclass, field
- from typing import Any

### class _KeepAlive
- def __init__(self)
- def _conns(self)
- def get(self, origin, timeout)
- def drop(self, origin)
- def _origin(url)
- def _post(url, body, headers, timeout)
- def _release(resp, origin)
- def _read_json(resp, origin, url)

### class Message

### class ToolCall

### class ChatResponse
- def parse_native_tool_calls(message)
- def parse_openai_tool_calls(message)
- def estimate_tokens(text)
- def image_message(text, images)
- def image_file_message(text, paths)

### class ModelClient
- def chat(self, messages, sampling)
- def chat_stream(self, messages, sampling)
- def chat_response(self, messages, sampling, tools)

### class FakeClient
- def __init__(self, reply)
- def chat(self, messages, sampling)

### class HttpModelClient
- def __init__(self, api_base, api_key, model, timeout)
- def _payload(self, messages, sampling, tools)
- def _post(self, payload)
- def _content(message)
- def chat_response(self, messages, sampling, tools)
- def chat(self, messages, sampling)
- def chat_stream(self, messages, sampling)
- def _stream_payload(self, messages, sampling, payload)

### class NativeModelClient
- def __init__(self, endpoint, model, timeout, think, num_ctx)
- def _body(self, messages)
- def _post_chat(self, body)
- def _request(self, body)
- def chat_response(self, messages, sampling, tools)
- def chat(self, messages, sampling)
- def chat_stream(self, messages, sampling)

### class MetaModelAPIClient
- def __init__(self, api_key, model, endpoint, timeout)
- def client_for_config(config)

## src/system/config.py

_Configuration for Aidon, loaded from the environment and .env._

- from __future__ import annotations
- import os
- import sys
- from dataclasses import dataclass
- from pathlib import Path
- def _env_int(name, default)
- def _env_float(name, default)
- def _tool_posture()
- def default_home()
- def load_dotenv(path)

### class Config
- def load(cls, home)
- def workdir(self)
- def library_dir(self)
- def ingest_path(self)
- def ensure_home(self)

## src/system/runtime.py

_Runtime construction helpers shared by CLI and service startup._

- from __future__ import annotations
- import os
- import sys
- import threading
- from datetime import datetime
- from pathlib import Path
- from interface.approval import ApprovalGate, Decision
- from capabilities.sandbox import Sandbox
- from config import Config
- from goal_tools import _deep_search_fns, _env_int
- def _startup_style(kind, text)
- def _cli_gate(home, timeout_seconds, conversation_id)
- def _scheduled_gate(sandboxed)
- def _make_web_researcher(config, conversation_context)
- def _network_available(execution_backend, sandbox)
- def _run_workspace(config, run_id)
- def _run_sandbox(config, run_id)
- def make_deep_researcher(config)
- def _make_governor(config, budget_key)
- def _make_memory(config)

### class _LazyMemory
- def __init__(self, config)
- def _get(self)
- def __getattr__(self, name)

## src/agentic/loop.py

_Goal loop: plan, execute in sandbox, verify, approve, learn._

- from __future__ import annotations
- import inspect
- import json
- import os
- import re
- import sys
- import time
- from pathlib import Path
- from interface.approval import ApprovalGate, Decision
- from system.model_client import Message, ModelClient
- from capabilities.sandbox import Sandbox
- from capabilities.tools import ToolRegistry
- from verify import verify_plan
- from capability_interview import CapabilityInterviewMixin
- from plan_execution import PlanExecutionMixin
- from plan_run import PlanRunMixin
- from tool_dispatch import ToolDispatchMixin, _normalize_shell_args
- from run_finalization import RunFinalizationMixin
- from run_support import RunSupportMixin
- from planning import PlanningMixin, MAX_REPLANS, _SKILL_FULL_CHARS
- from elapsed import ElapsedTimer
- from run_types import MAX_ATTEMPTS, MAX_PLAN_REPAIRS, Plan, RunReport, SIDE_EFFECT_TOOL_WORDS, Step, _critic_wanted, _mentions_file, _model_verifier_wanted, _resolve_count, _resolve_critic_mode, _resolve_model_verifier_mode, format_duration, format_elapsed, format_run_stats, plan_is_reversible
- def run_react(client, messages, tools)

### class GoalRunner
- def __init__(self, client, sandbox, gate, home, memory, conversation_id, plugins, execution_backend, budget, trace, model_verifier, kernel_mode, semantic_router, use_semantic_router_skip, run_id, run_control, researcher, extra_tools, router, versioned_writes, network_available, guidance, image_paths, force_web, stream_callback, conversation_context, route_callback, trace_callback, allowed_side_effect_tools, gate_context, think_max, research_mode, deep_researcher, deadline_seconds, mode, question_ask, conversation_key, resume_plan, clef_client, acquisition_governor, resume_interview, conversation_thread_id)
- def _chat(self, phase, messages, usage_phase)
- def _chat_goal_with_memory(self, goal)
- def _backend_name(self)
- def run(self, goal, spec, research_report, live_actions)
- def _propose_join_step(self, goal, dags)
- def _is_image_edit_goal(self, goal)
- def _composed_plan(self, experiences, goal)

## src/agentic/interview.py

_Interview to a verified spec, in chat, not in cards._

- from __future__ import annotations
- import json
- from dataclasses import dataclass, field
- from pathlib import Path
- from system.model_client import Message, ModelClient
- from spec import PLACEHOLDERS, SPEC_SHEET_TEMPLATE, Spec, _parse_budget, parse_spec_sheet, spec_sheet, spec_sheet_md
- def _content_words(text)
- def _goals_related(new_goal, prev_goal)

### class InterviewResult

### class InterviewRunner
- def __init__(self, client, home, memory, gate, conversation_id, max_questions)
- def _reply(self, messages)
- def start_from_message(self, message, ask, approve, use_memory)
- def ensure_template(self)
- def _save_spec(self, spec)
- def load_attached_spec(self, sheet_text, approve)
- def _prefill(spec, previous)
- def _record_exchange(self, role, text, exchanges)

## src/agentic/spec.py

_Verified goal specification model and Markdown sheet parsing._

- from __future__ import annotations
- import json
- from dataclasses import dataclass, field

### class Spec
- def to_dict(self)
- def from_dict(cls, data)
- def verify(self)
- def spec_sheet(spec)
- def spec_sheet_md(spec)
- def _parse_budget(text)
- def parse_spec_sheet(text)

## src/agentic/research.py

_Real research: facts with sources, not model assertions._

- from __future__ import annotations
- import urllib.request
- from dataclasses import dataclass, field
- from datetime import datetime
- from memory.kb import strip_html

### class Source
- def to_dict(self)

### class ResearchReport
- def to_dict(self)

### class _NoRedirect
- def redirect_request(self, req, fp, code, msg, headers, newurl)

### class Researcher
- def __init__(self, timeout_seconds, allowlist, grants, parallel_tools, allow_local, cache)
- def fetch(self, url)
- def research(self, question, urls, claims)

## src/agentic/planning.py

_Plan construction and research replanning for GoalRunner._

- from __future__ import annotations
- import json
- import os
- import re
- from system.model_client import Message
- from run_types import Plan, _resolve_count

### class PlanningMixin
- def _fallback_image_edit_plan(self, goal)
- def _memory_query_variants(query)
- def _memory_context(self, query)
- def _plan(self, goal, failure_context, spec, research_context, skill_full, triage_note)
- def _research_and_replan(self, plan, goal, spec)
- def _failure_lessons_note(self, goal)

## src/agentic/dag.py

_Adaptive DAG: Aidon edits its own workflow, by task, not by tool list._

- from __future__ import annotations
- import copy
- import os
- from dataclasses import dataclass, field
- from adapt import _replace_in_args, _replace_word, _word_map, distinctive_words
- def route_executor(node)
- def _relativize_value(value, run_dir)
- def relativize_paths(dag_dict, run_dir)

### class DAGNode
- def to_dict(self)
- def from_dict(cls, data)

### class DAG
- def __init__(self, nodes)
- def snapshot(self)
- def add(self, node)
- def remove(self, node_id)
- def modify(self, node_id, args, deliverable, depends_on)
- def reorder(self, node_id, before_id)
- def relativize(self, run_dir)
- def validate(self)
- def validate_strict(self)
- def topological_order(self)
- def to_plan_steps(self)
- def compute_levels(items)
- def dag_from_experience(experience)
- def _assumption_holds(assumption, old_goal, new_goal)
- def adapt_dag(experience, new_goal, client)
- def compose_dags(dags)
- def combine_dags(dags, join)

## src/agentic/adapt.py

_Adapt a saved workflow to a new goal, instead of replaying it blindly._

- from __future__ import annotations
- import json
- import re
- from memory.embedder import tokens
- from memory.experience import dag_similarity_threshold, goal_shape_for
- def distinctive_words(goal)
- def _word_map(old_goal, new_goal)
- def _replace_word(text, mapping)
- def _replace_in_args(args, mapping)
- def generalize_nodes(nodes, old_goal)
- def instantiate_template(template, new_goal)
- def adapt_tools_skills(experience, new_goal)
- def adapt_experience(experience, new_goal, client)

## src/agentic/dag_executor.py

_DAG executor with crash-resume checkpoints._

- from __future__ import annotations
- import hashlib
- import json
- def _is_transient(exc)
- def resolve_parallel_workers(max_workers)

### class DAGExecutor
- def __init__(self, dag, run_node, state, run_id)
- def _checkpoint_key(self, node_id)
- def _dag_fingerprint(self)
- def _ensure_identity(self)
- def _get_checkpoint(self, node_id)
- def _set_checkpoint(self, node_id, result)
- def _clear_checkpoint(self, node_id)
- def _clear_all_checkpoints(self)
- def partial_results(self)
- def execute(self)
- def execute_parallel(self, max_workers)
- def resume(self)

## src/agentic/plan_run.py

_Plan-wide validation, repair, and execution coordinator._

- from __future__ import annotations
- import json
- import re
- from interface.approval import Decision
- from verify import budget_currency_criteria, requested_exact_content_criteria, requested_shopping_item_criteria, verify_plan
- from run_types import MAX_ATTEMPTS, MAX_PLAN_REPAIRS, Plan, RunReport, Step, _critic_wanted, _mentions_file, _model_verifier_wanted, _resolve_count, _resolve_model_verifier_mode, plan_is_reversible

### class PlanRunMixin
- def _execute_plan(self, goal, plan)

## src/agentic/verify.py

_Verifier: evidence, not assertion._

- from __future__ import annotations
- import json
- import re
- import zipfile
- import zlib
- from decimal import Decimal, InvalidOperation
- from pathlib import Path
- def _relative_name(workdir, name)
- def resolve_in_workdir(workdir, name)
- def _pdf_literal_strings(content)
- def _extract_pdf_text(data)
- def _extract_office_text(path)
- def _extract_binary_text(path)
- def read_deliverable(path, head_chars)
- def _ledger_total(workdir, name)
- def _currency_cents(amount)
- def _currency_list(workdir, name)
- def budget_currency_criteria(goal, deliverables, workdir)
- def requested_shopping_item_criteria(goal, deliverables, workdir)
- def check_criterion(workdir, criterion)
- def requested_exact_content_criteria(goal, deliverables)
- def verify_plan(workdir, deliverables, criteria)

## src/agentic/dag_store.py

_DAG library, file-based, for the WebUI DAG editor._

- from __future__ import annotations
- import json
- import re
- from pathlib import Path
- from memory.experience import dag_similarity_threshold
- from dag import DAG, DAGNode
- def _goal_words(goal)
- def _goal_slug(goal)
- def _safe_id(dag_id)

### class DagStore
- def __init__(self, home)
- def _path(self, dag_id)
- def list_dags(self)
- def get(self, dag_id)
- def save(self, dag_id, goal, nodes, memory, merge, layout)
- def learn(self, goal, nodes)
- def delete(self, dag_id)

## src/agentic/learn_cycle.py

_Idle self-improvement cycle over the skill library._

- from __future__ import annotations
- import re
- def _keywords(text)
- def _signature(skill)
- def _consolidate(library, skills, auto_retire, survivor_note)
- def run_learn_cycle(home, sandbox, governor_check, max_per_day)

## src/agentic/governor.py

_Governor, Aidon governor concept, rebuilt, file-based caps, fail closed._

- from __future__ import annotations
- import json
- from datetime import date
- from pathlib import Path

### class Governor
- def __init__(self, home, max_calls, max_tokens, max_learns)
- def _path(self, conversation_id)
- def _load(self, conversation_id)
- def check(self, conversation_id, calls, tokens, learns)
- def record(self, conversation_id, calls, tokens, learns)

## src/memory/memory.py

_Memory and knowledge framework, SQLite+FAISS preferred with Qdrant fallback._

- from __future__ import annotations
- import time
- import uuid
- from collections import deque
- from pathlib import Path
- from embedder import Embedder, HashEmbedder, tokens
- from stores import COLLECTIONS, Hit, InMemoryStore, Point, QdrantStore, SQLiteFaissStore, SQLiteStore, make_store, retention_rank
- from retention import decay_score, is_grace_protected, should_prune, _now_iso, _today_iso
- def _text_shape(text)
- def _shape_overlap(a, b)

### class Memory
- def __init__(self, home, embedder, store, entity_graph)
- def _point_id(self, text)
- def _record_with_vector(self, collection, text, vector, sparse, payload)
- def record(self, collection, text, payload)
- def record_image(self, collection, image_path, description, payload)
- def record_stm(self, role, text, attachments, conversation_id)
- def record_episodic(self, conversation_id, text, payload, attachments)
- def remember(self, text)
- def record_access(self, collection, point_id)
- def recall(self, collection, query, limit, graph)
- def recall_both(self, query, episode_limit, knowledge_limit)
- def forget_search(self, query, limit)
- def forget(self, collection, point_id)
- def prune(self, collection)
- def promote_to_ltm(self, episodic_point, kind)
- def _mark_promoted(self, episodic_point)
- def list_points(self, collection, limit)
- def iter_points(self, collection)
- def conversation_history(self, conversation_id, limit)
- def conversation_context(self, conversation_id, max_exchanges)
- def record_summary(self, conversation_id, summary_text)

## src/memory/stores.py

_Memory point models, hybrid ranking, and vector-store adapters._

- from __future__ import annotations
- import atexit
- import json
- import heapq
- import math
- import os
- import sqlite3
- import threading
- from dataclasses import dataclass, field
- from pathlib import Path
- from embedder import keyword_sparse_vector, sparse_weights

### class Point

### class Hit
- def retention_rank(hits, limit)
- def _cosine(a, b)
- def _rrf(dense_ranked, sparse_ranked, limit)
- def _hybrid_search(points, vector, query_text, limit, sparse)

### class InMemoryStore
- def __init__(self)
- def upsert(self, collection, point)
- def get(self, collection, point_id)
- def delete(self, collection, point_id)
- def set_payload(self, collection, point_id, payload)
- def delete_where(self, collection, filters)
- def list_points(self, collection, limit)
- def iter_points(self, collection)
- def list_filtered(self, collection, filters, limit)
- def search(self, collection, vector, query_text, limit, sparse)

### class SQLiteStore
- def __init__(self, home)
- def _point(row)
- def upsert(self, collection, point)
- def get(self, collection, point_id)
- def delete(self, collection, point_id)
- def set_payload(self, collection, point_id, payload)
- def _rows(self, collection, limit, filters)
- def delete_where(self, collection, filters)
- def list_points(self, collection, limit)
- def iter_points(self, collection)
- def list_filtered(self, collection, filters, limit)
- def search(self, collection, vector, query_text, limit, sparse)

### class SQLiteFaissStore
- def __init__(self, home, dim)
- def _faiss_id(self, collection, point_id)
- def _make_index(self, collection, dim)
- def _normalized(self, vector)
- def _rebuild_index(self, collection)
- def upsert(self, collection, point)
- def delete(self, collection, point_id)
- def search(self, collection, vector, query_text, limit, sparse)
- def _sparse_from_text(text)
- def _close_clients()
- def _shared_client(url, path)

### class QdrantStore
- def __init__(self, home, url, dim)
- def _to_point(self, raw)
- def _vectors(self, point)
- def upsert(self, collection, point)
- def get(self, collection, point_id)
- def delete(self, collection, point_id)
- def set_payload(self, collection, point_id, payload)
- def _scroll_filtered(self, collection, filters, limit)
- def delete_where(self, collection, filters)
- def list_points(self, collection, limit)
- def iter_points(self, collection)
- def list_filtered(self, collection, filters, limit)
- def search(self, collection, vector, query_text, limit, sparse)
- def make_store(home, dim)

## src/capabilities/sandbox.py

_Sandbox: run a command in an isolated workdir, or say so loudly._

- from __future__ import annotations
- import os
- import shutil
- import subprocess
- import signal
- import threading
- from dataclasses import dataclass
- from pathlib import Path

### class SandboxResult
- def ok(self)

### class Sandbox
- def __init__(self, workdir, timeout_seconds, mem_mb, nproc, fsize_mb, cpu_seconds, backend, allow_network, require_isolation)
- def isolated(self)
- def run(self, command, env, input_text)
- def _apply_resource_limits(self)
- def _bwrap_argv(self, command, env)
- def _interpreter_exposes()

## src/capabilities/tools.py

_Sandbox tools: the only tools the loop executes directly._

- from __future__ import annotations
- import ast
- import json
- from dataclasses import dataclass
- from pathlib import Path

### class ToolResult
- def __new__(cls, text)
- def _confined(workdir, name)
- def _calc(expression)

### class Tool

### class ToolRegistry
- def __init__(self, workdir, sandbox, versioned_writes, network_available)
- def call(self, name, args)
- def names(self)

## src/capabilities/plugins.py

_Tool, skill, and plugin system, arena side._

- from __future__ import annotations
- import ast
- import importlib.util
- import json
- import re
- import shutil
- from dataclasses import dataclass, field
- from pathlib import Path
- import hashlib
- from plugin_scan import BLOCKING_TYPES, MAX_PLUGIN_BYTES, NAME_RE, SECRET_RE, Plugin, ScanFinding, _capability_policy, _existing_approved_plugin, adoption_gate, load_plugin, plugin_is_adopted, plugin_tree_hash, sandbox_module_paths, scan_plugin
- def plugin_tree_size(source_dir)

### class Preflight
- def __init__(self, ok, plugin, findings, gate_findings, approved_hash, body, message)
- def preflight_plugin(source_dir)
- def ask_plugin_approval(gate, approve, preflight, context)
- def _commit_plugin_locked(registry, source_dir, preflight, memory, conversation_id, test_evidence)
- def _toolbox_lock(registry)
- def commit_plugin(registry, source_dir, preflight, memory, conversation_id, test_evidence)

### class PluginRegistry
- def __init__(self, home)
- def load_all(self)
- def _load_all_locked(self)
- def tool_names(self)
- def tool_owner(self, name)
- def skill_texts(self)
- def _trusted_skill_stems(self)
- def call(self, name, args, ctx, context_factory, sandbox, attachments, approval_callback, execution_backend)
- def context_for(self, name, home, sandbox, network_available)
- def adopt(self, source_dir, gate, approve, memory, conversation_id, tool_posture, kernel_mode, test_backend_factory)

## src/capabilities/skill_lifecycle.py

_Skill and plugin lifecycle, plus a governor, stdlib only._

- from __future__ import annotations
- import json
- import os
- from datetime import date
- from pathlib import Path

### class LifecycleStore
- def __init__(self, home)
- def _load(self)
- def _save(self)
- def _entry(self, name)
- def state(self, name)
- def record_success(self, name)
- def record_failure(self, name)
- def record_learn(self, name)
- def governor_check(self, name, max_learns_per_day)

## src/interface/approval.py

_Approval gate: the human decides before any live action._

- from __future__ import annotations
- import threading
- from dataclasses import dataclass
- from typing import TYPE_CHECKING

### class Decision

### class ApprovalGate
- def __init__(self, decide, timeout_seconds, policy)
- def ask(self, kind, title, body)