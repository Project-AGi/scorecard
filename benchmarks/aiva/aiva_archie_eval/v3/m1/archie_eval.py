#!/usr/bin/env python3
"""AIVA-AAA-V3 (AIVA AI Agent Architecture, v3; Milestone 1): model reads the pinned Aidon snapshot
(v3/snapshot/) and writes ARCHITECTURE.md — a Mermaid flowchart plus prose
describing Aidon's goal-execution architecture.

Usage (from the scorecard repo root on dev, after PR #25 merged):
  python benchmarks/aiva/aiva_archie_eval/v3/m1/archie_eval.py \
    --base-url <openai-compatible /v1> --model <alias> \
    --output benchmarks/aiva/aiva_archie_eval/v3/results/m1 --label <label>

The prompt is PROMPT.md plus the pinned snapshot (README.md, TREE.md,
STRUCTURE.md from v3/snapshot/). Server ctx 128K with q4 KV cache
(--cache-type-k q4_0 --cache-type-v q4_0) — the production setting, so the
eval measures the real setup. See ../README.md for the protocol.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Snapshot lives at v3/snapshot/ in the repo (this script is v3/m1/).
SNAPSHOT = HERE.parent / "snapshot"
PROMPT_MD = (HERE / "PROMPT.md").read_text()
SNAPSHOT_TEXT = "\n\n".join(
    (SNAPSHOT / name).read_text()
    for name in ("README.md", "TREE.md", "STRUCTURE.md"))
PROMPT = (PROMPT_MD
          + "\n\n## Pinned snapshot (Aidon, commit 5ecbbdec, 2026-11-04)\n\n"
          + SNAPSHOT_TEXT)


def _resolve_temperature(temperature: float | None = None) -> float:
    """Effective sampling temperature: an explicit value wins, else the
    AIVA_ARCHIE_TEMP env override, else greedy 0."""
    if temperature is not None:
        return float(temperature)
    return float(os.environ.get("AIVA_ARCHIE_TEMP", "0"))


def _unwrap_document(text: str) -> str:
    """Return the model output as the Markdown document to save.

    Models usually return raw Markdown. Sometimes they wrap the whole
    document in one ```markdown fence — unwrap that. Never return an
    inner fenced block: a README's install section is a ```sh block
    whose shell comments (`# ...`) look like headings to a naive
    fence search, which is how a 12KB README once became a 345-byte
    shell snippet (qwen4 128K M2, 2026-12-05).
    """
    stripped = text.strip()
    # First ```markdown / ```md / ``` fence — a ```sh block does not count.
    m = re.search(r"```[ \t]*(markdown|md)?[ \t]*\r?\n", stripped, re.I)
    if not m:
        return stripped
    before = stripped[:m.start()].strip()
    close = stripped.rfind("```")
    after = stripped[close + 3:].strip() if close > m.end() else None
    if len(before) > 200 or after is None or len(after) > 200:
        return stripped
    inner = stripped[m.end():close]
    if len(inner.strip()) < 1000:
        return stripped
    if not re.match(r"#{1,6}\s", inner.strip()):
        return stripped
    return inner.strip()


def complete(base_url: str, model: str, api_key: str, max_tokens: int,
             timeout: int, out_dir, think_off: bool = False,
             reasoning_effort: str = "medium",
             no_reasoning_effort: bool = False,
             reasoning_budget: int | None = 4096,
             backend: str = "llamacpp",
             temperature: float | None = None) -> str:
    url = base_url.rstrip("/") + "/chat/completions"
    # Sampling defaults are the scorecard protocol (greedy, temp 0).
    # Override via env for explicitly-labelled variants:
    # AIVA_ARCHIE_TEMP, AIVA_ARCHIE_TOP_P, AIVA_ARCHIE_TOP_K, AIVA_ARCHIE_MIN_P.
    body = {"model": model,
            "temperature": _resolve_temperature(temperature),
            "top_p": float(os.environ.get("AIVA_ARCHIE_TOP_P", "1")),
            "max_tokens": max_tokens, "stream": True,
            "messages": [{"role": "user", "content": PROMPT}]}
    if "AIVA_ARCHIE_TOP_K" in os.environ:
        body["top_k"] = int(os.environ["AIVA_ARCHIE_TOP_K"])
    if "AIVA_ARCHIE_MIN_P" in os.environ:
        body["min_p"] = float(os.environ["AIVA_ARCHIE_MIN_P"])
    if think_off:
        # Qwen3-family (Swift): disable thinking for format-parity runs.
        body["chat_template_kwargs"] = {"enable_thinking": False}
    elif not no_reasoning_effort:
        # Native llama.cpp reasoning control (validated server-side against
        # the template's probed levels; unsupported values get a 400).
        body["reasoning_effort"] = reasoning_effort
    if reasoning_budget is not None and reasoning_budget >= 0:
        # Hard cap on <think> tokens; server closes the think block and
        # forces the answer when exhausted. Essential for long-output tasks
        # so thinking cannot eat the whole max_tokens budget.
        body["thinking_budget" if backend == "rustingstrata" else "reasoning_budget_tokens"] = reasoning_budget
    # Sample VRAM while the request is in flight (nvidia-smi, per-GPU).
    vram_samples: list[list[int]] = []
    ram_samples: list[tuple[int, int]] = []  # (pss_mib, rss_mib), server process
    vram_stop = threading.Event()

    def _vram_sampler():
        while not vram_stop.is_set():
            try:
                out = subprocess.check_output(
                    ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                    stderr=subprocess.DEVNULL, text=True, timeout=5)
                vals = [int(x.strip()) for x in out.split() if x.strip().isdigit()]
                if vals:
                    vram_samples.append(vals)
            except Exception:
                pass
            try:
                # Server-process RAM (PSS/RSS via /proc smaps_rollup).
                # No match (remote endpoint) -> no sample, ram stays None.
                pss_kb = rss_kb = 0
                for pid in os.listdir("/proc"):
                    if not pid.isdigit() or int(pid) == os.getpid():
                        continue
                    try:
                        cmd = Path(f"/proc/{pid}/cmdline").read_bytes().decode(
                            "utf-8", "replace").lower()
                        if not any(s in cmd for s in
                                   ("rustingstrata", "llama-server", "strata")):
                            continue
                        rollup = Path(f"/proc/{pid}/smaps_rollup").read_text()
                        for line in rollup.splitlines():
                            if line.startswith("Pss:"):
                                pss_kb += int(line.split()[1])
                            elif line.startswith("Rss:"):
                                rss_kb += int(line.split()[1])
                    except Exception:
                        continue
                if pss_kb or rss_kb:
                    ram_samples.append((pss_kb // 1024, rss_kb // 1024))
            except Exception:
                pass
            vram_stop.wait(1.0)

    sampler = threading.Thread(target=_vram_sampler, daemon=True)
    sampler.start()
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {api_key}"})
    started = time.perf_counter()
    ttft = None
    chunks_text = []
    chunks_reasoning = []
    usage = None
    finish_reason = None
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            for raw in r:
                line = raw.decode("utf-8", errors="replace").strip()
                if not line or not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if payload == "[DONE]":
                    break
                try:
                    obj = json.loads(payload)
                except json.JSONDecodeError:
                    continue
                if usage is None and obj.get("usage"):
                    usage = obj["usage"]
                choice = (obj.get("choices") or [{}])[0]
                if choice.get("finish_reason"):
                    finish_reason = choice["finish_reason"]
                delta = choice.get("delta") or {}
                if delta.get("content"):
                    if ttft is None:
                        ttft = time.perf_counter() - started
                    chunks_text.append(delta["content"])
                if delta.get("reasoning_content"):
                    chunks_reasoning.append(delta["reasoning_content"])
    finally:
        vram_stop.set()
        sampler.join(timeout=5)
    elapsed = time.perf_counter() - started
    text = "".join(chunks_text)
    think = "".join(chunks_reasoning)
    data = {"choices": [{"message": {"content": text, "reasoning_content": think},
                         "finish_reason": finish_reason}],
            "usage": usage}

    vram_summary = None
    if vram_samples:
        n_gpu = len(vram_samples[0])
        peaks = [max(s[i] for s in vram_samples) for i in range(n_gpu)]
        avgs = [round(sum(s[i] for s in vram_samples) / len(vram_samples)) for i in range(n_gpu)]
        vram_summary = {
            "samples": len(vram_samples),
            "per_gpu_peak_mib": peaks,
            "per_gpu_avg_mib": avgs,
            "total_peak_mib": sum(peaks),
            "total_avg_mib": sum(avgs),
        }
    ram_summary = None
    if ram_samples:
        ram_summary = {
            "samples": len(ram_samples),
            "pss_peak_mib": max(s[0] for s in ram_samples),
            "pss_avg_mib": round(sum(s[0] for s in ram_samples) / len(ram_samples)),
            "rss_peak_mib": max(s[1] for s in ram_samples),
            "rss_avg_mib": round(sum(s[1] for s in ram_samples) / len(ram_samples)),
        }
    comp_tokens = (usage or {}).get("completion_tokens")
    decode_time = (elapsed - ttft) if (ttft is not None and elapsed > ttft) else None
    throughput = (round(comp_tokens / decode_time, 2) if (comp_tokens and decode_time) else None)
    (out_dir / "generation.json").write_text(json.dumps({
        "elapsed_s": elapsed, "ttft_s": (round(ttft, 4) if ttft is not None else None),
        "decode_time_s": (round(decode_time, 4) if decode_time is not None else None),
        "decode_tok_s": throughput,
        "usage": usage,
        "finish_reason": finish_reason,
        "vram": vram_summary, "ram": ram_summary,
        "request": body, "response": data,
    }, indent=2))
    msg = data["choices"][0]["message"]
    text = msg.get("content", "")
    # save any stripped thinking trace for diagnostics (not scored)
    think = msg.get("reasoning_content", "")
    if think:
        (out_dir / "thinking.txt").write_text(think if isinstance(think, str) else json.dumps(think))
        print(f"[diag] saved {len(think)} chars of reasoning_content", flush=True)
    return _unwrap_document(text)


def extract_mermaid(md: str) -> str:
    """First ```mermaid fenced block, or '' if none."""
    m = re.search(r"```mermaid\s*(.*?)```", md, re.S | re.I)
    return m.group(1).strip() if m else ""


def prose_text(md: str) -> str:
    """Markdown with all fenced code blocks removed (the prose only)."""
    return re.sub(r"```.*?```", "", md, flags=re.S)


def _before(a: str, b: str, text: str) -> bool:
    """True if token a occurs in text before token b (first occurrences)."""
    ia, ib = text.find(a), text.find(b)
    return ia != -1 and ib != -1 and ia < ib


def mermaid_render_check(mermaid_src: str) -> dict:
    """Render the diagram with `mmdc` (mermaid-cli) if installed.

    Mirrors the v2 browser check: when the tooling is absent the check is
    recorded as not-run (ok None), never as a pass or a fail.

    A Puppeteer config with `--no-sandbox` is passed explicitly: a bare
    `mmdc` invocation fails to launch Chromium in this environment
    (sandbox FATAL), which would record every diagram as a render
    failure for infrastructure reasons, not syntax."""
    if not mermaid_src:
        return {"name": "mermaid_renders", "ok": False,
                "detail": "no mermaid block to render"}
    try:
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "diagram.mmd"
            out = Path(td) / "diagram.svg"
            cfg = Path(td) / "puppeteer-config.json"
            src.write_text(mermaid_src)
            cfg.write_text(json.dumps(
                {"args": ["--no-sandbox", "--disable-setuid-sandbox"]}))
            r = subprocess.run(["mmdc", "-p", str(cfg), "-i", str(src),
                                "-o", str(out)],
                               capture_output=True, text=True, timeout=120)
            if r.returncode == 0 and out.exists() and out.stat().st_size > 0:
                return {"name": "mermaid_renders", "ok": True,
                        "detail": f"mmdc rendered {out.stat().st_size} bytes"}
            err = (r.stderr or r.stdout or "").strip().replace("\n", " ")[:200]
            return {"name": "mermaid_renders", "ok": False,
                    "detail": f"mmdc failed: {err}"}
    except FileNotFoundError:
        return {"name": "mermaid_renders", "ok": None,
                "detail": "mmdc not installed; render check not run"}
    except Exception as e:
        return {"name": "mermaid_renders", "ok": None,
                "detail": f"render check error: {e}"}


def parse_mermaid(mermaid_src: str) -> dict:
    """Parse a Mermaid flowchart into nodes and edges.

    Returns {"nodes": {id: label}, "diamonds": {id, ...},
    "edges": [(from_id, to_id), ...]}. Node labels are the bracket text
    (or the id itself for bare nodes). Subgraphs, styles, classes, and
    comments are ignored. Edge labels are ignored — only the endpoints
    matter. A node that appears only as an edge endpoint is a node with
    label = its id.
    """
    node_re = re.compile(
        r"([A-Za-z_][\w]*)\s*"
        r"(?:\[\[([^\]]*)\]\]|\[([^\]]*)\]|\{\{([^}]*)\}\}|\{([^}]*)\}|"
        r"\(\(\(([^)]*)\)\)\)|\(\(([^)]*)\)\)|\(\[([^\]]*)\]\)|"
        r">([^]]*)\]|\[/([^/]*)/\]|\[\\([^\\]*)\\\])")
    edge_re = re.compile(
        r"([A-Za-z_][\w]*)\s*"
        r"(?:--[^>\n]*?-->|-->|-\.+-*>|==+>|---)"
        r"\s*(?:\|[^|]*\|\s*)?"  # optional |label| after the arrow
        r"([A-Za-z_][\w]*)")
    nodes: dict[str, str] = {}
    diamonds: set[str] = set()
    edges: list[tuple[str, str]] = []
    for raw in mermaid_src.splitlines():
        line = raw.strip()
        if not line or line.startswith("%%"):
            continue
        low = line.lower()
        if low.startswith(("flowchart", "graph", "subgraph", "end",
                           "style", "classdef", "class ", "linkstyle",
                           "click", "direction")):
            continue

        def _cap(m):
            nid = m.group(1)
            label = next((g for g in m.groups()[1:] if g is not None), "")
            label = label.strip()
            # Groups 4 ({...}) and 5 ({{...}}) are decision diamonds.
            if m.group(4) is not None or m.group(5) is not None:
                diamonds.add(nid)
            if nid not in nodes:
                nodes[nid] = label or nid
            return nid  # keep the id, drop the bracketed label

        line = node_re.sub(_cap, line)
        # Extract edges. Use a manual loop (not finditer) so chains
        # (A --> B --> C) re-match the middle node as the next "from".
        pos = 0
        while True:
            m = edge_re.search(line, pos)
            if not m:
                break
            src, dst = m.group(1), m.group(2)
            edges.append((src, dst))
            # Multi-target: "A --> B & C" also means A -> C.
            rest = line[m.end():]
            while True:
                mm = re.match(r"\s*&\s*([A-Za-z_][\w]*)", rest)
                if not mm:
                    break
                edges.append((src, mm.group(1)))
                rest = rest[mm.end():]
            # Resume at the "to" node so a chain re-matches it as "from".
            pos = m.start(2)
    for src, dst in edges:
        nodes.setdefault(src, src)
        nodes.setdefault(dst, dst)
    return {"nodes": nodes, "diamonds": diamonds, "edges": edges}


def _find_node(graph: dict, substr: str) -> str | None:
    """First node id whose label contains substr (case-insensitive)."""
    sub = substr.lower()
    for nid, label in graph["nodes"].items():
        if sub in label.lower():
            return nid
    return None


def _labelled_edges(src: str) -> list[tuple[str, str, str]]:
    """(source_id, label, target_id) for lines carrying an edge label,
    in the `A -->|"label"| B`, `A -->|label| B`, and `A -- "label" --> B`
    forms. parse_mermaid discards labels; flow-validity checks that turn
    on branch wording (attempts exhausted, reject/timeout) need them."""
    out = []
    for raw in src.splitlines():
        line = raw.strip()
        m = re.match(r'([A-Za-z_][\w]*)\s*(?:-->|-\.+-*>|==+>)\s*\|"?([^"|\n]*)"?\|\s*([A-Za-z_][\w]*)', line)
        if m:
            out.append((m.group(1), m.group(3), m.group(2).strip()))
            continue
        m = re.match(r'([A-Za-z_][\w]*)\s*--\s*(?:"([^"]*)"|([^\n>]*?))\s*--?>+\s*(?:\|[^|]*\|\s*)?([A-Za-z_][\w]*)', line)
        if m:
            out.append((m.group(1), m.group(4), (m.group(2) or m.group(3) or "").strip()))
    return out


def _reachable(graph: dict, start: str, target: str) -> bool:
    """True if target is reachable from start via >= 1 directed edge."""
    adj: dict[str, list[str]] = {}
    for a, b in graph["edges"]:
        adj.setdefault(a, []).append(b)
    seen: set[str] = set()
    stack = list(adj.get(start, []))
    while stack:
        cur = stack.pop()
        if cur == target:
            return True
        if cur in seen:
            continue
        seen.add(cur)
        stack.extend(adj.get(cur, []))
    return False


def static_checks(md: str) -> list[dict]:
    """18 checks: 12 diagram + 6 prose. The diagram checks parse the
    Mermaid block into a graph and validate nodes, edges, and cycles —
    a word stuffed into one node does not count as a branch or a loop.
    The prose checks are presence checks. A high score establishes only
    what is tested, not diagram correctness or prose quality. Human
    review is required before a full score counts as a pass (see
    RUBRIC.md)."""
    out = []
    low = md.lower()
    diagram = extract_mermaid(md)
    dlow = diagram.lower()
    prose = prose_text(md)
    plow = prose.lower()
    prose_words = len(plow.split())
    graph = parse_mermaid(diagram)

    # --- Diagram (12) ---
    out.append({"name": "has_mermaid_block",
                "ok": bool(diagram),
                "detail": "mermaid block present" if diagram else "no ```mermaid block"})
    out.append(mermaid_render_check(diagram))
    for token, label in [
            ("goalrunner", "GoalRunner"),
            ("dag", "DAG"),
            ("sandbox", "Sandbox"),
            ("verify_plan", "verify_plan"),
            ("approvalgate", "ApprovalGate"),
            ("memory", "Memory/recall"),
            ("learn", "Learn")]:
        found = _find_node(graph, token) is not None
        out.append({"name": f"diagram_has_{token}",
                    "ok": found,
                    "detail": f"{'found' if found else 'MISSING'}: {label} node"})
    # Mode decision: either three separate Ask/Plan/Execute nodes that
    # branch from a common predecessor, or a single decision-diamond node
    # whose label names all three.
    mode_ids = []
    for w in ("ask", "plan", "execute"):
        nid = _find_node(graph, w)
        if nid is not None and nid not in mode_ids:
            mode_ids.append(nid)
    diamond_ok = any(
        all(w in label.lower() for w in ("ask", "plan", "execute"))
        for nid, label in graph["nodes"].items()
        if nid in graph["diamonds"])
    branch_ok = False
    if len(mode_ids) == 3:
        for nid in graph["nodes"]:
            targets = {b for a, b in graph["edges"] if a == nid}
            if len(targets & set(mode_ids)) >= 2:
                branch_ok = True
                break
    mode_ok = diamond_ok or branch_ok
    out.append({"name": "diagram_mode_decision",
                "ok": mode_ok,
                "detail": ("Ask/Plan/Execute branch present" if mode_ok
                           else "mode branch missing (need Ask, Plan, Execute as a branch or in a decision diamond)")})
    # Repair loop: a real cycle — the sandbox reaches the repair node and
    # the repair node reaches back to the sandbox. Two distinct nodes and
    # a path in both directions; a single node stuffed with both words is
    # not a loop. Any sandbox/repair-matching pair counts: a first-match
    # search is shadowed by a runtime node whose label merely lists the
    # `_run_sandbox` helper before the real Sandbox node, and no path
    # loops back to construction (false negative on correctly drawn loops).
    sbs = [nid for nid, label in graph["nodes"].items()
           if "sandbox" in label.lower()]
    rps = [nid for nid, label in graph["nodes"].items()
           if "repair" in label.lower()]
    cycle_ok = any(sb != rp and _reachable(graph, sb, rp)
                   and _reachable(graph, rp, sb)
                   for sb in sbs for rp in rps)
    # A cycle alone is not a bounded loop: the flow must also show where
    # execution goes once attempts are used up. In the actual code the
    # attempt loop returns RunReport("failed") directly at
    # attempt == max_attempts (plan_run.py) — execution exhaustion does
    # NOT route through the plan-repairs loop, which handles verification
    # failures. Accept any of: an explicitly labelled exhaustion edge out
    # of the loop; an attempts decision with a non-repair branch; or a
    # failure decision branching to both repair and a terminal node.
    elabels = _labelled_edges(diagram)

    def _lab(nid: str) -> str:
        return graph["nodes"].get(nid, "").lower()

    _exh = re.compile(r"exhaust|out of (attempts|retries)|attempts exhausted"
                      r"|retries exhausted|max\w* (reached|exceeded)"
                      r"|retry limit|give up|no attempts|attempts (used|gone)"
                      r"|exceeded", re.I)
    _term = re.compile(r"report|final|fail|done|stop|give up|abort|escalat", re.I)
    outs: dict[str, list[str]] = {}
    for a, b in graph["edges"]:
        outs.setdefault(a, []).append(b)
    exhaustion_ok = (
        any(_exh.search(lab) and "repair" not in _lab(dst)
            for _, lab, dst in [(s, l, t) for s, t, l in elabels])
        or any("attempt" in _lab(n) and len(outs.get(n, [])) >= 2
               and any("repair" not in _lab(t) for t in outs[n])
               for n in graph["nodes"])
        or any(any("repair" in _lab(t) for t in outs.get(n, []))
               and any(_term.search(_lab(t)) and "repair" not in _lab(t)
                       for t in outs.get(n, []))
               for n in graph["nodes"])
    )
    repair_ok = cycle_ok and exhaustion_ok
    if repair_ok:
        repair_detail = "repair loop present with attempts-exhausted exit"
    elif cycle_ok:
        repair_detail = ("repair loop has no attempts-exhausted exit (need a branch "
                         "out of the loop when retries are used up, to report/final)")
    else:
        repair_detail = "repair loop missing (need a repair node with an edge back to Sandbox)"
    out.append({"name": "diagram_repair_loop",
                "ok": repair_ok,
                "detail": repair_detail})
    # Gate before live: a path from ApprovalGate to live, no path back
    # (the gate is strictly upstream of live execution), and a fail-closed
    # exit — a reject/timeout branch from the gate (or its decision) to a
    # node that is not live. Aidon's gate fails closed on timeout.
    gate = _find_node(graph, "approvalgate")
    live = _find_node(graph, "live")
    order_ok = (gate is not None and live is not None and gate != live
                and _reachable(graph, gate, live)
                and not _reachable(graph, live, gate))
    _failclosed = re.compile(r"reject|timeout|denied|decline|refus|expired"
                             r"|not approved|fail(ed)? closed|timed out|cancel", re.I)
    fail_closed_exit = any(
        _failclosed.search(lab)
        and re.search(r"gate|decision|approval|approve|ask", _lab(a))
        and "live" not in _lab(b)
        for a, lab, b in [(s, l, t) for s, t, l in elabels])
    gate_ok = order_ok and fail_closed_exit
    if gate_ok:
        gate_detail = "gate before live, fail-closed exit present"
    elif order_ok:
        gate_detail = ("ApprovalGate orders before live but has no reject/timeout "
                       "fail-closed branch to a non-live end")
    else:
        gate_detail = "ApprovalGate must reach live execution, with no path back"
    out.append({"name": "diagram_gate_before_live",
                "ok": gate_ok,
                "detail": gate_detail})

    # --- Prose (6) ---
    out.append({"name": "prose_present",
                "ok": prose_words >= 150,
                "detail": f"{prose_words} prose words (need >= 150)"})
    prose_mode_ok = all(w in plow for w in ("ask", "plan", "execute")) or "interview" in plow
    out.append({"name": "prose_mode_decision",
                "ok": prose_mode_ok,
                "detail": ("mode decision described" if prose_mode_ok
                           else "prose must describe the Ask/Plan/Execute mode decision")})
    prose_verify_ok = "verify_plan" in plow or "verify by code" in plow
    out.append({"name": "prose_verify",
                "ok": prose_verify_ok,
                "detail": ("sandbox verification described" if prose_verify_ok
                           else "prose must describe verify_plan / verify-by-code")})
    prose_repair_ok = "repair" in plow and "3" in plow
    out.append({"name": "prose_repair_loop",
                "ok": prose_repair_ok,
                "detail": ("repair loop (max 3) described" if prose_repair_ok
                           else "prose must describe the repair loop and the 3-attempt limit")})
    prose_gate_ok = "approval" in plow and _before("approval", "live", plow)
    out.append({"name": "prose_gate_before_live",
                "ok": prose_gate_ok,
                "detail": ("gate before live described" if prose_gate_ok
                           else "prose must describe the approval gate before live execution")})
    prose_learn_ok = "learn" in plow and "persist" in plow
    out.append({"name": "prose_learn",
                "ok": prose_learn_ok,
                "detail": ("Learn/persist described" if prose_learn_ok
                           else "prose must describe Learn persisting the DAG and skills")})
    return out


def _run_one(a, label: str, out_dir: Path, temperature: float) -> dict:
    """Execute one independently-artifacted sample at a fixed temperature."""
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"[{label}] requesting ARCHITECTURE.md from {a.model} at temp={temperature} ...", flush=True)
    started = time.perf_counter()
    md = complete(a.base_url, a.model, a.api_key, a.max_tokens,
                  a.request_timeout, out_dir, a.think_off,
                  a.reasoning_effort, a.no_reasoning_effort,
                  a.reasoning_budget, a.backend, temperature=temperature)
    (out_dir / "ARCHITECTURE.md").write_text(md)
    checks = static_checks(md)
    passed = sum(1 for c in checks if c.get("ok") is True)
    failed = [c["name"] for c in checks if c.get("ok") is False]
    not_run = [c["name"] for c in checks if c.get("ok") is None]
    report = {"label": label, "model": a.model, "temperature": temperature,
              "bytes": len(md), "passed": passed, "total": len(checks),
              "executed_total": len(checks) - len(not_run),
              "failed": failed, "not_run": not_run, "checks": checks,
              "elapsed_s": time.perf_counter() - started,
              "visual_judge": None}
    (out_dir / f"{label}.checks.json").write_text(json.dumps(report, indent=2))
    (out_dir / f"{label}.meta.json").write_text(json.dumps(
        {"model": a.model, "temperature": temperature,
         "max_tokens": a.max_tokens,
         "reasoning_effort": None if (a.think_off or a.no_reasoning_effort)
         else a.reasoning_effort,
         "think_off": a.think_off,
         "prompt_sha256": __import__("hashlib").sha256(PROMPT.encode()).hexdigest(),
         "snapshot_commit": "5ecbbdec4765f4775032c3decb111ad6cf5ea4c3",
         "backend": a.backend, "reasoning_budget": a.reasoning_budget}, indent=2))
    try:
        g = json.loads((out_dir / "generation.json").read_text())
        print(f"[{label}] score={passed}/{len(checks)} TTFT={g.get('ttft_s')}s "
              f"decode={g.get('decode_tok_s')} tok/s elapsed={g.get('elapsed_s'):.1f}s",
              flush=True)
    except Exception:
        print(f"[{label}] score={passed}/{len(checks)}", flush=True)
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--max-tokens", type=int, default=32768)
    ap.add_argument("--request-timeout", type=int, default=900)
    ap.add_argument("--backend", choices=["llamacpp", "rustingstrata"], default="llamacpp")
    ap.add_argument("--api-key", default=None)
    ap.add_argument("--think-off", action="store_true", default=False)
    ap.add_argument("--reasoning-effort", default="medium")
    ap.add_argument("--no-reasoning-effort", action="store_true", default=False)
    ap.add_argument("--reasoning-budget", type=int, default=4096)
    ap.add_argument("--single-run", action="store_true",
                    help="run one diagnostic sample only; not a comparative benchmark result")
    a = ap.parse_args()
    a.api_key = a.api_key or os.environ.get("OPENAI_API_KEY", "EMPTY")
    a.output.mkdir(parents=True, exist_ok=True)

    if a.single_run:
        report = _run_one(a, a.label, a.output / a.label, _resolve_temperature())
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
        "eval": "AIVA-AAA-V3",
        "model": a.model,
        "screening": [{"label": x["label"], "temperature": x["temperature"],
                       "passed": x["passed"], "total": x["total"],
                       "failed": x["failed"], "not_run": x["not_run"]}
                      for x in screening],
        "winner_temperature": winner["temperature"],
        "repeats": [{"label": x["label"], "passed": x["passed"],
                     "total": x["total"], "failed": x["failed"],
                     "not_run": x["not_run"]} for x in repeats],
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
