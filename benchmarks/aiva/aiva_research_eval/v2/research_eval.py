#!/usr/bin/env python3
"""AIVA research eval: structured, source-grounded report writing.

Three fixed fields (hardware, biology, history). Each gives the model a
numbered source pack (S1-S4) and asks for a report with named sections,
built only from that pack. Scored deterministically:

  coverage      - required facts present (keyword groups)
  faithfulness  - every number in the report appears in the source pack
  structure     - required section headings present
  citations     - at least four inline [S1]-[S4] citations

Score = 45% coverage + 25% faithfulness + 20% structure + 10% citations.
No LLM judge; a champion-as-judge cross-check can be added separately.

Usage:
  research_eval.py --base-url http://127.0.0.1:8080/v1 --model agents-a1 \
    --backend rustingstrata --label agents-a1-v2-research --output <outdir>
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
        "title": "RK3588 SoC brief",
        "sections": ["Overview", "Compute", "Media", "Memory"],
        "source": """[S1] The Rockchip RK3588 is an 8 nm system-on-chip with an
8-core CPU: four Cortex-A76 cores up to 2.4 GHz and four Cortex-A55 cores up
to 1.8 GHz.
[S2] Graphics is a Mali-G610 MP4 GPU. The integrated neural processing unit
delivers up to 6 TOPS at INT8 precision.
[S3] The media engine decodes 8K video at 60 fps and encodes 8K at 30 fps.
[S4] Memory support covers LPDDR4, LPDDR4x and LPDDR5, up to 32 GB.""",
        "facts": [
            ("8 nm process", ["8 nm"]),
            ("4x A76 up to 2.4 GHz", ["a76", "2.4"]),
            ("4x A55 up to 1.8 GHz", ["a55", "1.8"]),
            ("Mali-G610 MP4 GPU", ["mali-g610"]),
            ("6 TOPS INT8 NPU", ["6 tops"]),
            ("8K60 decode", ["8k", "60"]),
            ("8K30 encode", ["8k", "30"]),
            ("up to 32 GB LPDDR5", ["32 gb", "lpddr5"]),
        ],
    },
    {
        "field": "biology",
        "title": "Glycolysis pathway brief",
        "sections": ["Location", "Net yield", "Key steps", "Regulation"],
        "source": """[S1] Glycolysis takes place in the cytosol and does not
require oxygen. One glucose molecule is converted into two pyruvate
molecules.
[S2] The pathway has ten enzyme-catalysed steps. The net yield per glucose
is two ATP and two NADH.
[S3] The first committed step is catalysed by phosphofructokinase-1 (PFK-1),
converting fructose-6-phosphate into fructose-1,6-bisphosphate.
[S4] PFK-1 is the main rate-limiting enzyme of glycolysis and is inhibited
by high ATP and citrate.""",
        "facts": [
            ("cytosol, oxygen-independent", ["cytosol", "oxygen"]),
            ("glucose to 2 pyruvate", ["glucose", "pyruvate"]),
            ("ten steps", ["ten", "step"]),
            ("net 2 ATP", ["2 atp"]),
            ("net 2 NADH", ["2 nadh"]),
            ("PFK-1 first committed step", ["pfk-1", "committed"]),
            ("F6P to F1,6BP", ["fructose-6-phosphate",
                                "fructose-1,6-bisphosphate"]),
            ("PFK-1 rate-limiting, ATP/citrate inhibit",
             ["rate-limiting", "citrate"]),
        ],
    },
    {
        "field": "history",
        "title": "Silk Road brief",
        "sections": ["Overview", "Origins", "Goods", "Decline and legacy"],
        "source": """[S1] The Silk Road was a network of Eurasian trade routes
active from roughly the 2nd century BCE to the 15th century CE.
[S2] The name was coined in 1877 by the geographer Ferdinand von Richthofen.
The Han envoy Zhang Qian travelled in about 138-126 BCE and opened the
eastern routes.
[S3] Goods traded included silk, spices, tea, porcelain and horses.
[S4] The Mongol Empire unified much of the network in the 13th and 14th
centuries (Pax Mongolica). The Black Death spread along the routes in the
14th century.""",
        "facts": [
            ("2nd c BCE to 15th c CE", ["2nd", "15th"]),
            ("named 1877 by Richthofen", ["1877", "richthofen"]),
            ("Zhang Qian 138-126 BCE", ["zhang qian", "138", "126"]),
            ("silk, spices, tea, porcelain, horses",
             ["silk", "spices", "tea", "porcelain", "horses"]),
            ("Mongol Empire, Pax Mongolica",
             ["mongol", "pax mongolica"]),
            ("Black Death in 14th c", ["black death", "14th"]),
        ],
    },
]

NUM_RE = re.compile(r"\d+(?:\.\d+)?")


def norm(s):
    return re.sub(r"\s+", " ", s.lower())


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

    score = 100 * (0.45 * coverage + 0.25 * faithfulness
                   + 0.20 * structure + 0.10 * cite_score)
    return {"field": pack["field"], "title": pack["title"],
            "coverage": round(coverage, 3), "faithfulness": round(faithfulness, 3),
            "structure": round(structure, 3), "citations": citations,
            "cite_score": round(cite_score, 3), "score": round(score, 1),
            "facts": facts, "sections": sections,
            "numbers_in_report": nums, "numbers_not_in_source": bad}


def complete(base_url, model, prompt, max_tokens, timeout, reasoning_budget,
             backend):
    body = {"model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0, "top_p": 1, "max_tokens": max_tokens,
            "stream": False}
    if reasoning_budget is not None and reasoning_budget >= 0:
        body["thinking_budget" if backend != "llamacpp" else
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

Use ONLY the source pack below. Do not add outside facts. Cite inline as
[S1], [S2], [S3] or [S4] at least four times total. Output Markdown with
exactly these section headings:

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
    ap.add_argument("--backend", choices=["llamacpp", "rustingstrata", "fermion"],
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
    report = {"label": args.label, "model": args.model, "suite": "research",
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
