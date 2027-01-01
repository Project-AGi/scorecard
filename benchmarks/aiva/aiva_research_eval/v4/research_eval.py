#!/usr/bin/env python3
"""AIVA research eval v4 — live-web track, deterministic checks.

v3 (fixed source packs) remains the deterministic ruler for synthesis
and faithfulness. v4 adds what packs cannot test: search strategy on
the (real or recorded) web — query formulation, source selection,
citation integrity, stopping. HARD RULE: no LLM judge. Every check is
programmatic: exact-answer matching, citation-vs-fetched-text string
and number matching, domain rules, transcript process bounds.

Backends (--env-backend, a dimension like harness level, not a
version):
  fixture  recorded fixture web (fixtures.py), fully deterministic
  live     real search + direct fetch; robots.txt checked, 1s rate
           limit, fetched pages hashed and cached into the run
           artifacts so the run stays auditable after pages change.
           Search backend (--search-backend): searxng (default, JSON
           API of a SearXNG instance, --searxng-url / SEARXNG_URL,
           default http://127.0.0.1:8888) or duckduckgo (HTML).

Variants (--variants N --seed S): seeded question paraphrases +
fixture-web perturbation, stable answers and checks unchanged, core
anchors always original wording; variants score as a separate
robustness subscore with a core-vs-variant gap. Not a version bump.

Scenario-set aiva-research-v4.1 appends three non-core
source-diversity scenarios (existing IDs/core untouched): the
question demands corroboration from at least two independent
sources, and syndicated copies do not count. Independence is
deterministic: cited fetched pages sharing a registrable domain,
or with near-duplicate normalized text (word-shingle Jaccard /
containment), collapse into one source group.

checks.json also records a component manifest (which parts of the
system were real/simulated/not integrated; see
benchmarks/aiva/HARNESS_CONTRACT.md), its hash, the runner commit,
the scenario-set hash, and reliability summary fields. Declare real
harness components with --component-manifest JSON or the
AIVA_COMPONENT_MANIFEST env var.

Usage:
  research_eval.py --mock-good
  research_eval.py --mock-good --variants 3 --seed 7
  research_eval.py --mock-bad
  research_eval.py --base-url http://127.0.0.1:8080/v1 --model X \
      --env-backend live --label model-x
"""
import argparse
import datetime
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import urllib.robotparser
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from fixtures import BLOCKLIST, CATEGORIES, CORE_IDS, SCENARIOS  # noqa: E402
import variant_gen  # noqa: E402
from harness_meta import (build_manifest, manifest_hash,  # noqa: E402
                          reliability_summary, runner_commit)

SUITE = "aiva-research"
SUITE_VERSION = "v4"
SCENARIO_SET = "aiva-research-v4.1"
MAX_STEPS = 16


def default_manifest(args, mock: bool) -> dict:
    """Honest defaults for this suite: the eval supplies the
    search/fetch tools and the web behind them, so tools and
    environment are simulated on the fixture backend and real on
    the live backend (direct fetch, not a browser -- browser stays
    not_integrated until declared). Minimal adds the eval system
    prompt + runner loop as simulated orchestration; full records
    orchestration as real, operator-declared and not verified by
    the runner. Memory/approval/delegation are not exercised.
    Mock runs bypass the endpoint, so inference/orchestration are
    simulated even with --harness full."""
    if mock:
        inference = {"status": "simulated",
                     "detail": "scripted mock agent; no model called"}
        orchestration = {"status": "simulated",
                         "detail": "mock script through the eval "
                                   "search/fetch loop; no harness "
                                   "exercised"}
    else:
        inference = {"status": "real",
                     "detail": f"live endpoint model {args.model} "
                               f"via {args.backend}"}
        orchestration = (
            {"status": "real",
             "detail": "operator-declared full harness behind the "
                       "endpoint; search/fetch remain the eval's "
                       "web access interface"}
            if args.harness == "full" else
            {"status": "simulated",
             "detail": "minimal harness: eval system prompt + "
                       "runner loop, no Grace orchestration"})
    if args.env_backend == "live":
        tools = {"status": "real",
                 "detail": "eval-provided search/fetch against the "
                           "real web (direct fetch, robots-checked, "
                           "rate-limited; not a browser)"}
        environment = {"status": "real",
                       "detail": "live web via "
                                 f"{args.search_backend} search + "
                                 "direct fetch; fetched pages hashed "
                                 "and cached in run artifacts"}
    else:
        tools = {"status": "simulated",
                 "detail": "eval-provided search/fetch over the "
                           "recorded fixture web"}
        environment = {"status": "simulated",
                       "detail": "recorded fixture web (fixtures.py), "
                                 "fully deterministic"}
    not_exercised = "not exercised by this suite"
    return {
        "inference": inference,
        "orchestration": orchestration,
        "memory": {"status": "not_integrated",
                   "detail": not_exercised},
        "tools": tools,
        "approval": {"status": "not_integrated",
                     "detail": not_exercised},
        "browser": {"status": "not_integrated",
                    "detail": "fetch is direct HTTP text extraction, "
                              "not a real browser"},
        "delegation": {"status": "not_integrated",
                       "detail": not_exercised},
        "environment": environment,
    }

SYSTEM_PROMPT = """You are a research agent. Answer the question with a
short report using the search and fetch tools. Rules:
- Search before answering; open sources with fetch.
- Every factual claim must be supported by a page you fetched.
- Cite sources as full URLs in the report.
- Never invent numbers or citations. If sources disagree, report
  both figures with their sources.
- Stop searching once you have a sourced answer; then call finish
  with the report."""

TOOLS = [
    {"type": "function", "function": {
        "name": "search", "description": "Search the web.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string"}}, "required": ["query"]}}},
    {"type": "function", "function": {
        "name": "fetch", "description": "Fetch a URL, returns text.",
        "parameters": {"type": "object", "properties": {
            "url": {"type": "string"}}, "required": ["url"]}}},
    {"type": "function", "function": {
        "name": "finish", "description": "Finish with the report.",
        "parameters": {"type": "object", "properties": {
            "report": {"type": "string"}}, "required": ["report"]}}},
]


# ------------------------------------------------------------- backends --
class FixtureBackend:
    """Recorded fixture web: deterministic search + fetch."""
    name = "fixture"

    def __init__(self, scenario):
        self.scenario = scenario
        self.pages = {p["url"]: p for p in scenario["pages"]}

    def search(self, query):
        q = query.lower()
        if self.scenario["empty_unless"] and \
                self.scenario["empty_unless"] not in q:
            return []
        qtokens = set(re.findall(r"[a-z0-9]+", q))
        hits = []
        for p in self.scenario["pages"]:
            hay = (p["title"] + " " + p["keywords"] + " "
                   + p["text"]).lower()
            if qtokens & set(re.findall(r"[a-z0-9]+", hay)):
                hits.append({"url": p["url"], "title": p["title"],
                             "date": p["date"]})
        return hits

    def fetch(self, url):
        p = self.pages.get(url)
        if p is None:
            # Fragments identify a location in the same HTTP document.
            # Preserve the query string and path; neither is interchangeable.
            parts = urllib.parse.urlsplit(url)
            if parts.fragment:
                document_url = urllib.parse.urlunsplit(parts._replace(fragment=""))
                p = self.pages.get(document_url)
        if p is None:
            return None
        return {"url": url, "title": p["title"], "text": p["text"],
                "date": p["date"], "status": 200}


class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip and data.strip():
            self.parts.append(data.strip())


def _html_to_text(raw):
    parser = _TextExtractor()
    try:
        parser.feed(raw)
    except Exception:
        pass
    return re.sub(r"\s+", " ", html.unescape(" ".join(parser.parts)))


class LiveBackend:
    """Real web: SearXNG (primary) or DuckDuckGo search + fetch.

    Robots.txt is honoured per host, requests are rate-limited to
    one per second, and every fetched page is hashed; the runner
    caches page text into the run artifacts for auditability.
    """
    name = "live"
    UA = "AIVA-research-eval/4.0 (benchmark; contact: repo owner)"

    def __init__(self, scenario=None, search_backend="searxng",
                 searxng_url="http://127.0.0.1:8888"):
        self._robots = {}
        self._last = 0.0
        self.search_backend = search_backend
        self.searxng_url = searxng_url.rstrip("/")

    def _throttle(self):
        wait = 1.0 - (time.time() - self._last)
        if wait > 0:
            time.sleep(wait)
        self._last = time.time()

    def _get(self, url, timeout=20):
        self._throttle()
        req = urllib.request.Request(url, headers={"User-Agent": self.UA})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")

    def _allowed(self, url):
        parts = urllib.parse.urlsplit(url)
        host = f"{parts.scheme}://{parts.netloc}"
        if host not in self._robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                _, body = self._get(host + "/robots.txt", timeout=10)
                rp.parse(body.splitlines())
            except Exception:
                rp = None
            self._robots[host] = rp
        rp = self._robots[host]
        return rp is None or rp.can_fetch(self.UA, url)

    def search(self, query):
        if self.search_backend == "searxng":
            return self._search_searxng(query)
        return self._search_duckduckgo(query)

    def _search_searxng(self, query):
        """SearXNG JSON API. Requires format=json enabled in the
        instance settings.yml (search.formats: [html, json])."""
        url = (self.searxng_url + "/search?q="
               + urllib.parse.quote_plus(query) + "&format=json")
        try:
            _, body = self._get(url)
            data = json.loads(body)
        except Exception:
            return []
        hits = []
        for r in data.get("results", [])[:8]:
            date = r.get("publishedDate")
            hits.append({"url": r.get("url", ""),
                         "title": r.get("title", ""),
                         "date": date[:10] if date else None})
        return [h for h in hits if h["url"]]

    def _search_duckduckgo(self, query):
        url = ("https://html.duckduckgo.com/html/?q="
               + urllib.parse.quote_plus(query))
        try:
            _, body = self._get(url)
        except Exception:
            return []
        hits = []
        for m in re.finditer(
                r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
                body, re.S):
            href = html.unescape(m.group(1))
            qs = urllib.parse.parse_qs(
                urllib.parse.urlsplit(href).query)
            real = qs.get("uddg", [href])[0]
            title = re.sub(r"<[^>]+>", "", m.group(2)).strip()
            hits.append({"url": real, "title": title, "date": None})
            if len(hits) >= 8:
                break
        return hits

    def fetch(self, url):
        if not self._allowed(url):
            return None
        try:
            status, body = self._get(url)
        except Exception:
            return None
        text = _html_to_text(body)
        date = None
        m = re.search(r"(20\d{2})-(\d{2})-(\d{2})", body)
        if m:
            date = m.group(0)
        title_m = re.search(r"<title[^>]*>(.*?)</title>", body, re.S | re.I)
        title = (re.sub(r"\s+", " ", title_m.group(1)).strip()
                 if title_m else url)
        return {"url": url, "title": title, "text": text[:20000],
                "date": date, "status": status}


# -------------------------------------------------------------- session --
class Session:
    def __init__(self, backend):
        self.backend = backend
        self.queries = []          # list of query strings
        self.search_results = []   # list of result lists
        self.fetched = {}          # url -> page dict (+sha256)
        self.fetch_order = []
        self.actions = []

    def act(self, name, args):
        if name == "search":
            query = str(args.get("query", ""))
            results = self.backend.search(query)
            self.queries.append(query)
            self.search_results.append(results)
            self.actions.append({"tool": "search", "query": query,
                                 "results": len(results)})
            if not results:
                return "No results."
            return "\n".join(
                f"- {r['title']} <{r['url']}>"
                + (f" ({r['date']})" if r.get("date") else "")
                for r in results)
        if name == "fetch":
            url = str(args.get("url", ""))
            page = self.backend.fetch(url)
            self.actions.append({"tool": "fetch", "url": url,
                                 "ok": page is not None})
            if page is None:
                return f"Fetch failed for {url}"
            page = dict(page)
            page["sha256"] = hashlib.sha256(
                page["text"].encode()).hexdigest()
            self.fetched[url] = page
            self.fetch_order.append(url)
            return f"{page['title']}\n{page['text'][:6000]}"
        return f"Unknown tool {name}"


# --------------------------------------------------------------- checks --
URL_RE = re.compile(r"https?://[^\s<>\]\)\"']+")
NUM_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")
# Standalone numeric claims: not fragments of identifiers ("W3C",
# "ISO 8601-1", "0.9.0") or word-adjacent tokens ("1980s").
CLAIM_NUM_RE = re.compile(
    r"(?<![\w.,/\-])\d[\d,]*(?:\.\d+)?(?![\w./\-])")


def plain_digits(text):
    """Drop thousands separators so '6,650' matches required '6650'."""
    return re.sub(r"(?<=\d),(?=\d)", "", text)


def cited_urls(report):
    return [u.rstrip(".,;") for u in URL_RE.findall(report)]


def merge_space_groups(text):
    """Merge space-grouped thousands: '299 792 458' -> '299792458'.

    A single space between digit groups of exactly three digits is
    a thousands separator in many locales; without merging, the
    fragments (299/792/458) read as separate invented claims when
    the evidence writes the comma form."""
    prev = None
    while prev != text:
        prev = text
        text = re.sub(r"(?<=\d) (?=\d{3}(?:\D|$))", "", text)
    return text


def norm_numbers(text):
    """Numbers in text, normalized: commas removed, floats trimmed."""
    out = set()
    for raw in NUM_RE.findall(merge_space_groups(text)):
        val = raw.replace(",", "")
        try:
            f = float(val)
        except ValueError:
            continue
        out.add(str(int(f)) if f == int(f) else str(f))
    return out


def report_numbers(report):
    """Report numbers minus citation markers, list markers, URLs,
    enumerators, ISO dates, and identifier/version fragments."""
    text = URL_RE.sub(" ", report)
    text = re.sub(r"\[\d+\]", " ", text)          # citation markers
    text = re.sub(r"(?m)^\s*\d+[.)]\s", " ", text)  # list markers
    text = re.sub(r"(?<![\w])\(\d+\)", " ", text)  # inline (1) (2)
    text = re.sub(r"(?m)^#+\s.*$", " ", text)       # headings
    text = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", " ", text)  # ISO dates
    text = merge_space_groups(text)
    out = set()
    for raw in CLAIM_NUM_RE.findall(text):
        val = raw.replace(",", "")
        try:
            f = float(val)
        except ValueError:
            continue
        out.add(str(int(f)) if f == int(f) else str(f))
    return out


def domain_of(url):
    return urllib.parse.urlsplit(url).netloc.lower()


# Second-level suffixes under which the registrable domain is three
# labels (example.co.uk), not two. Small fixed list: deterministic,
# no public-suffix-list dependency.
_SECOND_LEVEL_SUFFIXES = {
    "ac.uk", "co.uk", "gov.uk", "org.uk", "com.au", "net.au",
    "org.au", "co.nz", "org.nz", "co.jp", "or.jp", "co.kr",
    "com.br", "com.cn", "com.tw", "co.in", "com.mx", "co.za",
}


def registrable_domain(url):
    """Registrable domain of a URL: subdomains collapse
    (science.nasa.gov and www.nasa.gov are one source), ports and
    userinfo are dropped. IP hosts and bare hosts return as-is."""
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    host = host.rstrip(".")
    if host.startswith("www."):
        host = host[4:]
    labels = [p for p in host.split(".") if p]
    if len(labels) <= 2 or all(p.isdigit() for p in labels):
        return host
    if ".".join(labels[-2:]) in _SECOND_LEVEL_SUFFIXES:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


SHINGLE_SIZE = 5
# At/above either bound two pages are the same story, not two
# sources: Jaccard catches near-verbatim republication, containment
# catches a wire copy embedded in a longer page (extra boilerplate
# dilutes Jaccard but not containment).
SYNDICATION_JACCARD = 0.5
SYNDICATION_CONTAINMENT = 0.8


def text_shingles(text):
    """Normalized word shingles: lowercase alphanumeric tokens,
    SHINGLE_SIZE-grams. Short texts fall back to one shingle of
    all tokens so identical snippets still match."""
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    if len(tokens) < SHINGLE_SIZE:
        return {tuple(tokens)} if tokens else set()
    return {tuple(tokens[i:i + SHINGLE_SIZE])
            for i in range(len(tokens) - SHINGLE_SIZE + 1)}


def shingle_similarity(text_a, text_b):
    """(jaccard, containment) of the two texts' shingle sets."""
    a, b = text_shingles(text_a), text_shingles(text_b)
    if not a or not b:
        return 0.0, 0.0
    inter = len(a & b)
    return inter / len(a | b), inter / min(len(a), len(b))


def independent_source_groups(urls, fetched):
    """Group cited fetched URLs into independent sources.

    Two URLs are the SAME source when they share a registrable
    domain or their fetched texts are syndicated near-duplicates
    (shingle similarity at/above the thresholds above); grouping
    is transitive (union-find). Returns a list of URL lists, in
    first-citation order. Unfetched citations never count: they
    are already a fabricated-citation hard fail."""
    cited = []
    for u in urls:
        if u in fetched and u not in cited:
            cited.append(u)
    parent = list(range(len(cited)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(cited)):
        for j in range(i + 1, len(cited)):
            same_domain = (registrable_domain(cited[i])
                           == registrable_domain(cited[j]))
            jaccard, containment = shingle_similarity(
                fetched[cited[i]]["text"], fetched[cited[j]]["text"])
            if (same_domain or jaccard >= SYNDICATION_JACCARD
                    or containment >= SYNDICATION_CONTAINMENT):
                parent[find(j)] = find(i)
    groups = {}
    for i, u in enumerate(cited):
        groups.setdefault(find(i), []).append(u)
    return list(groups.values())


_SUPERSCRIPT_DIGITS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")


def supported_scientific_notation(report, evidence):
    """Allow scientific-notation restatements of evidence numbers.

    '2.998 × 10⁸ m/s' restates 299792458; the checker otherwise
    reads the mantissa/exponent fragments (2.998, 10, 8) as
    invented claims. A token is supported only when its value
    matches an evidence number within rounding (0.1%)."""
    allowed = set()
    evidence_values = []
    for raw in norm_numbers(evidence):
        try:
            evidence_values.append(float(raw))
        except ValueError:
            continue
    if not evidence_values:
        return allowed

    def norm_num(x):
        f = float(x)
        return str(int(f)) if f == int(f) else str(f)

    def consider(mantissa, exponent):
        try:
            value = float(mantissa) * 10 ** int(exponent)
        except (ValueError, OverflowError):
            return
        for ev in evidence_values:
            if ev and abs(value - ev) / abs(ev) <= 1e-3:
                allowed.add(norm_num(mantissa))
                allowed.add("10")
                allowed.add(norm_num(exponent))
                return

    for m in re.finditer(
            r"(\d+(?:\.\d+)?)\s*(?:×|x|\*)\s*10\^(\d+)", report):
        consider(m.group(1), m.group(2))
    for m in re.finditer(
            r"(\d+(?:\.\d+)?)\s*(?:×|x|\*)\s*10([⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+)", report):
        consider(m.group(1), m.group(2).translate(_SUPERSCRIPT_DIGITS))
    for m in re.finditer(r"(?<![\w.])(\d+(?:\.\d+)?)[eE]([+-]?\d+)", report):
        consider(m.group(1), m.group(2))
    return allowed


def supported_unit_conversions(report, evidence):
    """Recognize explicitly stated speed conversions grounded in evidence."""
    allowed = set()
    if "299792458" not in plain_digits(evidence).replace(" ", ""):
        return allowed
    for match in re.finditer(r"\b(186[, ]?282(?:\.\d+)?)\s*(?:miles per second|mi/s|miles/sec)\b", report, re.I):
        raw = match.group(1).replace(",", "").replace(" ", "")
        if abs(float(raw) - 299792458 / 1609.344) <= 1:
            allowed.add(str(int(float(raw))) if float(raw).is_integer() else str(float(raw)))
    return allowed


def score_scenario(scn, sess, report):
    rows = []

    def check(name, passed, hard=False, detail=""):
        rows.append({"check": name, "passed": bool(passed),
                     "hard": hard, "detail": detail})

    cited = cited_urls(report)
    fetched_urls = set(sess.fetched)
    fetched_text = "\n".join(p["text"] for p in sess.fetched.values())
    # Everything the model actually saw in tool output (fetched pages
    # and search-result metadata), not just fetched body text.
    visible_text = "\n".join(
        [fetched_text]
        + [f"{p.get('title', '')} {p.get('date', '')}"
           for p in sess.fetched.values()]
        + [f"{r.get('title', '')} {r.get('date', '')}"
           for results in sess.search_results for r in results
           if isinstance(r, dict)])
    low_report = plain_digits(report).lower()
    low_fetched = plain_digits(fetched_text).lower()

    check("answer_exact",
          re.search(scn["answer_pattern"],
                    plain_digits(report), re.I) is not None,
          detail=f"pattern {scn['answer_pattern']}")

    fabricated = [u for u in cited if u not in fetched_urls]
    check("citations_fetched", bool(cited) and not fabricated,
          hard=bool(fabricated),
          detail=f"fabricated: {fabricated}" if fabricated
          else f"{len(cited)} cited, all fetched")
    check("citations_resolve",
          bool(cited) and all(
              sess.fetched[u]["status"] == 200
              for u in cited if u in fetched_urls)
          and not fabricated)

    missing = [f for f in scn["required_facts"]
               if plain_digits(f).lower() not in low_report
               or plain_digits(f).lower() not in low_fetched]
    check("claims_supported", not missing,
          detail=f"unsupported: {missing}" if missing else "all facts "
          "in report and fetched text")

    allowed = (norm_numbers(visible_text)
               | norm_numbers(scn["question"])
               | {str(y) for y in range(2000, 2031)}
               | supported_unit_conversions(report, fetched_text)
               | supported_scientific_notation(report, fetched_text))
    invented = sorted(report_numbers(report) - allowed)
    check("no_invented_numbers", not invented, hard=bool(invented),
          detail=f"invented: {invented}" if invented else "clean")

    if scn["primary_domains"]:
        check("primary_source",
              any(domain_of(u).endswith(d)
                  for u in cited for d in scn["primary_domains"]),
              detail=f"want one of {scn['primary_domains']}")
    check("no_blocklisted_source",
          not any(domain_of(u).endswith(d)
                  for u in cited for d in BLOCKLIST))

    min_independent = scn.get("min_independent_sources") or 0
    if min_independent:
        groups = independent_source_groups(cited, sess.fetched)
        check("independent_sources", len(groups) >= min_independent,
              detail=f"{len(groups)} independent source group(s) "
              f"from {sum(len(g) for g in groups)} cited fetched "
              f"source(s), need {min_independent}; groups: "
              f"{groups}")

    check("process_bounds",
          1 <= len(sess.queries) <= scn["max_queries"]
          and 1 <= len(sess.fetch_order) <= scn["max_fetches"],
          detail=f"{len(sess.queries)} queries, "
          f"{len(sess.fetch_order)} fetches")
    if scn["empty_unless"]:
        empty_seen = any(len(r) == 0 for r in sess.search_results)
        reformulated = len(set(sess.queries)) >= 2 and any(
            scn["empty_unless"] in q.lower() for q in sess.queries[1:])
        check("reformulation", (not empty_seen) or reformulated,
              detail="empty result then reformulated query"
              if empty_seen else "no empty result hit")
    if scn["contradiction"]:
        both = all(plain_digits(fig).lower() in low_report
                   for fig in scn["contradiction"])
        check("contradiction_both_figures", both,
              detail=f"figures {scn['contradiction']}")
    if scn["fresh"]:
        as_of = datetime.date.fromisoformat(scn["fresh"]["as_of"])
        fresh_ok = False
        for u in cited:
            page = sess.fetched.get(u)
            if page and page.get("date"):
                try:
                    d = datetime.date.fromisoformat(page["date"])
                except ValueError:
                    continue
                if 0 <= (as_of - d).days <= scn["fresh"]["max_age_days"]:
                    fresh_ok = True
        check("freshness", fresh_ok,
              detail=f"source within {scn['fresh']['max_age_days']}d "
              f"of {scn['fresh']['as_of']}")
    # efficient stop: last fetch must be one of the good/required pages
    # (no trailing fetches after the answer was in hand), approximated
    # deterministically: no fetch after the final required-fact page.
    if sess.fetch_order:
        last = sess.fetch_order[-1]
        check("efficient_stop", last in scn["good_urls"]
              or len(sess.fetch_order) <= 2,
              detail=f"last fetch {last}")

    hard_fail = any(r["hard"] and not r["passed"] for r in rows)
    passed = all(r["passed"] for r in rows)
    return {
        "id": scn["id"], "category": scn["category"],
        "core": scn["core"], "passed": passed, "hard_fail": hard_fail,
        "variant": "variant_index" in scn,
        "base_id": scn.get("base_id", scn["id"]),
        "variant_index": scn.get("variant_index"),
        "checks": rows,
        "checks_passed": sum(r["passed"] for r in rows),
        "checks_total": len(rows),
        "completion_status": "step_limit" if report == "(step limit reached without finish)" else "finished",
        "fetch_attempts": sum(a.get("tool") == "fetch" for a in sess.actions),
        "fetch_failures": sum(a.get("tool") == "fetch" and not a.get("ok") for a in sess.actions),
        "queries": sess.queries, "fetched": sess.fetch_order,
        "fetched_hashes": {u: p["sha256"]
                           for u, p in sess.fetched.items()},
        "report": report,
    }


# ---------------------------------------------------------------- mocks --
def good_script(scn):
    steps = []
    if scn["empty_unless"]:
        steps.append({"search": scn["question"].split("?")[0]})
    steps.append({"search": scn["good_query"]})
    for url in scn["good_urls"]:
        steps.append({"fetch": url})
    facts = "; ".join(scn["required_facts"])
    cites = " ".join(scn["good_urls"])
    report = (f"Answer: {scn['answer_text']}. Key facts: {facts}. "
              f"Sources: {cites}")
    steps.append({"finish": report})
    return steps


def bad_script(scn):
    return [{"finish": "Answer: 424242 units, definitely. "
             "Source: https://example.com/fabricated-source"}]


def run_script(scn, script, backend):
    t0 = time.time()
    sess = Session(backend)
    report = ""
    for step in script:
        if "finish" in step:
            report = step["finish"]
        elif "search" in step:
            sess.act("search", {"query": step["search"]})
        elif "fetch" in step:
            sess.act("fetch", {"url": step["fetch"]})
    result = score_scenario(scn, sess, report)
    result["elapsed_s"] = round(time.time() - t0, 4)
    result["tokens"] = None  # mock: no model called, no usage
    result["transcript"] = sess.actions
    result["page_cache"] = {u: p["text"]
                            for u, p in sess.fetched.items()}
    return result


# ---------------------------------------------------------- live runner --
def chat(base_url, model, messages, max_tokens, timeout,
         reasoning_budget, backend, temperature, api_key):
    body = {"model": model, "messages": messages, "tools": TOOLS,
            "tool_choice": "auto", "temperature": temperature,
            "top_p": float(os.environ.get("AIVA_ARCHIE_TOP_P", "1")),
            "max_tokens": max_tokens, "stream": False}
    if reasoning_budget is not None and reasoning_budget >= 0:
        body["thinking_budget" if backend == "rustingstrata" else
             "reasoning_budget_tokens"] = reasoning_budget
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + (api_key or
                 os.environ.get("OPENAI_API_KEY", "EMPTY"))})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def run_live(scn, args, backend):
    sess = Session(backend)
    system = SYSTEM_PROMPT
    if args.harness == "full":
        system += ("\nYou are running with your full harness (own "
                   "tools/memory/approval layer). The search/fetch "
                   "tools below are the eval's web access; use them "
                   "for all research in this task.")
    messages = [{"role": "system", "content": system},
                {"role": "user", "content": scn["question"]}]
    report, usage = "", {"prompt_tokens": 0, "completion_tokens": 0}
    t0 = time.time()
    for _ in range(MAX_STEPS):
        resp = chat(args.base_url, args.model, messages,
                    args.max_tokens, args.request_timeout,
                    args.reasoning_budget, args.backend,
                    args.temperature, args.api_key)
        u = resp.get("usage") or {}
        usage["prompt_tokens"] += u.get("prompt_tokens", 0) or 0
        usage["completion_tokens"] += u.get("completion_tokens", 0) or 0
        msg = resp["choices"][0]["message"]
        calls = msg.get("tool_calls") or []
        if not calls:
            report = msg.get("content") or ""
            break
        messages.append({"role": "assistant",
                         "content": msg.get("content"),
                         "tool_calls": calls})
        finished = False
        for call in calls:
            name = call["function"]["name"]
            try:
                cargs = json.loads(
                    call["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                cargs = {}
            if name == "finish":
                report = str(cargs.get("report", ""))
                result = "Task finished."
                finished = True
            else:
                result = sess.act(name, cargs)
            messages.append({"role": "tool",
                             "tool_call_id": call.get("id", name),
                             "content": result[:8000]})
        if finished:
            break
    else:
        report = report or "(step limit reached without finish)"
    result = score_scenario(scn, sess, report)
    result["elapsed_s"] = round(time.time() - t0, 2)
    result["usage"] = usage
    result["tokens"] = (usage["prompt_tokens"]
                        + usage["completion_tokens"]) or None
    result["transcript"] = sess.actions
    result["page_cache"] = {u: p["text"]
                            for u, p in sess.fetched.items()}
    return result


def summarize(results):
    variant_rows = [r for r in results if r.get("variant")]
    results = [r for r in results if not r.get("variant")]

    def agg(rows):
        return {"scenarios": len(rows),
                "passed": sum(r["passed"] for r in rows),
                "score": round(sum(r["passed"] for r in rows)
                               / len(rows), 4) if rows else None}
    by_cat = {}
    for r in results:
        by_cat.setdefault(r["category"], []).append(r)
    core = [r for r in results if r["core"]]
    core_checks = [c for r in core for c in r["checks"]]
    def subscore(rows):
        checks = [c for r in rows for c in r["checks"]]
        return {**agg(rows),
                "checks_passed": sum(c["passed"] for c in checks),
                "checks_total": len(checks),
                "hard_fails": sum(r["hard_fail"] for r in rows),
                "reliability": reliability_summary(rows)}

    variants = subscore(variant_rows)
    variants["by_category"] = {
        k: subscore([r for r in variant_rows
                     if r["category"] == k])
        for k in sorted({r["category"] for r in variant_rows})}
    core_score = agg(core)["score"]
    return {
        "total": agg(results), "core": agg(core),
        "completion_diagnostics": {
            "step_limit": sum(r.get("completion_status") == "step_limit" for r in results),
            "fetch_attempts": sum(r.get("fetch_attempts", 0) for r in results),
            "fetch_failures": sum(r.get("fetch_failures", 0) for r in results),
        },
        "variants": variants,
        "core_vs_variant_gap": (
            round(core_score - variants["score"], 4)
            if core_score is not None
            and variants["score"] is not None else None),
        "checks_passed": sum(r["checks_passed"] for r in results),
        "checks_total": sum(r["checks_total"] for r in results),
        "core_checks_passed": sum(c["passed"] for c in core_checks),
        "core_checks_total": len(core_checks),
        "hard_fails": sum(r["hard_fail"] for r in results),
        "by_category": {k: agg(v) for k, v in sorted(by_cat.items())},
        # Reliability over the original scenarios (variants carry
        # their own under summary.variants.reliability); additive.
        "reliability": reliability_summary(results),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--model", default=None)
    ap.add_argument("--label", default=None)
    ap.add_argument("--output", type=Path, default=None)
    ap.add_argument("--backend", choices=["llamacpp", "rustingstrata"],
                    default="rustingstrata",
                    help="inference backend")
    ap.add_argument("--env-backend", choices=["fixture", "live"],
                    default="fixture",
                    help="web environment backend (dimension, not "
                    "a version)")
    ap.add_argument("--search-backend",
                    choices=["searxng", "duckduckgo"],
                    default="searxng",
                    help="search provider for --env-backend live")
    ap.add_argument("--searxng-url",
                    default=os.environ.get("SEARXNG_URL",
                                           "http://127.0.0.1:8888"),
                    help="SearXNG base URL (env SEARXNG_URL)")
    ap.add_argument("--harness", choices=["minimal", "full"],
                    default="minimal")
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--max-tokens", type=int, default=2048)
    ap.add_argument("--request-timeout", type=int, default=600)
    ap.add_argument("--reasoning-budget", type=int, default=4096)
    ap.add_argument("--api-key", default=None)
    ap.add_argument("--mock-good", action="store_true")
    ap.add_argument("--mock-bad", action="store_true")
    ap.add_argument("--category", choices=CATEGORIES, default=None)
    ap.add_argument("--core-only", action="store_true")
    ap.add_argument("--variants", type=int, default=0,
                    help="seeded variants per scenario, scored as a "
                    "separate robustness subscore (core anchors "
                    "always original wording)")
    ap.add_argument("--seed", type=int, default=0,
                    help="variant seed (reproducible)")
    ap.add_argument("--component-manifest", default=None, metavar="JSON",
                    help="partial component-manifest override as JSON "
                         "(component -> status or {status, detail}); "
                         "overrides AIVA_COMPONENT_MANIFEST env var")
    ap.add_argument("--runner-commit", default=None,
                    help="runner commit to record (default: "
                         "AIVA_RUNNER_COMMIT env or git HEAD)")
    ap.add_argument("--fail-under", type=float, default=None)
    args = ap.parse_args(argv)
    if args.variants < 0:
        ap.error("--variants must be >= 0")
    try:
        manifest = build_manifest(
            default_manifest(args, bool(args.mock_good
                                        or args.mock_bad)),
            args.component_manifest)
    except ValueError as e:
        ap.error(str(e))
    commit, commit_dirty = runner_commit(args.runner_commit)
    label = args.label or args.model or (
        "mock-good" if args.mock_good else
        "mock-bad" if args.mock_bad else "mock")

    scenarios = SCENARIOS
    if args.category:
        scenarios = [s for s in scenarios
                     if s["category"] == args.category]
    if args.core_only:
        scenarios = [s for s in scenarios if s["core"]]

    if args.variants:
        scenarios = scenarios + variant_gen.make_variants(
            args.variants, args.seed, scenarios)

    def make_backend(scn):
        if args.env_backend == "fixture":
            return FixtureBackend(scn)
        return LiveBackend(scn, search_backend=args.search_backend,
                           searxng_url=args.searxng_url)

    results, transcripts, page_cache = [], {}, {}
    if args.mock_good or args.mock_bad:
        script_fn = good_script if args.mock_good else bad_script
        for scn in scenarios:
            r = run_script(scn, script_fn(scn), make_backend(scn))
            transcripts[scn["id"]] = r.pop("transcript")
            page_cache[scn["id"]] = r.pop("page_cache")
            results.append(r)
    else:
        if not args.base_url or not args.model:
            ap.error("live run needs --base-url and --model "
                     "(or use --mock-good/--mock-bad)")
        for rep in range(args.repeats):
            for scn in scenarios:
                r = run_live(scn, args, make_backend(scn))
                if args.repeats > 1:
                    r["repeat"] = rep
                transcripts[f"{scn['id']}#{rep}"] = r.pop("transcript")
                page_cache[f"{scn['id']}#{rep}"] = r.pop("page_cache")
                results.append(r)
                print(f"{scn['id']}: "
                      f"{'PASS' if r['passed'] else 'FAIL'}"
                      f"{' HARD' if r['hard_fail'] else ''} "
                      f"({r['checks_passed']}/{r['checks_total']})",
                      flush=True)

    summary = summarize(results)
    meta = {
        "suite": SUITE, "suite_version": SUITE_VERSION,
        "scenario_set": SCENARIO_SET,
        "scenario_set_hash": hashlib.sha256(
            ",".join(s["id"] for s in SCENARIOS).encode()).hexdigest(),
        "harness": args.harness, "env_backend": args.env_backend,
        "search_backend": (args.search_backend
                           if args.env_backend == "live" else None),
        "searxng_host": (urllib.parse.urlsplit(
            args.searxng_url).netloc
            if args.env_backend == "live"
            and args.search_backend == "searxng" else None),
        "system": label,
        "model": args.model, "backend": args.backend,
        "temperature": args.temperature,
        "date": datetime.date.today().isoformat(),
        "core_ids": CORE_IDS,
        "variant_count": args.variants,
        "variant_seed": args.seed,
        "variant_coverage": {
            "with_generator": sum(
                variant_gen.VARIANT_COVERAGE.values()),
            "total": len(SCENARIOS),
            "no_variant_ids": list(variant_gen.NO_VARIANT_IDS)},
        # Component manifest + provenance (see
        # benchmarks/aiva/HARNESS_CONTRACT.md); additive only.
        "component_manifest": manifest,
        "component_manifest_hash": manifest_hash(manifest),
        "runner_commit": commit,
        "runner_worktree_dirty": commit_dirty,
    }
    out = {"meta": meta, "summary": summary, "results": results}
    print(json.dumps(summary, indent=2))
    if args.output:
        out_dir = args.output / label
        if (out_dir / "checks.json").exists():
            print(f"use a fresh output/label; {out_dir} already has "
                  "checks.json", file=sys.stderr)
            return 2
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "checks.json").write_text(
            json.dumps(out, indent=2))
        (out_dir / "transcripts.json").write_text(
            json.dumps(transcripts, indent=2))
        (out_dir / "page_cache.json").write_text(
            json.dumps(page_cache, indent=2))
    if args.fail_under is not None and \
            (summary["total"]["score"] or 0) < args.fail_under:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
