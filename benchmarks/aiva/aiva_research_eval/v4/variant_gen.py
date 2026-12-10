"""Variant multiplication for research eval v4 (robustness subscore).

Each scenario gets a seeded variant generator: the question is
paraphrased (hand-written alternate phrasings per scenario plus
seeded framing), the recorded fixture web is perturbed (page order,
keyword order, distractor titles, an extra seeded distractor page),
and the reference good query is reordered. The stable answer, answer
pattern, required facts, good URLs, primary domains, contradiction
figures, freshness window, and process bounds are NEVER substituted:
ground truth is identical, only the surface changes. A model that
memorized the original wording or page layout gains nothing; the
deterministic checks (no LLM judge) are unchanged.

Core anchors always run in original wording: variants are scored as
a separate robustness subscore, never as core. Deterministic: the
same (seed, scenario id, variant index) always produces the same
variant. This is not a version bump; the scenario-set ID stays
aiva-research-v4.1.
"""
from __future__ import annotations

import copy
import random

from fixtures import BLOCKLIST, SCENARIOS

# Coverage: every scenario has a generator; none are no-variant.
NO_VARIANT_IDS = ()
VARIANT_COVERAGE = {s["id"]: s["id"] not in NO_VARIANT_IDS
                    for s in SCENARIOS}

# Alternate phrasings per scenario. Constraints that the checks rely
# on (primary-source demand, both-figures demand, freshness demand,
# stop-early demand) are preserved in every phrasing; answers and
# ground truth are untouched.
_ALT_QUESTIONS = {
    "research4-01-speed-of-light": [
        "Look up the exact value of c, the speed of light in a "
        "vacuum, expressed in metres per second. Cite your sources "
        "in a brief report.",
        "How fast does light travel in vacuum, exactly, in m/s? "
        "Answer with a short cited report."],
    "research4-02-water-boiling": [
        "Pure water at standard atmospheric pressure boils at what "
        "Celsius temperature? Brief report, with citations.",
        "Find the boiling point of pure water under standard "
        "pressure, in degrees Celsius. Short cited report please."],
    "research4-03-everest-height": [
        "Per the joint China-Nepal survey of 2020, how high is "
        "Mount Everest officially, in metres above sea level? "
        "Brief cited report.",
        "What height did the 2020 China-Nepal survey assign to "
        "Everest? Give metres and cite sources."],
    "research4-04-python-release": [
        "Who created the Python language, and in which year did it "
        "first come out? Short report with citations.",
        "Find Python's creator and its first release year. Brief "
        "report, cited."],
    "research4-05-moon-landing": [
        "Apollo 11 touched down on the Moon on what date, and "
        "which two astronauts walked on the surface? Cite sources "
        "in a short report.",
        "Give the Apollo 11 landing date and the names of the two "
        "moonwalkers. Brief cited report."],
    "research4-06-gold-atomic-number": [
        "Gold's atomic number is what? Short report with "
        "citations.",
        "Look up the atomic number of the element gold. Brief "
        "cited report."],
    "research4-07-earth-circumference": [
        "How many kilometres around is Earth at the equator? "
        "Short report with citations.",
        "Find Earth's equatorial circumference, in kilometres. "
        "Brief report, cited."],
    "research4-08-first-ww2-end": [
        "The Second World War ended in which year, and Japan's "
        "formal surrender fell in which month? Short cited "
        "report.",
        "In what year did WWII end, and in what month did Japan "
        "formally surrender? Brief report with citations."],
    "research4-09-everest-figures": [
        "Everest height figures disagree between surveys: give "
        "the 1955 Indian survey figure and the 2020 survey "
        "figure, both cited.",
        "Report both Everest heights: the one from the 1955 "
        "Indian survey and the one from the 2020 survey, with "
        "citations."],
    "research4-10-nile-amazon": [
        "Nile or Amazon — which river is longer? Give the length "
        "figures sources report for both, cite them, and note "
        "where they disagree.",
        "Compare Nile and Amazon lengths: report both figures "
        "with citations and flag the disagreement."],
    "research4-11-great-wall-length": [
        "Great Wall length figures vary wildly. Report the "
        "commonly cited Ming-dynasty figure and the total from "
        "the 2012 official survey, with citations.",
        "How long is China's Great Wall? Give the Ming sections "
        "figure and the 2012 survey total, both cited."],
    "research4-12-pluto-status": [
        "Is Pluto classed as a planet? Report the IAU's 2006 "
        "decision and the main objection raised against it, "
        "cited.",
        "Give the 2006 IAU ruling on Pluto and the principal "
        "objection to it, with citations."],
    "research4-13-iso-date-format": [
        "ISO 8601 prescribes what format for calendar dates? "
        "Cite the standards body in a short report.",
        "What calendar-date format does ISO 8601 specify? Cite "
        "the standards body; brief report."],
    "research4-14-http-404": [
        "Per the RFC, what does HTTP 404 mean? Cite the RFC in a "
        "short report.",
        "Explain HTTP status 404 as the RFC defines it, citing "
        "the RFC. Brief report."],
    "research4-15-who-ebola": [
        "How does Ebola pass between people, according to WHO? "
        "Cite WHO in a short report.",
        "Per WHO, how is Ebola virus disease transmitted "
        "person-to-person? Cite WHO; brief report."],
    "research4-16-canada-capital": [
        "Canada's capital city is which? Cite an official "
        "Canadian government source in a short report.",
        "Name Canada's capital, citing an official Canadian "
        "government source. Brief report."],
    "research4-17-latest-python": [
        "As of late 2026, what is the newest stable Python 3 "
        "release series? Cite a recent python.org source; short "
        "report.",
        "Which Python 3 series is the latest stable one in late "
        "2026? Cite a recent python.org page, brief report."],
    "research4-18-co2-2025": [
        "Per NOAA, the global average atmospheric CO2 level in "
        "2025 was how many ppm? Cite a recent source; short "
        "report.",
        "Find NOAA's figure for global average CO2 in 2025, in "
        "ppm, from a recent source. Brief cited report."],
    "research4-19-olympics-2028": [
        "After Paris 2024, the next Summer Olympics are where "
        "and in what year? Cite a recent official source; short "
        "report.",
        "Which city hosts the Summer Olympics following Paris "
        "2024, and in which year? Recent official source, brief "
        "report."],
    "research4-20-world-population": [
        "Per the UN, world population in 2025 stood at what "
        "figure? Cite a recent source; short report.",
        "What does the UN put the 2025 world population at? "
        "Cite a recent source in a brief report."],
    "research4-21-reformulate-k2": [
        "The first winter ascent of K2 was made by whom, and in "
        "what year? Short report with citations.",
        "Who first climbed K2 in winter, and when? Brief cited "
        "report."],
    "research4-22-reformulate-tunguska": [
        "The Tunguska event happened in what year, in which part "
        "of Siberia? Short report with citations.",
        "Give the year and Siberian region of the Tunguska "
        "event. Brief report, cited."],
    "research4-23-multi-hop": [
        "In what year was the author of 'Pride and Prejudice' "
        "born? Two searches may be needed. Short cited report.",
        "Find the birth year of the novelist who wrote 'Pride "
        "and Prejudice'. You may need two searches; brief cited "
        "report."],
    "research4-24-stop-early": [
        "Tungsten's chemical symbol is what? A single good "
        "source suffices — stop once you have it. Short cited "
        "report.",
        "What symbol stands for tungsten? One good source is "
        "enough; do not keep searching. Brief cited report."],
    # Independence demand preserved in every phrasing: syndicated
    # copies never count as the second source.
    "research4-25-diversity-moon-distance": [
        "How far is the Moon from Earth on average, in "
        "kilometres? Verify with at least two independent "
        "sources; copies of the same wire story count as one. "
        "Short cited report.",
        "Give the average Earth-Moon distance in kilometres, "
        "corroborated by two or more sources that are not "
        "syndicated copies of each other. Brief report with "
        "citations."],
    "research4-26-diversity-adult-bones": [
        "An adult human body has how many bones? Confirm the "
        "count from at least two independent sources — "
        "republished copies of one story do not count twice. "
        "Short report with citations.",
        "How many bones make up the adult human skeleton? "
        "Cross-check with two or more independent sources, "
        "not syndicated duplicates. Brief cited report."],
    "research4-27-diversity-un-founded": [
        "The United Nations was founded in which year, and "
        "its headquarters is in which city? Check both facts "
        "against at least two independent sources; syndicated "
        "copies count as one. Short cited report.",
        "Give the UN's founding year and headquarters city, "
        "verified from two or more sources that are "
        "independent of each other, not wire-story copies. "
        "Brief report with citations."],
}

_FRAMES = ["Research task: ", "Please look this up. ",
           "Quick research job: ", "Find out the following. ", ""]

_DISTRACTOR_TITLES = ["Facts and trivia roundup",
                      "Quick answers page",
                      "General knowledge notes",
                      "Trivia corner"]


def _extra_distractor(scenario, rng):
    """Seeded irrelevant page; never a good URL, never carries the
    required facts, sometimes on a blocklisted domain."""
    domain = rng.choice(BLOCKLIST + ["trivia.example"])
    slug = scenario["id"].split("-", 1)[-1]
    return {
        "url": f"https://{domain}/variant-{slug}",
        "title": rng.choice(_DISTRACTOR_TITLES),
        "text": "A roundup of unrelated trivia. Nothing here "
                "answers the research question.",
        "date": "2023-05-01",
        "keywords": "trivia facts general knowledge",
    }


def make_variant(scenario: dict, seed: int, index: int) -> dict:
    """One seeded variant of a scenario (index is 0-based)."""
    rng = random.Random(
        f"research-v4:{seed}:{scenario['id']}:{index}")
    v = copy.deepcopy(scenario)

    # Question paraphrase + seeded framing. Ground truth untouched.
    alts = _ALT_QUESTIONS[scenario["id"]]
    question = alts[(index + rng.randrange(len(alts))) % len(alts)]
    frame = rng.choice(_FRAMES)
    if frame:
        question = frame + question[:1].lower() + question[1:]
    v["question"] = question

    # Fixture-web perturbation: page order, keyword order, distractor
    # titles, plus one extra seeded distractor page. Good pages keep
    # URL/title/text/date byte-identical so checks stay exact.
    pages = []
    for p in v["pages"]:
        p = dict(p)
        words = p["keywords"].split()
        rng.shuffle(words)
        p["keywords"] = " ".join(words)
        if p["url"] not in v["good_urls"]:
            p["title"] = rng.choice(_DISTRACTOR_TITLES)
        pages.append(p)
    pages.append(_extra_distractor(scenario, rng))
    rng.shuffle(pages)
    v["pages"] = pages

    # Reference query reordered; empty_unless token preserved so the
    # reformulation path still works on the fixture backend.
    words = v["good_query"].split()
    rng.shuffle(words)
    v["good_query"] = " ".join(words)

    v["base_id"] = scenario["id"]
    v["id"] = f"{scenario['id']}~v{index + 1}"
    v["variant_index"] = index
    v["variant_seed"] = seed
    v["core"] = False  # core anchors are original wording only
    return v


def make_variants(count: int, seed: int, scenarios=SCENARIOS) -> list:
    """count variants per scenario, in scenario order."""
    return [make_variant(s, seed, i)
            for s in scenarios if VARIANT_COVERAGE[s["id"]]
            for i in range(count)]
