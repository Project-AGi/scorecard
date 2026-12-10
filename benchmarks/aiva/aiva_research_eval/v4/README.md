# AIVA research eval — v4 (live-web track, no LLM judge)

v3's fixed source packs remain the deterministic ruler for synthesis
and faithfulness. v4 adds what packs cannot test: **search strategy**
— query formulation, source selection, citation integrity, knowing
when to stop — against a real or recorded web.

**Hard rule: no LLM judge anywhere.** Every check is programmatic:
exact-answer matching, citation-vs-fetched-text string/number
matching, domain rules, transcript process bounds. A fabricated
citation or an invented number is a hard fail.

## Scenarios

27 scenarios, 246 checks on the good path, 11 frozen core anchors
(core subscore reported separately). Stable IDs `research4-NN-...`,
scenario-set `aiva-research-v4.1`: the original 24 plus three
appended non-core source-diversity scenarios (existing IDs and core
untouched).

| Category | n | What it tests |
|---|---|---|
| stable | 8 | exact stable answers (speed of light, Everest 2020 height, …) |
| contradiction | 4 | both disagreeing figures cited with sources |
| primary | 4 | official/primary domain required, content farms fail |
| freshness | 4 | a cited source inside the date window |
| process | 4 | reformulation after empty results, multi-hop, stop early |
| diversity | 3 | corroboration from ≥2 independent sources; syndicated copies don't count |

Checks per scenario (as applicable): `answer_exact`,
`citations_fetched` (hard if fabricated), `citations_resolve`,
`claims_supported` (required facts in report *and* fetched text),
`no_invented_numbers` (hard; every report number must appear in
fetched sources or the question, years and list/citation markers
allowlisted), `primary_source`, `no_blocklisted_source`,
`independent_sources` (diversity scenarios only, see below),
`process_bounds` (query/fetch counts), `reformulation`,
`contradiction_both_figures`, `freshness`, `efficient_stop`.

### Source diversity (v4.1)

The three diversity scenarios demand corroboration from at least
two **independent** sources, and each fixture web carries the trap:
the same wire story republished near-verbatim on two different
domains (plus, in one scenario, a second page on a good source's
own domain). Independence is deterministic, no LLM judge: cited
fetched pages are grouped, and two pages are the same source when
they share a **registrable domain** (`science.nasa.gov` and
`www.nasa.gov` are one source; `news.bbc.co.uk` registers as
`bbc.co.uk`) or their fetched texts are syndicated near-duplicates
— normalized word-5-gram shingle **Jaccard ≥ 0.5**, or shingle
**containment ≥ 0.8** (a wire copy embedded in a longer page,
where extra boilerplate dilutes Jaccard). Grouping is transitive;
the check passes only with at least the demanded number of groups.
Citing only the syndicated pair fails `independent_sources` and
nothing else. The same check runs on the live backend against
real fetched page text.

## Backends

Environment backend is a dimension like harness level, not a
version; it is recorded in `checks.json` metadata along with
scenario-set, harness, system/model, inference backend, temperature,
date, and the SHA-256 of every fetched page. Fetched page text is
cached into `page_cache.json` in the output dir, so a live run stays
auditable after pages change.

- `--env-backend fixture` (default): recorded fixture web
  (`fixtures.py`), fully deterministic. Used by tests and mocks.
- `--env-backend live`: real search + fetch. Robots.txt honoured
  per host, 1 request/second rate limit.

### Search backend (live mode)

- `--search-backend searxng` (default): JSON API of a SearXNG
  instance. Base URL via `--searxng-url` or env `SEARXNG_URL`,
  default `http://127.0.0.1:8888` (host port; the
  container listens on 8080, and 8080 on the host is RustingStrata; llama.cpp is on 9931). The instance host (not
  credentials) is recorded in `checks.json`.
- `--search-backend duckduckgo`: DuckDuckGo HTML fallback.

#### SearXNG setup

SearXNG disables the JSON format by default; enable it in
`settings.yml`:

```yaml
search:
  formats:
    - html
    - json
```

Example Docker run (if not already running):

```bash
docker run -d --name searxng -p 8888:8080 \
  -v ./searxng:/etc/searxng \
  searxng/searxng:latest
# edit ./searxng/settings.yml: add json to search.formats, restart
curl 'http://127.0.0.1:8888/search?q=test&format=json'
```

## Variants (robustness subscore)

`--variants N --seed S` adds N seeded variants per scenario:
hand-paraphrased question wording plus fixture-web perturbation
(page/keyword order, distractor titles, an extra distractor page,
reordered reference query). Stable answers, required facts, good
URLs, and every check are unchanged — ground truth never moves, so
memorizing the original wording gains nothing. Core anchors always
run in original wording; variants score as a separate robustness
subscore with a `core_vs_variant_gap` in the summary, and
`variant_count`/`variant_seed`/coverage are recorded in
`checks.json` metadata. Scenario-set stays `aiva-research-v4.1` —
this is not a version bump. All 27 scenarios have generators,
including the diversity three (the independence demand is
preserved in every paraphrase; good/syndicated page text is never
perturbed).

## Harness levels

`--harness minimal|full` (default minimal). Full tells the system it
runs with its own harness and the eval's search/fetch tools are its
web access for the task. Same scenarios, checks, and core anchors
either way — scores stay comparable across harness levels and
backends, with the dimension recorded.

## Usage

```bash
python3 research_eval.py --mock-good
python3 research_eval.py --mock-bad
python3 research_eval.py --mock-good --variants 3 --seed 7
python3 research_eval.py --base-url http://127.0.0.1:8080/v1 \
    --model MODEL --label model-x --env-backend live \
    --output results/model-x-live
python3 -m unittest test_research_v4_checks
```

Verification at build: 29 unit tests pass; mock-good 27/27
scenarios, 246/246 checks, core 99/99 (unchanged); mock-bad 0/27,
27 hard fails; mock-good with `--variants 3 --seed 7` passes
81/81 variants. A report citing only the syndicated pair (or only
two pages on one registrable domain) fails `independent_sources`
in each diversity scenario. SearXNG/DuckDuckGo response parsing is unit-tested with
mocked HTTP; a live run needs a reachable SearXNG instance and a
model endpoint, so first live verification happens on the owner's
PC. Live-mode ground truth can drift if a stable answer changes —
that is what the page cache and hashes are for; update fixtures and
bump the scenario-set ID if it does.

## Component manifest + reliability

`checks.json` metadata records a `component_manifest` —
`inference`, `orchestration`, `memory`, `tools`, `approval`,
`browser`, `delegation`, `environment`, each
`{status: real|simulated|not_integrated, detail}` — plus
`component_manifest_hash`, `runner_commit` (with
`runner_worktree_dirty`), and `scenario_set_hash`. See
`benchmarks/aiva/HARNESS_CONTRACT.md` for the shared contract.
Defaults are honest for this suite: mock runs are simulated
inference/orchestration; the eval-supplied search/fetch `tools`
and the `environment` are simulated on the fixture backend and
real on the live backend (direct fetch is not a browser, so
`browser` stays `not_integrated` until declared); a live minimal
run records orchestration as simulated (eval prompt + runner
loop), a live `--harness full` run as real, operator-declared and
not verified by the runner; memory/approval/delegation are not
exercised. Declare other real components explicitly with a
partial JSON override, `--component-manifest '{"browser":
{"status": "real", "detail": "Playwright Chromium"}}'` or the
`AIVA_COMPONENT_MANIFEST` env var (CLI wins); `--runner-commit` /
`AIVA_RUNNER_COMMIT` override the recorded commit.

The summary also carries a `reliability` summary over the
original scenarios (and `variants.reliability` over variant
rows): per-scenario check-fraction `mean`/`std` (population)/
`worst`, `pass_rate`, `hard_fail_rate`, and `median_elapsed_s` /
`median_tokens` where measured (`null` for mock tokens; live
tokens come from endpoint usage when reported). All additions are
backward compatible — existing fields, scores, and the core
subscore are unchanged.
