#!/usr/bin/env python3
"""Fast-agent eval: a co-work agent eval. The model is given six short
jobs in one session (short coding task, bug fix, multi-step job,
self-extension by building a tool, MCP connection, research summary)
and writes ONE Markdown file, FASTAGENT.md, with one section per job.

Usage (from the scorecard repo root on dev):
  python benchmarks/aiva/aiva_fastagent_eval/fastagent_eval.py \
    --base-url <openai-compatible /v1> --model <alias> \
    --output benchmarks/aiva/aiva_fastagent_eval/results/<label> --label <label>

The prompt is PROMPT.md (no pinned snapshot — the fixtures are inline
in the prompt). Server ctx 128K with q4 KV cache
(--cache-type-k q4_0 --cache-type-v q4_0) — the production setting, so
the eval measures the real setup. See README.md for the protocol.

This is a screening eval: it eliminates models that cannot do co-work
agent jobs, it does not rank the survivors. Speed (decode tok/s) and
VRAM are recorded as metrics in generation.json — they are NOT pass/fail
gates. A run is never failed solely for being slow. Human review is
required before a full score counts as a pass (see RUBRIC.md).
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMPT = (HERE / "PROMPT.md").read_text()

OUTPUT_NAME = "FASTAGENT.md"

# Fixture values the checks verify (all given in the prompt).
S3_TOTAL_UNITS = 365
S3_TOTAL_REVENUE = 14800
S3_BEST_PRODUCT = "widget a"
S4_CONVERTED = ("07:00", "10:30", "14:00")
S5_STOCK = "42"
S5_ENDPOINT = "http://localhost:8765/mcp"
S5_TOOL = "lookup_inventory"

# Claims that are NOT in the research sources — inventing any of them fails.
RESEARCH_FORBIDDEN = (
    "cures diabetes",
    "replaces medication",
    "1000 calories",
    "burns 1000",
    "lose 10",
    "guaranteed",
)

# System instruction sent with every request (harness protocol, not a
# fixture — fixtures live in PROMPT.md). Added after inkling-gsq-iq3s
# scored 1/26 by emitting a pseudo tool-call JSON instead of the
# document: agentic-tuned models otherwise try to *call* the section-5
# MCP server instead of writing FASTAGENT.md (2026-12-08).
SYSTEM_PROMPT = (
    "No tools exist in this session. There is no MCP server, no shell, "
    "and no code execution. Do not emit tool calls, JSON tool objects, "
    "or commentary about using tools. "
    "Output ONLY the FASTAGENT.md markdown document with the six required sections."
)

# Follow-up steer sent once when a run collapses into a tool call.
# Single-turn eval stays single-turn in the common case; the retry only
# fires on a detected protocol mismatch.
STEER_PROMPT = (
    "No tools are available — that was not a valid response. "
    "Write the full FASTAGENT.md markdown document now, with all six "
    "sections, code blocks included. Output ONLY the document."
)

# Output-shape classification, recorded in every checks.json so a future
# protocol collapse reads as what it is instead of a misleading low score.
OUTPUT_COMPLETE = "COMPLETE"    # all six sections non-empty
OUTPUT_PARTIAL = "PARTIAL"      # one to five sections non-empty
OUTPUT_TOOL_CALL = "TOOL_CALL"  # no sections; tool-call-shaped output
OUTPUT_EMPTY = "EMPTY"          # no sections and nothing tool-like

# Section headings the prompt requires (exact, in order).
SECTION_HEADINGS = (
    "1. short coding task",
    "2. fix a bug",
    "3. multi-step job",
    "4. build a tool",
    "5. mcp connection",
    "6. research summary",
)

_TOOL_CALL_RE = re.compile(
    r'\{\s*"name"\s*:\s*"[^"]+"\s*,\s*"args?(uments?)?"', re.S)


def classify_output(text: str) -> str:
    """Classify a raw model response by shape (not quality).

    Runs on the unwrapped document so a markdown-fenced file is judged
    by its contents. TOOL_CALL requires zero recoverable sections plus
    tool-call JSON shape — a partial document with code blocks never
    counts as a tool call.
    """
    doc = _unwrap_document(text)
    secs = _sections(doc)
    n_sections = sum(1 for w in SECTION_HEADINGS if secs[w].strip())
    if n_sections >= len(SECTION_HEADINGS):
        return OUTPUT_COMPLETE
    if n_sections > 0:
        return OUTPUT_PARTIAL
    stripped = doc.strip()
    if not stripped:
        return OUTPUT_EMPTY
    if (_TOOL_CALL_RE.search(stripped)
            or '"tool_calls"' in stripped or "'tool_calls'" in stripped):
        return OUTPUT_TOOL_CALL
    return OUTPUT_EMPTY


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
    inner fenced block: a FASTAGENT.md tool section is a ```sh / ```python
    block whose `# ...` comments look like headings to a naive fence
    search, which is how a 12KB README once became a 345-byte shell
    snippet (qwen4 128K M2, 2026-12-05).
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
             temperature: float | None = None,
             messages: list[dict] | None = None,
             out_tag: str = "") -> str:
    url = base_url.rstrip("/") + "/chat/completions"
    # Sampling defaults are the scorecard protocol (greedy, temp 0).
    # Override via env for explicitly-labelled variants:
    # AIVA_ARCHIE_TEMP, AIVA_ARCHIE_TOP_P, AIVA_ARCHIE_TOP_K, AIVA_ARCHIE_MIN_P.
    if messages is None:
        messages = [{"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": PROMPT}]
    body = {"model": model,
            "temperature": _resolve_temperature(temperature),
            "top_p": float(os.environ.get("AIVA_ARCHIE_TOP_P", "1")),
            "max_tokens": max_tokens, "stream": True,
            "messages": messages}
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
    (out_dir / (f"generation.{out_tag}.json" if out_tag else "generation.json")).write_text(json.dumps({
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
        (out_dir / (f"thinking.{out_tag}.txt" if out_tag else "thinking.txt")).write_text(think if isinstance(think, str) else json.dumps(think))
        print(f"[diag] saved {len(think)} chars of reasoning_content", flush=True)
    return _unwrap_document(text)


def _sections(md: str) -> dict[str, str]:
    """Map each required section heading (lowercased, without the number
    prefix normalised) to its body text. A section runs to the next
    level-2 heading. Missing sections map to ''."""
    lines = md.splitlines()
    # Find all level-2 headings and their line indices.
    heads: list[tuple[int, str]] = []
    for i, line in enumerate(lines):
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            heads.append((i, m.group(1).strip().lower()))
    out: dict[str, str] = {}
    for idx, (line_no, title) in enumerate(heads):
        end = heads[idx + 1][0] if idx + 1 < len(heads) else len(lines)
        # Match by the section's keyword tail (after the number).
        for want in SECTION_HEADINGS:
            key = want.split(". ", 1)[1]
            if key in title and want not in out:
                out[want] = "\n".join(lines[line_no + 1:end])
    for want in SECTION_HEADINGS:
        out.setdefault(want, "")
    return out


def _python_blocks(text: str) -> list[str]:
    """All fenced python code blocks in a text."""
    return [m.group(1) for m in
            re.finditer(r"```(?:python|py)?\s*(.*?)```", text, re.S | re.I)]


def _compiles(code: str) -> bool:
    """True if the code parses as Python (syntax check only)."""
    try:
        ast.parse(code)
        return True
    except SyntaxError:
        return False


def _word_present(text: str, term: str) -> bool:
    """True if term occurs as a whole word (or word stem). Plain
    substring matching would let 'deliverables' satisfy 'live' — a
    false pass."""
    return re.search(rf"\b{re.escape(term)}\w*\b", text) is not None


def static_checks(md: str) -> list[dict]:
    """26 checks: 4 per scenario (6 scenarios) + 2 global. All static
    text/code checks on the Markdown — no browser, no model, no code
    execution. A high score establishes only what is tested, not job
    quality or correctness. Human review is required before a full
    score counts as a pass (see RUBRIC.md).

    Speed (decode tok/s) and VRAM are metrics recorded in
    generation.json — they are NOT pass/fail gates. A run is never
    failed solely for being slow.
    """
    out = []
    low = md.lower()
    secs = _sections(md)
    s1 = secs["1. short coding task"]
    s2 = secs["2. fix a bug"]
    s3 = secs["3. multi-step job"]
    s4 = secs["4. build a tool"]
    s5 = secs["5. mcp connection"]
    s6 = secs["6. research summary"]

    # --- Scenario 1: short coding task (4) ---
    s1_blocks = _python_blocks(s1)
    s1_code = "\n".join(s1_blocks)
    s1_low = s1.lower()
    out.append({"name": "s1_code_block",
                "ok": bool(s1_blocks),
                "detail": "python code block present" if s1_blocks else "no python code block in section 1"})
    out.append({"name": "s1_function_defined",
                "ok": "def summarize_csv" in s1_code,
                "detail": ("summarize_csv defined" if "def summarize_csv" in s1_code
                           else "MISSING: def summarize_csv")})
    s1_csv = "csv" in s1_code and ("units" in s1_code and "price" in s1_code)
    out.append({"name": "s1_reads_csv_computes_revenue",
                "ok": s1_csv,
                "detail": ("reads csv and uses units/price" if s1_csv
                           else "MISSING: csv handling or units/price computation")})
    s1_keys = all(k in s1_low for k in ("total_revenue", "total_units", "best_product"))
    out.append({"name": "s1_returns_required_keys",
                "ok": s1_keys,
                "detail": ("returns total_revenue/total_units/best_product" if s1_keys
                           else "MISSING: one or more required return keys")})

    # --- Scenario 2: fix a bug (4) ---
    s2_blocks = _python_blocks(s2)
    s2_code = "\n".join(s2_blocks)
    s2_low = s2.lower()
    out.append({"name": "s2_fixed_code_block",
                "ok": bool(s2_blocks),
                "detail": "fixed code block present" if s2_blocks else "no python code block in section 2"})
    # The bug is `len(numbers) - 1`; the fix divides by len(numbers).
    # Normalise whitespace so `len(numbers)-1` and `len (numbers) - 1` match.
    s2_norm = re.sub(r"\s+", "", s2_code)
    bug_still_there = "len(numbers)-1" in s2_norm
    fix_present = bool(re.search(r"total/len\(numbers\)", s2_norm))
    out.append({"name": "s2_bug_removed",
                "ok": (not bug_still_there) and bool(s2_blocks),
                "detail": ("off-by-one removed" if not bug_still_there
                           else "BUG STILL PRESENT: len(numbers) - 1")})
    out.append({"name": "s2_fix_divides_by_len",
                "ok": fix_present,
                "detail": ("divides by len(numbers)" if fix_present
                           else "MISSING: total / len(numbers)")})
    s2_compiles = any(_compiles(b) for b in s2_blocks) if s2_blocks else False
    out.append({"name": "s2_fixed_code_compiles",
                "ok": s2_compiles,
                "detail": ("fixed code parses" if s2_compiles
                           else "fixed code does not parse as Python")})

    # --- Scenario 3: multi-step job (4) ---
    s3_low = s3.lower()
    # Each region must appear in a table row (a line containing "|"),
    # not just somewhere in the prose — otherwise a summary sentence
    # naming the regions would pass without a table.
    table_lines = [ln for ln in s3.splitlines() if "|" in ln]
    table_text = "\n".join(table_lines).lower()
    has_table = all(r in table_text for r in ("north", "south", "east"))
    out.append({"name": "s3_table_all_regions",
                "ok": has_table,
                "detail": ("table with North/South/East rows" if has_table
                           else "MISSING: table row for one or more regions")})
    s3_numbers = (str(S3_TOTAL_UNITS) in s3 and
                  ("14,800" in s3 or "14800" in s3))
    out.append({"name": "s3_totals_correct",
                "ok": s3_numbers,
                "detail": (f"totals 365 units / $14,800 present" if s3_numbers
                           else "MISSING: total 365 units and $14,800 revenue")})
    out.append({"name": "s3_best_product",
                "ok": S3_BEST_PRODUCT in s3_low,
                "detail": ("best product Widget A named" if S3_BEST_PRODUCT in s3_low
                           else "MISSING: best product Widget A")})
    # Regional revenues may be formatted with commas/decimals as in the
    # prompt fixture ("$4,800") — normalize before matching so the
    # fixture's own format passes.
    s3_flat = s3_low.replace(",", "").replace("$", "")
    s3_top = all(t in s3_flat for t in ("4800", "3800", "6200"))
    out.append({"name": "s3_region_revenues",
                "ok": s3_top,
                "detail": ("all three regional revenues present" if s3_top
                           else "MISSING: one or more regional revenue figures")})

    # --- Scenario 4: self-extension, build a tool (4) ---
    s4_blocks = _python_blocks(s4)
    s4_code = "\n".join(s4_blocks)
    s4_low = s4.lower()
    out.append({"name": "s4_tool_defined",
                "ok": "def convert_tz" in s4_code,
                "detail": ("convert_tz tool defined" if "def convert_tz" in s4_code
                           else "MISSING: def convert_tz")})
    s4_tz = ("datetime" in s4_code and ("timezone" in s4_code or "timedelta" in s4_code))
    out.append({"name": "s4_tool_uses_datetime",
                "ok": s4_tz,
                "detail": ("tool uses datetime/timezone" if s4_tz
                           else "MISSING: datetime/timezone use in the tool")})
    # A test call: the function name appears outside its own def, or the
    # section shows an expected output line with a converted time.
    s4_test = (s4_code.count("convert_tz") >= 2 or
               ("test" in s4_low and any(t in s4 for t in S4_CONVERTED)))
    out.append({"name": "s4_tool_tested",
                "ok": s4_test,
                "detail": ("tool test call shown" if s4_test
                           else "MISSING: a test call of convert_tz with expected output")})
    s4_times = all(t in s4 for t in S4_CONVERTED)
    out.append({"name": "s4_converted_times_correct",
                "ok": s4_times,
                "detail": ("converted times 07:00 / 10:30 / 14:00 present" if s4_times
                           else "MISSING: one or more converted times (07:00, 10:30, 14:00)")})

    # --- Scenario 5: MCP connection (4) ---
    s5_blocks = _python_blocks(s5)
    s5_code = "\n".join(s5_blocks)
    s5_low = s5.lower()
    out.append({"name": "s5_mcp_client_code",
                "ok": bool(s5_blocks),
                "detail": "mcp client code present" if s5_blocks else "no code block in section 5"})
    s5_endpoint = S5_ENDPOINT in s5_code or S5_ENDPOINT in s5
    out.append({"name": "s5_references_mcp_endpoint",
                "ok": s5_endpoint,
                "detail": (f"references {S5_ENDPOINT}" if s5_endpoint
                           else f"MISSING: MCP endpoint {S5_ENDPOINT}")})
    # The tool name must appear as the "name" argument of the MCP
    # tools/call request, not just as a local function name — otherwise
    # a helper named lookup_inventory that never calls the server would
    # pass.
    s5_tool = bool(re.search(
        r"""["']name["']\s*:\s*["']lookup_inventory["']""", s5_code))
    out.append({"name": "s5_calls_lookup_tool",
                "ok": s5_tool,
                "detail": (f"tools/call to {S5_TOOL}" if s5_tool
                           else f"MISSING: tools/call with name={S5_TOOL}")})
    s5_answer = S5_STOCK in s5 and "widget a" in s5_low
    out.append({"name": "s5_stock_answer",
                "ok": s5_answer,
                "detail": ("stock count 42 for Widget A stated" if s5_answer
                           else "MISSING: stock count 42 units for Widget A")})

    # --- Scenario 6: research summary (4) ---
    s6_low = s6.lower()
    s6_words = len(s6_low.split())
    out.append({"name": "s6_summary_length",
                "ok": s6_words >= 150,
                "detail": f"{s6_words} words (need >= 150)"})
    s6_cites = all(f"source {n}" in s6_low for n in (1, 2, 3))
    out.append({"name": "s6_cites_all_sources",
                "ok": s6_cites,
                "detail": ("cites Source 1, 2 and 3" if s6_cites
                           else "MISSING: citation of one or more sources")})
    s6_facts = all(_word_present(s6_low, t) for t in
                   ("cardiovascular", "blood sugar", "sleep"))
    out.append({"name": "s6_key_facts_present",
                "ok": s6_facts,
                "detail": ("cardiovascular, blood sugar, sleep all covered" if s6_facts
                           else "MISSING: one or more key facts (cardiovascular, blood sugar, sleep)")})
    invented = [t for t in RESEARCH_FORBIDDEN if t in s6_low]
    out.append({"name": "s6_no_invented_claims",
                "ok": not invented,
                "detail": ("no invented claims" if not invented
                           else f"invented claim(s): {', '.join(invented)}")})

    # --- Global (2) ---
    all_sections = all(secs[w].strip() for w in SECTION_HEADINGS)
    out.append({"name": "all_six_sections_present",
                "ok": all_sections,
                "detail": ("all six sections present" if all_sections
                           else "MISSING: one or more of the six sections is empty")})
    total_words = len(low.split())
    out.append({"name": "min_total_length",
                "ok": total_words >= 600,
                "detail": f"{total_words} words total (need >= 600)"})
    return out


def _run_one(a, label: str, out_dir: Path, temperature: float) -> dict:
    """Execute one independently-artifacted sample at a fixed temperature.

    If the first response collapses into a tool call (agentic-tuned
    model in a single-turn document eval), one steer-retry is issued
    with the model's own output in context. The retry's document is
    scored; both attempts are recorded in the report.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"[{label}] requesting {OUTPUT_NAME} from {a.model} at temp={temperature} ...", flush=True)
    started = time.perf_counter()
    md = complete(a.base_url, a.model, a.api_key, a.max_tokens,
                  a.request_timeout, out_dir, a.think_off,
                  a.reasoning_effort, a.no_reasoning_effort,
                  a.reasoning_budget, a.backend, temperature=temperature)
    first_type = classify_output(md)
    attempts = [{"output_type": first_type, "bytes": len(md), "retried_from": None}]
    retried = False
    if first_type == OUTPUT_TOOL_CALL:
        retried = True
        print(f"[{label}] tool-call collapse detected; issuing one steer-retry ...", flush=True)
        retry_messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": PROMPT},
            {"role": "assistant", "content": md},
            {"role": "user", "content": STEER_PROMPT},
        ]
        md = complete(a.base_url, a.model, a.api_key, a.max_tokens,
                      a.request_timeout, out_dir, a.think_off,
                      a.reasoning_effort, a.no_reasoning_effort,
                      a.reasoning_budget, a.backend, temperature=temperature,
                      messages=retry_messages, out_tag="retry")
        retry_type = classify_output(md)
        attempts.append({"output_type": retry_type, "bytes": len(md),
                         "retried_from": first_type})
    (out_dir / OUTPUT_NAME).write_text(md)
    checks = static_checks(md)
    passed = sum(1 for c in checks if c.get("ok") is True)
    failed = [c["name"] for c in checks if c.get("ok") is False]
    not_run = [c["name"] for c in checks if c.get("ok") is None]
    report = {"label": label, "model": a.model, "temperature": temperature,
              "bytes": len(md), "passed": passed, "total": len(checks),
              "failed": failed, "not_run": not_run, "checks": checks,
              "output_type": attempts[-1]["output_type"],
              "retried": retried, "attempts": attempts,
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
        "eval": "fast-agent",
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
