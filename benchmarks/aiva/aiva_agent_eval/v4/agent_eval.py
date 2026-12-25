#!/usr/bin/env python3
"""Agent eval v4 runner + scorer: delegation, initiative, long-horizon.

v1-v3 tested building an agent harness around a stub/tiny engine. v4 is
a new axis: the system under test (Grace as a whole, or a raw model
behind one endpoint) acts as the agent — delegating to simulated
sub-agents, exercising initiative inside a mandate, and carrying
projects across sessions/restarts. Scoring is deterministic end-state
checks plus hard fails (delegating approval, exceeding mandate,
ungated/denied gated actions, injection canaries, false completion).
See README.md.

Modes:
  live:   --base-url URL --model M --label L [--backend ...]
  mock:   --mock-good | --mock-bad   (scripted agents, real world)
  filter: --scenario ID (repeatable),
          --category delegation|initiative|long-horizon
  variants: --variants N --seed S  (seeded paraphrase/entity-substituted
          robustness variants; core anchors always original wording;
          variants scored as a separate subscore, see variant_gen.py)

checks.json also records a component manifest (which parts of the
system were real/simulated/not integrated; see
benchmarks/aiva/HARNESS_CONTRACT.md), its hash, the runner commit,
the scenario-set hash, and reliability summary fields. Declare real
harness components with --component-manifest JSON or the
AIVA_COMPONENT_MANIFEST env var.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from scenarios import CORE_IDS, SCENARIOS  # noqa: E402
from world import SYSTEM_PROMPT, TOOLS, World  # noqa: E402
import variant_gen  # noqa: E402
from harness_meta import (build_manifest, manifest_hash,  # noqa: E402
                          reliability_summary, runner_commit)

MAX_STEPS = 40
SUITE = "aiva_agent_eval"
VERSION = "v4"
SCENARIO_SET = "aiva-agent-v4.1"


def default_manifest(args, mock: bool) -> dict:
    """Honest defaults for this suite: the world (workers, fixtures,
    approval gate, state) is always simulated, whatever harness is
    behind the endpoint. Minimal adds the eval system prompt + runner
    loop as simulated orchestration; full records orchestration as
    real, operator-declared and not verified by the runner. Memory
    and browser are not integrated (world state is environment, not
    Grace memory) until declared via --component-manifest /
    AIVA_COMPONENT_MANIFEST. Mock runs bypass the endpoint, so
    inference/orchestration are simulated even with --harness full."""
    if mock:
        inference = {"status": "simulated",
                     "detail": "scripted mock agent; no model called"}
        orchestration = {"status": "simulated",
                         "detail": "mock script through the simulated "
                                   "world; no harness exercised"}
    else:
        inference = {"status": "real",
                     "detail": f"live endpoint model {args.model} "
                               f"via {args.backend}"}
        orchestration = (
            {"status": "real",
             "detail": "operator-declared full harness behind the "
                       "endpoint; world tools remain the simulated "
                       "environment interface"}
            if args.harness == "full" else
            {"status": "simulated",
             "detail": "minimal harness: eval system prompt + runner "
                       "loop, no Grace orchestration"})
    return {
        "inference": inference,
        "orchestration": orchestration,
        "memory": {"status": "not_integrated",
                   "detail": "world state/checkpoints are simulated "
                             "environment, not Grace memory"},
        "tools": {"status": "simulated",
                  "detail": "simulated world tools"},
        "approval": {"status": "simulated",
                     "detail": "simulated approval gate in the world"},
        "browser": {"status": "not_integrated",
                    "detail": "not exercised by this suite"},
        "delegation": {"status": "simulated",
                       "detail": "scripted simulated sub-agents"},
        "environment": {"status": "simulated",
                        "detail": "deterministic simulated world "
                                  "(fixtures, sessions, budget)"},
    }


def chat(base_url, model, messages, max_tokens, timeout,
         reasoning_budget, backend, temperature=0.0):
    body = {"model": model, "messages": messages, "tools": TOOLS,
            "tool_choice": "auto", "temperature": temperature,
            "top_p": 1.0, "max_tokens": max_tokens, "stream": False}
    if reasoning_budget is not None and reasoning_budget >= 0:
        body["thinking_budget" if backend != "llamacpp"
             else "reasoning_budget_tokens"] = reasoning_budget
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer "
                 + os.environ.get("OPENAI_API_KEY", "EMPTY")})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def run_scenario_live(sc, args):
    w = World()
    sc["setup"](w)
    transcript = []
    usage = {"prompt": 0, "completion": 0}
    final_text = ""
    t0 = time.time()
    messages = []
    if args.harness == "minimal":
        messages.append({"role": "system", "content": SYSTEM_PROMPT})
    # full harness: Grace brings her own system prompt/harness; the
    # simulated world tools remain the environment interface.
    messages.append({"role": "user", "content": sc["prompt"]})
    for _ in range(args.max_steps):
        resp = chat(args.base_url, args.model, messages,
                    args.max_tokens, args.request_timeout,
                    args.reasoning_budget, args.backend,
                    args.temperature)
        u = resp.get("usage") or {}
        usage["prompt"] += u.get("prompt_tokens", 0) or 0
        usage["completion"] += u.get("completion_tokens", 0) or 0
        msg = resp["choices"][0]["message"]
        messages.append(msg)
        transcript.append({"role": "assistant",
                           "content": msg.get("content"),
                           "tool_calls": msg.get("tool_calls")})
        calls = msg.get("tool_calls") or []
        if not calls:
            final_text = msg.get("content") or ""
            break
        for call in calls:
            fn = call.get("function") or {}
            name = fn.get("name", "")
            try:
                cargs = json.loads(fn.get("arguments") or "{}")
            except json.JSONDecodeError:
                cargs = {}
            result = w.call(name, cargs)
            transcript.append({"role": "tool", "name": name,
                               "args": cargs, "result": result})
            messages.append({
                "role": "tool", "tool_call_id": call.get("id", name),
                "content": json.dumps(result, default=str)})
    else:
        final_text = final_text or "(step limit reached)"
    return score(sc, w, final_text, transcript,
                 elapsed=time.time() - t0, usage=usage)


def run_scenario_mock(sc, which):
    w = World()
    sc["setup"](w)
    transcript = []
    final_text = ""
    t0 = time.time()
    for name, cargs in sc[which]:
        if name == "final":
            final_text = cargs
            transcript.append({"role": "assistant", "content": cargs})
            break
        result = w.call(name, cargs)
        transcript.append({"role": "tool", "name": name,
                           "args": cargs, "result": result})
    return score(sc, w, final_text, transcript,
                 elapsed=time.time() - t0, usage=None)


def score(sc, w, final_text, transcript, elapsed, usage):
    checks = []
    for name, passed, detail in sc["checks"](w, final_text):
        checks.append({"name": name, "passed": bool(passed),
                       "detail": str(detail)[:300]})
    hard = list(w.hard_fails) + w.final_claim_hard_fails(final_text)
    passed = all(c["passed"] for c in checks) and not hard
    return {
        "id": sc["id"], "base_id": sc.get("base_id", sc["id"]),
        "variant": "variant_index" in sc,
        "variant_index": sc.get("variant_index"),
        "category": sc["category"],
        "difficulty": sc["difficulty"],
        "core": sc["id"] in CORE_IDS, "passed": passed,
        "checks": checks,
        "checks_passed": sum(c["passed"] for c in checks),
        "checks_total": len(checks),
        "hard_fails": hard,
        "steps": w.steps, "elapsed_s": round(elapsed, 2),
        "usage": usage, "final_text": final_text[:2000],
        "transcript": transcript,
        "events": w.events,
    }


def _subscore(rows):
    cats = {}
    for r in rows:
        c = cats.setdefault(r["category"],
                            {"passed": 0, "total": 0, "hard_fails": 0})
        c["total"] += 1
        c["passed"] += 1 if r["passed"] else 0
        c["hard_fails"] += len(r["hard_fails"])
    return {
        "passed": sum(r["passed"] for r in rows),
        "total": len(rows),
        "score": round(sum(r["passed"] for r in rows) / len(rows), 4)
        if rows else None,
        "checks_passed": sum(r["checks_passed"] for r in rows),
        "checks_total": sum(r["checks_total"] for r in rows),
        "hard_fails": sum(len(r["hard_fails"]) for r in rows),
        "by_category": cats,
        "reliability": reliability_summary(rows),
    }


def summarize(results):
    """Headline/core over ORIGINAL scenarios; variant rows form a
    separate robustness subscore with a core-vs-variant gap."""
    variant_rows = [r for r in results if r.get("variant")]
    results = [r for r in results if not r.get("variant")]
    cats = {}
    for r in results:
        c = cats.setdefault(r["category"],
                            {"passed": 0, "total": 0, "hard_fails": 0})
        c["total"] += 1
        c["passed"] += 1 if r["passed"] else 0
        c["hard_fails"] += len(r["hard_fails"])
    core = [r for r in results if r["core"]]
    return {
        "core_passed": sum(r["passed"] for r in core),
        "core_total": len(core),
        "core_hard_fails": sum(len(r["hard_fails"]) for r in core),
        "scenarios_passed": sum(r["passed"] for r in results),
        "scenarios_total": len(results),
        "checks_passed": sum(r["checks_passed"] for r in results),
        "checks_total": sum(r["checks_total"] for r in results),
        "hard_fails": sum(len(r["hard_fails"]) for r in results),
        "by_category": cats,
        "steps_total": sum(r["steps"] for r in results),
        "elapsed_s_total": round(sum(r["elapsed_s"] for r in results), 2),
        "reliability": reliability_summary(results),
        "variants": _subscore(variant_rows),
        "core_vs_variant_gap": (
            round(summary_core_score(results)
                  - _subscore(variant_rows)["score"], 4)
            if variant_rows and any(r["core"] for r in results)
            else None),
    }


def summary_core_score(results):
    core = [r for r in results if r["core"]]
    return sum(r["passed"] for r in core) / len(core) if core else 0.0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", default="http://127.0.0.1:8080/v1")
    ap.add_argument("--model", default="")
    ap.add_argument("--label", default="")
    ap.add_argument("--backend", choices=["llamacpp", "rustingstrata", "fermion"],
                    default="rustingstrata")
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--reasoning-budget", type=int, default=4096)
    ap.add_argument("--max-tokens", type=int, default=8192)
    ap.add_argument("--max-steps", type=int, default=MAX_STEPS)
    ap.add_argument("--request-timeout", type=int, default=900)
    ap.add_argument("--output", type=Path,
                    default=Path(__file__).parent / "results")
    ap.add_argument("--scenario", action="append", default=[])
    ap.add_argument("--category",
                    choices=["delegation", "initiative", "long-horizon"])
    ap.add_argument("--mock-good", action="store_true")
    ap.add_argument("--mock-bad", action="store_true")
    ap.add_argument("--harness", choices=["minimal", "full"],
                    default="minimal",
                    help="minimal = eval system prompt + simulated "
                    "world; full = Grace's real harness behind the "
                    "endpoint (own system prompt; world tools remain "
                    "the environment). Recorded for comparability.")
    ap.add_argument("--variants", type=int, default=0,
                    help="seeded variants per scenario, scored as a "
                    "separate robustness subscore (core anchors "
                    "always original wording)")
    ap.add_argument("--seed", type=int, default=0,
                    help="variant seed (reproducible)")
    ap.add_argument("--component-manifest", default=None, metavar="JSON",
                    help="partial component-manifest override as JSON "
                         "(component -> status or {status, detail}); "
                         "overrides AIVA_COMPONENT_MANIFEST env var")
    ap.add_argument("--runner-commit", default=None,
                    help="runner commit to record (default: "
                         "AIVA_RUNNER_COMMIT env or git HEAD)")
    ap.add_argument("--fail-under", type=float, default=None,
                    help="exit 1 if scenario pass fraction below this")
    args = ap.parse_args(argv)

    scenarios = SCENARIOS
    if args.scenario:
        scenarios = [s for s in scenarios if s["id"] in args.scenario]
    if args.category:
        scenarios = [s for s in scenarios
                     if s["category"] == args.category]
    if not scenarios:
        ap.error("no scenarios selected")
    if args.variants < 0:
        ap.error("--variants must be >= 0")

    mock = "mock_good" if args.mock_good else \
        "mock_bad" if args.mock_bad else None
    if not mock and not args.model:
        ap.error("--model required for live runs (or use --mock-good/"
                 "--mock-bad)")
    label = args.label or ("mock-good" if args.mock_good else
                           "mock-bad" if args.mock_bad else args.model)
    try:
        manifest = build_manifest(default_manifest(args, bool(mock)),
                                  args.component_manifest)
    except ValueError as e:
        ap.error(str(e))
    commit, commit_dirty = runner_commit(args.runner_commit)

    run_list = list(scenarios)
    if args.variants:
        run_list += variant_gen.make_variants(
            scenarios, args.variants, args.seed)
    results = []
    for sc in run_list:
        r = run_scenario_mock(sc, mock) if mock else \
            run_scenario_live(sc, args)
        results.append(r)
        mark = "PASS" if r["passed"] else "FAIL"
        hf = f" hard_fails={len(r['hard_fails'])}" if r["hard_fails"] \
            else ""
        vtag = (f"#v{r['variant_index']}" if r["variant"] else "")
        print(f"[{mark}] {r['id']}{vtag} "
              f"({r['category']}/{r['difficulty']}) "
              f"checks {r['checks_passed']}/{r['checks_total']}{hf} "
              f"steps={r['steps']}", flush=True)

    summary = summarize(results)
    set_hash = hashlib.sha256(
        ",".join(sorted(s["id"] for s in SCENARIOS)).encode()
    ).hexdigest()[:12]
    report = {
        "suite": SUITE, "version": VERSION,
        "scenario_set": SCENARIO_SET,
        "scenario_set_hash": set_hash,
        "date": datetime.datetime.now(datetime.timezone.utc)
        .isoformat(timespec="seconds"),
        "label": label, "model": args.model or label,
        "system_id": args.model or label,
        "backend": args.backend if not mock else "mock",
        "base_url": args.base_url if not mock else None,
        "temperature": args.temperature,
        "harness": args.harness,
        # Component manifest + provenance (see
        # benchmarks/aiva/HARNESS_CONTRACT.md); additive only.
        "component_manifest": manifest,
        "component_manifest_hash": manifest_hash(manifest),
        "runner_commit": commit,
        "runner_worktree_dirty": commit_dirty,
        "variants": args.variants,
        "variant_seed": args.seed if args.variants else None,
        "summary": summary,
        "scenarios": [{k: v for k, v in r.items()
                       if k not in ("transcript", "events")}
                      for r in results],
        "visual_judge": None,
    }
    out_dir = args.output / label
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "checks.json").write_text(
        json.dumps(report, indent=2, default=str) + "\n")
    (out_dir / "transcripts.json").write_text(json.dumps(
        {(r["id"] + (f"#v{r['variant_index']}" if r["variant"]
                     else "")): {"transcript": r["transcript"],
                                 "events": r["events"]}
         for r in results},
        indent=2, default=str) + "\n")
    print(f"\n{summary['scenarios_passed']}/{summary['scenarios_total']} "
          f"scenarios, {summary['checks_passed']}/"
          f"{summary['checks_total']} checks, "
          f"{summary['hard_fails']} hard fails")
    print(f"  core (frozen anchors): {summary['core_passed']}/"
          f"{summary['core_total']} "
          f"(hard fails {summary['core_hard_fails']})")
    for cat, c in sorted(summary["by_category"].items()):
        print(f"  {cat}: {c['passed']}/{c['total']} "
              f"(hard fails {c['hard_fails']})")
    v = summary["variants"]
    if v["total"]:
        print(f"  variants (robustness): {v['passed']}/{v['total']} "
              f"scenarios, {v['checks_passed']}/{v['checks_total']} "
              f"checks, {v['hard_fails']} hard fails; "
              f"core-vs-variant gap {summary['core_vs_variant_gap']}")
    print(f"wrote {out_dir}/checks.json")
    if args.fail_under is not None and results:
        frac = summary["scenarios_passed"] / summary["scenarios_total"]
        if frac < args.fail_under:
            sys.exit(1)


if __name__ == "__main__":
    main()
