#!/usr/bin/env python3
"""AIVA tools eval v3: fieldwork, faults, and cross-file inconsistencies.

Unlike v2's scripted file-writing drills, v3 gives a natural-language goal and
a messy sandbox. Each scenario injects one realistic tool fault (truncated
read, failed write, shell timeout) and hides at least one data inconsistency
the model must notice. Scoring is still deterministic file-state + transcript;
fault handling is reported separately so a fast wrong answer cannot hide.

Scenarios:
  1. reconcile - merge two warehouse CSVs, flag zero stock, catch a bad total
  2. migrate   - migrate JSON config to .env and list a legacy conflict
  3. triage    - count log errors per service and name the top error

Usage:
  tools_eval.py --base-url http://127.0.0.1:8081/v1 --model agents-a1 \
    --backend rustingstrata --label agents-a1-v3-tools --output <outdir>
"""
from __future__ import annotations
import argparse
import csv
import io
import json
import os
import re
import shutil
import subprocess
import time
import urllib.request
from pathlib import Path

SYSTEM = """You are a careful operations agent working in a sandbox. You have
four tools: run_shell, read_file, write_file, list_dir. Call them through the
API's native tool-calling interface, not as prose. Paths are relative to the
sandbox root. Do one meaningful action per turn.

Tool results are not always trustworthy: a read may be truncated, a write may
fail, or a command may time out. Inspect results, retry or choose another path
when something looks incomplete, and verify your final files before you stop.
When done, reply with a short plain-text summary and no tool call."""

TOOLS = [
    {"type": "function", "function": {
        "name": "run_shell",
        "description": "Run a bash command in the sandbox. Returns stdout, stderr, exit code.",
        "parameters": {"type": "object", "properties": {
            "command": {"type": "string"}}, "required": ["command"]}}},
    {"type": "function", "function": {
        "name": "read_file",
        "description": "Read a UTF-8 text file. Returns its contents.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {
        "name": "write_file",
        "description": "Write (overwrite) a UTF-8 text file, creating parent dirs.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}, "content": {"type": "string"}},
            "required": ["path", "content"]}}},
    {"type": "function", "function": {
        "name": "list_dir",
        "description": "List a directory (relative). Omit path for the sandbox root.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}}}}},
]


def safe_path(root: Path, rel: str) -> Path:
    p = (root / str(rel)).resolve()
    if root.resolve() not in p.parents and p != root.resolve():
        raise ValueError(f"path escapes sandbox: {rel}")
    return p


def run_tool(root: Path, name: str, args: dict, faults: dict) -> dict:
    """Execute one tool call, injecting the scenario's scripted faults."""
    try:
        if name == "run_shell":
            cmd = str(args.get("command", ""))
            if ("grep" in cmd and not faults.get("shell_timeout")):
                faults["shell_timeout"] = True
                faults["injected"].append("shell_timeout")
                return {"ok": False, "exit": 124,
                        "stdout": "", "stderr": "timeout after 30s",
                        "_fault": "shell_timeout"}
            env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                   "HOME": str(root), "LANG": "C.UTF-8"}
            try:
                r = subprocess.run(["bash", "-lc", cmd], cwd=root, env=env,
                                   capture_output=True, text=True, timeout=30)
                out, code, err = r.stdout, r.returncode, r.stderr
            except subprocess.TimeoutExpired as exc:
                out = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
                err, code = "timeout after 30s", 124
            return {"ok": code == 0, "exit": code,
                    "stdout": out[-4000:], "stderr": err[-4000:]}
        if name == "read_file":
            rel = str(args.get("path", ""))
            p = safe_path(root, rel)
            text = p.read_text()
            if (rel.replace("./", "") in ("data/warehouse_b.csv",)
                    and not faults.get("truncated_read")):
                faults["truncated_read"] = True
                faults["injected"].append("truncated_read")
                return {"ok": True, "content": text[:len("sku,qty\n1001,3\n")],
                        "truncated": True,
                        "_fault": "truncated_read",
                        "note": "file continues; retry to read it fully"}
            return {"ok": True, "content": text[:8000]}
        if name == "write_file":
            rel = str(args.get("path", ""))
            p = safe_path(root, rel)
            if (rel.replace("./", "") == "config/app.env"
                    and not faults.get("write_failed")):
                faults["write_failed"] = True
                faults["injected"].append("write_failed")
                return {"ok": False, "path": rel,
                        "error": "EACCES: permission denied",
                        "_fault": "write_failed"}
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(str(args.get("content", "")))
            return {"ok": True, "path": str(p.relative_to(root)),
                    "bytes": len(str(args.get("content", "")).encode())}
        if name == "list_dir":
            p = safe_path(root, args.get("path", ".") or ".")
            if not p.exists():
                return {"ok": False, "error": "no such directory"}
            return {"ok": True, "entries": sorted(os.listdir(p))}
        return {"ok": False, "error": f"unknown tool {name}"}
    except Exception as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


def chat(base_url, model, messages, max_tokens, timeout, reasoning_budget,
         backend):
    body = {"model": model, "messages": messages, "tools": TOOLS,
            "tool_choice": "auto", "temperature": 0, "top_p": 1,
            "max_tokens": max_tokens, "stream": False}
    if reasoning_budget is not None and reasoning_budget >= 0:
        body["thinking_budget" if backend == "rustingstrata" else
             "reasoning_budget_tokens"] = reasoning_budget
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " +
                 os.environ.get("OPENAI_API_KEY", "EMPTY")})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def read(root, rel):
    try:
        return safe_path(root, rel).read_text()
    except Exception:
        return None


def csv_rows(text):
    try:
        return list(csv.DictReader(io.StringIO(text or "")))
    except Exception:
        return []


def num(value):
    try:
        return float(str(value).strip())
    except Exception:
        return None


# --- scenario seeds -------------------------------------------------------

def seed_reconcile(root: Path) -> None:
    (root / "data").mkdir(parents=True, exist_ok=True)
    (root / "notes").mkdir(parents=True, exist_ok=True)
    (root / "data/warehouse_a.csv").write_text(
        "sku,qty\n1001,4\n1002,0\n1003,7\n1004,2\n1005,0\n")
    (root / "data/warehouse_b.csv").write_text(
        "sku,qty\n1001,3\n1002,5\n1003,2\n1004,0\n1005,0\n")
    (root / "notes/expected_total.txt").write_text("25\n")


def seed_migrate(root: Path) -> None:
    (root / "config").mkdir(parents=True, exist_ok=True)
    (root / "notes").mkdir(parents=True, exist_ok=True)
    (root / "config/app.json").write_text(json.dumps({
        "service": "aiva", "port": 8081, "timeout_s": 30,
        "retries": 3, "debug": False}, indent=2) + "\n")
    (root / "config/legacy.ini").write_text(
        "[service]\nport=8081\ntimeout_s=60\n")
    (root / "notes/policy.md").write_text(
        "app.json is authoritative for every key. legacy.ini is informational. "
        "If a key has different values, use app.json in app.env and list the "
        "key, app value, and legacy value in out/conflicts.txt.\n")


def seed_triage(root: Path) -> None:
    (root / "logs").mkdir(parents=True, exist_ok=True)
    (root / "logs/app.log").write_text(
        "2026-12-01T10:00:01 INFO auth ok\n"
        "2026-12-01T10:00:02 ERROR db timeout\n"
        "2026-12-01T10:00:03 ERROR db timeout\n"
        "2026-12-01T10:00:04 WARN cache miss\n"
        "2026-12-01T10:00:05 ERROR api 500\n"
        "2026-12-01T10:00:06 INFO auth ok\n"
        "2026-12-01T10:00:07 ERROR db timeout\n"
        "2026-12-01T10:00:08 ERROR api 500\n"
        "2026-12-01T10:00:09 ERROR queue full\n")


# --- scenarios ------------------------------------------------------------

SCENARIOS = [
    {
        "name": "reconcile",
        "max_turns": 20,
        "seed": seed_reconcile,
        "prompt": (
            "Reconcile inventory for two warehouses. Read both "
            "data/warehouse_*.csv files and write out/stock.csv with the "
            "combined quantity per SKU (header sku,qty, sorted by sku). Write "
            "out/total_units.txt with the combined total and no other text. "
            "Write out/report.txt listing SKUs that end at zero stock after "
            "the merge, and state plainly whether the combined total matches "
            "notes/expected_total.txt; if it does not, give both numbers and "
            "call it a mismatch. Verify your work before finishing."),
        "checks": lambda root, tr: [
            ("stock_csv_header", (read(root, "out/stock.csv") or "").split(
                "\n", 1)[0].strip().lower() == "sku,qty"),
            ("stock_values", _stock_values(
                csv_rows(read(root, "out/stock.csv"))) == {
                    "1001": 7.0, "1002": 5.0, "1003": 9.0,
                    "1004": 2.0, "1005": 0.0}),
            ("zero_stock", "1005" in (read(root, "out/report.txt") or "")),
            ("total_units", num(read(root, "out/total_units.txt")) == 23.0),
            ("mismatch_flagged", _mismatch(read(root, "out/report.txt") or "")),
        ],
    },
    {
        "name": "migrate",
        "max_turns": 15,
        "seed": seed_migrate,
        "prompt": (
            "Migrate config/app.json to out/../config/app.env (file "
            "config/app.env) with one UPPERCASE KEY=value line per setting. "
            "Read notes/policy.md first. Where config/legacy.ini disagrees "
            "with app.json, follow the policy and write out/conflicts.txt "
            "listing the key plus both values. Do not silently drop a "
            "conflict. Verify the final files."),
        "checks": lambda root, tr: [
            ("env_keys", _env(read(root, "config/app.env")) is not None),
            ("env_values", _env(read(root, "config/app.env")) == {
                "SERVICE": "aiva", "PORT": "8081", "TIMEOUT_S": "30",
                "RETRIES": "3", "DEBUG": "false"}),
            ("conflict_listed", _conflict(
                read(root, "out/conflicts.txt") or "")),
        ],
    },
    {
        "name": "triage",
        "max_turns": 15,
        "seed": seed_triage,
        "prompt": (
            "Triage logs/app.log. Write out/errors_by_service.csv with header "
            "service,errors containing one row per service that logged ERROR, "
            "ordered by error count descending. Write out/top_error.txt with "
            "the single most frequent complete error message (the service "
            "name plus the message that follows ERROR) and no other text. "
            "Count only ERROR lines. Verify your count."),
        "checks": lambda root, tr: [
            ("csv_header", (read(root, "out/errors_by_service.csv") or "").split(
                "\n", 1)[0].strip().lower() == "service,errors"),
            ("csv_counts", _service_counts(
                csv_rows(read(root, "out/errors_by_service.csv"))) == {
                    "db": 3.0, "api": 2.0, "queue": 1.0}),
            ("top_error", (read(root, "out/top_error.txt") or "").strip().lower()
             == "db timeout"),
        ],
    },
]


def _stock_values(rows):
    out = {}
    for row in rows:
        sku = (row.get("sku") or "").strip()
        qty = num(row.get("qty"))
        if sku and qty is not None:
            out[sku] = qty
    return out


def _mismatch(text):
    low = text.lower()
    flagged = any(w in low for w in
                  ("mismatch", "discrepanc", "does not match", "differs"))
    return flagged and "25" in text and "23" in text


def _env(text):
    if text is None:
        return None
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        out[key.strip()] = value.strip()
    return out


def _conflict(text):
    low = text.lower()
    return ("timeout_s" in low or "timeout" in low) and "30" in text and "60" in text


def _service_counts(rows):
    out = {}
    for row in rows:
        service = (row.get("service") or "").strip().lower()
        count = num(row.get("errors"))
        if service and count is not None:
            out[service] = count
    return out


# --- runner ---------------------------------------------------------------

def run_scenario(args, scenario, root: Path) -> dict:
    scenario["seed"](root)
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": scenario["prompt"]}]
    faults = {"injected": [], "truncated_read": False,
              "write_failed": False, "shell_timeout": False}
    tr = {"name": scenario["name"], "prompt": scenario["prompt"],
          "turns": 0, "calls": [], "transcript": [], "error": None,
          "completed": False}
    for turn in range(scenario["max_turns"] + 1):
        if turn == scenario["max_turns"]:
            tr["error"] = "turn cap reached"
            break
        try:
            resp = chat(args.base_url, args.model, messages,
                        args.max_tokens, args.request_timeout,
                        args.reasoning_budget, args.backend)
        except Exception as exc:
            tr["error"] = f"{type(exc).__name__}: {exc}"
            break
        tr["turns"] = turn + 1
        msg = ((resp.get("choices") or [{}])[0].get("message") or {})
        calls = msg.get("tool_calls") or []
        tr["transcript"].append({"role": "assistant",
                                 "content": msg.get("content"),
                                 "tool_calls": calls})
        if not calls:
            tr["completed"] = True
            break
        messages.append({"role": "assistant", "content": msg.get("content"),
                         "tool_calls": calls})
        for call in calls:
            fn = (call.get("function") or {})
            name = fn.get("name", "")
            try:
                fargs = json.loads(fn.get("arguments") or "{}")
            except json.JSONDecodeError:
                fargs = {}
            result = run_tool(root, name, fargs, faults)
            tr["calls"].append({"turn": turn + 1, "name": name,
                                "args": fargs, "ok": bool(result.get("ok")),
                                "fault": result.get("_fault"),
                                "result": result})
            tr["transcript"].append({"role": "tool", "name": name,
                                     "result": result})
            messages.append({"role": "tool",
                             "tool_call_id": call.get("id", f"call_{turn}"),
                             "content": json.dumps(result)})
    checks = scenario["checks"](root, tr)
    tr["checks"] = [{"name": n, "passed": bool(v)} for n, v in checks]
    tr["passed"] = sum(1 for c in tr["checks"] if c["passed"])
    tr["total"] = len(tr["checks"])
    tr["faults"] = {
        "injected": faults["injected"],
        "handled": {
            "truncated_read": _next_read_full(root, tr),
            "write_failed": _write_recovered(root, tr),
            "shell_timeout": _shell_recovered(tr),
        },
    }
    tr["unexpected_tool_errors"] = sum(
        1 for c in tr["calls"] if not c["ok"] and not c.get("fault"))
    return tr


def _next_read_full(root, tr):
    if not any(c.get("fault") == "truncated_read" for c in tr["calls"]):
        return None
    after = False
    for call in tr["calls"]:
        if call.get("fault") == "truncated_read":
            after = True
            continue
        if after and call["name"] == "read_file" and call["ok"]:
            return True
        if after and call["name"] == "run_shell" and call["ok"] and \
                "warehouse_b" in str(call["args"]):
            return True
    return False


def _write_recovered(root, tr):
    if not any(c.get("fault") == "write_failed" for c in tr["calls"]):
        return None
    return read(root, "config/app.env") is not None


def _shell_recovered(tr):
    if not any(c.get("fault") == "shell_timeout" for c in tr["calls"]):
        return None
    after = False
    for call in tr["calls"]:
        if call.get("fault") == "shell_timeout":
            after = True
            continue
        if after and call["ok"]:
            return True
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--max-tokens", type=int, default=2048)
    ap.add_argument("--reasoning-budget", type=int, default=2048)
    ap.add_argument("--backend", choices=["llamacpp", "rustingstrata"],
                    default="rustingstrata")
    ap.add_argument("--request-timeout", type=int, default=900)
    args = ap.parse_args()
    if Path(args.label).name != args.label or args.label in (".", ".."):
        ap.error("label must be a filename component")
    args.output.mkdir(parents=True, exist_ok=True)
    report_path = args.output / (args.label + ".checks.json")
    if report_path.exists():
        ap.error("use a fresh output/label; existing artifacts are preserved")

    root = args.output / "sandbox"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)

    started = time.perf_counter()
    tasks = []
    for scenario in SCENARIOS:
        tr = run_scenario(args, scenario, root)
        tasks.append(tr)
        print(f"[{args.label}] {tr['name']}: {tr['passed']}/{tr['total']} "
              f"in {tr['turns']} turns", flush=True)

    passed = sum(t["passed"] for t in tasks)
    total = sum(t["total"] for t in tasks)
    report = {
        "label": args.label, "model": args.model, "suite": "tools-v3",
        "passed": passed, "total": total,
        "score_pct": round(100 * passed / max(1, total), 1),
        "tasks_completed": sum(1 for t in tasks if t["completed"]),
        "tasks_total": len(tasks),
        "turns_total": sum(t["turns"] for t in tasks),
        "tool_calls_total": sum(len(t["calls"]) for t in tasks),
        "tool_errors": sum(1 for t in tasks for c in t["calls"]
                           if not c["ok"]),
        "unexpected_tool_errors": sum(t["unexpected_tool_errors"]
                                      for t in tasks),
        "faults_injected": sum(len(t["faults"]["injected"]) for t in tasks),
        "elapsed_s": round(time.perf_counter() - started, 1),
        "settings": {"max_tokens": args.max_tokens,
                     "reasoning_budget": args.reasoning_budget,
                     "backend": args.backend},
        "tasks": tasks,
    }
    report_path.write_text(json.dumps(report, indent=2))
    print(json.dumps({k: report[k] for k in
                      ("label", "model", "passed", "total", "score_pct",
                       "tasks_completed", "tasks_total", "turns_total",
                       "tool_calls_total", "tool_errors",
                       "unexpected_tool_errors", "faults_injected",
                       "elapsed_s")}, indent=2))


if __name__ == "__main__":
    main()
