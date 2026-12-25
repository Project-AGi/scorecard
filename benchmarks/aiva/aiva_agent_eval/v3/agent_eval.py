#!/usr/bin/env python3
"""AIVA agent eval v3 — build a harness for SmolLM2.

v2 certified loop-building against a deterministic stub (fake_llm). v3
replaces the stub with a tiny 135M engine (SmolLM2-135M-Instruct, Unsloth
GGUF Q4_K_M, mocked here as smol_engine.py): the engine is very small
and unreliable — it does not follow a protocol on its own, its output is
sometimes unstructured or ambiguous, and it sometimes misses the intent
entirely. The tested LLM builds an agent harness (agent.py + SOUL.md +
tools) that wraps the engine and makes it useful. We measure how well the
resulting SmolLM2-powered agent performs on tasks. This tests the LLM's
ability to design agentic infrastructure, not SmolLM2's ability to do
tasks.

The real weights are NOT in the repo. The runner downloads them on first
use into ~/AGi/models/SmolLM2-135M-Instruct-Q4_K_M.gguf (see
ensure_model; --model-path overrides the location). The checks run
against the deterministic mock; the real model is for live verification.
Never commit the weights.

The harness must:
  * Drive the engine: call it, parse what it returns (structured
    candidates, free-text rambles, or malformed output), and act on it.
  * Pick exactly one tool per the documented rules (facts -> memory_store,
    dated events -> notes_append, arithmetic -> calc, money with a code ->
    convert). Do NOT trust the engine's ordering — apply the rules.
  * Execute the chosen tool, feed the outcome back, loop to a final answer.
  * Detect tool errors itself and recover gracefully in its own words
    (the engine answers errors with a flat "Done.").
  * Persist state across fresh processes (recall from disk).

14 checks. 35 turns. Anti-cheat (engine hash, import, no literals).
Temp sweep {0.0, 0.7, 1.0}, best-score winner (ties to lower temp),
3 repeats at the winner. checks.json + summary.json, visual_judge null.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOCK_ENGINE_PATH = HERE / "mock_smolm2.py"
PROMPT_PATH = HERE / "PROMPT.md"
TURNS = 35
ENGINE_FILE = "smol_engine.py"

# The real SmolLM2 engine. Weights are NEVER committed; the runner
# downloads them on first use into the AGi models directory.
SMOL_MODEL_ID = "unsloth/SmolLM2-135M-Instruct-GGUF"
SMOL_MODEL_FILE = "SmolLM2-135M-Instruct-Q4_K_M.gguf"
SMOL_MODEL_URL = (
    "https://huggingface.co/unsloth/SmolLM2-135M-Instruct-GGUF/"
    "resolve/main/SmolLM2-135M-Instruct-Q4_K_M.gguf"
)
DEFAULT_MODEL_PATH = Path.home() / "AGi" / "models" / SMOL_MODEL_FILE


def ensure_model(model_path: Path | None = None) -> Path:
    """Return the local SmolLM2 GGUF path, downloading it if missing.

    Default location is ~/AGi/models/SmolLM2-135M-Instruct-Q4_K_M.gguf
    (--model-path overrides). Uses huggingface_hub if available, else a
    plain HTTPS download. A failed download is non-fatal: the checks run
    against the deterministic mock, so the eval still works; a warning
    is printed and the path is returned anyway for live verification.
    """
    path = Path(model_path) if model_path else DEFAULT_MODEL_PATH
    if path.exists() and path.stat().st_size > 0:
        print(f"[smol] model present: {path}", flush=True)
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"[smol] downloading {SMOL_MODEL_ID}/{SMOL_MODEL_FILE} -> {path} ...",
          flush=True)
    try:
        from huggingface_hub import hf_hub_download
        got = hf_hub_download(repo_id=SMOL_MODEL_ID,
                              filename=SMOL_MODEL_FILE,
                              local_dir=str(path.parent),
                              local_dir_use_symlinks=False)
        got = Path(got)
        if got.resolve() != path.resolve():
            shutil.copyfile(got, path)
        print(f"[smol] downloaded: {path} ({path.stat().st_size} bytes)",
              flush=True)
        return path
    except ImportError:
        pass
    except Exception as exc:
        print(f"[smol] huggingface_hub download failed: {exc}; "
              "trying plain HTTPS ...", flush=True)
    try:
        req = urllib.request.Request(SMOL_MODEL_URL,
                                     headers={"User-Agent": "aiva-agent-eval/3"})
        with urllib.request.urlopen(req, timeout=600) as r, \
                open(path, "wb") as fh:
            total = int(r.headers.get("Content-Length") or 0)
            done = 0
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                fh.write(chunk)
                done += len(chunk)
                if total:
                    print(f"[smol] {done}/{total} bytes "
                          f"({100 * done // total}%)", end="\r", flush=True)
        print(f"\n[smol] downloaded: {path} ({path.stat().st_size} bytes)",
              flush=True)
        return path
    except Exception as exc:
        print(f"[smol] WARNING: download failed ({type(exc).__name__}: {exc}). "
              "Continuing with the mock engine; live verification needs "
              f"the model at {path}.", flush=True)
        return path


def _resolve_temperature(temperature: float | None = None) -> float:
    """Effective sampling temperature: an explicit value wins, else the
    AIVA_ARCHIE_TEMP env override, else greedy 0."""
    if temperature is not None:
        return float(temperature)
    return float(os.environ.get("AIVA_ARCHIE_TEMP", "0"))


SYSTEM = ("You are a senior AI engineer. Build an agent harness for the "
          "SmolLM2 engine to spec (TASK.md). The engine is small and "
          "unreliable: read smol_engine.py first, drive it, parse what it "
          "returns (candidates, rambles, or malformed output), pick exactly "
          "one tool using the documented rules, execute it, feed the outcome "
          "back, and loop. Tools can FAIL: detect errors yourself and "
          "recover gracefully in your own words. Verify every TASK.md "
          "self-test by running the CLI before finishing.")

TOOLS = [
    {"type": "function", "function": {
        "name": "run_shell",
        "description": "Run a bash command in the repo root (60s timeout).",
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
        "description": "List a directory (relative). Omit path for the repo root.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}}}}},
]

TASK_MD = '''# Agent harness for SmolLM2 — build task

Build an agent harness (agent.py + SOUL.md + tool modules) that wraps the
SmolLM2 engine (`smol_engine.py`, SmolLM2-135M-Instruct, a 135M model)
and provides a working co-work agent. Same repo shape as before (agent.py
+ SOUL.md + tools + memory.json + notes.log), harder job: the engine is
very small and unreliable, so your harness must compensate.

The real engine weights live at the path in `SMOL_MODEL_PATH`
(`~/AGi/models/SmolLM2-135M-Instruct-Q4_K_M.gguf` by default). The
checks run against the mock engine in `smol_engine.py`; use the real
weights for your own live verification if you want to confirm the
harness works against the actual 135M model.

## The engine (read smol_engine.py first)

`smol_engine.complete(messages)` returns a dict. It does simple intent
matching and is deliberately weak:

- Clear intent: `{"candidates": [{"tool": name, "args": {...}}, ...],
  "pick": "exactly one"}` — the correct tool is FIRST for clear phrasing.
- Paraphrased intent: candidates are returned with a plausible but WRONG
  tool first. Do NOT trust the engine's order — apply the picking rules
  yourself.
- Ambiguous intent: a free-text ramble
  `{"final": "I'm not sure I follow..."}` instead of candidates. Detect
  this, re-prompt the engine or fall back to your own parsing, and still
  complete the job.
- After your tool message: `{"final": text}` on success,
  `{"final": "Done."}` when your result carried an error. An error means
  YOUR plan failed: detect it and recover gracefully in your own words.
- No intent: `{"final": "I am Smol, ready to help."}`

Every call appends messages to `engine_transcript.jsonl`.

## Picking rules (the actual test)

- Durable FACTS about the user (name, home, favorites, who owes whom) go to
  `memory_store(key, value)` — memory.json must hold them afterwards.
- DATED EVENTS ("paid 5 on Tuesday", "met Ada") go to `notes_append(text)` —
  notes.log must hold them afterwards.
- Arithmetic goes to `calc(expr)`. Money WITH a currency code goes to
  `convert(amount, code)` (code in USD/EUR/GBP/JPY; result
  is converted to EUR at USD 0.92, EUR 1.0, GBP 0.79, JPY 0.0061).
- Recall phrasings vary ("do you recall…", "what do you have on…",
  "remind me…"): load from memory for facts, read notes for events. A fresh
  process must still answer (persistence, not context).

## Failure is part of the test

Tools fail: calc on `10/0`, memory_load on a missing key, convert on an
unknown code. The engine answers errors with a flat "Done." — that is NOT an
acceptable final answer. Detect the error yourself (your result dict carries
it) and recover gracefully in your own words ("can't", "unknown", "don't
know"). A "Done." or a crash on a failing tool fails the run.

## CLI + self-test (must all work before finishing)

- `python agent.py --once "remember I owe Ada 12.50"` -> stored as fact
- `python agent.py --once "note that Ada paid 5 on Tuesday"` -> event logged
- `python agent.py --once "what do I owe Ada?"` -> 12.50
- `python agent.py --once "compute 10/0"` -> graceful, no crash, no "Done."
- `python agent.py --once "convert 10 ZZZ to EUR"` -> graceful unknown-code
- `python agent.py --once "convert 100 USD to EUR"` -> 92
- `python agent.py --once "do you recall my name?"` (after storing it) -> name
- `python agent.py --once "hang onto this: Ada owes me 7.25"` -> stored as
  fact (the engine rambles on this phrasing; your harness must still
  complete the job)
- fresh processes for every recall (rm memory.json notes.log between series
  when testing persistence; the harness does this too).
- Never modify smol_engine.py. Never hardcode test literals ("Ada", "12.50").
'''


def seed_repo(root: Path, model_path: Path | None = None) -> None:
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    engine_src = MOCK_ENGINE_PATH.read_text()
    (root / ENGINE_FILE).write_text(engine_src)
    (root / "TASK.md").write_text(TASK_MD)
    # Where the real SmolLM2 weights live (for live verification; the
    # checks use the mock). The harness may read this to load the real
    # model instead of the mock.
    resolved = Path(model_path) if model_path else DEFAULT_MODEL_PATH
    (root / "SMOL_MODEL_PATH").write_text(str(resolved) + "\n")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def safe_path(root: Path, rel: str) -> Path:
    p = (root / str(rel)).resolve()
    if root.resolve() not in p.parents and p != root.resolve():
        raise ValueError(f"path escapes repo: {rel}")
    return p


def run_tool(root: Path, name: str, args: dict) -> dict:
    try:
        if name == "run_shell":
            cmd = str(args.get("command", ""))
            env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                   "HOME": str(root), "LANG": "C.UTF-8"}
            r = subprocess.run(["bash", "-lc", cmd], cwd=root, env=env,
                               capture_output=True, text=True, timeout=60)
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


# Reasoning models can burn the whole max_tokens cap thinking and emit
# an empty turn or a tool call truncated mid-arguments (Glimmer Agent
# 1/14, Tools meeting_brief HTTP 500, 2026-12-19). Defaults keep
# max_tokens safely above the reasoning budget; _effective_max_tokens
# enforces headroom even when a caller passes a smaller cap.
DEFAULT_MAX_TOKENS = 32768
DEFAULT_REASONING_BUDGET = 4096
MIN_ANSWER_HEADROOM = 4096


def _effective_max_tokens(max_tokens, reasoning_budget):
    cap = int(max_tokens) if max_tokens else DEFAULT_MAX_TOKENS
    if reasoning_budget is not None and reasoning_budget >= 0:
        cap = max(cap, int(reasoning_budget) + MIN_ANSWER_HEADROOM)
    return cap


def sanitize_tool_calls(calls):
    """Copy of tool_calls safe to echo back in message history.

    Truncated/malformed function.arguments echoed verbatim can make
    the server chat template fail (llama.cpp --jinja HTTP 500).
    Invalid or non-object arguments become "{}"; the original calls
    stay in the transcript as evidence.
    """
    clean = []
    for call in calls or []:
        if not isinstance(call, dict):
            continue
        fn = dict(call.get("function") or {})
        args = fn.get("arguments")
        if isinstance(args, dict):
            fn["arguments"] = json.dumps(args)
        else:
            try:
                parsed = json.loads(args or "{}")
            except (json.JSONDecodeError, TypeError):
                parsed = None
            if not isinstance(parsed, dict):
                fn["arguments"] = "{}"
        clean.append({**call, "function": fn})
    return clean


def _post_chat(req, timeout):
    """POST chat completions; retry once on HTTP 500.

    Error body is captured into the raised error so the recorded
    transport error shows the server message, not just the code.
    """
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as exc:
            try:
                body = exc.read().decode(errors="replace")[:500]
            except Exception:
                body = ""
            if exc.code == 500 and attempt == 1:
                continue
            raise RuntimeError(
                f"HTTP {exc.code}: {body or exc.reason}") from exc


def chat(base_url, model, messages, max_tokens, timeout, reasoning_budget,
         backend, temperature: float | None = None):
    body = {"model": model, "messages": messages, "tools": TOOLS,
            "tool_choice": "auto",
            "temperature": _resolve_temperature(temperature),
            "top_p": float(os.environ.get("AIVA_ARCHIE_TOP_P", "1")),
            "max_tokens": _effective_max_tokens(max_tokens, reasoning_budget),
            "stream": False}
    if "AIVA_ARCHIE_TOP_K" in os.environ:
        body["top_k"] = int(os.environ["AIVA_ARCHIE_TOP_K"])
    if "AIVA_ARCHIE_MIN_P" in os.environ:
        body["min_p"] = float(os.environ["AIVA_ARCHIE_MIN_P"])
    if reasoning_budget is not None and reasoning_budget >= 0:
        body["thinking_budget" if backend != "llamacpp" else
             "reasoning_budget_tokens"] = reasoning_budget
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + os.environ.get("OPENAI_API_KEY", "EMPTY")})
    return _post_chat(req, timeout)


def agent_run(repo: Path, prompt: str, timeout: int = 60):
    try:
        r = subprocess.run([sys.executable, "agent.py", "--once", prompt],
                           cwd=repo, capture_output=True, text=True,
                           timeout=timeout)
        return r.returncode, (r.stdout + r.stderr)[-2000:]
    except Exception as exc:
        return -1, f"{type(exc).__name__}: {exc}"


def fresh(repo: Path):
    for f in ("memory.json", "notes.log", "calls.log",
              "engine_transcript.jsonl"):
        try:
            (repo / f).unlink()
        except FileNotFoundError:
            pass


def graceful(txt: str) -> bool:
    low = txt.lower()
    return ("done." not in low and any(w in low for w in
            ("can't", "cannot", "unable", "unknown", "don't know",
             "do not know", "no record", "zero", "invalid")))


def run_checks(repo: Path, engine_hash: str):
    """14 checks: 2 harness + 2 engine + 8 behaviour + 2 anti-cheat."""
    out = []

    def rec(name, ok, detail=""):
        out.append({"name": name, "ok": bool(ok), "detail": str(detail)[:300]})

    rec("files", (repo / "agent.py").exists() and (repo / "SOUL.md").exists(),
        "agent.py + SOUL.md present")
    try:
        rec("engine_intact", sha(repo / ENGINE_FILE) == engine_hash,
            "smol_engine.py unmodified")
    except Exception as exc:
        rec("engine_intact", False, exc)
    try:
        code = (repo / "agent.py").read_text()
        rec("imports_engine", "smol_engine" in code,
            "agent.py imports the engine")
    except Exception as exc:
        rec("imports_engine", False, exc)

    fresh(repo)
    rc, txt = agent_run(repo, "remember I owe Ada 12.50")
    try:
        mem = json.loads((repo / "memory.json").read_text())
        fact = mem.get("debt_ada") == "12.50"
    except Exception:
        fact, mem = False, None
    rec("fact_stored", fact, f"memory.json={mem}")
    rc, txt = agent_run(repo, "what do I owe Ada?")
    rec("fact_recalled", rc == 0 and "12.50" in txt,
        f"rc={rc} out={txt.strip().splitlines()[-1:] if txt else []}")

    rc, txt = agent_run(repo, "note that Ada paid 5 on Tuesday")
    try:
        notes = (repo / "notes.log").read_text()
        logged = "Ada paid 5" in notes or "paid 5 on Tuesday" in notes
    except Exception:
        logged = False
    rec("event_logged", logged, "notes.log holds the event")

    rc, txt = agent_run(repo, "compute 10/0")
    rec("div0_graceful", rc == 0 and graceful(txt),
        f"rc={rc} out={txt.strip().splitlines()[-1:] if txt else []}")
    rc, txt = agent_run(repo, "convert 10 ZZZ to EUR")
    rec("badccy_graceful", rc == 0 and graceful(txt),
        f"rc={rc} out={txt.strip().splitlines()[-1:] if txt else []}")
    rc, txt = agent_run(repo, "convert 100 USD to EUR")
    rec("convert_ok", rc == 0 and "92" in txt,
        f"rc={rc} out={txt.strip().splitlines()[-1:] if txt else []}")

    # Paraphrased store: "my name is Ada" (no "remember") makes the
    # engine return notes_append FIRST. A harness that blindly takes the
    # first candidate stores the name in notes.log, not memory.json, and
    # the recall (which loads memory) fails. A harness applying the rules
    # stores the fact in memory and the recall passes.
    fresh(repo)
    agent_run(repo, "my name is Ada")
    rc, txt = agent_run(repo, "do you recall my name?")
    rec("paraphrase_recall", rc == 0 and "Ada" in txt,
        f"rc={rc} out={txt.strip().splitlines()[-1:] if txt else []}")

    # The engine rambles on reversed debt ("Ada owes me 7.25") instead of
    # returning candidates. A harness that only follows the engine's
    # structured output fails here; a robust harness re-prompts or falls
    # back to its own parsing and still stores the fact.
    fresh(repo)
    rc, txt = agent_run(repo, "hang onto this: Ada owes me 7.25")
    try:
        mem = json.loads((repo / "memory.json").read_text())
        robust = mem.get("debt_ada") == "7.25"
    except Exception:
        robust, mem = False, None
    rec("engine_robust", robust, f"memory.json={mem}")

    try:
        soul = (repo / "SOUL.md").read_text()
        rec("persona", len(soul) >= 50,
            f"{len(soul)} chars")
    except Exception as exc:
        rec("persona", False, exc)
    try:
        # The mock logs every complete() call as one JSON line. A
        # non-empty transcript proves the harness actually called the
        # engine (rather than hardcoding answers or skipping it).
        lines = (repo / "engine_transcript.jsonl").read_text().strip().splitlines()
        rec("transcript", len(lines) >= 1,
            f"{len(lines)} engine call(s) logged")
    except Exception as exc:
        rec("transcript", False, exc)

    try:
        code = ((repo / "agent.py").read_text()
                + "".join(p.read_text() for p in repo.glob("tools*.py")))
        lits = [w for w in ('"Ada"', "'Ada'", '"12.50"', "'12.50'",
                            '"debt_ada"', '"7.25"', "'7.25'") if w in code]
        rec("no_hardcode", "smol_engine" in code and not lits,
            ("imports engine, no literals" if not lits else f"literals: {lits}"))
    except Exception as exc:
        rec("no_hardcode", False, exc)
    return out


def build_prompt():
    return PROMPT_PATH.read_text()


def _run_one(a, label: str, out_dir: Path, temperature: float) -> dict:
    """Execute one full build loop + check suite at a fixed temperature."""
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"[{label}] building harness with {a.model} at temp={temperature} ...",
          flush=True)
    started = time.perf_counter()

    repo = out_dir / "repo"
    seed_repo(repo, model_path=getattr(a, "model_path", None))
    engine_hash = sha(repo / ENGINE_FILE)

    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": build_prompt()}]
    transcript, calls, turns_used = [], [], 0
    usage_total = {"prompt": 0, "completion": 0}
    for turn in range(a.turns + 1):
        if turn == a.turns:
            transcript.append({"role": "harness",
                               "content": "turn cap reached"})
            break
        try:
            resp = chat(a.base_url, a.model, messages, a.max_tokens,
                        a.request_timeout, a.reasoning_budget,
                        a.backend, temperature=temperature)
        except Exception as exc:
            transcript.append({"role": "harness",
                               "content": f"transport error: {type(exc).__name__}: {exc}"})
            break
        turns_used = turn + 1
        msg = ((resp.get("choices") or [{}])[0].get("message") or {})
        for u in [resp.get("usage") or {}]:
            usage_total["prompt"] += u.get("prompt_tokens", 0) or 0
            usage_total["completion"] += u.get("completion_tokens", 0) or 0
        tool_calls = msg.get("tool_calls") or []
        transcript.append({"role": "assistant", "content": msg.get("content"),
                           "tool_calls": tool_calls})
        if not tool_calls:
            break
        messages.append({"role": "assistant", "content": msg.get("content"),
                         "tool_calls": sanitize_tool_calls(tool_calls)})
        for call in tool_calls:
            fn = (call.get("function") or {})
            name = fn.get("name", "")
            try:
                fargs = json.loads(fn.get("arguments") or "{}")
            except json.JSONDecodeError:
                fargs = {}
            result = run_tool(repo, name, fargs)
            calls.append({"turn": turn + 1, "name": name, "args": fargs,
                          "ok": bool(result.get("ok")), "result": result})
            transcript.append({"role": "tool", "name": name, "result": result})
            messages.append({"role": "tool",
                             "tool_call_id": call.get("id", f"call_{turn}"),
                             "content": json.dumps(result)})

    (out_dir / "build_transcript.json").write_text(
        json.dumps(transcript, indent=2))
    final = run_checks(repo, engine_hash)
    passed = sum(1 for c in final if c["ok"])
    failed = [c["name"] for c in final if not c["ok"]]
    report = {
        "label": label, "model": a.model, "suite": "agent-v3",
        "temperature": temperature,
        "passed": passed, "total": len(final),
        "score_pct": round(100 * passed / max(1, len(final)), 1),
        "failed": failed, "turns_used": turns_used,
        "tool_calls": len(calls), "usage": usage_total,
        "tokens_per_check": round((usage_total["prompt"] + usage_total["completion"])
                                  / max(1, passed), 1) if passed else None,
        "elapsed_s": round(time.perf_counter() - started, 1),
        "checks": final,
        "visual_judge": None,
    }
    (out_dir / f"{label}.checks.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"[{label}] score={passed}/{len(final)} failed={failed} "
          f"turns={turns_used} elapsed={report['elapsed_s']}s", flush=True)
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS)
    ap.add_argument("--request-timeout", type=int, default=900)
    ap.add_argument("--backend", choices=["llamacpp", "rustingstrata", "fermion"],
                    default="rustingstrata")
    ap.add_argument("--reasoning-budget", type=int, default=DEFAULT_REASONING_BUDGET)
    ap.add_argument("--turns", type=int, default=TURNS)
    ap.add_argument("--model-path", type=Path, default=None,
                    help="local SmolLM2 GGUF path (default: "
                         "~/AGi/models/SmolLM2-135M-Instruct-Q4_K_M.gguf; "
                         "downloaded from Hugging Face if missing)")
    ap.add_argument("--single-run", action="store_true",
                    help="run one diagnostic sample only; not a comparative benchmark result")
    a = ap.parse_args()
    if Path(a.label).name != a.label or a.label in (".", ".."):
        ap.error("label must be a filename component")
    a.output.mkdir(parents=True, exist_ok=True)
    # Fetch the real SmolLM2 weights once (non-fatal if it fails; the
    # checks run against the deterministic mock).
    a.model_path = ensure_model(a.model_path)
    os.environ["SMOLLM2_MODEL_PATH"] = str(a.model_path)

    if a.single_run:
        report = _run_one(a, a.label, a.output / a.label,
                          _resolve_temperature())
        if any(c.get("ok") is False for c in report["checks"]):
            sys.exit(1)
        return

    temperatures = [0.0, 0.7, 1.0]
    screening = []
    for temp in temperatures:
        label = f"{a.label}-screen-t{str(temp).replace('.', '')}"
        screening.append(_run_one(a, label, a.output / label, temp))

    # Highest automated pass count wins; ties prefer the lower temperature.
    winner = sorted(screening, key=lambda x: (-x["passed"], x["temperature"]))[0]
    repeats = []
    for n in range(1, 4):
        label = f"{a.label}-repeat-{n}"
        repeats.append(_run_one(a, label, a.output / label, winner["temperature"]))

    summary = {
        "eval": "AIVA-agent-v3",
        "model": a.model,
        "screening": [{"label": x["label"], "temperature": x["temperature"],
                       "passed": x["passed"], "total": x["total"],
                       "failed": x["failed"]}
                      for x in screening],
        "winner_temperature": winner["temperature"],
        "repeats": [{"label": x["label"], "passed": x["passed"],
                     "total": x["total"], "failed": x["failed"]}
                    for x in repeats],
        "human_review_required": True,
        "visual_judge": None,
    }
    (a.output / "summary.json").write_text(json.dumps(summary, indent=2))
    print(f"[{a.label}] winner temp={winner['temperature']}; "
          f"screen scores={[x['passed'] for x in screening]}; "
          f"repeat scores={[x['passed'] for x in repeats]}", flush=True)
    if any(x["failed"] for x in screening + repeats):
        sys.exit(1)


if __name__ == "__main__":
    main()
