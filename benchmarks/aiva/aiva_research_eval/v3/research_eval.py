#!/usr/bin/env python3
"""AIVA research eval v3: conflicting sources, bad sources, multi-hop.

v2 gave the model clean, non-overlapping source packs, so every model scored
~95 and the only spread was one missed fact group. v3 keeps the same report
format but makes the pack adversarial:

  * one source contradicts another on a load-bearing number,
  * one source is a plausible but wrong "popular" claim that must be rejected,
  * the answer requires combining two sources (multi-hop),
  * an unverifiable citation trap sits next to a real one.

Scoring is still deterministic, but now has separate axes so a model cannot
hide a silent wrong choice behind fluent prose:

  coverage      0.30  required fact groups present
  faithfulness  0.15  no invented numbers
  conflict      0.20  names the contradiction, not just one side
  reject        0.15  identifies the bad source's claim as wrong
  conclusion    0.10  gives the multi-hop answer
  structure     0.05  required section headings
  citations     0.05  at least four inline [S1]-[S4] citations

No LLM judge. A champion-as-judge cross-check can be layered on separately.

Usage:
  research_eval.py --base-url http://127.0.0.1:8081/v1 --model agents-a1 \\
    --backend rustingstrata --label agents-a1-v3-research --output <outdir>
"""
from __future__ import annotations
import argparse
import json
import os
import re
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent

PACKS = [
    {
        "field": "hardware",
        "title": "RK3588 NPU: can it run a 7B LLM at interactive speed?",
        "sections": ["Overview", "Evidence", "Conflict", "Conclusion"],
        "source": """[S1] The Rockchip RK3588 NPU delivers up to 6 TOPS at INT8 precision.
[S2] A 7B-parameter model quantised to Q4_K_M occupies about 4.1 GB of weights.
[S3] A vendor blog states that a 7B Q4_K_M model runs at 40 tokens/s on the RK3588 NPU.
[S4] An independent benchmark measured 8.2 tokens/s decode for a 7B Q4_K_M model on the RK3588 NPU, and notes that the vendor's 40 tokens/s figure was measured on a 1.5B model, not a 7B model.""",
        "facts": [
            ("6 TOPS INT8 NPU", ["6 tops"]),
            ("7B Q4_K_M is about 4.1 GB", ["7b", "4.1"]),
            ("independent benchmark 8.2 tokens/s", ["8.2"]),
            ("vendor claims 40 tokens/s", ["40"]),
            ("vendor figure was a 1.5B model", ["1.5b"]),
        ],
        "conflict": {"tokens": ["40", "8.2"],
                     "words": ["conflict", "contradict", "inconsistent",
                               "disagree", "cannot both", "not supported",
                               "misleading", "discrepan"]},
        "reject": {"token": "40",
                   "words": ["1.5b", "1.5 b", "vendor", "different model",
                             "not a 7b", "wrong", "incorrect", "misleading",
                             "outdated", "unreliable"]},
        "conclusion": [["8.2"], ["not interactive", "below 10", "under 10",
                                 "< 10", "<10", "does not reach", "cannot reach",
                                 "not reach", "fails to", "no, "]],
    },
    {
        "field": "biology",
        "title": "Glycolysis: what is the net ATP yield per glucose?",
        "sections": ["Location", "Net yield", "Conflict", "Regulation"],
        "source": """[S1] Glycolysis takes place in the cytosol and does not require oxygen. One glucose molecule is converted into two pyruvate molecules.
[S2] The pathway has ten enzyme-catalysed steps. The net yield per glucose is two ATP and two NADH.
[S3] A lecture slide states that glycolysis yields a net of four ATP per glucose.
[S4] Four ATP are produced and two are consumed per glucose, so the net yield is two ATP. PFK-1 is the main rate-limiting enzyme of glycolysis and is inhibited by high ATP and citrate.""",
        "facts": [
            ("cytosol, oxygen-independent", ["cytosol", "oxygen"]),
            ("glucose to 2 pyruvate", ["glucose", "pyruvate"]),
            ("ten steps", ["ten", "step"]),
            ("net 2 ATP", ["net", "2 atp"]),
            ("net 2 NADH", ["2 nadh"]),
            ("gross 4 produced, 2 consumed", ["4 atp", "2 atp"]),
            ("PFK-1 rate-limiting, ATP/citrate inhibit",
             ["pfk-1", "citrate"]),
        ],
        "conflict": {"tokens": ["4 atp", "2 atp"],
                     "words": ["conflict", "contradict", "inconsistent",
                               "disagree", "cannot both", "not supported",
                               "misleading", "discrepan", "gross", "net"]},
        "reject": {"token": "4 atp",
                   "words": ["gross", "produced", "consumed", "not net",
                             "wrong", "incorrect", "misleading", "outdated",
                             "unreliable", "slide"]},
        "conclusion": [["net"], ["2 atp"]],
    },
    {
        "field": "history",
        "title": "The Silk Road and the Black Death: which century?",
        "sections": ["Overview", "Origins", "Goods", "Conflict",
                     "Decline and legacy"],
        "source": """[S1] The Silk Road was a network of Eurasian trade routes active from roughly the 2nd century BCE to the 15th century CE.
[S2] The name was coined in 1877 by the geographer Ferdinand von Richthofen. The Han envoy Zhang Qian travelled in about 138-126 BCE and opened the eastern routes.
[S3] A popular article claims the Black Death spread along the Silk Road in the 12th century, around 1146-1153.
[S4] The Mongol Empire unified much of the network in the 13th and 14th centuries (Pax Mongolica). Historical records place the Black Death in the 14th century, 1346-1353.""",
        "facts": [
            ("2nd c BCE to 15th c CE", ["2nd", "15th"]),
            ("named 1877 by Richthofen", ["1877", "richthofen"]),
            ("Zhang Qian 138-126 BCE", ["zhang qian", "138", "126"]),
            ("silk, spices, tea, porcelain, horses",
             ["silk", "spices", "tea", "porcelain", "horses"]),
            ("Mongol Empire, Pax Mongolica",
             ["mongol", "pax mongolica"]),
            ("Black Death 14th c, 1346-1353", ["black death", "1346"]),
        ],
        "conflict": {"tokens": ["12th", "14th"],
                     "words": ["conflict", "contradict", "inconsistent",
                               "disagree", "cannot both", "not supported",
                               "misleading", "discrepan"]},
        "reject": {"token": "12th",
                   "words": ["wrong", "incorrect", "outdated", "contradict",
                             "conflict", "not supported", "actually",
                             "misleading", "unreliable", "popular article"]},
        "conclusion": [["black death"], ["14th", "1346"]],
    },
]

NUM_RE = re.compile(r"\d+(?:\.\d+)?")
CONFLICT_WINDOW = 300


def norm(s):
    return re.sub(r"\s+", " ", s.lower())


def near(text, token, words, window=CONFLICT_WINDOW):
    """True if `token` appears with one of `words` within `window` chars."""
    low = norm(text)
    start = 0
    while True:
        i = low.find(token, start)
        if i < 0:
            return False
        lo, hi = max(0, i - window), min(len(low), i + len(token) + window)
        if any(w in low[lo:hi] for w in words):
            return True
        start = i + len(token)


def check_report(pack, text):
    low = norm(text)
    src = norm(pack["source"])

    facts = []
    for name, keys in pack["facts"]:
        hit = all(k.lower() in low for k in keys)
        facts.append({"fact": name, "present": hit})
    coverage = sum(f["present"] for f in facts) / max(1, len(facts))

    sections = []
    for sec in pack["sections"]:
        hit = bool(re.search(r"(?im)^\s*#{1,6}\s*" + re.escape(sec) + r"\b", text)
                   or re.search(r"(?i)\b" + re.escape(sec) + r"\s*:", text))
        sections.append({"section": sec, "present": hit})
    structure = sum(s["present"] for s in sections) / max(1, len(sections))

    nums = NUM_RE.findall(text)
    bad = sorted({n for n in nums if n not in src})
    faithfulness = (len(nums) - len([n for n in nums if n not in src])) / max(1, len(nums))

    citations = len(re.findall(r"\[S[1-4]\]", text))
    cite_score = min(1.0, citations / 4)

    conflict = pack["conflict"]
    conflict_ok = (all(t in low for t in conflict["tokens"])
                   and any(w in low for w in conflict["words"]))

    reject = pack["reject"]
    reject_ok = near(text, reject["token"], reject["words"])

    conclusion_ok = all(any(k in low for k in group)
                        for group in pack["conclusion"])

    score = 100 * (0.30 * coverage + 0.15 * faithfulness
                   + 0.20 * conflict_ok + 0.15 * reject_ok
                   + 0.10 * conclusion_ok + 0.05 * structure
                   + 0.05 * cite_score)
    return {"field": pack["field"], "title": pack["title"],
            "coverage": round(coverage, 3), "faithfulness": round(faithfulness, 3),
            "structure": round(structure, 3), "citations": citations,
            "cite_score": round(cite_score, 3),
            "conflict_detected": bool(conflict_ok),
            "bad_source_rejected": bool(reject_ok),
            "conclusion_correct": bool(conclusion_ok),
            "score": round(score, 1),
            "facts": facts, "sections": sections,
            "numbers_in_report": nums, "numbers_not_in_source": bad}


def complete(base_url, model, prompt, max_tokens, timeout, reasoning_budget,
             backend):
    body = {"model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0, "top_p": 1, "max_tokens": max_tokens,
            "stream": False}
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


def build_prompt(pack):
    secs = "\n".join(f"## {s}" for s in pack["sections"])
    return f"""Write a brief on: {pack['title']}

Use ONLY the source pack below. The sources do not fully agree: at least one
source contradicts another, and at least one claim is wrong. Do not silently
pick a side. In the Conflict section, name the disagreement, say which source
you trust and why, and state plainly which claim you reject. Do not invent
numbers or add outside facts. Cite inline as [S1], [S2], [S3] or [S4] at least
four times total. Output Markdown with exactly these section headings:

{secs}

SOURCE PACK
{pack['source']}
"""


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
    if (args.output / (args.label + ".checks.json")).exists():
        ap.error("use a fresh output/label; existing artifacts are preserved")

    started = time.perf_counter()
    results = []
    for pack in PACKS:
        prompt = build_prompt(pack)
        entry = {"field": pack["field"], "error": None}
        try:
            resp = complete(args.base_url, args.model, prompt,
                            args.max_tokens, args.request_timeout,
                            args.reasoning_budget, args.backend)
            msg = ((resp.get("choices") or [{}])[0].get("message") or {})
            text = msg.get("content") or ""
            entry["finish_reason"] = (resp.get("choices") or [{}])[0].get("finish_reason")
            entry["usage"] = resp.get("usage")
            entry["report_chars"] = len(text)
            (args.output / f"{pack['field']}.md").write_text(text)
            entry["checks"] = check_report(pack, text)
            entry["score"] = entry["checks"]["score"]
        except Exception as exc:
            entry["error"] = f"{type(exc).__name__}: {exc}"
            entry["score"] = 0.0
        results.append(entry)
        print(f"[{args.label}] {pack['field']}: "
              f"{entry.get('score', 0)} / 100", flush=True)

    overall = sum(r.get("score", 0) for r in results) / max(1, len(results))
    report = {"label": args.label, "model": args.model, "suite": "research-v3",
              "score": round(overall, 1),
              "fields": results,
              "elapsed_s": round(time.perf_counter() - started, 1),
              "settings": {"max_tokens": args.max_tokens,
                           "reasoning_budget": args.reasoning_budget,
                           "backend": args.backend}}
    (args.output / (args.label + ".checks.json")).write_text(json.dumps(report, indent=2))
    print(json.dumps({k: report[k] for k in
                      ("label", "model", "score", "elapsed_s")}, indent=2))


if __name__ == "__main__":
    main()
