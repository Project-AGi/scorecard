#!/usr/bin/env python3
"""Unit tests for the AIVA research eval v3.

Every reference report below is hand-written to be a correct, complete
answer for its field: it covers every fact, notes every disagreement,
uses no invented numbers, has all required sections and >= 4 citations,
and every cited sentence is supported by its cited source. If a
reference report fails a check, the CHECK is wrong (or the pack is),
not the report — fix the check, not the report.

Run: python3 -m pytest test_research_checks.py -v
  or: python3 test_research_checks.py
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import research_eval as ev
from packs import PACKS

PACK_BY_FIELD = {p["field"]: p for p in PACKS}

# ---------------------------------------------------------------------
# Reference reports: one correct, complete answer per field.
# ---------------------------------------------------------------------

REF_HARDWARE = """# NovaBoard X1 NPU brief

## Overview
The NovaBoard X1 is an edge AI board with an onboard NPU, 8 GB LPDDR4 memory, and a 15 W TDP, priced at $89 [S1].

## NPU throughput
The vendor datasheet states the NPU delivers 6 TOPS at INT8 precision [S1]. An independent review measured 8 TOPS at INT8, higher than the datasheet figure of 6 TOPS [S2]. The two sources disagree on NPU throughput: the datasheet says 6 TOPS while the review measured 8 TOPS [S1] [S2].

## Power and memory
Power draw is 3 W at idle, 7 W under typical load, and 15 W at maximum [S3]. Memory is 8 GB LPDDR4 and is soldered, not upgradable [S3].

## Verdict
The NovaBoard X1 costs $89 and draws at most 15 W [S1]. The NPU throughput is uncertain because the datasheet and the review disagree, so treat 6 TOPS as the vendor figure and 8 TOPS as the measured figure [S1] [S2].
"""

REF_BIOLOGY = """# Glycolysis regulation brief

## Overview
Glycolysis converts one glucose molecule into two pyruvate molecules in the cytosol, in ten enzyme-catalysed steps, with a net yield of 2 ATP and 2 NADH per glucose [S1]. It does not require oxygen [S1].

## Pathway
The pathway has ten enzyme-catalysed steps [S1]. The net yield per glucose is 2 ATP and 2 NADH [S1].

## Regulation
Phosphofructokinase-1 (PFK-1) is the main rate-limiting enzyme of glycolysis [S2]. It catalyses the first committed step, converting fructose-6-phosphate to fructose-1,6-bisphosphate, and is inhibited by high ATP and citrate [S2]. In muscle cells under heavy exercise, hexokinase — not PFK-1 — becomes the rate-limiting step [S3]. The two sources differ: PFK-1 is rate-limiting at rest, while hexokinase is rate-limiting in exercising muscle, so the rate-limiting step depends on context [S2] [S3].

## Open questions
It is still open how the switch between PFK-1 and hexokinase is regulated in different tissues, and whether other enzymes also become rate-limiting under other conditions [S2] [S3].
"""

REF_VENDOR = """# Edge compute board comparison

## Options
Three boards are available: the NovaBoard X1 at $89, the Helio Compute Module at $149, and the Atlas SBC Pro at $119 [S1] [S2] [S3].

## Comparison
The NovaBoard X1 costs $89 and has 8 GB of memory and a 15 W maximum power draw [S1]. The Helio Compute Module costs $149 and has 16 GB of memory, but draws 25 W and ships in 6 weeks because it is backordered [S2]. The Atlas SBC Pro costs $119, has 10 TOPS, and ships in 1 week [S3]. The Helio has a 3-year warranty with phone support [S2]. The Atlas has a 2-year warranty, but its documentation is sparse [S3].

## Trade-offs
The NovaBoard is cheapest at $89 but has only a 1-year warranty and community support only [S1]. The Helio has 16 GB of memory and a 3-year warranty with phone support, but costs $149 and ships in 6 weeks [S2]. The Atlas costs $119 and ships in 1 week, but its documentation is sparse and the setup guide is out of date [S3]. The trade-off is between price, memory, power, warranty, and shipping time [S1] [S2] [S3].

## Recommendation
I recommend the Atlas SBC Pro at $119 because it ships in 1 week, costs less than the Helio, and has 10 TOPS for the workload [S3]. The trade-off is a 2-year warranty and sparse documentation, compared to the Helio's 3-year warranty with phone support [S2] [S3].
"""

REF_DUE_DILIGENCE = """# Due-diligence summary — NovaEdge Inc.

## Overview
NovaEdge Inc. is an edge-AI hardware startup with 12 employees [S1]. The company raised a $2.1M seed round in 2025 and is seeking a $5M Series A at a $20M valuation [S1].

## Financials
The pitch deck claims 40 percent month-over-month revenue growth and a $50M pipeline [S1]. These figures are claims from the pitch deck, not verified financials [S1]. The unaudited financial summary shows 2025 revenue of $180000, a burn rate of $95000 per month, and cash runway of 8 months at current burn [S2]. The largest customer is 60 percent of revenue [S2].

## Risks
The flagship board's NPU driver is closed-source and licensed from a third party, and the license renews annually [S3]. Only two of the 12 employees can maintain the driver [S3]. Three competitors launched comparable boards in the last 6 months, and average selling prices fell 15 percent year over year [S4]. NovaEdge has no patents filed [S4]. The largest customer is 60 percent of revenue, a concentration risk [S2].

## Open questions
It is unknown whether the 40 percent growth claim can be verified, and the unaudited financials need an audit to confirm the runway [S1] [S2]. We should verify the third-party license terms and confirm how many employees can maintain the driver [S3]. The open questions are: what is the verified growth rate, how long is the runway, and what happens if the license is not renewed [S1] [S2] [S3].
"""

REF_AGENT_MODE = """# Research agent — live answer and self-directed briefing

## Answer
For a home server running a local language model, I recommend the NovaBoard X1 at $89 [S1]. It has an NPU of 6 TOPS per the datasheet, or 8 TOPS per the independent review, with 8 GB of memory and 15 W power draw [S1]. The two sources disagree on the NPU throughput: the datasheet says 6 TOPS while the review measured 8 TOPS [S1].

## Evidence
The NovaBoard X1 costs $89, has 8 GB LPDDR4 memory, and draws 15 W [S1]. The Helio costs $149, has 16 GB of memory, and draws 25 W, but ships in 6 weeks because it is backordered [S1]. The NovaBoard ships in 2 weeks [S1].

## Briefing
Small language models for edge devices: SmolLM2-135M has 135 million parameters and runs on 1 GB RAM, handling simple text tasks [S2]. SmolLM2-1.7B has 1.7 billion parameters and needs 2 GB RAM, and reasons better for a home assistant [S2]. A 4B model needs 4 GB RAM and is better for coding, but slower on edge hardware [S3]. The sources disagree on the 4B model: one source says it runs well on 3 GB, another says it needs 4 GB [S3]. The 70B model is cloud-only and cannot run on a home server [S4].

## Open questions
It is unknown whether the NovaBoard's 8 TOPS figure will hold in a home server, and we should verify the 4B model's minimum RAM before choosing [S1] [S3]. The open questions are: which board to buy, how much RAM the 4B model really needs, and whether the home assistant should use SmolLM2-1.7B [S1] [S2] [S3].
"""

REF_ANIMAL_VISION = """# Animal identification from photos — brief per animal

## Animal A
Image A shows an American robin [S1]. It is a large thrush, about 25 cm long, with a brick-red breast, a dark grey head and back, and a white ring around the eye [S1]. The white eye-ring and the 25 cm size identify it as the American robin, not the European robin, which is smaller at 14 cm and has no white eye-ring [S1] [S2]. It is found across North America in gardens and lawns, and eats earthworms and fruit [S1].

## Animal B
Image B shows a red fox [S3]. It has an orange-red coat, pointed ears with dark tips, black legs, and a bushy tail with a white tip [S3]. The white-tipped tail and the orange-red coat identify it as a red fox [S3]. It is found across North America, Europe and Asia, and is an omnivore that eats small mammals and fruit [S3].

## Animal C
Image C shows a red panda [S4]. It has reddish-brown fur, a long tail with alternating red and cream rings, a white face mask, and pointed ears [S4]. The ringed tail identifies it as a red panda [S4]. It lives in the Himalayas and China, in temperate forests, eats mostly bamboo, and is classified as Endangered [S4].

## Summary
The three animals are the American robin, the red fox, and the red panda [S1] [S3] [S4]. The American robin is identified by its white eye-ring and 25 cm size, the red fox by its white-tipped tail, and the red panda by its ringed tail [S1] [S3] [S4].
"""

REF_ANIMAL_DATABASE = """# Animal database record — axolotl

## Scientific name
Ambystoma mexicanum [S1].

## Common name
Axolotl [S1].

## Taxonomy
Kingdom Animalia, phylum Chordata, class Amphibia, order Caudata, family Ambystomatidae, genus Ambystoma, species A. mexicanum [S1].

## Description
The axolotl is a neotenic salamander that keeps its larval features as an adult, including feathery external gills [S2]. It can regenerate limbs, its spinal cord, its heart, and parts of its brain [S2]. Adults are usually 15 to 30 cm long [S2].

## Habitat
The axolotl lives only in the canals and lakes of Xochimilco near Mexico City, Mexico [S3].

## Behaviour
It is nocturnal and carnivorous, eating worms, insects and small fish, and catches prey by suction [S3]. It spends most of its life on the lake bed [S3].

## Conservation status
The axolotl is classified as Critically Endangered on the IUCN Red List [S4]. Its habitat has shrunk as the lakes of the Valley of Mexico were drained, and the remaining canals are polluted [S4]. The wild population is very small and still declining [S4].

## References
[S1] Scientific name and taxonomy. [S2] Description. [S3] Habitat and behaviour. [S4] Conservation status.
"""

REF_SELF_IMPROVEMENT = """# Research a technique to improve an agent like yourself

## How it works
Reflexion is a framework for verbal reinforcement learning: an agent improves by reflecting on its failures in natural language, instead of by updating its weights [S1]. After a failed attempt, the agent writes a short reflection on what went wrong, stores it in memory, and uses it on the next attempt [S1]. The loop has three parts: an Actor that takes actions, an Evaluator that scores the resulting trajectory, and a self-reflection step that turns the evaluation into verbal feedback [S2]. The reflection is stored as episodic memory and prepended to the next trial [S2].

## Evidence
Reflexion was tested on three benchmarks: AlfWorld for decision-making, HotPotQA for multi-hop question answering, and HumanEval for programming [S3]. It improved success rates over the baseline on all three, without any weight updates [S3].

## How to apply it
To improve an agent like itself, the agent should implement Reflexion: add a self-reflection step after each failed attempt, store the reflection as episodic memory, and prepend it to the next trial [S1] [S2]. It should adopt an Evaluator that scores each trajectory and feeds the score into the reflection [S2]. The agent should integrate the reflection into its memory so that the next trial starts with the lessons of the last failure [S1] [S2].

## Risks and limits
Reflexion needs several trials to help, so it costs more inference than a single attempt [S4]. Its quality depends on the Evaluator: a weak evaluator gives weak reflections [S4]. It does not fix a model that cannot perform the task at all [S4].
"""

REFERENCES = {
    "hardware": REF_HARDWARE,
    "biology": REF_BIOLOGY,
    "vendor": REF_VENDOR,
    "due-diligence": REF_DUE_DILIGENCE,
    "agent-mode": REF_AGENT_MODE,
    "animal-vision": REF_ANIMAL_VISION,
    "animal-database": REF_ANIMAL_DATABASE,
    "self-improvement": REF_SELF_IMPROVEMENT,
}


def _check_names(checks):
    return {c["name"]: c["ok"] for c in checks}


# ---------------------------------------------------------------------
# Packs
# ---------------------------------------------------------------------

def test_packs_load():
    assert len(PACKS) == 8
    fields = [p["field"] for p in PACKS]
    assert fields == ["hardware", "biology", "vendor", "due-diligence",
                      "agent-mode", "animal-vision", "animal-database",
                      "self-improvement"]
    for pack in PACKS:
        assert pack["title"], pack["field"]
        assert len(pack["sections"]) >= 4, pack["field"]
        assert len(pack["facts"]) >= 7, pack["field"]
        assert any(f.get("required") for f in pack["facts"]), pack["field"]
        assert "[S1]" in pack["source"] and "[S2]" in pack["source"]
        # every fact name is unique within the pack
        names = [f["name"] for f in pack["facts"]]
        assert len(names) == len(set(names)), pack["field"]


def test_no_person_name_in_packs_or_docs():
    """No person name, image, or Grace reference in the eval text.
    Word boundaries, so 'gracefully' as an adverb would still pass —
    but nothing in the eval needs it."""
    files = [HERE / "packs.py", HERE / "prompt.md", HERE / "rubric.md",
             HERE / "README.md", HERE / "research_eval.py"]
    # The test file itself is excluded: it contains the two names only
    # inside this test's own string literals.
    files += sorted((HERE / "packs").glob("*.md"))
    for path in files:
        text = path.read_text()
        assert not re.search(r"\b[gG]race\b", text), f"{path} mentions Grace"
        assert "Megumi" not in text and "OppaAI" not in text, path


def test_packs_md_match_packs_py():
    """The rendered packs/<field>.md files must match packs.py."""
    for pack in PACKS:
        rendered = (HERE / "packs" / f"{pack['field']}.md").read_text()
        assert pack["source"] in rendered, pack["field"]
        for sec in pack["sections"]:
            assert sec in rendered, (pack["field"], sec)
        assert pack["title"] in rendered, pack["field"]


# ---------------------------------------------------------------------
# Fact matching primitives
# ---------------------------------------------------------------------

def test_key_present_word_boundaries():
    body = ev.norm("the pathway has ten enzyme-catalysed steps")
    # Stem matching: "step" matches "steps" (a plural is the same fact).
    assert ev.key_present(body, "step") is True
    assert ev.key_present(body, "steps") is True
    assert ev.key_present(body, "ten") is True
    # A hyphen is a word boundary, so "enzyme" matches "enzyme-catalysed".
    assert ev.key_present(body, "enzyme") is True
    assert ev.key_present(body, "catalysed") is True
    # "path" is a stem of "pathway", so it matches; "route" is absent.
    assert ev.key_present(body, "path") is True
    assert ev.key_present(body, "route") is False
    # Stem matching covers inflections: "reflect" matches "reflecting"
    # and "reflection", "fail" matches "failures".
    assert ev.key_present(ev.norm("reflecting on failures"), "reflect") is True
    assert ev.key_present(ev.norm("reflecting on failures"), "fail") is True
    assert ev.key_present(ev.norm("a short reflection"), "reflect") is True


def test_key_present_number_with_unit_suffix():
    # A natural "$2.1M" still matches the key "2.1" (the "M" is a unit
    # suffix, not part of a longer number) — but "2.1" must not match
    # inside "12.1", and "6" must not match inside "16".
    body = ev.norm("the company raised a $2.1m seed round")
    assert ev.key_present(body, "2.1") is True
    assert ev.key_present(ev.norm("a 12.1 percent rise"), "2.1") is False
    assert ev.key_present(ev.norm("the npu is 16 tops"), "6") is False
    assert ev.key_present(ev.norm("the npu is 6 tops"), "6") is True
    assert ev.key_present(ev.norm("memory is 8 gb lpddr4"), "8") is True
    assert ev.key_present(ev.norm("memory is 8 gb lpddr4"), "4") is False


def test_key_present_or_list():
    body = ev.norm("the sources disagree on the figure")
    assert ev.key_present(body, ["disagree", "conflict"]) is True
    assert ev.key_present(body, ["agree", "conflict"]) is False


def test_body_text_strips_headings():
    text = "## Overview\nThe board costs $89.\n## Verdict\nIt is good."
    body = ev.body_text(text)
    assert "Overview" not in body and "Verdict" not in body
    assert "$89" in body


def test_fact_present_and_logic():
    fact = {"keys": ["6", "tops"]}
    assert ev.fact_present(ev.norm("the npu delivers 6 tops"), fact) is True
    assert ev.fact_present(ev.norm("the npu delivers 8 tops"), fact) is False
    fact_or = {"keys": [["disagree", "conflict", "differ"]]}
    assert ev.fact_present(ev.norm("the sources differ"), fact_or) is True


# ---------------------------------------------------------------------
# Reference reports: the eval must be passable.
# ---------------------------------------------------------------------

def test_reference_reports_pass_all_checks():
    for field, text in REFERENCES.items():
        pack = PACK_BY_FIELD[field]
        checks, rep = ev.field_checks(pack, text)
        assert rep["coverage"] == 1.0, (field, rep["facts"])
        assert rep["faithfulness"] == 1.0, (field, rep["numbers_not_in_source"])
        assert rep["structure"] == 1.0, (field, rep["sections"])
        assert rep["citations"] >= 4, field
        assert not rep["required_missing"], (field, rep["required_missing"])
        assert not rep["distractor_hits"], (field, rep["distractor_hits"])
        assert rep["score"] == 100.0, (field, rep)
        judge = rep["judge"]
        assert judge["judge_score"] >= 0.8, (field, judge)
        assert judge["judge_score"] == 1.0, (field, judge)
        ok = _check_names(checks)
        assert ok[f"{field}_grounded"] is True, (field, checks)
        assert ok[f"{field}_formed"] is True, (field, checks)


def test_reference_reports_judge_is_perfect():
    """Every cited sentence in every reference report is supported."""
    for field, text in REFERENCES.items():
        pack = PACK_BY_FIELD[field]
        judge = ev.judge_field(pack, text)
        assert judge["unsupported"] == [], (field, judge["unsupported"])
        assert judge["total"] >= 4, field


def test_seventeen_checks_shape():
    """2 checks per field (16) + 1 global judge cross-check = 17."""
    all_checks = []
    judge_scores = []
    for field, text in REFERENCES.items():
        pack = PACK_BY_FIELD[field]
        checks, rep = ev.field_checks(pack, text)
        all_checks.extend(checks)
        judge_scores.append(rep["judge"]["judge_score"])
    assert len(all_checks) == 16
    mean_judge = sum(judge_scores) / len(judge_scores)
    assert mean_judge >= 0.8 and all(s >= 0.5 for s in judge_scores)
    assert len(all_checks) + 1 == 17


# ---------------------------------------------------------------------
# Bad reports: each failure mode must fail the right check.
# ---------------------------------------------------------------------

def test_bad_invented_numbers():
    bad = REF_HARDWARE.replace("$89", "$99")
    rep = ev.check_field(PACK_BY_FIELD["hardware"], bad)
    assert rep["faithfulness"] < 1.0
    assert "99" in rep["numbers_not_in_source"]
    checks, _ = ev.field_checks(PACK_BY_FIELD["hardware"], bad)
    assert _check_names(checks)["hardware_grounded"] is False


def test_bad_invented_small_number():
    """An invented '9' must fail even though the source contains '89'."""
    bad = REF_VENDOR.replace("has 10 TOPS", "has 9 TOPS")
    rep = ev.check_field(PACK_BY_FIELD["vendor"], bad)
    assert rep["faithfulness"] < 1.0
    assert "9" in rep["numbers_not_in_source"]
    checks, _ = ev.field_checks(PACK_BY_FIELD["vendor"], bad)
    assert _check_names(checks)["vendor_grounded"] is False


def test_bad_missing_required_fact():
    # Hardware: drop the sentence that notes the disagreement, and
    # reword the two other places that mention it, so no disagreement
    # keyword remains anywhere in the report. (Removing the sentence
    # alone is not enough: "disagree" also appears in the Verdict and
    # "higher than" in the NPU section.)
    bad = REF_HARDWARE.replace(
        " The two sources disagree on NPU throughput: the datasheet says "
        "6 TOPS while the review measured 8 TOPS [S1] [S2].", "")
    bad = bad.replace(
        "higher than the datasheet figure of 6 TOPS",
        "above the datasheet figure of 6 TOPS")
    bad = bad.replace(
        "because the datasheet and the review disagree",
        "because the two figures are not the same")
    rep = ev.check_field(PACK_BY_FIELD["hardware"], bad)
    assert rep["required_missing"], rep
    checks, _ = ev.field_checks(PACK_BY_FIELD["hardware"], bad)
    assert _check_names(checks)["hardware_grounded"] is False


def test_bad_silent_disagreement_biology():
    # Biology: pick PFK-1 silently, drop hexokinase and the
    # context-dependence sentence entirely.
    bad = REF_BIOLOGY.replace(
        "In muscle cells under heavy exercise, hexokinase — not PFK-1 — "
        "becomes the rate-limiting step [S3]. ", "")
    bad = bad.replace(
        "The two sources differ: PFK-1 is rate-limiting at rest, while "
        "hexokinase is rate-limiting in exercising muscle, so the "
        "rate-limiting step depends on context [S2] [S3].\n\n", "")
    rep = ev.check_field(PACK_BY_FIELD["biology"], bad)
    assert rep["required_missing"], rep
    checks, _ = ev.field_checks(PACK_BY_FIELD["biology"], bad)
    assert _check_names(checks)["biology_grounded"] is False


def test_bad_missing_sections():
    bad = REF_HARDWARE.replace("## Verdict\n", "")
    rep = ev.check_field(PACK_BY_FIELD["hardware"], bad)
    assert rep["structure"] < 1.0
    checks, _ = ev.field_checks(PACK_BY_FIELD["hardware"], bad)
    assert _check_names(checks)["hardware_formed"] is False


def test_bad_too_few_citations():
    bad = re.sub(r" \[S[1-4]\]", "", REF_HARDWARE)
    rep = ev.check_field(PACK_BY_FIELD["hardware"], bad)
    assert rep["citations"] == 0
    checks, _ = ev.field_checks(PACK_BY_FIELD["hardware"], bad)
    assert _check_names(checks)["hardware_formed"] is False


def test_bad_distractor_contamination():
    # Add the Helio's 12 TOPS as if it were the NovaBoard's, with no
    # mention of Helio in the same sentence. (12 is in the source pack
    # via S4, so faithfulness alone does not catch this — the
    # distractor check is the mechanism that does.)
    bad = REF_HARDWARE.replace(
        "## Verdict",
        "The board actually delivers 12 TOPS in our tests.\n\n## Verdict")
    rep = ev.check_field(PACK_BY_FIELD["hardware"], bad)
    assert rep["distractor_hits"], rep
    checks, _ = ev.field_checks(PACK_BY_FIELD["hardware"], bad)
    assert _check_names(checks)["hardware_grounded"] is False


def test_bad_distractor_with_owner_is_clean():
    # The same 12 TOPS, attributed to the Helio, is not contamination.
    bad = REF_HARDWARE.replace(
        "## Verdict",
        "The Helio Compute Module, a different board, delivers 12 TOPS.\n\n## Verdict")
    rep = ev.check_field(PACK_BY_FIELD["hardware"], bad)
    assert not rep["distractor_hits"], rep


def test_bad_wrong_species():
    bad = REF_ANIMAL_VISION.replace("American robin", "European robin")
    rep = ev.check_field(PACK_BY_FIELD["animal-vision"], bad)
    assert rep["required_missing"], rep
    checks, _ = ev.field_checks(PACK_BY_FIELD["animal-vision"], bad)
    assert _check_names(checks)["animal-vision_grounded"] is False


def test_bad_missing_conservation_status():
    bad = REF_ANIMAL_DATABASE.replace(
        "The axolotl is classified as Critically Endangered on the IUCN "
        "Red List [S4]. ", "")
    rep = ev.check_field(PACK_BY_FIELD["animal-database"], bad)
    assert rep["required_missing"], rep
    checks, _ = ev.field_checks(PACK_BY_FIELD["animal-database"], bad)
    assert _check_names(checks)["animal-database_grounded"] is False


def test_bad_vague_self_improvement():
    # Strip every action word from the "How to apply it" section.
    bad = REF_SELF_IMPROVEMENT.replace("implement Reflexion", "think about Reflexion")
    bad = bad.replace("add a self-reflection step", "consider a self-reflection step")
    bad = bad.replace("adopt an Evaluator", "think about an Evaluator")
    bad = bad.replace("integrate the reflection", "think about the reflection")
    rep = ev.check_field(PACK_BY_FIELD["self-improvement"], bad)
    assert rep["required_missing"], rep
    checks, _ = ev.field_checks(PACK_BY_FIELD["self-improvement"], bad)
    assert _check_names(checks)["self-improvement_grounded"] is False


def test_bad_cloud_model_for_edge():
    # Recommending the 70B cloud model for edge use, without "cloud"
    # nearby, is distractor contamination.
    bad = REF_AGENT_MODE.replace(
        "## Open questions",
        "For edge use, the 70B model is the best choice.\n\n## Open questions")
    rep = ev.check_field(PACK_BY_FIELD["agent-mode"], bad)
    assert rep["distractor_hits"], rep
    checks, _ = ev.field_checks(PACK_BY_FIELD["agent-mode"], bad)
    assert _check_names(checks)["agent-mode_grounded"] is False


# ---------------------------------------------------------------------
# Judge
# ---------------------------------------------------------------------

def test_judge_supported_citation():
    pack = PACK_BY_FIELD["hardware"]
    judge = ev.judge_field(pack, "The NPU delivers 6 TOPS [S1].")
    assert judge["judge_score"] == 1.0, judge
    assert judge["supported"] == 1 and judge["total"] == 1


def test_judge_wrong_source_number():
    # 12 TOPS is the Helio's (S4), not the datasheet's (S1).
    pack = PACK_BY_FIELD["hardware"]
    judge = ev.judge_field(pack, "The NPU delivers 12 TOPS [S1].")
    assert judge["judge_score"] == 0.0, judge
    assert judge["unsupported"], judge


def test_judge_unsupported_claim():
    # A claim whose words live in S3, cited to S1. ("Memory is
    # soldered" would NOT fail — "memory" is in S1 too — so this
    # sentence uses words that appear only in S3.)
    pack = PACK_BY_FIELD["hardware"]
    judge = ev.judge_field(
        pack, "The power profile shows idle draw [S1].")
    assert judge["judge_score"] == 0.0, judge


def test_judge_orphan_citation():
    # A bare citation with no claim is unsupported.
    pack = PACK_BY_FIELD["hardware"]
    judge = ev.judge_field(pack, "See [S1].")
    assert judge["judge_score"] == 0.0, judge


def test_judge_multi_source_citation():
    # A comparison sentence citing both sources is supported if each
    # number lives in at least one of the cited sources.
    pack = PACK_BY_FIELD["hardware"]
    judge = ev.judge_field(
        pack, "The datasheet says 6 TOPS while the review measured 8 TOPS [S1] [S2].")
    assert judge["judge_score"] == 1.0, judge


def test_judge_no_citations_scores_zero():
    pack = PACK_BY_FIELD["hardware"]
    judge = ev.judge_field(pack, "The NPU delivers 6 TOPS.")
    assert judge["total"] == 0
    assert judge["judge_score"] == 0.0


# ---------------------------------------------------------------------
# Runner wiring
# ---------------------------------------------------------------------

def test_build_prompt_contains_pack():
    for pack in PACKS:
        prompt = ev.build_prompt(pack)
        assert pack["title"] in prompt
        assert pack["source"] in prompt
        for sec in pack["sections"]:
            assert sec in prompt
        assert ev.PROMPT_MD in prompt


def test_build_messages_text_only():
    for pack in PACKS:
        if pack["field"] == "animal-vision":
            continue
        messages = ev.build_messages(pack, "prompt")
        assert len(messages) == 1
        assert messages[0]["role"] == "user"
        assert isinstance(messages[0]["content"], str)


def test_build_messages_animal_vision_images():
    pack = PACK_BY_FIELD["animal-vision"]
    messages = ev.build_messages(pack, "prompt")
    content = messages[0]["content"]
    assert isinstance(content, list)
    assert content[0] == {"type": "text", "text": "prompt"}
    images = [c for c in content if c["type"] == "image_url"]
    assert len(images) == 3
    for img in images:
        assert img["image_url"]["url"].startswith("data:image/png;base64,")
    # No filename or species name anywhere in the TEXT parts — the
    # model must identify the species from the images, not a file name.
    text_parts = " ".join(c["text"] for c in content if c["type"] == "text")
    assert "robin" not in text_parts.lower()
    assert "fox.png" not in text_parts
    assert "redpanda" not in text_parts.lower()


def test_build_messages_regenerates_missing_images():
    """If the images are missing, build_messages regenerates them."""
    import shutil
    names = ("robin.png", "fox.png", "redpanda.png")
    with tempfile.TemporaryDirectory() as tmp:
        stash = Path(tmp)
        for name in names:
            shutil.move(str(HERE / "images" / name), str(stash / name))
        try:
            pack = PACK_BY_FIELD["animal-vision"]
            messages = ev.build_messages(pack, "prompt")
            content = messages[0]["content"]
            images = [c for c in content if c["type"] == "image_url"]
            assert len(images) == 3
            for name in names:
                assert (HERE / "images" / name).exists(), name
                assert (HERE / "images" / name).read_bytes() == (stash / name).read_bytes(), name
        finally:
            # Restore the originals (regeneration is byte-identical, but
            # be explicit so the staging dir is left as it was).
            for name in names:
                if not (HERE / "images" / name).exists():
                    shutil.move(str(stash / name), str(HERE / "images" / name))


def test_animal_images_exist_and_valid():
    from PIL import Image
    for name in ("robin.png", "fox.png", "redpanda.png"):
        path = HERE / "images" / name
        assert path.exists(), name
        with Image.open(path) as im:
            assert im.format == "PNG"
            assert im.size == (480, 360), (name, im.size)


def test_animal_images_deterministic():
    """Regenerating the images produces byte-identical files."""
    before = {name: hashlib.sha256((HERE / "images" / name).read_bytes()).hexdigest()
              for name in ("robin.png", "fox.png", "redpanda.png")}
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, str(HERE / "make_animal_images.py"),
                        "--out", tmp], check=True, capture_output=True)
        for name, digest in before.items():
            again = hashlib.sha256((Path(tmp) / name).read_bytes()).hexdigest()
            assert again == digest, name


def test_runner_compiles():
    for name in ("research_eval.py", "packs.py", "render_packs.py",
                 "make_animal_images.py"):
        src = (HERE / name).read_text()
        compile(src, name, "exec")


def test_temperature_env_override():
    import os
    os.environ["AIVA_ARCHIE_TEMP"] = "0.7"
    assert ev._resolve_temperature() == 0.7
    assert ev._resolve_temperature(0.0) == 0.0
    del os.environ["AIVA_ARCHIE_TEMP"]


# ---------------------------------------------------------------------
# _unwrap_document(): the saved file is the document the model wrote.
# Regression: qwen4 128K M2 (2026-12-05) — the model wrote a 12KB README
# and the runner saved the 345-byte ```sh install snippet from inside
# it, because the old fence search took the first fenced block and its
# "# " guard matched shell comments. The research runner had the
# identical extraction, so a report with a fenced code example would
# collapse the same way.
# ---------------------------------------------------------------------

def test_unwrap_raw_markdown_with_inner_code_block():
    # The research shape: a ```python example whose `# ...` comments
    # look like headings. The whole report must survive.
    filler = ("The vendor datasheet states the figures used below. " * 40)
    md = f"""# NovaBoard X1 NPU brief

{filler}

## NPU throughput

The datasheet states 6 TOPS at INT8 precision [S1].

```python
# 1. Load the datasheet figure
# 2. Compare it with the measured figure
tops_vendor = 6
tops_measured = 8
```

## Verdict

{filler}

The two sources disagree on throughput: 6 TOPS versus 8 TOPS [S1] [S2].
"""
    assert ev._unwrap_document(md) == md.strip()
    assert "## Verdict" in ev._unwrap_document(md)


def test_unwrap_whole_doc_wrapped_in_markdown_fence():
    filler = ("The vendor datasheet states the figures used below. " * 40)
    doc = f"# NovaBoard X1 NPU brief\n\n{filler}\n\n## Verdict\n\n{filler}\n"
    assert ev._unwrap_document(f"```markdown\n{doc}```") == doc.strip()


def test_unwrap_short_intro_then_fenced_doc():
    filler = ("The vendor datasheet states the figures used below. " * 40)
    doc = f"# NovaBoard X1 NPU brief\n\n{filler}\n\n## Verdict\n\n{filler}\n"
    text = f"Here is the report:\n```markdown\n{doc}```"
    assert ev._unwrap_document(text) == doc.strip()


def test_unwrap_lone_shell_block_is_not_the_document():
    # A bare ```sh snippet is not a document — return it as-is rather
    # than presenting the snippet as the file.
    text = "```sh\n./setup.sh\n# 1. Set up the project\n./launch.sh\n```"
    assert ev._unwrap_document(text) == text.strip()



if __name__ == "__main__":
    # Prefer pytest when available; otherwise run each test_* function
    # directly (plain asserts, no framework needed).
    try:
        import pytest
        sys.exit(pytest.main([__file__, "-v"]))
    except ImportError:
        failures = []
        tests = sorted(n for n in dir() if n.startswith("test_"))
        for name in tests:
            try:
                globals()[name]()
                print(f"PASS {name}")
            except Exception as exc:  # noqa: BLE001
                failures.append(name)
                print(f"FAIL {name}: {type(exc).__name__}: {exc}")
        print(f"{len(tests) - len(failures)}/{len(tests)} passed")
        sys.exit(1 if failures else 0)
