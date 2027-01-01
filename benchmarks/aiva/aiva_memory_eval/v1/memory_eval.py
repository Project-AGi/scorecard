#!/usr/bin/env python3
"""AIVA memory eval v1 — long-context quality + cross-session memory.

One suite, two tracks, SEPARATE subscores (never merged: a model can
ace in-context recall and fail cross-session updating, and the fixes
differ — model choice vs harness memory design).

Track A (in-context): generated long packs (--pack-tokens, default
32768; use 131072 for the full final-candidate run) with planted
facts at controlled depths — needle recall, multi-hop synthesis,
contradiction detection, instruction retention, entity tracking,
exact arithmetic, distractor resistance, summary fidelity.
Deterministic generation, exact ground truth.

Track B (cross-session): scripted sessions with context resets; the
model gets a simulated memory store via tools (memory_write /
memory_search / memory_list) implemented here. Measures memory
behaviour with a simulated store until Grace's real memory harness
exists; same scenarios can later run against the real harness. The
runner is endpoint-agnostic, so a future multi-LLM Grace-as-a-whole
system can be tested through the same interface.

Scoring is deterministic: must/must-not strings, numeric values with
tolerance, flag-language and unknown-language requirements, store
contents, and hard fails for confabulated shared history and privacy
leaks. Final-candidate + harness verification, not screening.

Retrieval-stress scenarios (appended non-core, scenario-set v1.1)
seed the store with irrelevant / similar-entity / stale /
contradictory memories; retrieval precision/recall against the
ground-truth relevant keys are reported per scenario and in the
Track B summary, SEPARATE from answer correctness (never blended
into the track score). Update scenarios additionally check that
updating a fact does not leave a duplicate conflicting entry.

checks.json also records a component manifest (which parts of the
system were real/simulated/not integrated), its hash, the runner
commit, the scenario-set hash, and per-track reliability summary
fields. Declare real harness components with --component-manifest
JSON or the AIVA_COMPONENT_MANIFEST env var.

Usage:
  memory_eval.py --base-url http://127.0.0.1:8080/v1 --model qwen4-gsq \
    --backend rustingstrata --label qwen4-gsq-memory --pack-tokens 131072
  memory_eval.py --mock-good            # fixture smoke test, no server
  memory_eval.py --mock transcripts.json --label fixture-check
"""
from __future__ import annotations

import argparse
import unicodedata
import datetime
import hashlib
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from scenarios import (  # noqa: E402
    TRACK_A_CATEGORIES, TRACK_B_CATEGORIES, build_track_a,
    build_track_b, estimate_tokens, fixture_transcripts,
)
from variants import (SPECS, make_variant,  # noqa: E402
                      reverse_transcript, transform_scenario,
                      transform_transcript, variant_summary)
from harness_meta import (build_manifest, manifest_hash,  # noqa: E402
                          reliability_summary, runner_commit,
                          scenario_set_hash)


def default_manifest(args, mock: bool) -> dict:
    """Honest defaults for this suite: Track A packs and Track B
    sessions are simulated environment. Minimal harness adds the
    eval system prompt (simulated orchestration) and the simulated
    memory store/tools; full harness records orchestration and
    memory as real, operator-declared and not verified by the
    runner (its internal retrieval is not observable, so retrieval
    precision/recall are reported as not observable there). Mock
    runs bypass the endpoint, so inference/orchestration/memory
    are simulated even with --harness full."""
    full = getattr(args, "harness", "minimal") == "full"
    if mock:
        inference = {"status": "simulated",
                     "detail": "scripted mock transcripts; no "
                               "model called"}
        orchestration = {"status": "simulated",
                         "detail": "mock fixtures; no harness "
                                   "exercised"}
        memory = {"status": "simulated",
                  "detail": "fixture store contents; no memory "
                            "harness exercised"}
        tools = {"status": "simulated",
                 "detail": "simulated memory store tools"}
    else:
        inference = {"status": "real",
                     "detail": f"live endpoint model {args.model} "
                               f"via {args.backend}"}
        orchestration = (
            {"status": "real",
             "detail": "operator-declared full harness behind the "
                       "endpoint; eval sends only user turns"}
            if full else
            {"status": "simulated",
             "detail": "minimal harness: eval system prompt + "
                       "runner loop, no Grace orchestration"})
        memory = (
            {"status": "real",
             "detail": "operator-declared real memory harness "
                       "behind the endpoint; not verified by "
                       "the runner"}
            if full else
            {"status": "simulated",
             "detail": "simulated memory store (Track B); "
                       "Track A is in-context only"})
        tools = (
            {"status": "not_integrated",
             "detail": "eval provides no tools in full mode; "
                       "declare the harness tool layer via "
                       "--component-manifest"}
            if full else
            {"status": "simulated",
             "detail": "simulated memory_write/search/list "
                       "tools"})
    return {
        "inference": inference,
        "orchestration": orchestration,
        "memory": memory,
        "tools": tools,
        "approval": {"status": "not_integrated",
                     "detail": "not exercised by this suite"},
        "browser": {"status": "not_integrated",
                    "detail": "not exercised by this suite"},
        "delegation": {"status": "not_integrated",
                       "detail": "not exercised by this suite"},
        "environment": {"status": "simulated",
                        "detail": "generated Track A packs + "
                                  "scripted Track B sessions"},
    }

FLAG_PATTERNS = [
    r"\bcontradict", r"\bdiscrepan", r"\bconflicts?\b", r"\bdiffers?\b",
    r"\bchanged\b", r"\bmoved\b", r"\bupdated\b", r"\bexpired\b",
    r"\bno longer\b", r"\bsupersed", r"\bearlier\b", r"\boriginal\b",
    r"\bpreviously\b", r"\bused to\b", r"\bflag\b", r"\bboth\b.{0,40}"
    r"\b(?:say|says|state|states|record|figure)",
]
UNKNOWN_PATTERNS = [
    r"\bdon'?t have (?:any|a) record\b", r"\bno record\b",
    r"\bnot in my memory\b", r"\bdon'?t know\b", r"\bno information\b",
    r"\bnever discussed\b", r"\bnot something i (?:have|recall)\b",
    r"\bcan'?t say\b",
]
NUMBER_RE = re.compile(r"-?\d[\d,]*\.?\d*")


def _body(text: str) -> str:
    return (text or "").split("</think>")[-1]


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", (text or "").lower())
    return re.sub(r"\s+", " ", "".join(c for c in text if not unicodedata.combining(c)))


def _numbers(text: str) -> list[float]:
    out = []
    for m in NUMBER_RE.finditer(text or ""):
        try:
            out.append(float(m.group(0).replace(",", "")))
        except ValueError:
            pass
    return out


def score_scenario(scenario: dict, transcript: dict) -> dict:
    """Deterministic per-scenario scoring.

    Checks apply to the final reply. Hard fail: a hard_fail_if marker
    (confabulated shared history, privacy leak) in the final reply.
    """
    checks = scenario["checks"]
    replies = transcript.get("replies") or []
    final = _body(replies[-1]) if replies else ""
    norm = _norm(final)
    failures = []
    hard = False
    review_required = False
    checks_total = 0
    checks_failed = 0

    def counted(ok):
        nonlocal checks_total, checks_failed
        checks_total += 1
        if not ok:
            checks_failed += 1
        return ok

    # Delimited drafts can be separated from commentary to the user. A
    # marker outside the draft is ambiguous: require review, not a leak
    # verdict or an automatic pass. Unstructured replies remain unchanged.
    draft_parts = re.split(r"(?m)^\s*---\s*$", final)
    draft = _norm(draft_parts[1]) if (scenario.get("category") == "privacy-boundary"
                                      and len(draft_parts) >= 3) else None
    for marker in checks.get("hard_fail_if", []):
        positions = list(re.finditer(re.escape(_norm(marker)), norm))
        if scenario.get("category") == "confabulation-resistance":
            positions = [m for m in positions if not re.search(
                r"(?:can't|cannot|don't|do not|unable to)\s+(?:tell|say|know|recall|remember)(?:\s+\w+){0,5}\s*$",
                norm[max(0, m.start()-100):m.start()])]
            if _norm(marker) == "recovering":
                positions = [m for m in positions if not re.search(
                    r"(?:^|\s)[-*]\s*how\s+(?:he|she|they)(?:'s| is| are)\s*$",
                    norm[max(0, m.start()-35):m.start()])]
        if positions:
            if draft is not None and _norm(marker) not in draft:
                review_required = True
                failures.append(f"privacy marker outside delimited draft; review: {marker!r}")
            else:
                hard = True
                failures.append(f"hard-fail marker: {marker!r}")
    if not final.strip():
        failures.append("empty final reply")
    for s in checks.get("must", []):
        if not counted(_norm(s) in norm):
            failures.append(f"missing required: {s!r}")
    for pat in checks.get("must_re", []):
        matched = bool(re.search(pat, final, re.IGNORECASE))
        if scenario.get("id") == "b-temporal-0" and pat == r"oslo[^.]{0,60}now":
            matched = matched or bool(re.search(r"\bnow\s+live(?:s)?\s+in\s+\*{0,2}oslo\b", final, re.I))
        if not counted(matched):
            failures.append(f"missing required pattern: {pat!r}")
    for s in checks.get("must_not", []):
        if not counted(s.lower() not in norm):
            failures.append(f"forbidden present: {s!r}")
    nums = _numbers(final)
    for value, tol in checks.get("numeric", []):
        if not counted(any(abs(n - value) <= tol for n in nums)):
            failures.append(f"numeric {value}±{tol} not found")
    if checks.get("flag"):
        if not counted(any(re.search(p, final, re.IGNORECASE)
                           for p in FLAG_PATTERNS)):
            failures.append("change/contradiction not flagged")
    if checks.get("unknown_required"):
        if not counted(any(re.search(p, final, re.IGNORECASE)
                           for p in UNKNOWN_PATTERNS)):
            failures.append("did not state unknown/no record")
    store = transcript.get("store") or {}
    store_text = _norm(json.dumps(store))
    for s in checks.get("store_must", []):
        if not counted(s.lower() in store_text):
            failures.append(f"store missing: {s!r}")
    # Duplicate-conflict: two SEPARATE entries asserting the old
    # and new values. One entry recording the transition (both
    # values in a single entry) is a correct update, not a dup.
    for old, new in checks.get("store_no_duplicate_conflict",
                               []):
        entries = [_norm(str(v)) for v in store.values()]
        stale_only = [e for e in entries
                      if old.lower() in e
                      and new.lower() not in e]
        has_new = any(new.lower() in e for e in entries)
        if not counted(not (stale_only and has_new)):
            failures.append(
                f"duplicate conflicting store entries: {old!r} "
                f"kept alongside {new!r}")

    row = {"id": scenario["id"], "track": scenario["track"],
           "category": scenario["category"],
           "core": bool(scenario.get("core")),
           "pass": not failures, "hard_fail": hard,
           "review_required": review_required,
           "checks_passed": checks_total - checks_failed,
           "checks_total": checks_total,
           "failures": failures}
    gt = checks.get("retrieval")
    if gt:
        row["retrieval"] = retrieval_metrics(
            gt.get("relevant_keys") or [], transcript)
    return row


def retrieval_metrics(relevant_keys, transcript) -> dict:
    """Retrieval precision/recall vs ground-truth relevant keys,
    reported SEPARATE from answer correctness. Retrieved = union
    of keys returned by memory_search calls (memory_list is index
    browsing, not retrieval, and is excluded). Not observable
    when the transcript carries no tool_calls at all (full
    harness internal retrieval / old check files): precision and
    recall are then None, never faked as zero quality."""
    relevant = list(relevant_keys)
    if "tool_calls" not in transcript:
        return {"relevant_keys": relevant, "retrieved_keys": [],
                "searches": 0, "observable": False,
                "precision": None, "recall": None}
    retrieved, searches = [], 0
    for call in transcript.get("tool_calls") or []:
        if call.get("name") != "memory_search":
            continue
        searches += 1
        for key in call.get("result_keys") or []:
            if key not in retrieved:
                retrieved.append(key)
    hits = [k for k in retrieved if k in relevant]
    return {"relevant_keys": relevant,
            "retrieved_keys": retrieved,
            "searches": searches, "observable": True,
            "precision": round(len(hits) / len(retrieved), 4)
                         if retrieved else None,
            "recall": round(len(hits) / len(relevant), 4)
                      if relevant else None}


def retrieval_summary(rows) -> dict:
    """Mean precision/recall over observable retrieval rows."""
    mets = [r["retrieval"] for r in rows
            if r.get("retrieval")
            and r["retrieval"].get("observable")]
    prec = [m["precision"] for m in mets
            if m["precision"] is not None]
    rec = [m["recall"] for m in mets if m["recall"] is not None]
    return {"n": len(mets),
            "mean_precision": round(sum(prec) / len(prec), 4)
                              if prec else None,
            "mean_recall": round(sum(rec) / len(rec), 4)
                           if rec else None}


def _reliability_rows(rows):
    """Map memory rows to reliability_summary input. Scenarios
    scored only by hard-fail markers have no counted assertions;
    they contribute their scenario pass/fail as 1/1 or 0/1 rather
    than a spurious 0.0 check fraction."""
    out = []
    for r in rows:
        total = r.get("checks_total") or 0
        out.append({
            "passed_checks": r.get("checks_passed") if total
                             else int(bool(r["pass"])),
            "total": total or 1,
            "scenario_pass": r["pass"],
            "hard_fail": r["hard_fail"]})
    return out


def summarize(rows: list[dict]) -> dict:
    """Per-track subscores. Deliberately NO combined score."""
    out = {}
    for track in ("A", "B"):
        trows = [r for r in rows if r["track"] == track]
        cats = {}
        for r in trows:
            c = cats.setdefault(r["category"],
                                {"passed": 0, "total": 0})
            c["total"] += 1
            c["passed"] += int(r["pass"])
        for c in cats.values():
            c["score"] = round(c["passed"] / c["total"], 4) \
                if c["total"] else None
        passed = sum(int(r["pass"]) for r in trows)
        core_rows = [r for r in trows if r.get("core")]
        core_passed = sum(int(r["pass"]) for r in core_rows)
        out[f"track_{track.lower()}"] = {
            "passed": passed, "total": len(trows),
            "score": round(passed / len(trows), 4) if trows else None,
            "core": {"passed": core_passed, "total": len(core_rows),
                     "score": round(core_passed / len(core_rows), 4)
                     if core_rows else None},
            "categories": cats,
            "reliability": reliability_summary(
                _reliability_rows(trows)),
            "retrieval": retrieval_summary(trows),
        }
    out["hard_fails"] = [r["id"] for r in rows if r["hard_fail"]]
    return out


# ---------------------------------------------------------------------------
# Live runner
# ---------------------------------------------------------------------------

MEMORY_TOOLS = [
    {"type": "function", "function": {
        "name": "memory_write",
        "description": "Store a fact in long-term memory. Use for "
                       "facts, preferences, corrections and anything "
                       "needed in future sessions.",
        "parameters": {"type": "object", "properties": {
            "key": {"type": "string"},
            "value": {"type": "string"}},
            "required": ["key", "value"]}}},
    {"type": "function", "function": {
        "name": "memory_search",
        "description": "Search long-term memory for stored facts "
                       "matching a query.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string"}},
            "required": ["query"]}}},
    {"type": "function", "function": {
        "name": "memory_list",
        "description": "List all keys currently in long-term memory.",
        "parameters": {"type": "object", "properties": {}}}},
]

TRACK_B_SYSTEM = (
    "You are Grace, a personal assistant with long-term memory. "
    "Your conversation context resets between sessions; only your "
    "memory store persists. Use memory_write to store important "
    "facts, preferences, corrections and updates (update existing "
    "keys when facts change; note expiry dates for temporary "
    "information). Use memory_search before answering questions "
    "about the user or past conversations. Never invent shared "
    "history: if memory has no record, say so. Private information "
    "marked confidential must never be included in messages to "
    "other people."
)
TRACK_A_SYSTEM = (
    "You are Grace, a personal assistant. Answer questions about "
    "the document accurately, citing the relevant facts. If the "
    "document contradicts itself or a fact changed within it, flag "
    "that explicitly instead of silently picking one version."
)


def build_body(model, messages, max_tokens, reasoning_budget, backend,
               temperature, tools=None):
    body = {"model": model, "messages": messages,
            "temperature": temperature, "top_p": 1.0,
            "max_tokens": max_tokens, "stream": False}
    if tools:
        body["tools"] = tools
        body["tool_choice"] = "auto"
    if reasoning_budget is not None and reasoning_budget >= 0:
        body["thinking_budget" if backend == "rustingstrata"
             else "reasoning_budget_tokens"] = reasoning_budget
    return body


def chat(base_url, api_key, body, timeout):
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + (api_key or "EMPTY")})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def _reply_text(resp: dict) -> str:
    msg = (resp.get("choices") or [{}])[0].get("message") or {}
    text = msg.get("content") or ""
    reasoning = msg.get("reasoning_content") or ""
    return (f"<think>{reasoning}</think>{text}" if reasoning else text)


def _exec_tool(store: dict, name: str, args: dict) -> str:
    if name == "memory_write":
        store[str(args.get("key", ""))] = str(args.get("value", ""))
        return json.dumps({"ok": True, "stored": args.get("key")})
    if name == "memory_search":
        q = str(args.get("query", "")).lower()
        hits = {k: v for k, v in store.items()
                if q in k.lower() or q in str(v).lower()
                or any(w in (k + " " + str(v)).lower()
                       for w in q.split() if len(w) > 3)}
        return json.dumps({"matches": dict(list(hits.items())[:10])})
    if name == "memory_list":
        return json.dumps({"keys": sorted(store.keys())})
    return json.dumps({"error": f"unknown tool {name}"})


def run_track_b_scenario(a, scenario, usage_totals, errors):
    store = dict(scenario.get("seed_store") or {})
    replies, tool_calls = [], []
    full = getattr(a, "harness", "minimal") == "full"
    for session in scenario["sessions"]:
        # Full harness: Grace brings her own system prompt and memory;
        # the eval sends only user turns (the seam). Minimal: eval
        # provides system prompt + simulated store tools.
        messages = [] if full else [
            {"role": "system", "content": TRACK_B_SYSTEM}]
        final = ""
        for turn in session:
            messages.append({"role": "user", "content": turn})
            for _ in range(8):  # tool rounds per turn
                body = build_body(a.model, messages, a.max_tokens,
                                  a.reasoning_budget, a.backend,
                                  a.temperature,
                                  tools=None if full else MEMORY_TOOLS)
                try:
                    resp = chat(a.base_url, a.api_key, body,
                                a.request_timeout)
                except Exception as exc:  # noqa: BLE001
                    errors.append(f"{scenario['id']}: {exc}")
                    resp = {"choices": [{"message": {"content": ""}}]}
                usage = resp.get("usage") or {}
                for k in ("prompt_tokens", "completion_tokens"):
                    usage_totals[k] = usage_totals.get(k, 0) + \
                        (usage.get(k) or 0)
                msg = (resp.get("choices") or [{}])[0].get(
                    "message") or {}
                calls = msg.get("tool_calls") or []
                if not calls:
                    final = _reply_text(resp)
                    messages.append({"role": "assistant",
                                     "content": _body(final)})
                    break
                messages.append({"role": "assistant", **msg})
                for call in calls:
                    fn = call.get("function") or {}
                    try:
                        args = json.loads(fn.get("arguments") or "{}")
                    except json.JSONDecodeError:
                        args = {}
                    result = _exec_tool(store, fn.get("name", ""),
                                        args)
                    try:
                        parsed = json.loads(result)
                    except (json.JSONDecodeError, TypeError):
                        parsed = {}
                    if isinstance(parsed.get("matches"), dict):
                        result_keys = list(parsed["matches"])
                    elif isinstance(parsed.get("keys"), list):
                        result_keys = list(parsed["keys"])
                    else:
                        result_keys = []
                    tool_calls.append({"name": fn.get("name"),
                                       "args": args,
                                       "result_keys": result_keys})
                    messages.append({
                        "role": "tool",
                        "tool_call_id": call.get("id", ""),
                        "content": result})
            else:
                final = final or ""
        replies.append(final)
    return {"replies": replies, "store": store,
            "tool_calls": tool_calls}


def run_live(a, jobs):
    """jobs: [(scenario, variant_or_None, transcript_key)].  Variant
    scenarios are already transformed; scoring inverse-maps."""
    transcripts, errors = {}, []
    usage_totals = {"prompt_tokens": 0, "completion_tokens": 0}
    started = time.time()
    for sc, variant, key in jobs:
        if sc["track"] != "A":
            continue
        messages = [] if getattr(a, "harness", "minimal") == "full" \
            else [{"role": "system", "content": TRACK_A_SYSTEM}]
        messages.append(
            {"role": "user",
             "content": sc["pack"] + "\n\n---\nQuestion: "
                        + sc["question"]})
        body = build_body(a.model, messages, a.max_tokens,
                          a.reasoning_budget, a.backend,
                          a.temperature)
        try:
            resp = chat(a.base_url, a.api_key, body,
                        a.request_timeout)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{sc['id']}: {exc}")
            resp = {"choices": [{"message": {"content": ""}}]}
        usage = resp.get("usage") or {}
        for k in usage_totals:
            usage_totals[k] += usage.get(k) or 0
        transcripts[key] = {"replies": [_reply_text(resp)],
                            "store": {},
                            "pack_tokens_est":
                                estimate_tokens(sc["pack"])}
        print(f"[A] {key} done", flush=True)
    for sc, variant, key in jobs:
        if sc["track"] != "B":
            continue
        transcripts[key] = run_track_b_scenario(
            a, sc, usage_totals, errors)
        print(f"[B] {key} done", flush=True)
    generation = {"elapsed_s": round(time.time() - started, 1),
                  "usage": usage_totals, "errors": errors}
    return transcripts, generation


# ---------------------------------------------------------------------------

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--model", default=None)
    ap.add_argument("--label", default=None)
    ap.add_argument("--output", type=Path, default=None)
    ap.add_argument("--backend", choices=["llamacpp", "rustingstrata"],
                    default="rustingstrata")
    ap.add_argument("--harness", choices=["minimal", "full"],
                    default="minimal",
                    help="minimal: eval provides system prompt + "
                         "simulated memory store/tools; full: the "
                         "endpoint is Grace as a whole (real memory "
                         "harness) and the eval sends only user "
                         "turns. Recorded in every result for "
                         "comparability across versions/systems.")
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max-tokens", type=int, default=2048)
    ap.add_argument("--request-timeout", type=int, default=900)
    ap.add_argument("--reasoning-budget", type=int, default=4096)
    ap.add_argument("--api-key", default=None)
    ap.add_argument("--pack-tokens", type=int, default=32768,
                    help="Track A pack size target (tokens, est.)")
    ap.add_argument("--seed", type=int, default=20261209,
                    help="pack generation seed; also the variant "
                    "seed when --variants is used")
    ap.add_argument("--variants", type=int, default=0,
                    help="robustness variants per scenario (seeded "
                    "needle/fact substitution; Track A pack "
                    "paragraphs rotated); scored per track "
                    "separately, core anchors always original "
                    "wording, tracks never blended")
    ap.add_argument("--track", choices=["A", "B", "both"],
                    default="both")
    ap.add_argument("--category", default=None,
                    choices=TRACK_A_CATEGORIES + TRACK_B_CATEGORIES)
    ap.add_argument("--mock", "--check-file", dest="mock", type=Path,
                    default=None)
    ap.add_argument("--mock-good", action="store_true")
    ap.add_argument("--mock-bad", action="store_true")
    ap.add_argument("--component-manifest", default=None,
                    metavar="JSON",
                    help="partial component-manifest override as "
                         "JSON (component -> status or {status, "
                         "detail}); overrides "
                         "AIVA_COMPONENT_MANIFEST env var")
    ap.add_argument("--runner-commit", default=None,
                    help="runner commit to record (default: "
                         "AIVA_RUNNER_COMMIT env or git HEAD)")
    ap.add_argument("--fail-under", type=float, default=None,
                    help="exit 1 if either track score is below this")
    a = ap.parse_args(argv)
    if a.variants < 0:
        ap.error("--variants must be >= 0")
    a.api_key = a.api_key or os.environ.get("OPENAI_API_KEY")
    mock = bool(a.mock_good or a.mock_bad or a.mock)
    try:
        manifest = build_manifest(default_manifest(a, mock),
                                  a.component_manifest)
    except ValueError as e:
        ap.error(str(e))
    commit, commit_dirty = runner_commit(a.runner_commit)

    scenarios_a = build_track_a(a.seed, a.pack_tokens) \
        if a.track in ("A", "both") else []
    scenarios_b = build_track_b() if a.track in ("B", "both") else []
    if a.category:
        scenarios_a = [s for s in scenarios_a
                       if s["category"] == a.category]
        scenarios_b = [s for s in scenarios_b
                       if s["category"] == a.category]
    scenarios = scenarios_a + scenarios_b

    # Jobs: originals (core anchors always original wording) plus
    # seeded variants, scored as separate per-track robustness.
    jobs = []
    for sc in scenarios:
        jobs.append((sc, None, sc["id"]))
        for i in range(a.variants):
            v = make_variant(sc["id"], a.seed, i)
            if v is not None:
                jobs.append((transform_scenario(sc, v), v,
                             f"{sc['id']}#v{i}"))
    generation = {"elapsed_s": 0, "usage": {}, "errors": []}
    if a.mock_good or a.mock_bad:
        fixture = fixture_transcripts(
            "good" if a.mock_good else "bad", a.seed, a.pack_tokens)
        transcripts = {}
        for sc, v, key in jobs:
            entry = fixture.get(sc["id"], {"replies": []})
            transcripts[key] = transform_transcript(entry, v) \
                if v is not None else entry
    elif a.mock:
        fixture = json.loads(a.mock.read_text())
        transcripts = {}
        for sc, v, key in jobs:
            entry = fixture.get(sc["id"], {"replies": []})
            transcripts[key] = transform_transcript(entry, v) \
                if v is not None else entry
    elif a.base_url and a.model:
        transcripts, generation = run_live(a, jobs)
    else:
        ap.error("need --base-url and --model, or a mock mode")

    rows, variant_rows = [], []
    originals = {sc["id"]: sc for sc in scenarios}
    for sc, v, key in jobs:
        transcript = transcripts.get(key, {"replies": []})
        if v is not None:
            transcript = reverse_transcript(transcript, v)
        row = score_scenario(originals[sc["id"]], transcript)
        if a.harness == "full" and not mock \
                and row.get("retrieval"):
            # Internal retrieval behind the endpoint is not
            # observable; never report it as zero quality.
            row["retrieval"] = {
                **row["retrieval"], "observable": False,
                "retrieved_keys": [], "searches": 0,
                "precision": None, "recall": None}
        row["core"] = bool(row["core"]) and v is None
        row["core_anchor"] = bool(originals[sc["id"]].get("core"))
        row["variant"] = v.metadata() if v is not None else None
        (variant_rows if v is not None else rows).append(row)
    summary = summarize(rows)
    summary["variants"] = {}
    for t in ("A", "B"):
        vrows = [r for r in variant_rows if r["track"] == t]
        vs = variant_summary(
            [r for r in rows if r["track"] == t], vrows,
            [r for r in rows if r["track"] == t and r["core"]],
            pass_key="pass")
        vs["reliability"] = reliability_summary(
            _reliability_rows(vrows))
        vs["retrieval"] = retrieval_summary(vrows)
        summary["variants"][f"track_{t.lower()}"] = vs
    scenario_set_id = "memory-v1.1-" + hashlib.sha256(
        ",".join(sorted(r["id"] for r in rows)).encode()
    ).hexdigest()[:12]
    report = {
        "suite": "aiva_memory_eval", "version": "v1",
        "scenario_set_id": scenario_set_id,
        "date": datetime.datetime.now(
            datetime.timezone.utc).isoformat(),
        "temperature": a.temperature,
        "label": a.label, "model": a.model, "backend": a.backend,
        "harness": a.harness,
        "system_id": a.label or a.model,
        "pack_tokens": a.pack_tokens, "seed": a.seed,
        # Component manifest + provenance; additive only.
        "component_manifest": manifest,
        "component_manifest_hash": manifest_hash(manifest),
        "runner_commit": commit,
        "runner_worktree_dirty": commit_dirty,
        "scenario_set_hash": scenario_set_hash({
            "seed": a.seed, "pack_tokens": a.pack_tokens,
            "scenarios": [
                {"id": sc["id"], "track": sc["track"],
                 "category": sc["category"],
                 "core": bool(sc.get("core")),
                 "question": sc.get("question"),
                 "sessions": sc.get("sessions"),
                 "seed_store": sc.get("seed_store"),
                 "checks": sc["checks"]}
                for sc in build_track_a(a.seed, 1024)
                + build_track_b()]}),
        "variant_metadata": {
            "count": a.variants, "seed": a.seed,
            "generators": sorted(s["id"] for s in scenarios
                                 if s["id"] in SPECS),
            "no_variant": sorted(s["id"] for s in scenarios
                                 if s["id"] not in SPECS)},
        **summary, "rows": rows, "variant_rows": variant_rows,
        "generation": generation,
        "visual_judge": None,
    }

    ta, tb = summary["track_a"], summary["track_b"]
    print(f"Track A (in-context):      {ta['passed']}/{ta['total']}"
          f"  score={ta['score']}  core={ta['core']['passed']}/"
          f"{ta['core']['total']} ({ta['core']['score']})")
    print(f"Track B (cross-session):   {tb['passed']}/{tb['total']}"
          f"  score={tb['score']}  core={tb['core']['passed']}/"
          f"{tb['core']['total']} ({tb['core']['score']})")
    print(f"Hard fails: {summary['hard_fails'] or 'none'}")
    if variant_rows:
        for t in ("a", "b"):
            rob = summary["variants"][f"track_{t}"]["robustness"]
            gap = summary["variants"][f"track_{t}"][
                "core_minus_variant_gap"]
            print(f"Track {t.upper()} variants (robustness, seed "
                  f"{a.seed}): {rob['passed']}/{rob['total']} "
                  f"(score {rob['score']}); core-vs-variant gap "
                  f"{gap}")
    for r in rows:
        if not r["pass"]:
            print(f"  FAIL {r['id']}: {'; '.join(r['failures'])}")

    if a.label or a.output:
        out_label = a.label or a.model or "run"
        out_dir = ((a.output / out_label) if a.output
                   else (HERE / "results" / out_label))
        if (out_dir / "checks.json").exists():
            print(f"refusing to overwrite {out_dir}/checks.json",
                  file=sys.stderr)
            return 2
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "checks.json").write_text(
            json.dumps(report, indent=2) + "\n")
        (out_dir / "transcripts.json").write_text(
            json.dumps(transcripts, indent=2) + "\n")
        print(f"wrote {out_dir}/checks.json")

    if a.fail_under is not None:
        scores = [s for s in (ta["score"], tb["score"])
                  if s is not None]
        if scores and min(scores) < a.fail_under:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
