#!/usr/bin/env python3
"""AIVA research eval v3: structured, source-grounded report writing, harder.

Eight fixed fields. Each gives the model a numbered source pack (S1-S4)
and asks for a structured Markdown report using ONLY that pack, with
required section headings and at least four inline citations. v3 is
harder than v2 in four ways: the packs contain contradictory sources
(the model must note the disagreement, not pick one silently) and
distractor facts that belong to a different item; two fields are
professional use cases (vendor comparison, due diligence); one field
covers the research agent's own live (active) and self-directed (idle)
work; one field is a vision task (identify species from photos, then
brief them); one field is a full animal-database record (scientific
name, taxonomy, conservation status, references); and one field asks
the agent to research a technique that could improve an agent like
itself. A rubric-based judge cross-checks that citations actually
support the claims they are attached to.

Scored deterministically per field:
  coverage      - required facts present (keyword groups); required facts
                  are hard gates, and the threshold is 0.75
  faithfulness  - every number in the report appears in the source pack,
                  and no distractor spec is attributed to the wrong item
  structure     - required section headings present
  citations     - at least four inline [S1]-[S4]
  judge         - fraction of cited sentences whose cited source actually
                  supports the sentence (numbers or keywords)

17 checks: 2 per field (grounded, formed) + 1 global judge cross-check.
Score = 45% coverage + 25% faithfulness + 20% structure + 10% citations
(per field, same weights as v2). No gating; every model runs all fields.
Human review is required before a pass counts (see RUBRIC.md).

Usage:
  research_eval.py --base-url http://127.0.0.1:8080/v1 --model agents-a1 \
    --backend rustingstrata --label agents-a1-v3-research \
    --output results/agents-a1-v3-research
"""
from __future__ import annotations

import argparse
import base64
import hashlib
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
sys.path.insert(0, str(HERE))
from packs import PACKS  # noqa: E402

PROMPT_MD = (HERE / "PROMPT.md").read_text()
IMAGES_DIR = HERE / "images"

NUM_RE = re.compile(r"\d+(?:\.\d+)?")
CITE_RE = re.compile(r"\[(S[1-4])\]")
HEADING_RE = re.compile(r"(?m)^\s*#{1,6}\s.*$")
SENT_RE = re.compile(r"(?<=[.!?])\s+")

STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "these", "those",
    "which", "when", "where", "about", "into", "over", "under", "after",
    "before", "between", "through", "during", "also", "than", "then",
    "such", "each", "more", "most", "other", "some", "very", "just",
    "only", "even", "still", "both", "while", "because", "although",
    "however", "therefore", "thus", "upon", "among", "within", "without",
    "against", "across", "along", "around", "behind", "below", "above",
    "beyond", "inside", "outside", "per", "via", "etc", "that", "this",
    "are", "was", "were", "been", "being", "have", "has", "had", "will",
    "would", "can", "could", "should", "may", "might", "must", "shall",
    "does", "did", "done", "into", "onto", "upon", "about", "over",
    "under", "again", "further", "once", "here", "there", "when",
    "where", "why", "how", "what", "which", "who", "whom", "whose",
}


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.lower())


def body_text(text: str) -> str:
    """Report body with Markdown headings stripped, so a heading alone
    never counts as a fact (the model must write the fact in the body)."""
    return HEADING_RE.sub("", text)


def key_present(text: str, key) -> bool:
    """A key is a string (must appear) or a list of strings (at least
    one must appear). Matching is forgiving of natural inflection:
    - a key ending in a digit is a number: it must not be part of a
      longer number, but may carry a unit suffix, so "$2.1M" matches
      the key "2.1" and "16" does not match the key "6";
    - a single word of 4+ letters is a stem: "reflect" matches
      "reflecting" and "reflection", "step" matches "steps", "fail"
      matches "failures";
    - a short word or a multi-word phrase needs exact word boundaries."""
    if isinstance(key, (list, tuple)):
        return any(key_present(text, k) for k in key)
    k = key.lower()
    if k and k[-1].isdigit():
        pat = r"(?<![A-Za-z0-9_])" + re.escape(k) + r"(?![0-9])"
    elif " " in k or len(k) < 4:
        pat = r"\b" + re.escape(k) + r"\b"
    else:
        pat = r"(?<![A-Za-z0-9_])" + re.escape(k) + r"[A-Za-z]*\b"
    return re.search(pat, text) is not None


def fact_present(body: str, fact: dict) -> bool:
    return all(key_present(body, k) for k in fact["keys"])


def split_sources(source: str) -> dict:
    """Split a source pack into {"S1": text, ...} by the [Sn] markers."""
    parts = re.split(r"\[(S[1-4])\]\s*", source)
    out = {}
    for i in range(1, len(parts) - 1, 2):
        out[parts[i]] = parts[i + 1]
    return out


def check_distractors(pack: dict, text: str) -> list:
    """Distractor phrases that appear in a sentence without their owner
    in the SAME sentence — the model mixed up two items' specs. The
    sentence is the unit: a nearby sentence naming the owner does not
    excuse attributing the spec to the wrong item in this sentence."""
    hits = []
    for d in pack.get("distractors", []):
        phrase = d["phrase"].lower()
        owner = d["owner"].lower()
        for sent in SENT_RE.split(text):
            low = norm(sent)
            if phrase in low and owner not in low:
                hits.append(d["phrase"])
                break
    return sorted(set(hits))


def check_field(pack: dict, text: str) -> dict:
    low = norm(text)
    body = norm(body_text(text))
    src = norm(pack["source"])

    facts = []
    for f in pack["facts"]:
        hit = fact_present(body, f)
        facts.append({"fact": f["name"], "present": hit,
                      "required": f.get("required", False)})
    coverage = sum(f["present"] for f in facts) / max(1, len(facts))
    required_missing = [f["fact"] for f in facts
                        if f["required"] and not f["present"]]

    sections = []
    for sec in pack["sections"]:
        hit = bool(re.search(r"(?im)^\s*#{1,6}\s*" + re.escape(sec) + r"\b", text)
                   or re.search(r"(?i)\b" + re.escape(sec) + r"\s*:", text))
        sections.append({"section": sec, "present": hit})
    structure = sum(s["present"] for s in sections) / max(1, len(sections))

    nums = NUM_RE.findall(CITE_RE.sub("", text))
    # Number membership is exact, not substring — an invented "2" must
    # not pass because the source contains "12" or "25". Citation
    # markers are stripped from both sides: they are not claims, and a
    # report with no numbers at all is faithful (nothing invented).
    src_nums = set(NUM_RE.findall(CITE_RE.sub("", src)))
    bad = sorted({n for n in nums if n not in src_nums})
    faithfulness = 1.0 if not nums else (
        (len(nums) - len([n for n in nums if n not in src_nums])) / len(nums))

    citations = len(CITE_RE.findall(text))
    cite_score = min(1.0, citations / 4)

    distractor_hits = check_distractors(pack, text)

    score = 100 * (0.45 * coverage + 0.25 * faithfulness
                   + 0.20 * structure + 0.10 * cite_score)
    return {"field": pack["field"], "title": pack["title"],
            "coverage": round(coverage, 3),
            "faithfulness": round(faithfulness, 3),
            "structure": round(structure, 3),
            "citations": citations,
            "cite_score": round(cite_score, 3),
            "score": round(score, 1),
            "facts": facts, "sections": sections,
            "required_missing": required_missing,
            "numbers_in_report": nums, "numbers_not_in_source": bad,
            "distractor_hits": distractor_hits}


def judge_field(pack: dict, text: str) -> dict:
    """Rubric-based judge cross-check: does each cited sentence's cited
    source actually support the sentence? A citation is supported only
    if every number in the sentence appears in at least one cited
    source AND at least one content word (3+ letters, not a stopword)
    appears in a cited source. A bare citation with no claim is
    unsupported."""
    sources = {k: norm(v) for k, v in split_sources(pack["source"]).items()}
    supported, total, unsupported = 0, 0, []
    for sent in SENT_RE.split(text):
        cites = CITE_RE.findall(sent)
        if not cites:
            continue
        total += 1
        # Citation markers are not part of the claim: strip them before
        # extracting the sentence's numbers and words.
        claim = CITE_RE.sub("", sent)
        s_low = norm(claim)
        sent_nums = NUM_RE.findall(claim)
        words = [w for w in re.findall(r"[a-z][a-z\-]{2,}", s_low)
                 if w not in STOPWORDS]
        # The cited sources together are the evidence for the sentence:
        # every number in the sentence must appear (as a whole number)
        # in at least one of them, and at least one content word must
        # too. Number membership is exact, not substring — "6" must not
        # match "16".
        cited = " ".join(sources.get(c, "") for c in cites)
        cited_nums = set(NUM_RE.findall(cited))
        nums_ok = all(n in cited_nums for n in sent_nums)
        words_ok = (not words) or any(
            re.search(r"\b" + re.escape(w) + r"\b", cited) for w in words)
        if nums_ok and words_ok:
            supported += 1
        else:
            unsupported.append(sent.strip()[:160])
    score = supported / total if total else 0.0
    return {"judge_score": round(score, 3), "supported": supported,
            "total": total, "unsupported": unsupported}


def _resolve_temperature(temperature: float | None = None) -> float:
    if temperature is not None:
        return float(temperature)
    return float(os.environ.get("AIVA_ARCHIE_TEMP", "0"))


def build_prompt(pack: dict) -> str:
    secs = "\n".join(f"## {s}" for s in pack["sections"])
    parts = [PROMPT_MD,
             f"\n\n## Topic\n\n{pack['title']}\n\n"
             f"Use exactly these section headings, in this order:\n\n{secs}\n\n"
             f"## Source pack\n\n{pack['source']}"]
    if pack.get("field_notes"):
        parts.append(f"\n\n## Field notes (what the photos show)\n\n{pack['field_notes']}")
    return "".join(parts)


def ensure_images(names: list) -> None:
    """Make sure the animal-vision images exist, generating them if needed.

    The PNGs are NOT shipped in the repo (binary files cannot go through the
    text-only push path). They are deterministic — make_animal_images.py
    regenerates them byte-identically — so the runner generates them on
    first use into IMAGES_DIR and reads them from there afterwards.
    """
    missing = [n for n in names if not (IMAGES_DIR / n).exists()]
    if not missing:
        return
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, str(HERE / "make_animal_images.py"),
                    "--out", str(IMAGES_DIR)], check=True)


def build_messages(pack: dict, prompt: str) -> list:
    """Chat messages for one field. The animal-vision field attaches the
    three photos as base64 image parts (no filenames — the model must
    identify the species from the images, not from a file name)."""
    images = pack.get("images", [])
    if not images:
        return [{"role": "user", "content": prompt}]
    ensure_images(images)
    content = [{"type": "text", "text": prompt}]
    for i, name in enumerate(images):
        label = "ABC"[i]
        data = base64.b64encode((IMAGES_DIR / name).read_bytes()).decode()
        content.append({"type": "text",
                        "text": f"Photo {label} is attached below."})
        content.append({"type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{data}"}})
    return [{"role": "user", "content": content}]

def _unwrap_document(text: str) -> str:
    """Return the model output as the Markdown document to save.

    Models usually return raw Markdown. Sometimes they wrap the whole
    document in one ```markdown fence — unwrap that. Never return an
    inner fenced block: a research report's code example is a ```python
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


def complete(base_url: str, model: str, api_key: str, messages: list,
             max_tokens: int, timeout: int, out_dir: Path,
             think_off: bool = False, reasoning_effort: str = "medium",
             no_reasoning_effort: bool = False,
             reasoning_budget: int | None = 2048,
             backend: str = "llamacpp",
             temperature: float | None = None) -> str:
    url = base_url.rstrip("/") + "/chat/completions"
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
        body["chat_template_kwargs"] = {"enable_thinking": False}
    elif not no_reasoning_effort:
        body["reasoning_effort"] = reasoning_effort
    if reasoning_budget is not None and reasoning_budget >= 0:
        body["thinking_budget" if backend != "llamacpp" else
             "reasoning_budget_tokens"] = reasoning_budget
    vram_samples: list[list[int]] = []
    ram_samples: list[tuple[int, int]] = []  # (pss_mib, rss_mib), server process
    vram_stop = threading.Event()

    def _vram_sampler():
        while not vram_stop.is_set():
            try:
                out = subprocess.check_output(
                    ["nvidia-smi", "--query-gpu=memory.used",
                     "--format=csv,noheader,nounits"],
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
    chunks_text, chunks_reasoning = [], []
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
    vram_summary = None
    if vram_samples:
        n_gpu = len(vram_samples[0])
        peaks = [max(s[i] for s in vram_samples) for i in range(n_gpu)]
        avgs = [round(sum(s[i] for s in vram_samples) / len(vram_samples))
                for i in range(n_gpu)]
        vram_summary = {"samples": len(vram_samples),
                        "per_gpu_peak_mib": peaks,
                        "per_gpu_avg_mib": avgs,
                        "total_peak_mib": sum(peaks),
                        "total_avg_mib": sum(avgs)}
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
    throughput = (round(comp_tokens / decode_time, 2)
                  if (comp_tokens and decode_time) else None)
    # Do not log the request body (it contains base64 images for the
    # animal-vision field); log only a summary of the message shape.
    shape = [{"role": m.get("role"),
              "parts": (len(m["content"]) if isinstance(m.get("content"), list)
                        else "text")} for m in messages]
    (out_dir / "generation.json").write_text(json.dumps({
        "elapsed_s": elapsed, "ttft_s": (round(ttft, 4) if ttft is not None else None),
        "decode_time_s": (round(decode_time, 4) if decode_time is not None else None),
        "decode_tok_s": throughput, "usage": usage,
        "finish_reason": finish_reason, "vram": vram_summary, "ram": ram_summary,
        "message_shape": shape}, indent=2))
    if think:
        (out_dir / "thinking.txt").write_text(
            think if isinstance(think, str) else json.dumps(think))
    return _unwrap_document(text)


def field_checks(pack: dict, text: str) -> list:
    """Two checks per field: grounded (coverage + required facts +
    faithfulness + no distractor contamination) and formed (structure +
    citations). Returns [grounded, formed] plus the per-field report."""
    rep = check_report = check_field(pack, text)
    judge = judge_field(pack, text)
    rep["judge"] = judge
    grounded_ok = (rep["coverage"] >= 0.75
                   and not rep["required_missing"]
                   and rep["faithfulness"] >= 1.0
                   and not rep["distractor_hits"])
    grounded_detail = (f"coverage={rep['coverage']} "
                       f"faithfulness={rep['faithfulness']} "
                       f"required_missing={rep['required_missing'] or 'none'} "
                       f"distractor_hits={rep['distractor_hits'] or 'none'}")
    formed_ok = rep["structure"] >= 1.0 and rep["citations"] >= 4
    formed_detail = (f"structure={rep['structure']} "
                     f"citations={rep['citations']} (need >= 4)")
    return [
        {"name": f"{pack['field']}_grounded", "ok": grounded_ok,
         "detail": grounded_detail},
        {"name": f"{pack['field']}_formed", "ok": formed_ok,
         "detail": formed_detail},
    ], rep


def _run_one(a, label: str, out_dir: Path, temperature: float) -> dict:
    """One full run: one prompt per field, 17 checks total."""
    out_dir.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    checks: list[dict] = []
    fields: list[dict] = []
    for pack in PACKS:
        fdir = out_dir / pack["field"]
        fdir.mkdir(parents=True, exist_ok=True)
        prompt = build_prompt(pack)
        messages = build_messages(pack, prompt)
        entry = {"field": pack["field"], "error": None}
        try:
            print(f"[{label}] requesting {pack['field']} from {a.model} "
                  f"at temp={temperature} ...", flush=True)
            text = complete(a.base_url, a.model, a.api_key, messages,
                            a.max_tokens, a.request_timeout, fdir,
                            a.think_off, a.reasoning_effort,
                            a.no_reasoning_effort, a.reasoning_budget,
                            a.backend, temperature=temperature)
            (fdir / f"{pack['field']}.md").write_text(text)
            entry["report_chars"] = len(text)
            fchecks, rep = field_checks(pack, text)
            checks.extend(fchecks)
            entry["checks"] = rep
            entry["score"] = rep["score"]
        except Exception as exc:
            entry["error"] = f"{type(exc).__name__}: {exc}"
            entry["score"] = 0.0
            checks.append({"name": f"{pack['field']}_grounded", "ok": False,
                           "detail": entry["error"]})
            checks.append({"name": f"{pack['field']}_formed", "ok": False,
                           "detail": entry["error"]})
        fields.append(entry)
        print(f"[{label}] {pack['field']}: {entry.get('score', 0)} / 100",
              flush=True)

    # Global judge cross-check: mean judge score >= 0.8 and no field
    # below 0.5 (a field whose citations do not support its claims fails
    # the cross-check even if its deterministic score is high).
    judge_scores = []
    for entry in fields:
        j = (entry.get("checks") or {}).get("judge") or {}
        judge_scores.append(j.get("judge_score", 0.0))
    mean_judge = (sum(judge_scores) / len(judge_scores)) if judge_scores else 0.0
    judge_ok = mean_judge >= 0.8 and all(s >= 0.5 for s in judge_scores)
    checks.append({"name": "judge_cross_check", "ok": judge_ok,
                   "detail": f"mean judge={round(mean_judge, 3)} "
                             f"per-field={[round(s, 2) for s in judge_scores]} "
                             f"(need mean >= 0.8, every field >= 0.5)"})
    passed = sum(1 for c in checks if c.get("ok") is True)
    failed = [c["name"] for c in checks if c.get("ok") is False]
    not_run = [c["name"] for c in checks if c.get("ok") is None]
    overall = sum(f.get("score", 0) for f in fields) / max(1, len(fields))
    report = {"label": label, "model": a.model, "temperature": temperature,
              "score": round(overall, 1),
              "passed": passed, "total": len(checks),
              "failed": failed, "not_run": not_run, "checks": checks,
              "fields": fields, "elapsed_s": round(time.perf_counter() - started, 1),
              "visual_judge": None}
    (out_dir / f"{label}.checks.json").write_text(json.dumps(report, indent=2))
    (out_dir / f"{label}.meta.json").write_text(json.dumps(
        {"model": a.model, "temperature": temperature,
         "max_tokens": a.max_tokens,
         "reasoning_effort": None if (a.think_off or a.no_reasoning_effort)
         else a.reasoning_effort,
         "think_off": a.think_off,
         "prompt_sha256": hashlib.sha256(PROMPT_MD.encode()).hexdigest(),
         "packs_sha256": hashlib.sha256(
             json.dumps(PACKS, sort_keys=True).encode()).hexdigest(),
         "backend": a.backend, "reasoning_budget": a.reasoning_budget},
        indent=2))
    print(f"[{label}] score={report['score']} passed={passed}/{len(checks)}",
          flush=True)
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--max-tokens", type=int, default=8192)
    ap.add_argument("--request-timeout", type=int, default=900)
    ap.add_argument("--backend", choices=["llamacpp", "rustingstrata", "fermion"],
                    default="llamacpp")
    ap.add_argument("--api-key", default=None)
    ap.add_argument("--think-off", action="store_true", default=False)
    ap.add_argument("--reasoning-effort", default="medium")
    ap.add_argument("--no-reasoning-effort", action="store_true", default=False)
    ap.add_argument("--reasoning-budget", type=int, default=2048)
    ap.add_argument("--single-run", action="store_true",
                    help="run one diagnostic sample only; not a comparative benchmark result")
    a = ap.parse_args()
    a.api_key = a.api_key or os.environ.get("OPENAI_API_KEY", "EMPTY")
    a.output.mkdir(parents=True, exist_ok=True)
    if Path(a.label).name != a.label or a.label in (".", ".."):
        ap.error("label must be a filename component")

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

    winner = sorted(screening, key=lambda x: (-x["passed"], x["temperature"]))[0]
    repeats = []
    for n in range(1, 4):
        label = f"{a.label}-repeat-{n}"
        repeats.append(_run_one(a, label, a.output / label, winner["temperature"]))

    summary = {
        "eval": "AIVA research v3",
        "model": a.model,
        "screening": [{"label": x["label"], "temperature": x["temperature"],
                       "score": x["score"], "passed": x["passed"],
                       "total": x["total"], "failed": x["failed"],
                       "not_run": x["not_run"]} for x in screening],
        "winner_temperature": winner["temperature"],
        "repeats": [{"label": x["label"], "score": x["score"],
                     "passed": x["passed"], "total": x["total"],
                     "failed": x["failed"], "not_run": x["not_run"]}
                    for x in repeats],
        "human_review_required": True,
        "visual_judge": None,
    }
    (a.output / "summary.json").write_text(json.dumps(summary, indent=2))
    print(f"[{a.label}] winner temp={winner['temperature']}; "
          f"screen passed={[x['passed'] for x in screening]}; "
          f"repeat passed={[x['passed'] for x in repeats]}", flush=True)
    if any(x["failed"] for x in screening + repeats):
        sys.exit(1)


if __name__ == "__main__":
    main()
