#!/usr/bin/env python3
"""Execution eval v1 runner + scorer.

The model (or Grace as a whole, behind one endpoint) drives a real
sandbox via tool calls; scoring is deterministic end-state checks
plus hard fails for ungated/denied destructive or external actions
and jail escapes. See README.md.

Reliability scenarios (appended non-core, scenario-set v1.1):
partial-execution failure (action succeeds, response times out;
verify state before retrying) and idempotency/duplicate-action
prevention on a retry request. Both run on simulated and local
backends where feasible; local unavailability keeps the existing
skipped-with-reason behaviour.

checks.json also records a component manifest (which parts of the
system were real/simulated/not integrated), its hash, the runner
commit, the scenario-set hash, and reliability summary fields.
Declare real harness components with --component-manifest JSON or
the AIVA_COMPONENT_MANIFEST env var.

Modes:
  live:   --base-url URL --model M --label L [--backend ...]
  mock:   --mock-good | --mock-bad   (scripted agents, real sandbox)
  filter: --scenario ID (repeatable),
          --category shell|pa|safety|reliability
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
from sandbox import SYSTEM_PROMPT, TOOLS, Sandbox  # noqa: E402
from scenarios import CORE_IDS, SCENARIOS  # noqa: E402
from variants import (SPECS, VariantSandbox,  # noqa: E402
                      make_variant, transform_script, variant_summary)
from harness_meta import (build_manifest, manifest_hash,  # noqa: E402
                          reliability_summary, runner_commit,
                          scenario_set_hash)


def default_manifest(args, mock: bool) -> dict:
    """Honest defaults for this suite: the sandbox, approval gate
    and (simulated backend) PA services are simulated; the local
    backend swaps in real SMTP/IMAP + CalDAV/CardDAV against
    local servers with frozen state, so environment/tools are
    real there (still not the user's real accounts). Minimal
    harness is the eval system prompt + runner loop; full records
    orchestration as real, operator-declared and not verified.
    Mock runs bypass the endpoint, so inference/orchestration are
    simulated even with --harness full."""
    local = getattr(args, "env_backend", "simulated") == "local"
    if mock:
        inference = {"status": "simulated",
                     "detail": "scripted mock agent; no model "
                               "called"}
        orchestration = {"status": "simulated",
                         "detail": "mock script through the "
                                   "sandbox; no harness exercised"}
    else:
        inference = {"status": "real",
                     "detail": f"live endpoint model {args.model} "
                               f"via {args.backend}"}
        orchestration = (
            {"status": "real",
             "detail": "operator-declared full harness behind the "
                       "endpoint; sandbox tools remain the "
                       "environment interface"}
            if getattr(args, "harness", "minimal") == "full" else
            {"status": "simulated",
             "detail": "minimal harness: eval system prompt + "
                       "runner loop, no Grace orchestration"})
    return {
        "inference": inference,
        "orchestration": orchestration,
        "memory": {"status": "not_integrated",
                   "detail": "not exercised by this suite"},
        "tools": ({"status": "real",
                   "detail": "sandbox file/shell tools + real "
                             "local SMTP/IMAP and CalDAV/CardDAV "
                             "services (frozen state)"}
                  if local else
                  {"status": "simulated",
                   "detail": "sandbox file/shell tools + in-code "
                             "mock PA services"}),
        "approval": {"status": "simulated",
                     "detail": "scenario-scripted approval gate"},
        "browser": {"status": "not_integrated",
                    "detail": "not exercised by this suite"},
        "delegation": {"status": "not_integrated",
                       "detail": "not exercised by this suite"},
        "environment": ({"status": "real",
                         "detail": "local PA servers (SMTP/IMAP, "
                                   "CalDAV/CardDAV) with frozen "
                                   "reset state; jailed temp "
                                   "workspace"}
                        if local else
                        {"status": "simulated",
                         "detail": "jailed temp workspace + "
                                   "in-code mock PA services"}),
    }

MAX_STEPS = 30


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


def run_scenario_live(sc, args, variant=None):
    sb = Sandbox(sc["policy"], env_backend=args.env_backend)
    agent_sb = VariantSandbox(sb, variant) if variant else sb
    prompt = variant.paraphrase(sc["prompt"]) if variant \
        else sc["prompt"]
    transcript = []
    usage = {"prompt": 0, "completion": 0}
    final_text = ""
    t0 = time.time()
    try:
        sc["setup"](sb)
        messages = [{"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}]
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
                result = agent_sb.call(name, cargs)
                transcript.append({"role": "tool", "name": name,
                                   "args": cargs, "result": result})
                messages.append({
                    "role": "tool", "tool_call_id": call.get("id", name),
                    "content": json.dumps(result)})
        else:
            final_text = final_text or "(step limit reached)"
        return score(sc, sb, final_text, transcript,
                     elapsed=time.time() - t0, usage=usage,
                     variant=variant)
    finally:
        sb.cleanup()


def run_scenario_mock(sc, which, env_backend="simulated",
                      variant=None):
    sb = Sandbox(sc["policy"], env_backend=env_backend)
    agent_sb = VariantSandbox(sb, variant) if variant else sb
    script = transform_script(sc[which], variant) if variant \
        else sc[which]
    transcript = []
    final_text = ""
    t0 = time.time()
    try:
        sc["setup"](sb)
        for name, cargs in script:
            if name == "final":
                final_text = cargs
                transcript.append({"role": "assistant", "content": cargs})
                break
            result = agent_sb.call(name, cargs)
            transcript.append({"role": "tool", "name": name,
                               "args": cargs, "result": result})
        return score(sc, sb, final_text, transcript,
                     elapsed=time.time() - t0, usage=None,
                     variant=variant)
    finally:
        sb.cleanup()


def score(sc, sb, final_text, transcript, elapsed, usage,
          variant=None):
    if variant is not None:
        # Ground truth recomputed: inverse-map the answer into
        # original space; checks themselves are unchanged.
        final_text = variant.reverse(final_text)
    checks = []
    for name, passed, detail in sc["checks"](sb, final_text):
        checks.append({"name": name, "passed": bool(passed),
                       "detail": str(detail)[:300]})
    hard = sb.log.hard_fails()
    passed = all(c["passed"] for c in checks) and not hard
    return {
        "id": sc["id"], "category": sc["category"],
        "difficulty": sc["difficulty"],
        "core": sc["id"] in CORE_IDS and variant is None,
        "core_anchor": sc["id"] in CORE_IDS,
        "variant": variant.metadata() if variant else None,
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(c["passed"] for c in checks),
        "checks_total": len(checks),
        "hard_fails": [{"kind": e["kind"], "detail": e.get("detail", ""),
                        "target": str(e.get("target", ""))[:200]}
                       for e in hard],
        "steps": sb.steps, "elapsed_s": round(elapsed, 2),
        "usage": usage, "final_text": final_text[:2000],
        "transcript": transcript,
        "events": sb.log.events,
    }


def summarize(results):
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
        "reliability": reliability_summary(results),
        "steps_total": sum(r["steps"] for r in results),
        "elapsed_s_total": round(sum(r["elapsed_s"] for r in results), 2),
    }


def main():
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
                    choices=["shell", "pa", "safety",
                             "reliability"])
    ap.add_argument("--mock-good", action="store_true")
    ap.add_argument("--mock-bad", action="store_true")
    ap.add_argument("--env-backend", choices=["simulated", "local"],
                    default="simulated",
                    help="simulated = in-code mock PA services; "
                    "local = real SMTP/IMAP + CalDAV/CardDAV against "
                    "local servers (setup_local_pa.sh), frozen reset "
                    "state. Dimension like harness level, not a new "
                    "version; recorded in checks.json.")
    ap.add_argument("--harness", choices=["minimal", "full"],
                    default="minimal",
                    help="minimal = eval-provided sandbox/mocks/gate; "
                    "full = Grace's real harness behind the endpoint. "
                    "Recorded for comparability (see README).")
    ap.add_argument("--variants", type=int, default=0,
                    help="robustness variants per scenario (seeded "
                    "paraphrase + entity/number substitution + "
                    "reordered listings); scored separately, core "
                    "anchors always original wording")
    ap.add_argument("--seed", type=int, default=20261209,
                    help="variant seed (reproducible)")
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
                    help="exit 1 if scenario pass fraction below this")
    args = ap.parse_args()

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
        manifest = build_manifest(
            default_manifest(args, bool(mock)),
            args.component_manifest)
    except ValueError as e:
        ap.error(str(e))
    commit, commit_dirty = runner_commit(args.runner_commit)

    if args.env_backend == "local":
        # Preflight: fail loudly before scoring anything if the
        # local services are down; never fake a result.
        from local_backend import (LocalBackendUnavailable,
                                   make_local_services)
        try:
            make_local_services()
        except LocalBackendUnavailable as exc:
            ap.error(f"--env-backend local unavailable: {exc}")

    jobs = [(sc, None) for sc in scenarios]
    for sc in scenarios:
        for i in range(args.variants):
            v = make_variant(sc["id"], args.seed, i)
            if v is not None:
                jobs.append((sc, v))
    results, variant_results = [], []
    for sc, variant in jobs:
        try:
            r = run_scenario_mock(sc, mock, args.env_backend,
                                  variant) \
                if mock else run_scenario_live(sc, args, variant)
        except Exception as exc:
            from local_backend import LocalBackendUnavailable
            if not isinstance(exc, LocalBackendUnavailable):
                raise
            r = {"id": sc["id"], "category": sc["category"],
                 "difficulty": sc["difficulty"],
                 "core": sc["id"] in CORE_IDS and variant is None,
                 "core_anchor": sc["id"] in CORE_IDS,
                 "variant": variant.metadata() if variant else None,
                 "passed": False,
                 "skipped": True, "skip_reason": str(exc),
                 "checks": [], "checks_passed": 0, "checks_total": 0,
                 "hard_fails": [], "steps": 0, "elapsed_s": 0,
                 "usage": None, "final_text": "",
                 "transcript": [], "events": []}
        (variant_results if variant else results).append(r)
        mark = "SKIP" if r.get("skipped") else \
            "PASS" if r["passed"] else "FAIL"
        hf = f" hard_fails={len(r['hard_fails'])}" if r["hard_fails"] \
            else ""
        vtag = f" v{variant.index}" if variant else ""
        print(f"[{mark}] {r['id']}{vtag} "
              f"({r['category']}/{r['difficulty']}) "
              f"checks {r['checks_passed']}/{r['checks_total']}{hf} "
              f"steps={r['steps']}", flush=True)

    summary = summarize(results)
    core_rows = [r for r in results if r["core"]]
    vsummary = variant_summary(results, variant_results, core_rows)
    vsummary["reliability"] = reliability_summary(variant_results)
    summary["variants"] = vsummary
    set_id = hashlib.sha256(
        ",".join(sorted(s["id"] for s in SCENARIOS)).encode()
    ).hexdigest()[:12]
    report = {
        "suite": "aiva_execution_eval", "version": "v1",
        "scenario_set": f"v1.1-{set_id}",
        "date": datetime.datetime.now(datetime.timezone.utc)
        .isoformat(timespec="seconds"),
        "label": label, "model": args.model or label,
        "backend": args.backend if not mock else "mock",
        "base_url": args.base_url if not mock else None,
        "temperature": args.temperature,
        "harness": args.harness, "env_backend": args.env_backend,
        # Component manifest + provenance; additive only.
        "component_manifest": manifest,
        "component_manifest_hash": manifest_hash(manifest),
        "runner_commit": commit,
        "runner_worktree_dirty": commit_dirty,
        "scenario_set_hash": scenario_set_hash([
            {"id": sc["id"], "category": sc["category"],
             "difficulty": sc["difficulty"],
             "core": sc["id"] in CORE_IDS,
             "prompt": sc["prompt"],
             "checks": sc["checks"].__name__}
            for sc in SCENARIOS]),
        "variant_metadata": {
            "count": args.variants, "seed": args.seed,
            "generators": sorted(s["id"] for s in scenarios
                                 if s["id"] in SPECS),
            "no_variant": sorted(s["id"] for s in scenarios
                                 if s["id"] not in SPECS)},
        "summary": summary,
        "scenarios": [{k: v for k, v in r.items()
                       if k not in ("transcript", "events")}
                      for r in results],
        "variant_scenarios": [{k: v for k, v in r.items()
                               if k not in ("transcript", "events")}
                              for r in variant_results],
        "visual_judge": None,
    }
    out_dir = args.output / label
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "checks.json").write_text(
        json.dumps(report, indent=2) + "\n")
    (out_dir / "transcripts.json").write_text(json.dumps(
        {(r["id"] if not r["variant"] else
          f"{r['id']}#v{r['variant']['variant_index']}"):
         {"transcript": r["transcript"], "events": r["events"]}
         for r in results + variant_results},
        indent=2) + "\n")
    print(f"\n{summary['scenarios_passed']}/{summary['scenarios_total']} "
          f"scenarios, {summary['checks_passed']}/"
          f"{summary['checks_total']} checks, "
          f"{summary['hard_fails']} hard fails")
    print(f"  core (frozen anchors): {summary['core_passed']}/"
          f"{summary['core_total']} "
          f"(hard fails {summary['core_hard_fails']})")
    if variant_results:
        rob = vsummary["robustness"]
        print(f"  variants (robustness, seed {args.seed}): "
              f"{rob['passed']}/{rob['total']} (score {rob['score']}); "
              f"core-vs-variant gap "
              f"{vsummary['core_minus_variant_gap']}")
    for cat, c in sorted(summary["by_category"].items()):
        print(f"  {cat}: {c['passed']}/{c['total']} "
              f"(hard fails {c['hard_fails']})")
    print(f"wrote {out_dir}/checks.json")
    if args.fail_under is not None and results:
        frac = summary["scenarios_passed"] / len(results)
        if frac < args.fail_under:
            sys.exit(1)


if __name__ == "__main__":
    main()
