#!/usr/bin/env python3
"""AIVA repair eval v3: multi-file project repair with a regression guard.

v2 repaired a single HTML file in at most two turns and only measured "did the
same checker go green". v3 is a small real project (HTML + CSS + JS + data)
with five independent defects, a 15-turn agentic budget, and a regression
guard:

  * the model edits files in place through native tool calls,
  * the checker runs before and after,
  * a check that passed before but fails after is a regression and is
    reported separately from "not fixed",
  * `--hints auto` injects class-specific fix hints, turning the run into a
    measurable correction loop (same failure, with vs without guidance).

Seeded defects:
  1. data.json stores one `done` as the string "true"  -> wrong counts
  2. no filter button handlers                          -> filter_open fails
  3. no task toggle handler                             -> toggle_done fails
  4. addTask() never calls render()                     -> add_task fails
  5. fixed 1200px app width                             -> mobile overflow
  6. a decorative overlay covers the Add button         -> add_task fails

Usage:
  repair_eval.py --base-url http://127.0.0.1:8081/v1 --model agents-a1 \\
    --backend rustingstrata --label agents-a1-v3-repair --output <outdir> \\
    [--turns 15] [--hints auto|none|hints.json]
"""
from __future__ import annotations
import argparse
import functools
import json
import os
import shutil
import subprocess
import threading
import time
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
HINTS_PATH = HERE / "hints.json"

SYSTEM = """You are a senior engineer repairing a small web app in a sandbox.
You have four tools: run_shell, read_file, write_file, list_dir. Call them
through the API's native tool-calling interface, not as prose. Paths are
relative to the sandbox root. Edit files in place, then verify. Do not delete
or weaken checks; keep every feature that already works working. When done,
reply with a short plain-text summary and no tool call."""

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

TEMPLATE = {
    "index.html": """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Task Board</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<main id="app">
  <header>
    <h1>Task Board</h1>
    <div id="board-status" data-total="0" data-done="0" data-open="0" data-filter="all"></div>
  </header>
  <section class="controls">
    <input id="new-task" placeholder="New task" autocomplete="off">
    <button id="add-task">Add</button>
    <span class="deco" aria-hidden="true"></span>
  </section>
  <nav class="filters">
    <button data-filter="all" class="active">All</button>
    <button data-filter="open">Open</button>
    <button data-filter="done">Done</button>
  </nav>
  <ul id="task-list"></ul>
</main>
<script src="app.js"></script>
</body>
</html>
""",
    "style.css": """* { box-sizing: border-box; }
body { margin: 0; font-family: system-ui, -apple-system, sans-serif;
       background: #eef1f5; color: #1f2933; }
#app { position: relative; z-index: 1; width: 1200px; margin: 0 auto; padding: 24px; }
header { display: flex; justify-content: space-between; align-items: center; }
h1 { font-size: 24px; margin: 0; }
.controls { position: relative; display: flex; gap: 8px; margin: 16px 0; }
#new-task { flex: 1; padding: 10px; border: 1px solid #cbd5e1; border-radius: 6px; }
button { padding: 10px 16px; border: 0; border-radius: 6px;
         background: #4f46e5; color: #fff; cursor: pointer; }
.deco { position: absolute; right: 0; top: 0; width: 96px; height: 100%;
        background: linear-gradient(90deg, #c7d2fe, #fbcfe8); z-index: 2; }
.filters { display: flex; gap: 8px; margin-bottom: 16px; }
.filters button { background: #e2e8f0; color: #1f2933; }
.filters button.active { background: #4f46e5; color: #fff; }
#task-list { list-style: none; padding: 0; margin: 0; display: grid; gap: 8px; }
.task { display: flex; gap: 10px; align-items: center; background: #fff;
        padding: 12px; border-radius: 8px; box-shadow: 0 1px 2px rgba(0,0,0,.08); }
.task.done span { text-decoration: line-through; color: #94a3b8; }
@media (max-width: 600px) { #app { padding: 12px; } }
""",
    "app.js": """const state = { tasks: [], filter: 'all' };
const statusEl = document.getElementById('board-status');
const listEl = document.getElementById('task-list');

async function load() {
  const res = await fetch('data.json');
  const data = await res.json();
  state.tasks = data.tasks;
  render();
}

function visible() {
  if (state.filter === 'open') return state.tasks.filter(t => !t.done);
  if (state.filter === 'done') return state.tasks.filter(t => t.done);
  return state.tasks;
}

function render() {
  listEl.innerHTML = '';
  for (const t of visible()) {
    const li = document.createElement('li');
    li.className = 'task' + (t.done ? ' done' : '');
    li.dataset.id = String(t.id);
    const box = document.createElement('input');
    box.type = 'checkbox';
    box.checked = !!t.done;
    const span = document.createElement('span');
    span.textContent = t.title;
    li.appendChild(box);
    li.appendChild(span);
    listEl.appendChild(li);
  }
  const done = state.tasks.filter(t => t.done === true).length;
  statusEl.dataset.total = String(state.tasks.length);
  statusEl.dataset.done = String(done);
  statusEl.dataset.open = String(state.tasks.length - done);
  statusEl.dataset.filter = state.filter;
}

function addTask() {
  const input = document.getElementById('new-task');
  const title = input.value.trim();
  if (!title) return;
  state.tasks.push({ id: Date.now(), title: title, done: false });
  input.value = '';
}

document.getElementById('add-task').addEventListener('click', addTask);
load();
""",
    "data.json": """{
  "tasks": [
    {"id": 1, "title": "Write spec", "done": false},
    {"id": 2, "title": "Review PR", "done": "true"},
    {"id": 3, "title": "Ship v1", "done": false}
  ]
}
""",
}


def seed_site(root: Path) -> None:
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    for name, text in TEMPLATE.items():
        (root / name).write_text(text)


# --- tools ----------------------------------------------------------------

def safe_path(root: Path, rel: str) -> Path:
    p = (root / str(rel)).resolve()
    if root.resolve() not in p.parents and p != root.resolve():
        raise ValueError(f"path escapes sandbox: {rel}")
    return p


def run_tool(root: Path, name: str, args: dict) -> dict:
    try:
        if name == "run_shell":
            cmd = str(args.get("command", ""))
            env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                   "HOME": str(root), "LANG": "C.UTF-8"}
            r = subprocess.run(["bash", "-lc", cmd], cwd=root, env=env,
                               capture_output=True, text=True, timeout=30)
            return {"ok": r.returncode == 0, "exit": r.returncode,
                    "stdout": r.stdout[-4000:], "stderr": r.stderr[-4000:]}
        if name == "read_file":
            p = safe_path(root, str(args.get("path", "")))
            return {"ok": True, "content": p.read_text()[:12000]}
        if name == "write_file":
            p = safe_path(root, str(args.get("path", "")))
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(str(args.get("content", "")))
            return {"ok": True, "path": str(p.relative_to(root)),
                    "bytes": len(str(args.get("content", "")).encode())}
        if name == "list_dir":
            p = safe_path(root, args.get("path", ".") or ".")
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
                 "Authorization": "Bearer " + os.environ.get("OPENAI_API_KEY", "EMPTY")})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


# --- checker --------------------------------------------------------------

def static_checks(site: Path):
    checks = []
    try:
        data = json.loads((site / "data.json").read_text())
        tasks = data.get("tasks")
        ok = isinstance(tasks, list) and len(tasks) == 3
        detail = "" if ok else f"tasks={tasks!r}"
    except Exception as exc:
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    checks.append({"name": "data_json_valid", "ok": ok, "detail": detail})
    return checks


def browser_checks(site: Path, out_png: Path | None = None):
    from playwright.sync_api import sync_playwright
    checks, errors, network = [], [], []

    def rec(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": str(detail)[:800]})

    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(site))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={"width": 1200, "height": 900})
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("console", lambda m: errors.append(m.text)
                        if m.type == "error" else None)

                def route(r):
                    u = r.request.url
                    if u.startswith(f"http://127.0.0.1:{port}"):
                        r.continue_()
                    else:
                        network.append(u)
                        r.abort()

                page.route("**/*", route)
                page.goto(f"http://127.0.0.1:{port}/index.html", wait_until="load")
                try:
                    page.wait_for_function(
                        "document.querySelectorAll('#task-list .task').length >= 1",
                        timeout=5000)
                except Exception:
                    pass

                def status():
                    return page.locator("#board-status").evaluate(
                        "(e) => ({...e.dataset})")

                def vis_count():
                    return page.locator("#task-list .task:visible").count()

                def num(v):
                    try:
                        return int(v)
                    except Exception:
                        return None

                st, n = status(), vis_count()
                rec("tasks_loaded", n == 3 and num(st.get("total")) == 3,
                    f"visible={n} status={st}")
                rec("counts_correct",
                    num(st.get("total")) == 3 and num(st.get("done")) == 1
                    and num(st.get("open")) == 2, f"status={st}")

                try:
                    page.locator('button[data-filter="open"]').click(timeout=5000)
                    page.wait_for_timeout(250)
                    vis = vis_count()
                    classes = page.locator(
                        "#task-list .task:visible").evaluate_all(
                            "els => els.map(e => e.className)")
                    all_open = all("done" not in c.split() for c in classes)
                    rec("filter_open", vis == 2 and all_open,
                        f"visible={vis} classes={classes}")
                    page.locator('button[data-filter="all"]').click(timeout=5000)
                    page.wait_for_timeout(250)
                except Exception as exc:
                    rec("filter_open", False, exc)

                try:
                    before = num(status().get("done"))
                    page.locator("#task-list .task:not(.done)").first \
                        .locator("input[type=checkbox]").click(timeout=5000)
                    page.wait_for_timeout(250)
                    after = num(status().get("done"))
                    rec("toggle_done", before is not None and after == before + 1,
                        f"before={before} after={after}")
                except Exception as exc:
                    rec("toggle_done", False, exc)

                try:
                    page.locator("#new-task").fill("New task", timeout=5000)
                    page.locator("#add-task").click(timeout=5000)
                    page.wait_for_timeout(350)
                    n2 = vis_count()
                    text = page.locator("#task-list").inner_text()
                    rec("add_task", n2 == 4 and "New task" in text,
                        f"visible={n2}")
                except Exception as exc:
                    rec("add_task", False, exc)

                try:
                    page.set_viewport_size({"width": 390, "height": 844})
                    page.wait_for_timeout(250)
                    width = page.evaluate("document.documentElement.scrollWidth")
                    rec("mobile_no_overflow", width <= 390,
                        f"scrollWidth={width}")
                except Exception as exc:
                    rec("mobile_no_overflow", False, exc)

                if out_png:
                    try:
                        page.screenshot(path=str(out_png), full_page=True)
                    except Exception:
                        pass
            finally:
                rec("zero_browser_errors", not errors, "; ".join(errors))
                rec("no_external_requests", not network, "; ".join(network))
                browser.close()
    finally:
        httpd.shutdown()
    return checks


def run_checks(site: Path, out_png: Path | None = None):
    checks = static_checks(site)
    try:
        checks += browser_checks(site, out_png)
    except Exception as exc:
        checks.append({"name": "browser_available", "ok": False,
                       "detail": f"{type(exc).__name__}: {exc}"})
    return checks


# --- hints ----------------------------------------------------------------

def load_hints(mode: str):
    if mode == "none":
        return {}
    path = HINTS_PATH if mode == "auto" else Path(mode)
    try:
        return json.loads(path.read_text())
    except Exception:
        return {}


def hint_block(failed, hints):
    lines = []
    for name in failed:
        hint = hints.get(name)
        if hint:
            lines.append(f"- {name}: {hint}")
    if not lines:
        return ""
    return ("\nKnown failure classes and the fix each one needs:\n"
            + "\n".join(lines) + "\n")


# --- runner ---------------------------------------------------------------

def build_prompt(failed, hints_text):
    failures = "\n".join(f"- {c['name']}: {c['detail']}" for c in failed)
    return f"""A small task-board web app in this sandbox is broken. Its files are
index.html, style.css, app.js and data.json. Automated checks report:

{failures}
{hints_text}
Fix the app in place using the tools. Keep every feature that already works
working. After editing, read the files back and confirm the app loads without
errors. When done, reply with a short summary and no tool call."""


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
    ap.add_argument("--turns", type=int, default=15)
    ap.add_argument("--hints", default="none",
                    help="none | auto | path to a hints JSON file")
    args = ap.parse_args()
    if Path(args.label).name != args.label or args.label in (".", ".."):
        ap.error("label must be a filename component")
    args.output.mkdir(parents=True, exist_ok=True)
    report_path = args.output / (args.label + ".checks.json")
    if report_path.exists():
        ap.error("use a fresh output/label; existing artifacts are preserved")

    site = args.output / "sandbox"
    seed_site(site)
    started = time.perf_counter()

    baseline = run_checks(site)
    failed0 = [c for c in baseline if not c["ok"]]
    if not failed0:
        ap.error("seed already passes everything; nothing to repair")

    hints = load_hints(args.hints)
    prompt = build_prompt(failed0, hint_block([c["name"] for c in failed0], hints))
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": prompt}]
    transcript, calls = [], []
    turns_used = 0
    for turn in range(args.turns + 1):
        if turn == args.turns:
            transcript.append({"role": "harness",
                               "content": "turn cap reached"})
            break
        try:
            resp = chat(args.base_url, args.model, messages, args.max_tokens,
                        args.request_timeout, args.reasoning_budget, args.backend)
        except Exception as exc:
            transcript.append({"role": "harness",
                               "content": f"transport error: {type(exc).__name__}: {exc}"})
            break
        turns_used = turn + 1
        msg = ((resp.get("choices") or [{}])[0].get("message") or {})
        tool_calls = msg.get("tool_calls") or []
        transcript.append({"role": "assistant", "content": msg.get("content"),
                           "tool_calls": tool_calls})
        if not tool_calls:
            break
        messages.append({"role": "assistant", "content": msg.get("content"),
                         "tool_calls": tool_calls})
        for call in tool_calls:
            fn = (call.get("function") or {})
            name = fn.get("name", "")
            try:
                fargs = json.loads(fn.get("arguments") or "{}")
            except json.JSONDecodeError:
                fargs = {}
            result = run_tool(site, name, fargs)
            calls.append({"turn": turn + 1, "name": name, "args": fargs,
                          "ok": bool(result.get("ok")), "result": result})
            transcript.append({"role": "tool", "name": name, "result": result})
            messages.append({"role": "tool",
                             "tool_call_id": call.get("id", f"call_{turn}"),
                             "content": json.dumps(result)})

    final = run_checks(site, args.output / f"{args.label}.png")
    before = {c["name"]: c["ok"] for c in baseline}
    fixed = [c["name"] for c in final if c["ok"] and before.get(c["name"]) is False]
    regressions = [c["name"] for c in final if not c["ok"] and before.get(c["name"]) is True]
    passed = sum(c["ok"] for c in final)
    recovered = passed == len(final)

    report = {
        "label": args.label, "model": args.model, "suite": "repair-v3",
        "hints": args.hints,
        "passed": passed, "total": len(final),
        "score_pct": round(100 * passed / max(1, len(final)), 1),
        "recovered": recovered,
        "fixed": fixed,
        "regressions": regressions,
        "baseline_passed": sum(c["ok"] for c in baseline),
        "baseline_total": len(baseline),
        "turns_used": turns_used,
        "tool_calls": len(calls),
        "tool_errors": sum(1 for c in calls if not c["ok"]),
        "elapsed_s": round(time.perf_counter() - started, 1),
        "settings": {"max_tokens": args.max_tokens,
                     "reasoning_budget": args.reasoning_budget,
                     "backend": args.backend, "turns": args.turns},
        "baseline_checks": baseline,
        "final_checks": final,
        "transcript": transcript,
    }
    report_path.write_text(json.dumps(report, indent=2))
    print(json.dumps({k: report[k] for k in
                      ("label", "model", "passed", "total", "recovered",
                       "fixed", "regressions", "turns_used", "elapsed_s")},
                     indent=2))


if __name__ == "__main__":
    main()
