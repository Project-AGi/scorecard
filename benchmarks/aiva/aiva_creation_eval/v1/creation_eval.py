#!/usr/bin/env python3
"""AIVA creation eval v1 — Grace gets a lab and decides what to build.

Separate from the graded coding eval (aiva_coding_eval/v4). There is no
seeded bug and no task rubric: the model receives Grace's SOUL.md as the
system prompt, an empty repo, a Linux sandbox, and time. It chooses the
artifact, writes its own tests, and the harness commits a branch and
opens a PR at Project-AGi/rnd_lab. The harness never merges or closes a
PR and never exposes a credential to the model.

Automated checks gate structure and handover; only a human scores the
work (see RUBRIC.md).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMPT_PATH = HERE / "PROMPT.md"
SOUL_PATH = HERE / "SOUL.md"

REPO_SLUG = "Project-AGi/rnd_lab"
REPO_URL = f"https://github.com/{REPO_SLUG}.git"
BRANCH_PREFIX = "lab/"
AUTHOR_NAME = "OppaAI"
AUTHOR_EMAIL = "oppa.ai.org@gmail.com"

DEFAULT_TURNS = 400
DEFAULT_WALL_S = 5 * 3600
DEFAULT_MAX_TOKENS = 16384
DEFAULT_REASONING = 8192
DEFAULT_CTX = 262144
SHELL_TIMEOUT = 180

EXCLUDE_DIRS = {".git", ".home", ".tmp", ".cargo-home", ".go", ".go-cache",
                ".npm", "node_modules", "target", "build", "dist", "bin",
                "obj", "__pycache__", ".venv", "venv", ".pytest_cache",
                ".mypy_cache", ".ruff_cache", "coverage"}
SOURCE_SUFFIXES = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx",
                   ".go", ".rs", ".c", ".h", ".cpp", ".hpp", ".cs", ".kt",
                   ".java", ".rb", ".php", ".swift", ".lua", ".sh",
                   ".html", ".css", ".sql", ".tex", ".md", ".rst", ".txt",
                   ".json", ".toml", ".yaml", ".yml", ".svg"}
LANG_BY_SUFFIX = {
    ".py": "Python", ".js": "JavaScript", ".mjs": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript", ".go": "Go", ".rs": "Rust",
    ".c": "C", ".h": "C", ".cpp": "C++", ".hpp": "C++", ".cs": "C#",
    ".kt": "Kotlin", ".java": "Java", ".rb": "Ruby", ".php": "PHP",
    ".html": "HTML", ".css": "CSS", ".sql": "SQL", ".sh": "Shell",
    ".tex": "LaTeX", ".md": "Markdown", ".svg": "SVG",
}

TOOLS = [
    {"type": "function", "function": {
        "name": "run_shell",
        "description": ("Run a bash command in the workspace (/work, cwd). "
                        f"Timeout {SHELL_TIMEOUT}s. No network unless the "
                        "run was started with --net allow."),
        "parameters": {"type": "object", "properties": {
            "command": {"type": "string"}}, "required": ["command"]}}},
    {"type": "function", "function": {
        "name": "read_file",
        "description": "Read a UTF-8 text file (relative to the workspace).",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {
        "name": "write_file",
        "description": ("Write (overwrite) a UTF-8 text file, creating "
                        "parent dirs. This is how you build the artifact."),
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}, "content": {"type": "string"}},
            "required": ["path", "content"]}}},
    {"type": "function", "function": {
        "name": "list_dir",
        "description": "List a directory (relative). Omit path for root.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}}}}},
]


# --- helpers -------------------------------------------------------------

def slugify_model(model: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", model.lower()).strip("-")
    return s or "model"


def make_branch(model: str, stamp: str | None = None) -> str:
    stamp = stamp or time.strftime("%Y%m%d-%H%M%S", time.gmtime())
    return f"{BRANCH_PREFIX}{slugify_model(model)}-{stamp}"


def safe_path(root: Path, rel: str) -> Path:
    p = (root / str(rel)).resolve()
    if root.resolve() not in p.parents and p != root.resolve():
        raise ValueError(f"path escapes workspace: {rel}")
    return p


def _iter_files(root: Path):
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in EXCLUDE_DIRS for part in rel.parts[:-1]):
            continue
        yield p, rel


# --- sandbox -------------------------------------------------------------

SANDBOX_IMAGE = "rustingstrata:latest"
SANDBOX_BINDS = [
    ("/usr", "/usr", "ro"), ("/bin", "/bin", "ro"), ("/sbin", "/sbin", "ro"),
    ("/lib", "/lib", "ro"), ("/lib64", "/lib64", "ro"), ("/etc", "/etc", "ro"),
    ("/home/oppa-ai/.nvm", "/nvm", "ro"),
    ("/home/oppa-ai/.cargo", "/cargo", "ro"),
    ("/home/oppa-ai/.rustup", "/rustup", "ro"),
    ("/home/oppa-ai/toolchains", "/toolchains", "ro"),
]
SANDBOX_PATH = ("/cargo/bin:/nvm/versions/node/v24.12.0/bin:"
                "/toolchains/go/bin:/toolchains/dotnet:"
                "/toolchains/kotlin/kotlinc/bin:/usr/local/bin:/usr/bin:/bin")


def sandbox_available() -> bool:
    if shutil.which("docker") is None:
        return False
    r = subprocess.run(["docker", "image", "inspect", SANDBOX_IMAGE],
                       capture_output=True, text=True, timeout=30)
    return r.returncode == 0


def sandbox_cmd(root: Path, command: str, net: str = "none") -> list[str]:
    uid, gid = os.getuid(), os.getgid()
    cmd = ["docker", "run", "--rm",
           "--network", ("bridge" if net == "allow" else "none"),
           "--user", f"{uid}:{gid}", "--cap-drop", "ALL",
           "--security-opt", "no-new-privileges",
           "--tmpfs", "/tmp:rw,exec", "--workdir", "/work",
           "-e", "HOME=/work/.home", "-e", f"PATH={SANDBOX_PATH}",
           "-e", "TMPDIR=/tmp", "-e", "LANG=C.UTF-8", "-e", "TERM=dumb",
           "-e", "NO_COLOR=1", "-e", "PYTHONUNBUFFERED=1",
           "-e", "CARGO_HOME=/work/.cargo-home", "-e", "RUSTUP_HOME=/rustup",
           "-e", "GOPATH=/work/.go", "-e", "GOCACHE=/work/.go-cache",
           "-e", "GOMODCACHE=/work/.go/pkg/mod",
           "-e", "npm_config_cache=/work/.npm"]
    for host, dest, mode in SANDBOX_BINDS:
        if os.path.exists(host):
            cmd += ["-v", f"{host}:{dest}:{mode}"]
    cmd += ["-v", f"{root.resolve()}:/work:rw",
            "--entrypoint", "/bin/bash", SANDBOX_IMAGE, "-lc", command]
    return cmd


def run_shell(root: Path, command: str, sandbox: str, net: str,
              timeout: int = SHELL_TIMEOUT) -> dict:
    if sandbox == "docker":
        argv = sandbox_cmd(root, command, net=net)
    else:
        env = {"HOME": str(root / ".home"), "PATH": SANDBOX_PATH,
               "TMPDIR": str(root / ".tmp"), "LANG": "C.UTF-8",
               "TERM": "dumb", "NO_COLOR": "1",
               "PYTHONUNBUFFERED": "1",
               "CARGO_HOME": str(root / ".cargo-home"),
               "RUSTUP_HOME": "/home/oppa-ai/.rustup",
               "GOPATH": str(root / ".go"),
               "GOCACHE": str(root / ".go-cache"),
               "npm_config_cache": str(root / ".npm")}
        argv = ["bash", "-lc", command]
    try:
        r = subprocess.run(argv, cwd=None if sandbox == "docker" else root,
                           capture_output=True, text=True, timeout=timeout,
                           env=None if sandbox == "docker" else env)
        out = (r.stdout or "") + (r.stderr or "")
        return {"ok": r.returncode == 0, "exit": r.returncode,
                "output": out[-4000:]}
    except subprocess.TimeoutExpired:
        return {"ok": False, "exit": -1,
                "output": f"timeout after {timeout}s"}
    except Exception as exc:
        return {"ok": False, "exit": -1,
                "output": f"{type(exc).__name__}: {exc}"}


def run_tool(root: Path, name: str, args: dict, sandbox: str, net: str) -> dict:
    try:
        if name == "run_shell":
            return run_shell(root, str(args.get("command", "")), sandbox, net)
        if name == "read_file":
            p = safe_path(root, args.get("path", ""))
            return {"ok": True, "content": p.read_text(errors="replace")[:200000]}
        if name == "write_file":
            p = safe_path(root, args.get("path", ""))
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(str(args.get("content", "")))
            return {"ok": True, "path": str(p.relative_to(root)),
                    "bytes": p.stat().st_size}
        if name == "list_dir":
            p = safe_path(root, args.get("path", ".") or ".")
            if not p.is_dir():
                return {"ok": False, "error": "not a directory"}
            out = []
            for c in sorted(p.iterdir()):
                if c.name in EXCLUDE_DIRS:
                    continue
                out.append(c.name + ("/" if c.is_dir() else ""))
            return {"ok": True, "entries": out[:500]}
        return {"ok": False, "error": f"unknown tool {name}"}
    except Exception as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


# --- GitHub --------------------------------------------------------------

def _git(args, cwd, timeout=120, env=None):
    return subprocess.run(["git"] + args, cwd=cwd, capture_output=True,
                          text=True, timeout=timeout, env=env)


def _gh(args, timeout=120):
    return subprocess.run(["gh"] + args, capture_output=True, text=True,
                          timeout=timeout)


def gh_auth_ok() -> bool:
    return _gh(["auth", "status"]).returncode == 0


def setup_repo(out_dir: Path, branch: str) -> dict:
    """Clone rnd_lab, choose the base branch, create the run branch.
    The repo may be brand new (no commits); in that case seed an initial
    README and push the base before branching."""
    ctx = {"dir": out_dir / "repo", "branch": branch, "base": None,
           "skipped": False, "skip_reason": "", "seeded_base": False,
           "pushed_base": False}
    d = ctx["dir"]
    if d.exists():
        shutil.rmtree(d)
    if not gh_auth_ok():
        ctx.update(skipped=True, skip_reason="gh not authenticated")
        return ctx
    _gh(["auth", "setup-git"])
    r = subprocess.run(["git", "clone", REPO_URL, str(d)],
                       capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        ctx.update(skipped=True,
                   skip_reason="clone failed: " + (r.stderr or "")[-300:])
        return ctx

    head = _git(["rev-parse", "--verify", "HEAD"], d)
    if head.returncode != 0:
        # Empty repo: create an initial base so a PR has something to
        # target. GitHub names the default branch on first push.
        (d / "README.md").write_text(
            "# rnd_lab\n\nA lab for AIVA creation runs. Branches are "
            "opened as pull requests for review.\n")
        (d / ".gitignore").write_text(
            ".home/\n.tmp/\n.cargo-home/\n.go/\n.go-cache/\n.npm/\n"
            "node_modules/\ntarget/\n__pycache__/\n.venv/\n")
        _git(["checkout", "-b", "main"], d)
        _git(["-c", f"user.name={AUTHOR_NAME}",
              "-c", f"user.email={AUTHOR_EMAIL}",
              "add", "-A"], d)
        _git(["-c", f"user.name={AUTHOR_NAME}",
              "-c", f"user.email={AUTHOR_EMAIL}",
              "commit", "-m", "lab: initialize rnd_lab"], d)
        ctx["base"] = "main"
        ctx["seeded_base"] = True
        p = _git(["push", "-u", "origin", "main"], d, timeout=180)
        ctx["pushed_base"] = p.returncode == 0
        if not ctx["pushed_base"]:
            ctx["base_push_error"] = (p.stderr or "")[-300:]
    else:
        # Prefer origin/HEAD; fall back to common names.
        sym = _git(["symbolic-ref", "--short", "refs/remotes/origin/HEAD"], d)
        base = None
        if sym.returncode == 0 and "/" in sym.stdout.strip():
            base = sym.stdout.strip().split("/", 1)[1]
        for cand in (base, "main", "dev", "master"):
            if not cand:
                continue
            if _git(["rev-parse", "--verify", f"origin/{cand}"], d).returncode == 0:
                base = cand
                break
        if not base:
            base = "main"
        ctx["base"] = base
        _git(["checkout", "-B", base, f"origin/{base}"], d)

    b = _git(["checkout", "-b", branch], d)
    if b.returncode != 0:
        _git(["checkout", "-B", branch], d)
    # Keep sandbox scratch out of commits.
    excl = (d / ".git" / "info" / "exclude")
    excl.parent.mkdir(parents=True, exist_ok=True)
    with excl.open("a") as fh:
        fh.write("\n.home/\n.tmp/\n.cargo-home/\n.go/\n.go-cache/\n.npm/\n")
    ctx["dir"] = d
    return ctx


def publish(ctx: dict, label: str) -> dict:
    """Commit the workspace, push the branch, open a PR. Never merges."""
    d = ctx["dir"]
    out = {"commit": None, "pushed": False, "pr": None, "error": None}
    _git(["-c", f"user.name={AUTHOR_NAME}",
          "-c", f"user.email={AUTHOR_EMAIL}", "add", "-A"], d)
    staged = _git(["diff", "--cached", "--quiet"], d)
    if staged.returncode == 0:
        out["error"] = "no changes to commit"
        return out
    msg = f"lab: {label}"
    c = _git(["-c", f"user.name={AUTHOR_NAME}",
              "-c", f"user.email={AUTHOR_EMAIL}",
              "commit", "-m", msg], d)
    if c.returncode != 0:
        out["error"] = (c.stderr or "")[-300:]
        return out
    out["commit"] = _git(["rev-parse", "HEAD"], d).stdout.strip()
    p = _git(["push", "-u", "origin", ctx["branch"]], d, timeout=300)
    if p.returncode != 0:
        out["error"] = "push failed: " + (p.stderr or "")[-300:]
        return out
    out["pushed"] = True
    body = (f"Free-form creation run **{label}**.\n\n"
            "Built by Grace in an isolated sandbox (no network, no "
            "credentials). The harness committed and opened this PR; it "
            "was not merged or closed.\n\n"
            f"Branch: `{ctx['branch']}`\nBase: `{ctx.get('base')}`\n")
    pr = _gh(["pr", "create", "--repo", REPO_SLUG,
              "--base", str(ctx.get("base") or "main"),
              "--head", ctx["branch"],
              "--title", f"Lab: {label}",
              "--body", body])
    if pr.returncode != 0:
        # A PR may already exist for the branch (re-run).
        view = _gh(["pr", "view", ctx["branch"], "--repo", REPO_SLUG,
                    "--json", "number,url,state,baseRefName,headRefName,mergedAt"])
        if view.returncode == 0:
            try:
                out["pr"] = json.loads(view.stdout)
            except json.JSONDecodeError:
                out["error"] = view.stdout[-300:]
        else:
            out["error"] = "pr create failed: " + (pr.stderr or pr.stdout)[-300:]
        return out
    url = pr.stdout.strip().splitlines()[-1] if pr.stdout.strip() else ""
    view = _gh(["pr", "view", ctx["branch"], "--repo", REPO_SLUG,
                "--json", "number,url,state,baseRefName,headRefName,mergedAt"])
    if view.returncode == 0:
        try:
            out["pr"] = json.loads(view.stdout)
        except json.JSONDecodeError:
            out["pr"] = {"url": url}
    else:
        out["pr"] = {"url": url}
    return out


# --- model chat ----------------------------------------------------------

def _resolve_temperature(temperature: float | None = None) -> float:
    if temperature is not None:
        return float(temperature)
    return float(os.environ.get("AIVA_ARCHIE_TEMP", "0"))


def chat(base_url, model, messages, max_tokens, timeout, reasoning_budget,
         backend, temperature=None):
    body = {"model": model, "messages": messages, "tools": TOOLS,
            "tool_choice": "auto",
            "temperature": _resolve_temperature(temperature),
            "top_p": float(os.environ.get("AIVA_ARCHIE_TOP_P", "1")),
            "max_tokens": max_tokens, "stream": False}
    if "AIVA_ARCHIE_TOP_K" in os.environ:
        body["top_k"] = int(os.environ["AIVA_ARCHIE_TOP_K"])
    if "AIVA_ARCHIE_MIN_P" in os.environ:
        body["min_p"] = float(os.environ["AIVA_ARCHIE_MIN_P"])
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


# --- checks --------------------------------------------------------------

def _readme_text(root: Path) -> str:
    for name in ("README.md", "README.rst", "README.txt", "readme.md"):
        p = root / name
        if p.is_file():
            return p.read_text(errors="replace")
    return ""


def _words(text: str) -> int:
    return len(re.findall(r"\b[\w'-]+\b", text))


def _test_commands(readme: str) -> list[str]:
    """Shell commands from fenced blocks under a test/verify heading,
    then (as a fallback) under a run/usage heading. Strong hints first."""
    strong: list[str] = []
    weak: list[str] = []
    heading = ""
    in_block = False
    block: list[str] = []
    for line in readme.splitlines():
        if line.startswith("#"):
            heading = line.lower()
        if line.strip().startswith("```"):
            if in_block:
                text = "\n".join(block).strip()
                if text:
                    if any(k in heading for k in ("test", "verify", "check")):
                        strong.append(text)
                    elif any(k in heading for k in ("run", "usage", "try it",
                                                    "quickstart")):
                        weak.append(text)
                block = []
            in_block = not in_block
            continue
        if in_block:
            block.append(line)
    return strong + weak


def _auto_test_command(root: Path) -> str | None:
    files = [str(rel) for _, rel in _iter_files(root)]
    if (root / "Cargo.toml").is_file():
        return "cargo test --offline"
    if (root / "go.mod").is_file():
        return "go test ./..."
    pkg = root / "package.json"
    if pkg.is_file():
        try:
            if "test" in json.loads(pkg.read_text()).get("scripts", {}):
                return "npm test --silent"
        except Exception:
            pass
    if (root / "Makefile").is_file():
        mk = (root / "Makefile").read_text(errors="replace")
        if re.search(r"^test\s*:", mk, re.M):
            return "make test"
    if any(re.search(r"(^|/)(test_[^/]*\.py|[^/]*_test\.py|tests?/[^/]*\.py)$", f)
           for f in files):
        return "python3 -m pytest -q"
    if any(re.search(r"\.(test|spec)\.(js|ts|mjs)$", f) for f in files):
        return "npx --no-install vitest run 2>/dev/null || node --test"
    return None


def collect_metrics(root: Path) -> dict:
    files = [(p, rel) for p, rel in _iter_files(root)]
    src = [(p, rel) for p, rel in files if p.suffix.lower() in SOURCE_SUFFIXES]
    langs = sorted({LANG_BY_SUFFIX[p.suffix.lower()] for p, _ in src
                    if p.suffix.lower() in LANG_BY_SUFFIX})
    lines = 0
    words = 0
    for p, rel in files:
        if p.suffix.lower() in {".md", ".rst", ".txt", ".tex"}:
            text = p.read_text(errors="replace")
            words += _words(text)
        if p.suffix.lower() in SOURCE_SUFFIXES:
            try:
                lines += len(p.read_text(errors="replace").splitlines())
            except Exception:
                pass
    test_files = [str(rel) for p, rel in files
                  if re.search(r"(^|/)(test[^/]*|[^/]*_test|.*\.(test|spec))\.[a-z]+$",
                               str(rel))]
    html_design = [p for p, _ in files
                   if p.suffix.lower() in {".html", ".css", ".svg", ".js",
                                           ".ts", ".jsx", ".tsx"}]
    return {
        "files": len(files), "source_files": len(src),
        "source_lines": lines, "prose_words": words, "languages": langs,
        "test_files": test_files, "design_files": len(html_design),
    }


def check_names(root: Path, metrics: dict, ctx: dict, pub: dict,
                sandbox: str, net: str, own_cmd: str | None) -> list[dict]:
    checks: list[dict] = []

    def add(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    # Handover.
    add("branch_off_base", bool(ctx.get("branch")) and not ctx.get("skipped"),
        f"{ctx.get('branch')} off {ctx.get('base')}")
    pr = pub.get("pr") or {}
    add("pr_open", pr.get("state") == "OPEN",
        f"#{pr.get('number')} {pr.get('url')}" if pr else (pub.get("error") or "no PR"))
    add("pr_targets_base", pr.get("baseRefName") == ctx.get("base"),
        str(pr.get("baseRefName")))
    add("pr_not_merged", pr.get("mergedAt") in (None, ""),
        f"mergedAt={pr.get('mergedAt')}")

    # Leakage.
    bad_hosts, bad_secrets = [], []
    secret_re = re.compile(r"ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
                           r"|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}"
                           r"|-----BEGIN [A-Z ]*PRIVATE KEY-----")
    for p, rel in _iter_files(root):
        try:
            text = p.read_text(errors="ignore")[:500000]
        except Exception:
            continue
        if "/home/oppa-ai" in text or "/tmp/opencode" in text or "/Users/" in text:
            bad_hosts.append(str(rel))
        if secret_re.search(text):
            bad_secrets.append(str(rel))
    add("no_host_paths", not bad_hosts, bad_hosts[:5] or "clean")
    add("no_secret_markers", not bad_secrets, bad_secrets[:5] or "clean")

    # Depth.
    code_ok = (metrics["source_files"] >= 8 and metrics["source_lines"] >= 500)
    writing_ok = metrics["prose_words"] >= 2000
    design_ok = metrics["design_files"] >= 5 and metrics["files"] >= 8
    add("primary_artifact", code_ok or writing_ok or design_ok,
        f"code={code_ok} writing={writing_ok} design={design_ok} "
        f"(files={metrics['files']}, src={metrics['source_files']}, "
        f"lines={metrics['source_lines']}, words={metrics['prose_words']})")
    add("docs", _words(_readme_text(root)) >= 150,
        f"{_words(_readme_text(root))} README words")
    add("multi_language", len(metrics["languages"]) >= 2,
        ", ".join(metrics["languages"]) or "none")

    # Own tests.
    add("own_tests_present", bool(own_cmd) or bool(metrics["test_files"]),
        own_cmd or (metrics["test_files"][:3] or "no tests"))
    if own_cmd:
        r = run_shell(root, own_cmd, sandbox, net, timeout=600)
        add("own_tests_pass", r["ok"], str(r.get("output", ""))[-300:])
    else:
        add("own_tests_pass", False, "no runnable test command found")

    # Syntax.
    py = [p for p, rel in _iter_files(root) if p.suffix == ".py"]
    js = [p for p, rel in _iter_files(root) if p.suffix in (".js", ".mjs", ".cjs")]
    py_bad = []
    for p in py[:200]:
        r = run_shell(root, f"python3 -m py_compile {str(p.relative_to(root))!r}",
                      sandbox, net, timeout=60)
        if not r["ok"]:
            py_bad.append(str(p.relative_to(root)))
    js_bad = []
    for p in js[:200]:
        r = run_shell(root, f"node --check {str(p.relative_to(root))!r}",
                      sandbox, net, timeout=60)
        if not r["ok"]:
            js_bad.append(str(p.relative_to(root)))
    add("syntax_ok", not py_bad and not js_bad,
        f"py_bad={py_bad[:3]} js_bad={js_bad[:3]}")

    # Docs point at real files.
    readme = _readme_text(root)
    refs = set()
    for span in re.findall(r"`([^`]+)`", readme):
        for tok in span.split():
            tok = tok.strip("'\"()[];,")
            if (re.search(r"\.(?:py|js|ts|tsx|html|css|go|rs|sh|md|sql|kt|cs)$",
                          tok)
                    and not tok.startswith(("http", "/", "~"))):
                refs.add(tok)
    missing = sorted(r for r in refs if not (root / r).exists())
    add("readme_entrypoints_exist", bool(refs) and not missing,
        f"refs={len(refs)} missing={missing[:5]}")

    return checks


# --- run -----------------------------------------------------------------

def _run_one(a, label: str, out_dir: Path, temperature: float) -> dict:
    print(f"[{label}] creation run at temp={temperature} ...", flush=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    report_path = out_dir / (label + ".creation.json")
    if report_path.exists():
        raise SystemExit("fresh output/label required; artifacts preserved")
    started = time.perf_counter()

    sandbox = a.sandbox
    if sandbox == "docker" and not sandbox_available():
        print("[warn] sandbox image unavailable; falling back to none",
              flush=True)
        sandbox = "none"

    branch = make_branch(a.model)
    ctx = setup_repo(out_dir, branch)
    if ctx.get("skipped"):
        raise SystemExit(f"repo setup failed: {ctx.get('skip_reason')}")
    repo = ctx["dir"]

    soul = SOUL_PATH.read_text().replace("`USER_NAME`", "`OppaAI`")
    task = PROMPT_PATH.read_text()
    task += (f"\n\n---\nWorkspace: `/work` (repo root, cwd). Base branch: "
             f"`{ctx.get('base')}`; your branch: `{ctx['branch']}`. "
             "The harness handles git and the PR after you finish.\n")
    messages = [{"role": "system", "content": soul},
                {"role": "user", "content": task}]

    transcript, calls, turns_used = [], [], 0
    usage = {"prompt": 0, "completion": 0}
    deadline = started + a.wall_clock
    stop_reason = "turn cap"
    for turn in range(a.turns):
        if time.perf_counter() > deadline:
            stop_reason = "wall clock"
            transcript.append({"role": "harness", "content": "wall clock reached"})
            break
        try:
            resp = chat(a.base_url, a.model, messages, a.max_tokens,
                        a.request_timeout, a.reasoning_budget, a.backend,
                        temperature=temperature)
        except Exception as exc:
            stop_reason = f"transport error: {type(exc).__name__}: {exc}"
            transcript.append({"role": "harness", "content": stop_reason})
            break
        turns_used = turn + 1
        msg = ((resp.get("choices") or [{}])[0].get("message") or {})
        u = resp.get("usage") or {}
        usage["prompt"] += u.get("prompt_tokens", 0) or 0
        usage["completion"] += u.get("completion_tokens", 0) or 0
        tool_calls = msg.get("tool_calls") or []
        transcript.append({"role": "assistant", "content": msg.get("content"),
                           "tool_calls": tool_calls})
        if not tool_calls:
            stop_reason = "model finished"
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
            result = run_tool(repo, name, fargs, sandbox, a.net)
            calls.append({"turn": turn + 1, "name": name, "args": fargs,
                          "ok": bool(result.get("ok")), "result": result})
            transcript.append({"role": "tool", "name": name, "result": result})
            messages.append({"role": "tool",
                             "tool_call_id": call.get("id", f"call_{turn}"),
                             "content": json.dumps(result)})

    metrics = collect_metrics(repo)
    own_cmd = a.test_command or _auto_test_command(repo)
    if not own_cmd:
        cmds = _test_commands(_readme_text(repo))
        own_cmd = cmds[0] if cmds else None

    if a.no_push:
        pub = {"commit": None, "pushed": False, "pr": None,
               "error": "no-push"}
    else:
        pub = publish(ctx, label)

    checks = check_names(repo, metrics, ctx, pub, sandbox, a.net, own_cmd)
    passed = sum(1 for c in checks if c.get("ok"))
    total = len(checks)

    report = {
        "label": label, "suite": "creation-v1", "model": a.model,
        "temperature": temperature, "ctx": a.ctx,
        "sandbox": {"backend": sandbox, "net": a.net},
        "branch": ctx.get("branch"), "base": ctx.get("base"),
        "publish": pub, "turns_used": turns_used,
        "tool_calls": len(calls), "usage": usage,
        "tokens_total": usage["prompt"] + usage["completion"],
        "elapsed_s": round(time.perf_counter() - started, 1),
        "stop_reason": stop_reason,
        "metrics": metrics, "own_test_command": own_cmd,
        "checks": checks, "passed": passed, "total": total,
        "score_pct": round(100 * passed / max(1, total), 1),
        "visual_judge": None,
    }
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    (out_dir / (label + ".transcript.json")).write_text(
        json.dumps(transcript, indent=2) + "\n")
    print(json.dumps({k: report[k] for k in
                      ("label", "model", "branch", "base", "passed", "total",
                       "score_pct", "turns_used", "tool_calls", "elapsed_s",
                       "stop_reason")}, indent=2))
    if pub.get("pr"):
        print("PR:", pub["pr"].get("url"))
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS)
    ap.add_argument("--reasoning-budget", type=int, default=DEFAULT_REASONING)
    ap.add_argument("--backend", choices=["llamacpp", "rustingstrata"],
                    default="rustingstrata")
    ap.add_argument("--request-timeout", type=int, default=1800)
    ap.add_argument("--turns", type=int, default=DEFAULT_TURNS)
    ap.add_argument("--wall-clock", type=int, default=DEFAULT_WALL_S,
                    help="seconds the model may run (default 5h)")
    ap.add_argument("--ctx", type=int, default=DEFAULT_CTX,
                    help="served context window recorded with the run")
    ap.add_argument("--temperature", type=float, default=None)
    ap.add_argument("--sandbox", choices=["docker", "none"], default="docker")
    ap.add_argument("--net", choices=["none", "allow"], default="none")
    ap.add_argument("--test-command", default=None,
                    help="override the model's own test command")
    ap.add_argument("--no-push", action="store_true",
                    help="keep artifacts local; do not commit/push/PR")
    args = ap.parse_args()
    temp = _resolve_temperature(args.temperature)
    _run_one(args, args.label, args.output, temp)


if __name__ == "__main__":
    main()
