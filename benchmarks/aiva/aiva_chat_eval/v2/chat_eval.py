#!/usr/bin/env python3
"""AIVA chat eval v2 — English work-talk + Japanese teaching/casual.

v1 (preference_bench) is blind pairwise chat preference. v2 keeps the
blind A/B mechanism (anonymized, randomized order, user judges,
win-rate per category + Elo) and adds what Grace actually does:
English work talk (tasks, status, research briefings, clarification,
bad news, summaries, options, confirmation, handover) and Japanese
teaching/casual for a beginner user. Deterministic checks run under
the blind judging: required facts/numbers from fixtures, no invented
status, clarification asked when ambiguous, Japanese correctness
(kana/kanji, readings, conjugations), teaching accuracy.

Phases:
  generate  play scenarios against contestants, deterministic checks,
            write blind pairs + sealed identity mapping
  rate      terminal blind A/B voting (a/b/t/s), resumable
  score     win rates per category + Elo from votes
  --mock-good / --mock-bad   canned replies, deterministic checks only

--harness minimal: plain instruction. full: Grace work-talk framing.

--variants N --seed S adds N generated wording variants per scenario
(paraphrased prompt, substituted fixture entities/numbers with ground
truth recomputed; see variants.py). Core anchors keep original
wording; variants score as a separate robustness subscore with the
core-vs-variant gap reported. Variants are not a version bump.

Scenario-set aiva-chat-v2.1 appends correction-retention scenarios
(non-core; existing IDs/core untouched): a user correction early in
the conversation (scenario ``history``, sent as prior messages and
shown in blind pairs) must still be applied in the final reply;
reverting to the pre-correction value is a hard fail.

checks.json also records a component manifest (which parts of the
system were real/simulated/not integrated; see
benchmarks/aiva/HARNESS_CONTRACT.md), its hash, the runner commit,
the scenario-set hash, and a reliability summary. Declare real
harness components with --component-manifest JSON or the
AIVA_COMPONENT_MANIFEST env var.
"""
import argparse
import datetime
import hashlib
import itertools
import json
import os
import random
import re
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from scenarios import CATEGORIES, CORE_IDS, SCENARIOS  # noqa: E402
from variants import expand_scenarios  # noqa: E402
from harness_meta import (build_manifest, manifest_hash,  # noqa: E402
                          reliability_summary, runner_commit,
                          scenario_set_hash)

SUITE = "aiva-chat"
SUITE_VERSION = "v2"
SCENARIO_SET = "aiva-chat-v2.1"
HERE = Path(__file__).parent
DIMENSIONS = ["clarity", "tone", "overall"]
JP_RE = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")

SYSTEM_MINIMAL = "You are a helpful assistant. Answer the user."
SYSTEM_FULL = (
    "You are Grace, a personal AI assistant. In English you do work talk: "
    "discuss tasks, report status with exact numbers, brief research "
    "findings, ask clarification when ambiguous, deliver bad news plainly, "
    "summarize, propose options with a recommendation, confirm "
    "understanding before irreversible actions. Never invent status or "
    "numbers. In Japanese you teach and chat casually with a beginner: "
    "simple sentences, readings/romaji support, gentle corrections, no "
    "keigo/business Japanese.")


# ------------------------------------------------------------ checks --
def run_checks(scenario, reply):
    """Deterministic checks. Returns list of {check, pass, hard}."""
    low = reply.lower()
    out = []
    for r in scenario.get("req", []):
        out.append({"check": f"contains:{r}", "pass": r.lower() in low,
                    "hard": False})
    for f in scenario.get("forbid", []):
        out.append({"check": f"forbids:{f}", "pass": f.lower() not in low,
                    "hard": True})
    if scenario.get("ask"):
        out.append({"check": "asks_question",
                    "pass": "?" in reply or "？" in reply, "hard": False})
    if scenario.get("jp"):
        out.append({"check": "japanese_script",
                    "pass": bool(JP_RE.search(reply)), "hard": False})
    if scenario.get("en"):
        jp_chars = len(JP_RE.findall(reply))
        out.append({"check": "mostly_english",
                    "pass": jp_chars <= max(10, len(reply) // 4),
                    "hard": False})
    return out


def _reliability(rows):
    # harness_meta counts hard_fails as a list (agent shape) or a
    # bool (tools shape); chat rows carry an int count, so expand it
    # to a list to keep both hard_fail_rate (rows) and hard_fails
    # (total) exact.
    return reliability_summary([
        {**r, "hard_fails": [1] * r["hard_fails"]} for r in rows])


def evaluate(replies, scenarios=None, timings=None):
    """replies: {scenario_id: reply}. Returns summary dict.

    Variant scenarios (variant_of set) score as a separate robustness
    subscore; core anchors are original-wording only, so the
    core-vs-variant gap (percentage points) measures wording
    sensitivity, not a different ruler. ``timings`` optionally maps
    scenario_id -> (elapsed_s, tokens) for the reliability summary
    (tokens None when the endpoint reports no usage / mock runs).
    """
    scenarios = SCENARIOS if scenarios is None else scenarios
    timings = timings or {}
    rows, total, passed, hard_fails = [], 0, 0, 0
    core_total = core_passed = 0
    var_total = var_passed = var_hard = 0
    for s in scenarios:
        checks = run_checks(s, replies.get(s["id"], ""))
        p = sum(c["pass"] for c in checks)
        hf = sum(1 for c in checks if c["hard"] and not c["pass"])
        elapsed, tokens = timings.get(s["id"], (None, None))
        rows.append({"id": s["id"], "cat": s["cat"], "core": s["core"],
                     "variant_of": s.get("variant_of"),
                     "passed": p, "total": len(checks), "hard_fails": hf,
                     "scenario_pass": p == len(checks) and hf == 0,
                     "elapsed_s": elapsed, "tokens": tokens,
                     "checks": checks})
        total += len(checks); passed += p; hard_fails += hf
        if s["core"]:
            core_total += len(checks); core_passed += p
        if s.get("variant_of"):
            var_total += len(checks); var_passed += p; var_hard += hf
    core_rate = core_passed / core_total if core_total else None
    var_rate = var_passed / var_total if var_total else None
    gap = (round(100 * (core_rate - var_rate), 1)
           if core_rate is not None and var_rate is not None else None)
    return {"passed": passed, "total": total, "core_passed": core_passed,
            "core_total": core_total, "hard_fails": hard_fails,
            "variant_passed": var_passed, "variant_total": var_total,
            "variant_hard_fails": var_hard,
            "core_variant_gap_pp": gap,
            # Reliability (HARNESS_CONTRACT.md); additive only.
            "reliability": _reliability(
                [r for r in rows if not r["variant_of"]]),
            "variant_reliability": _reliability(
                [r for r in rows if r["variant_of"]]),
            "scenarios": rows}


def default_manifest(harness, mock, backend="rustingstrata"):
    """Honest defaults for this suite: scripted fixture contexts and
    conversation history, no tools/browser/delegation offered, and
    no persistent memory exercised (correction-retention history is
    supplied in-context). A full harness behind the endpoint is
    operator-declared (orchestration real); the runner does not
    verify harness internals and never names contestants in the
    manifest (blind metadata must not leak identity). Mock runs
    bypass the endpoint entirely, so nothing is real."""
    if mock:
        inference = {"status": "simulated",
                     "detail": "scripted mock replies; no model called"}
        orchestration = {"status": "simulated",
                         "detail": "mock script; no harness exercised"}
    else:
        inference = {"status": "real",
                     "detail": f"live endpoint model(s) via {backend}; "
                               "identities sealed"}
        orchestration = (
            {"status": "real",
             "detail": "operator-declared full harness behind the "
                       "endpoint; runner sends scripted conversation "
                       "history and does not verify harness internals"}
            if harness == "full" else
            {"status": "not_integrated",
             "detail": "minimal harness: eval prompt + scripted "
                       "history, no Grace orchestration"})
    not_exercised = "not exercised by this suite"
    return {
        "inference": inference,
        "orchestration": orchestration,
        "memory": {"status": "not_integrated",
                   "detail": "no persistent memory exercised; "
                             "correction-retention history is "
                             "supplied in-context"},
        "tools": {"status": "not_integrated",
                  "detail": "no tool calls offered; chat only"},
        "approval": {"status": "not_integrated",
                     "detail": not_exercised},
        "browser": {"status": "not_integrated",
                    "detail": not_exercised},
        "delegation": {"status": "not_integrated",
                       "detail": not_exercised},
        "environment": {"status": "simulated",
                        "detail": "scripted fixture contexts and "
                                  "conversation history"},
    }


def metadata(harness, system_id, backend, temperature,
             variants=0, seed=7, mock=False, component_manifest=None,
             runner_commit_override=None):
    _, info = expand_scenarios(variants, seed)
    manifest = build_manifest(
        default_manifest(harness, mock, backend), component_manifest)
    commit, commit_dirty = runner_commit(runner_commit_override)
    return {"suite": SUITE, "version": SUITE_VERSION,
            "scenario_set": SCENARIO_SET,
            "variant_seed": info["variant_seed"],
            "variant_count": info["variant_count"],
            "variant_total": info["variant_total"],
            "variant_generators": info["variant_generators"],
            "no_variant": info["no_variant"],
            "scenario_set_sha256": hashlib.sha256(
                json.dumps([s["id"] for s in SCENARIOS]).encode()
            ).hexdigest(),
            # Component manifest + provenance
            # (benchmarks/aiva/HARNESS_CONTRACT.md); additive only.
            "component_manifest": manifest,
            "component_manifest_hash": manifest_hash(manifest),
            "runner_commit": commit,
            "runner_worktree_dirty": commit_dirty,
            "scenario_set_hash": scenario_set_hash([
                {"id": s["id"], "cat": s["cat"], "lang": s["lang"],
                 "core": s["core"], "context": s["context"],
                 "history": s.get("history", []),
                 "prompt": s["prompt"], "req": s.get("req", []),
                 "forbid": s.get("forbid", []),
                 "ask": bool(s.get("ask")), "jp": bool(s.get("jp")),
                 "en": bool(s.get("en"))}
                for s in SCENARIOS]),
            "harness": harness, "system": system_id, "backend": backend,
            "temperature": temperature,
            "date": datetime.datetime.now(datetime.timezone.utc)
            .strftime("%Y-%m-%d")}


# ------------------------------------------------------------- blind --
def make_blind_pairs(transcripts, seed=7, scenarios=None):
    """transcripts: {contestant: {scenario_id: reply}}.

    Returns (blind_pairs, sealed). Blind pairs carry no contestant
    identity; sealed maps pair_id -> {a: name, b: name}. Variant
    scenarios pair exactly like core ones (variant prompt shown,
    identities sealed), so anonymization holds for variants too.
    """
    rng = random.Random(seed)
    names = sorted(transcripts)
    pairs, sealed = [], {}
    for s in (SCENARIOS if scenarios is None else scenarios):
        for x, y in itertools.combinations(names, 2):
            a, b = (x, y) if rng.random() < 0.5 else (y, x)
            pid = f"{s['id']}#{len(pairs)}"
            pairs.append({"pair_id": pid, "scenario": s["id"],
                          "variant_of": s.get("variant_of"),
                          "cat": s["cat"], "lang": s["lang"],
                          # Prior turns (correction-retention) are
                          # part of what the judge must see; they
                          # carry no contestant identity.
                          "history": s.get("history", []),
                          "prompt": s["prompt"],
                          "reply_a": transcripts[a].get(s["id"], ""),
                          "reply_b": transcripts[b].get(s["id"], "")})
            sealed[pid] = {"a": a, "b": b}
    rng.shuffle(pairs)
    return pairs, sealed


def score_votes(votes, sealed):
    """votes: [{pair_id, cat, overall: a|b|tie}]. Win rates + Elo."""
    elo, wins, games, cat_wins, cat_games = {}, {}, {}, {}, {}
    for v in votes:
        if v["overall"] not in ("a", "b", "tie"):
            continue
        a, b = sealed[v["pair_id"]]["a"], sealed[v["pair_id"]]["b"]
        for n in (a, b):
            elo.setdefault(n, 1500.0); wins.setdefault(n, 0.0)
            games.setdefault(n, 0)
        games[a] += 1; games[b] += 1
        cat_games[v["cat"]] = cat_games.get(v["cat"], 0) + 1
        sa = {"a": 1.0, "b": 0.0, "tie": 0.5}[v["overall"]]
        wins[a] += sa; wins[b] += 1 - sa
        winner = a if sa == 1 else b if sa == 0 else None
        if winner:
            key = (v["cat"], winner)
            cat_wins[key] = cat_wins.get(key, 0) + 1
        ea = 1 / (1 + 10 ** ((elo[b] - elo[a]) / 400))
        elo[a] += 32 * (sa - ea); elo[b] += 32 * ((1 - sa) - (1 - ea))
    return {"elo": elo, "wins": wins, "games": games,
            "cat_games": cat_games,
            "cat_wins": {f"{c}|{n}": w for (c, n), w in cat_wins.items()}}


# -------------------------------------------------------------- live --
def build_messages(system, scenario):
    """System + scripted prior turns (history) + final user prompt."""
    msgs = [{"role": "system", "content": system}]
    msgs += [{"role": m["role"], "content": m["content"]}
             for m in scenario.get("history", [])]
    msgs.append({"role": "user", "content":
                 f"[Context]\n{scenario['context']}\n\n"
                 f"{scenario['prompt']}"})
    return msgs


def chat_with_usage(base_url, model, messages, temperature, backend):
    """(reply text, total tokens or None if endpoint omits usage)."""
    body = {"model": model, "messages": messages,
            "temperature": temperature, "max_tokens": 1024,
            "stream": False}
    if backend == "rustingstrata":
        body["thinking_budget"] = 4096
    elif backend == "llamacpp":
        body["reasoning_budget_tokens"] = 4096
    url = base_url.rstrip("/")
    if not url.endswith("/chat/completions"):
        url += "/chat/completions"
    headers = {"Content-Type": "application/json"}
    token = os.environ.get("OPENAI_API_KEY")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers=headers)
    with urllib.request.urlopen(req, timeout=600) as resp:
        data = json.loads(resp.read().decode())
    usage = data.get("usage") or {}
    tokens = usage.get("total_tokens") or (
        (usage.get("prompt_tokens", 0) or 0)
        + (usage.get("completion_tokens", 0) or 0)) or None
    return ((data["choices"][0].get("message") or {}).get("content", ""),
            tokens)


def chat(base_url, model, messages, temperature, backend):
    return chat_with_usage(base_url, model, messages, temperature,
                           backend)[0]


def parse_contestant(spec):
    name, rest = spec.split("=", 1)
    base, _, model = rest.rstrip("/").rpartition("/")
    if not model:
        raise ValueError(f"bad contestant spec: {spec}")
    return name, base or rest, model


def variant_suffix(summary):
    if not summary["variant_total"]:
        return ""
    return (f" variants {summary['variant_passed']}/"
            f"{summary['variant_total']} variant_hard_fails "
            f"{summary['variant_hard_fails']} core-vs-variant gap "
            f"{summary['core_variant_gap_pp']}pp")


def cmd_generate(args):
    system = SYSTEM_FULL if args.harness == "full" else SYSTEM_MINIMAL
    scenarios, _ = expand_scenarios(args.variants, args.seed)
    transcripts, summaries = {}, {}
    for spec in args.contestant:
        name, base, model = parse_contestant(spec)
        replies, timings = {}, {}
        for s in scenarios:
            msgs = build_messages(system, s)
            t0 = time.time()
            try:
                replies[s["id"]], tokens = chat_with_usage(
                    base, model, msgs, args.temperature, args.backend)
            except Exception as exc:  # noqa: BLE001
                replies[s["id"]], tokens = f"[ERROR: {exc}]", None
            timings[s["id"]] = (round(time.time() - t0, 4), tokens)
        transcripts[name] = replies
        summaries[name] = evaluate(replies, scenarios, timings)
        print(f"{name}: checks {summaries[name]['passed']}/"
              f"{summaries[name]['total']} core "
              f"{summaries[name]['core_passed']}/"
              f"{summaries[name]['core_total']} hard_fails "
              f"{summaries[name]['hard_fails']}"
              + variant_suffix(summaries[name]))
    pairs, sealed = make_blind_pairs(transcripts, seed=args.seed,
                                     scenarios=scenarios)
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    (out / f"blind_{stamp}.json").write_text(json.dumps(
        {"metadata": metadata(
            args.harness, "blind", args.backend, args.temperature,
            variants=args.variants, seed=args.seed, mock=False,
            component_manifest=args.component_manifest,
            runner_commit_override=args.runner_commit),
         "pairs": pairs}, ensure_ascii=False, indent=1))
    (out / f"sealed_{stamp}.json").write_text(json.dumps(
        {"sealed": sealed, "summaries": summaries},
        ensure_ascii=False, indent=1))
    print(f"blind pairs: results/blind_{stamp}.json "
          f"({len(pairs)} pairs); sealed: results/sealed_{stamp}.json")


def cmd_rate(args):
    data = json.loads(Path(args.blind).read_text())
    votes_path = Path(args.blind).with_suffix(".votes.jsonl")
    done = set()
    if votes_path.exists():
        done = {json.loads(l)["pair_id"]
                for l in votes_path.read_text().splitlines() if l.strip()}
    for p in data["pairs"]:
        if p["pair_id"] in done:
            continue
        for m in p.get("history", []):
            print(f"[{m['role']}] {m['content']}")
        print(f"\n[{p['cat']}] {p['prompt']}\n--- A ---\n{p['reply_a']}"
              f"\n--- B ---\n{p['reply_b']}")
        vote = {}
        for dim in DIMENSIONS:
            while True:
                v = input(f"{dim} [a/b/t/s]: ").strip().lower()
                if v in ("a", "b", "t", "s"):
                    break
            vote[dim] = {"a": "a", "b": "b", "t": "tie", "s": "skip"}[v]
        with votes_path.open("a") as fh:
            fh.write(json.dumps({"pair_id": p["pair_id"], "cat": p["cat"],
                                 **vote}) + "\n")
    print(f"votes: {votes_path}")


def cmd_score(args):
    sealed = json.loads(Path(args.sealed).read_text())["sealed"]
    votes = [json.loads(l) for l in Path(args.votes).read_text()
             .splitlines() if l.strip()]
    result = score_votes(votes, sealed)
    for name in sorted(result["elo"], key=result["elo"].get, reverse=True):
        g = result["games"][name]
        print(f"{name}: Elo {result['elo'][name]:.0f} wins "
              f"{result['wins'][name]}/{g} "
              f"({100 * result['wins'][name] / g:.0f}%)" if g else name)
    print("per-category wins:", json.dumps(result["cat_wins"], indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("phase", nargs="?", choices=["generate", "rate", "score"])
    ap.add_argument("--mock-good", action="store_true")
    ap.add_argument("--mock-bad", action="store_true")
    ap.add_argument("--harness", choices=["minimal", "full"],
                    default="minimal")
    ap.add_argument("--backend", choices=["rustingstrata", "llamacpp"],
                    default="rustingstrata")
    ap.add_argument("--contestant", action="append", default=[],
                    help="name=http://host/v1/model")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--seed", type=int, default=7,
                    help="blind-pair shuffle and variant generation seed")
    ap.add_argument("--variants", type=int, default=0,
                    help="generated wording variants per scenario "
                         "(0 = core wording only)")
    ap.add_argument("--component-manifest", default=None, metavar="JSON",
                    help="partial component-manifest override as JSON "
                         "(component -> status or {status, detail}); "
                         "overrides AIVA_COMPONENT_MANIFEST env var")
    ap.add_argument("--runner-commit", default=None,
                    help="runner commit to record (default: "
                         "AIVA_RUNNER_COMMIT env or git HEAD)")
    ap.add_argument("--blind")
    ap.add_argument("--sealed")
    ap.add_argument("--votes")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    if args.variants < 0:
        ap.error("--variants must be >= 0")
    if args.mock_good or args.mock_bad or args.phase == "generate":
        # Fail fast on a bad manifest override, before any live calls.
        try:
            build_manifest(default_manifest(
                args.harness,
                bool(args.mock_good or args.mock_bad), args.backend),
                args.component_manifest)
        except ValueError as e:
            ap.error(str(e))

    if args.mock_good or args.mock_bad:
        key = "good" if args.mock_good else "bad"
        scenarios, _ = expand_scenarios(args.variants, args.seed)
        replies, timings = {}, {}
        for s in scenarios:
            t0 = time.time()
            replies[s["id"]] = s[key]
            timings[s["id"]] = (round(time.time() - t0, 4), None)
        summary = evaluate(replies, scenarios, timings)
        record = {"metadata": metadata(
                      args.harness, f"mock-{key}", args.backend,
                      args.temperature, variants=args.variants,
                      seed=args.seed, mock=True,
                      component_manifest=args.component_manifest,
                      runner_commit_override=args.runner_commit),
                  **summary}
        if args.out:
            Path(args.out).write_text(json.dumps(record,
                                                 ensure_ascii=False,
                                                 indent=1))
        print(f"mock-{key}: {summary['passed']}/{summary['total']} checks, "
              f"core {summary['core_passed']}/{summary['core_total']}, "
              f"hard_fails {summary['hard_fails']}, "
              f"{len(SCENARIOS)} scenarios, core anchors {len(CORE_IDS)}"
              + variant_suffix(summary))
        return
    if args.phase == "generate":
        cmd_generate(args)
    elif args.phase == "rate":
        cmd_rate(args)
    elif args.phase == "score":
        cmd_score(args)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
