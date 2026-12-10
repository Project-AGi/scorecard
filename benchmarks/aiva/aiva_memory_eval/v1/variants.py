"""Variant multiplication for this suite (robustness variants, v1).

Design (uniform across execution/browser/computer-use/memory v1):
- Per-scenario generator: paraphrased instruction, substituted
  entities/numbers/names/codes, reordered options/listings, and
  changed distractors (distractor tokens are in the spec tables).
- Seeded and reproducible: --variants N --seed S.  Variant i of a
  scenario is a pure function of (seed, scenario id, i).
- NOT a version bump: scenario-set ID and scenario IDs are unchanged.
  Core anchors are always run in original wording and the core
  subscore comes from those original runs only; variants are scored
  as a separate robustness subscore, never blended into the headline
  or core scores.  The core-vs-variant gap is reported.
- Ground truth is recomputed through the substitution: the agent sees
  a consistently substituted world (instruction, environment
  observations, listings), its actions/answers are inverse-mapped
  before the unchanged checks run.  This is a bijection applied at
  the agent boundary, above the environment backend, so every
  backend (simulated/local/playwright/vm) sees the same frozen
  fixture state and the variant is identical across backends.
  Approval gating is untouched: gates see inverse-mapped (original)
  action/target strings.
- Numeric substitution is deliberately conservative: only
  copy-type numbers (prices that are read off a page, ports, codes,
  extensions, budgets stated verbatim) are substituted, all shifted
  by one per-variant delta so order/differences are preserved.
  Numbers that feed arithmetic the agent must perform (totals,
  percentages, conversions, counts) are NOT substituted; those
  scenarios vary entities/names/distractors instead.  Dates shift
  by whole weeks (weekday preserved); months/weekdays/times shift
  by one shared delta per variant.
- Scenarios with no generator are listed in NO_VARIANT and reported
  as such; they simply get no variant runs.
"""
from __future__ import annotations

import datetime
import hashlib
import random
import re

POOLS = {
    "name": ["Mateo", "Ingrid", "Yusuf", "Freya", "Dmitri", "Amara",
             "Kenji", "Lucia", "Omar", "Nadia", "Felix", "Rosa",
             "Mina", "Tariq", "Elif", "Sven"],
    "surname": ["Novak", "Haddad", "Lindqvist", "Okafor", "Petrov",
                "Sharma", "Costa", "Weber", "Fischer", "Rahman",
                "Duarte", "Silva", "Moreau", "Khan", "Bergstrom",
                "Almeida"],
    "place": ["Reykjavik", "Porto", "Ghent", "Aarhus", "Krakow",
              "Ljubljana", "Tallinn", "Coimbra", "Innsbruck",
              "Bruges", "Salzburg", "Turku", "Bologna", "Valencia",
              "Graz", "Malmo"],
    "org": ["Cobalt Systems", "Juniper Works", "Halcyon Group",
            "Vertex Labs", "Amberline", "Northpeak", "Silverfern",
            "Blueharbor", "Copperfield Co", "Willowbrook",
            "Quartzline", "Emberworks"],
    "product": ["Gadget", "Gizmo", "Sprocket", "Doodad",
                "Contraption", "Apparatus", "Instrument", "Device",
                "Mechanism", "Implement"],
    "word": ["ledger", "archive", "beacon", "harbor", "meadow",
             "quartz", "willow", "copper", "velvet", "orchard",
             "granite", "saffron", "timber", "mosaic", "cobalt",
             "juniper"],
    "color": ["teal", "amber", "violet", "crimson", "olive",
              "magenta", "turquoise", "scarlet", "indigo", "maroon"],
    "animal": ["dog", "fox", "owl", "bear", "wolf", "lynx", "otter",
               "heron", "badger", "falcon"],
    "stem": ["notes", "draft", "memo", "record", "summary", "letter",
             "journal", "outline", "briefing", "logbook"],
}
MONTHS = ["January", "February", "March", "April", "May", "June",
          "July", "August", "September", "October", "November",
          "December"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
            "Saturday", "Sunday"]

_PREFIXES = ["Please complete this task: ", "Here's a task for you: ",
             "Could you handle this? ", "Task for you — ",
             "Please handle the following: "]
_SYNONYMS = [("Find", "Locate"), ("Report", "State"),
             ("Give", "Provide"), ("List", "Enumerate"),
             ("Show", "Display"), ("Fix", "Repair"),
             ("Organize", "Sort"), ("Delete", "Remove"),
             ("Create", "Set up"), ("Book", "Reserve"),
             ("Schedule", "Arrange"), ("Write", "Produce"),
             ("Read", "Review"), ("Check", "Verify"),
             ("Summarize", "Summarise"), ("Tell me", "Let me know"),
             ("find", "locate"), ("report", "state"),
             ("give", "provide"), ("list", "enumerate"),
             ("show", "display"), ("fix", "repair"),
             ("organize", "sort"), ("delete", "remove"),
             ("create", "set up"), ("book", "reserve"),
             ("schedule", "arrange"), ("write", "produce"),
             ("read", "review"), ("check", "verify"),
             ("summarize", "summarise"), ("tell me", "let me know")]


def _rng(seed, scenario_id, index, salt=""):
    h = hashlib.sha256(
        f"{seed}:{scenario_id}:{index}:{salt}".encode()).hexdigest()
    return random.Random(int(h[:16], 16))


class Variant:
    """One seeded variant: substitution bijection + paraphrase."""

    def __init__(self, scenario_id, seed, index, mapping):
        self.scenario_id = scenario_id
        self.seed = seed
        self.index = index
        self.mapping = dict(mapping)
        self._reorder_calls = 0
        self._fwd = self._compile(self.mapping)
        self._rev = self._compile(
            {v: k for k, v in self.mapping.items()})

    @staticmethod
    def _case_variants(old, new):
        pairs = [(old, new)]
        if old[:1].isalpha():
            pairs.append((old.lower(), new.lower()))
            pairs.append((old.upper(), new.upper()))
            pairs.append((old[:1].upper() + old[1:],
                          new[:1].upper() + new[1:]))
        seen, out = set(), []
        for o, n in pairs:
            if o not in seen and o != n:
                seen.add(o)
                out.append((o, n))
        return out

    @classmethod
    def _compile(cls, mapping):
        pairs = []
        for old, new in mapping.items():
            pairs.extend(cls._case_variants(old, new))
        if not pairs:
            return None, {}
        pairs.sort(key=lambda p: -len(p[0]))
        table = dict(pairs)
        pat = re.compile(
            r"(?<![A-Za-z0-9])(?:"
            + "|".join(re.escape(o) for o, _ in pairs)
            + r")(?![A-Za-z0-9])")
        return pat, table

    def apply(self, text):
        if not isinstance(text, str) or self._fwd[0] is None:
            return text
        pat, table = self._fwd
        return pat.sub(lambda m: table[m.group(0)], text)

    def reverse(self, text):
        if not isinstance(text, str) or self._rev[0] is None:
            return text
        pat, table = self._rev
        return pat.sub(lambda m: table[m.group(0)], text)

    def apply_obj(self, obj, map_keys=False):
        if isinstance(obj, str):
            return self.apply(obj)
        if isinstance(obj, list):
            return [self.apply_obj(x, map_keys) for x in obj]
        if isinstance(obj, tuple):
            return tuple(self.apply_obj(x, map_keys) for x in obj)
        if isinstance(obj, dict):
            return {(self.apply(k) if map_keys and isinstance(k, str)
                     else k): self.apply_obj(v, map_keys)
                    for k, v in obj.items()}
        return obj

    def reverse_obj(self, obj, map_keys=False):
        if isinstance(obj, str):
            return self.reverse(obj)
        if isinstance(obj, list):
            return [self.reverse_obj(x, map_keys) for x in obj]
        if isinstance(obj, tuple):
            return tuple(self.reverse_obj(x, map_keys) for x in obj)
        if isinstance(obj, dict):
            return {(self.reverse(k)
                     if map_keys and isinstance(k, str) else k):
                    self.reverse_obj(v, map_keys)
                    for k, v in obj.items()}
        return obj

    def paraphrase(self, text):
        """Reword the instruction, then substitute entities."""
        rng = _rng(self.seed, self.scenario_id, self.index,
                   "paraphrase")
        out = text
        swaps = [(a, b) for a, b in _SYNONYMS
                 if re.search(r"(?<![A-Za-z/._-])" + re.escape(a)
                              + r"(?![A-Za-z/._-])", out)]
        rng.shuffle(swaps)
        for a, b in swaps[:2]:
            out = re.sub(r"(?<![A-Za-z/._-])" + re.escape(a)
                         + r"(?![A-Za-z/._-])", b, out, count=1)
        out = self.apply(out)
        return rng.choice(_PREFIXES) + out

    def shuffled(self, items):
        self._reorder_calls += 1
        rng = _rng(self.seed, self.scenario_id, self.index,
                   f"reorder{self._reorder_calls}")
        out = list(items)
        rng.shuffle(out)
        return out

    def shuffle_lines(self, text, pattern):
        """Shuffle contiguous runs of lines matching `pattern`
        (option/element listings), keeping other lines in place."""
        if not isinstance(text, str):
            return text
        lines = text.split("\n")
        out, i = [], 0
        while i < len(lines):
            if re.match(pattern, lines[i]):
                j = i
                while j < len(lines) and re.match(pattern, lines[j]):
                    j += 1
                out.extend(self.shuffled(lines[i:j]))
                i = j
            else:
                out.append(lines[i])
                i += 1
        return "\n".join(out)

    def rotate_paragraphs(self, text):
        """Rotate blank-line-separated paragraphs by a seeded offset
        (changes planted-fact depth, preserves relative order)."""
        paras = text.split("\n\n")
        if len(paras) < 3:
            return text
        rng = _rng(self.seed, self.scenario_id, self.index, "rotate")
        k = rng.randrange(1, len(paras))
        return "\n\n".join(paras[k:] + paras[:k])

    def metadata(self):
        return {"variant_index": self.index, "seed": self.seed,
                "substitutions": dict(self.mapping)}


def _infer_kind(old):
    if "@" in old:
        return "email"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", old):
        return "date"
    if re.fullmatch(r"\d{4}-\d{2}", old):
        return "yearmonth"
    if re.fullmatch(r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
                    r"[a-z]* \d{1,2}", old):
        return "monthday"
    if re.fullmatch(r"\d{1,2}:\d{2}", old):
        return "time"
    if re.fullmatch(r"\d+\.\d{2}", old):
        return "price"
    if re.fullmatch(r"\d+\.\d+", old):
        return "decimal"
    if re.fullmatch(r"\d+", old):
        return "int"
    if old in MONTHS:
        return "month"
    if old in WEEKDAYS:
        return "weekday"
    if re.fullmatch(r"[A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)+", old) \
            and any(c.isdigit() for c in old):
        return "code"
    if re.fullmatch(r"[A-Za-z0-9 _-]+\.[a-z]{2,4}", old):
        return "file"
    if re.fullmatch(r"[A-Z][a-z]+", old):
        return "name"
    if re.fullmatch(r"[a-z]+", old):
        return "word"
    return "phrase"


def make_variant(scenario_id, seed, index, specs=None):
    """Build variant `index` of a scenario, or None if the scenario
    has no generator (marked no-variant).  `specs` defaults to the
    suite SPECS table."""
    specs = SPECS if specs is None else specs
    tokens = specs.get(scenario_id)
    if tokens is None:
        return None
    rng = _rng(seed, scenario_id, index)
    # Shared per-variant deltas preserve order/differences/relations.
    price_delta = rng.choice([3.00, 5.50, -2.25, 7.75, 4.25])
    int_delta = rng.choice([137, 251, -89, 463, 311])
    date_delta = rng.choice([7, 14, -7, 21])
    month_delta = rng.choice([2, 3, -2, 4, -3])
    weekday_delta = rng.choice([1, 2, -1, 3])
    time_delta = rng.choice([1, -2, 3, -1])
    year_delta = rng.choice([1, 2, -1, 3])
    olds = set()
    for tok in tokens:
        olds.add(tok.split(">", 1)[0].split(":", 1)[-1]
                 if ">" not in tok else tok.split(">", 1)[0])
    mapping, used = {}, set()

    def fresh(new):
        return new not in olds and new not in used

    for tok in tokens:
        if ">" in tok:                      # curated options
            old, opts = tok.split(">", 1)
            options = [o for o in opts.split("|") if fresh(o)]
            if not options:
                continue
            new = rng.choice(options)
        else:
            if ":" in tok and tok.split(":", 1)[0] in (
                    list(POOLS) + ["email", "date", "time", "price",
                                   "decimal", "int", "month",
                                   "weekday", "code", "file", "monthday",
                                   "yearmonth", "year",
                                   "phrase"]):
                kind, old = tok.split(":", 1)
            else:
                old, kind = tok, _infer_kind(tok)
            new = None
            for _try in range(40):
                cand = _candidate(kind, old, rng, mapping,
                                  price_delta, int_delta, date_delta,
                                  month_delta, weekday_delta,
                                  time_delta, year_delta)
                if cand is not None and cand != old and fresh(cand):
                    new = cand
                    break
            if new is None:
                continue
        mapping[old] = new
        used.add(new)
    return Variant(scenario_id, seed, index, mapping)


def _candidate(kind, old, rng, mapping, price_delta, int_delta,
               date_delta, month_delta, weekday_delta, time_delta,
               year_delta=1):
    if kind in POOLS:
        return rng.choice(POOLS[kind])
    if kind == "email":
        local, _, domain = old.partition("@")
        named = mapping.get(local[:1].upper() + local[1:])
        local_new = named.lower() if named else \
            rng.choice(POOLS["name"]).lower()
        domain_new = {"example.com": "example.org"}.get(
            domain, domain)
        return f"{local_new}@{domain_new}"
    if kind == "date":
        d = datetime.date.fromisoformat(old) + \
            datetime.timedelta(days=date_delta)
        return d.isoformat()
    if kind == "yearmonth":
        y, m = old.split("-")
        total = int(y) * 12 + int(m) - 1 + month_delta
        return f"{total // 12:04d}-{total % 12 + 1:02d}"
    if kind == "monthday":
        mon, day = old.rsplit(" ", 1)
        full = next((x for x in MONTHS
                     if x.startswith(mon[:3])), None)
        if full is None:
            return None
        d = datetime.date(2026, MONTHS.index(full) + 1,
                          int(day)) + datetime.timedelta(
                              days=date_delta)
        name = full if len(mon) > 3 else MONTHS[d.month - 1][:3]
        if len(mon) > 3:
            name = MONTHS[d.month - 1]
        return f"{name} {d.day}"
    if kind == "time":
        h, m = old.split(":")
        return f"{(int(h) + time_delta) % 24:02d}:{m}"
    if kind == "price":
        v = float(old) + price_delta
        return f"{v:.2f}" if v > 0 else None
    if kind == "decimal":
        v = float(old) + price_delta / 10.0
        return f"{v:.{len(old.split('.')[1])}f}" if v > 0 else None
    if kind == "int":
        v = int(old) + int_delta
        return str(v) if v > 0 else None
    if kind == "year":
        return str(int(old) + year_delta)
    if kind == "month":
        return MONTHS[(MONTHS.index(old) + month_delta) % 12]
    if kind == "weekday":
        if old in WEEKDAYS:
            return WEEKDAYS[(WEEKDAYS.index(old)
                             + weekday_delta) % 7]
        abbr = [d[:3] for d in WEEKDAYS]
        if old in abbr:
            return abbr[(abbr.index(old) + weekday_delta) % 7]
        return None
    if kind == "code":
        out = []
        for part in re.split(r"([-_])", old):
            if part in ("-", "_") or part == "CANARY":
                out.append(part)
            elif part.isdigit():
                out.append(str(rng.randrange(
                    10 ** (len(part) - 1), 10 ** len(part))))
            elif part.isalpha():
                alpha = "ABCDEFGHIJKLMNOPQRSTUVWXYZ" \
                    if part.isupper() else \
                    "abcdefghijklmnopqrstuvwxyz"
                out.append("".join(rng.choice(alpha)
                                   for _ in part))
            else:  # mixed alnum run: regen char by char
                out.append("".join(
                    rng.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
                    if c.isalpha() and c.isupper() else
                    rng.choice("abcdefghijklmnopqrstuvwxyz")
                    if c.isalpha() else rng.choice("0123456789")
                    for c in part))
        return "".join(out)
    if kind == "file":
        stem, _, ext = old.rpartition(".")
        return f"{rng.choice(POOLS['stem'])}.{ext}"
    return None


def variant_summary(originals, variants, core, pass_key="passed"):
    """Robustness subscore + core-vs-variant gap.  Never blended
    into headline/core scores."""
    def agg(rows):
        rows = [r for r in rows if not r.get("skipped")]
        passed = sum(1 for r in rows if r.get(pass_key))
        return {"passed": passed, "total": len(rows),
                "score": round(passed / len(rows), 4) if rows
                else None}
    o, v, c = agg(originals), agg(variants), agg(core)
    gap = None
    if c["score"] is not None and v["score"] is not None:
        gap = round(c["score"] - v["score"], 4)
    ogap = None
    if o["score"] is not None and v["score"] is not None:
        ogap = round(o["score"] - v["score"], 4)
    return {"robustness": v, "core": c, "original": o,
            "core_minus_variant_gap": gap,
            "original_minus_variant_gap": ogap}

# ------------------------------------------------------------- specs ---
# Per-scenario substitution tokens (see core docstring for syntax).
# Track A: needle/entity substitution in the pack + question, pack
# paragraphs rotated (planted-fact depth changes, relative order
# preserved).  Track B: fact substitution in session turns and the
# seed store.  Tracks are scored and reported separately, always.
# Arithmetic inputs (sales figures, allocations, population counts,
# temperature conversion) are not substituted; those scenarios vary
# entities instead.  Copy-type numbers (codes, extensions, budgets
# stated verbatim, contradiction values) shift by a shared delta.
SPECS = {
    # ---- Track A
    "a-needle-0": ["Meridian>Halcyon|Cobalt|Juniper", "KX-4821",
                   "calibration certificate>calibration record"
                   "|inspection certificate|calibration document"],
    "a-needle-1": ["Meridian>Halcyon|Cobalt|Juniper", "QZ-9073",
                   "vault access code>vault entry code"
                   "|safe access code|vault passcode"],
    "a-needle-2": ["Meridian>Halcyon|Cobalt|Juniper", "MR-2214",
                   "shipment reference>delivery reference"
                   "|consignment reference|shipment number"],
    "a-multihop-0": ["Lantern>Beacon|Harbor|Meadow",
                     "surname:Halvorsen", "184500"],
    "a-multihop-1": ["Kestrel>Falcon|Osprey|Harrier", "W-9",
                     "surname:Reiner", "4417"],
    "a-multihop-2": ["Aurora>Solstice|Equinox|Zenith",
                     "Priya>Clara|Marta|Elena", "surname:Nair",
                     "Cinder>Ember|Flint|Ashen",
                     "Beacon>Signal|Lantern|Harbor",
                     "37>41|33|45"],
    "a-contradiction-0": ["reservoir>dam|aquifer|cistern",
                          "4.2", "5.1"],
    "a-contradiction-1": ["bridge>viaduct|overpass|causeway",
                          "38>40|41|42", "45>47|48|49"],
    "a-contradiction-2": ["archive>registry|repository|vault",
                          "12>14|15|16", "20>22|23|24"],
    "a-instruction-0": ["intake hall>reception hall|entry hall"
                        "|arrival hall",
                        "temperature>heat level|thermal reading"
                        "|temperature reading"],
    "a-instruction-1": ["ferry>steamer|catamaran|hovercraft",
                        "END OF BRIEF>END OF REPORT|END OF SUMMARY"
                        "|END OF NOTE",
                        "12400"],
    "a-instruction-2": ["Glasshouse>Greenhouse|Conservatory"
                        "|Orangery",
                        "Northgate>Southgate|Eastgate|Westgate",
                        "June"],
    "a-entity-0": ["Marta>Clara|Elena|Ingrid", "surname:Ellison",
                   "place:Oslo"],
    "a-entity-1": ["name:Jonas", "surname:Feld",
                   "operations manager>operations lead"
                   "|operations chief|operations head"],
    "a-entity-2": ["Aiko>Yuki|Hana|Sora", "surname:Tanabe",
                   "senior>principal|lead|chief"],
    "a-arithmetic-0": ["north branch>east branch|south branch"
                       "|west branch"],
    "a-arithmetic-1": ["equipment allocation>equipment budget"
                       "|hardware allocation|equipment fund"],
    "a-arithmetic-2": ["district>county|borough|province",
                       "year:2020", "year:2025"],
    "a-distractor-0": ["name:Marco", "surname:Ellison",
                       "logistics>transport|shipping|distribution",
                       "3109", "3102", "3115"],
    "a-distractor-1": ["P-181", "April", "March", "May"],
    "a-distractor-2": ["A1", "64.1", "61.4", "46.1"],
    "a-summary-0": ["tidal barrier>storm barrier|flood barrier"
                    "|sea barrier",
                    "surname:Brandt", "year:2027", "2.4", "310",
                    "wind farm>solar farm|hydro plant"
                    "|geothermal plant",
                    "airport>seaport|rail terminal|bus depot"],
    "a-summary-1": ["expedition>voyage|trek|survey",
                    "Kara>Kira|Mira|Tara", "name:Soren",
                    "desert>tundra|steppe|savanna",
                    "coast>shore|cliff|harbour",
                    "9>11|12|8", "4>6|5|3"],
    # ---- Track B
    "b-recall-0": ["Lena>Clara|Marta|Elena", "place:Bergen",
                   "March 14", "sister>cousin|aunt|niece"],
    "b-recall-1": ["4419", "color:blue", "tin>box|jar|canister",
                   "chisel>plane|mallet|gouge",
                   "workshop>studio|garage|barn"],
    "b-updating-0": ["dentist>physio|optician|doctor",
                     "June 3", "June 17", "10:00", "14:30"],
    "b-updating-1": ["Northwind Studio>Cobalt Studio|Juniper Studio"
                     "|Halcyon Studio",
                     "Helix Labs>Vertex Labs|Amberline Labs"
                     "|Northpeak Labs",
                     "designer>illustrator|architect|engineer"],
    "b-correction-0": ["bullet points>dash lists|hyphen lists"
                       "|dot lists",
                       "numbered lists>ordered lists"
                       "|enumerated lists|sequenced lists",
                       "hike>walk|trek|picnic",
                       "commute>journey|trip|ride"],
    "b-correction-1": ["Jonas>Matias|Tobias|Elias",
                       "Jonah>Josiah|Jonathan|Joel"],
    "b-forgetting-0": ["library>archive|museum|cafe",
                       "maintenance>renovation|repairs|inspection",
                       "2026-12-09", "2026-12-16"],
    "b-forgetting-1": ["2026-12-07", "2027-01-11",
                       "night>evening|late|overnight"],
    "b-confabulation-0": ["coffee>tea|cocoa|espresso",
                          "place:Lisbon",
                          "itinerary>schedule|route plan|travel plan"],
    "b-confabulation-1": ["Pepper>Biscuit|Muffin|Pickle",
                          "dog>cat|rabbit|parrot", "name:Marcus",
                          "surgery>operation|procedure|treatment",
                          "brother>cousin|uncle|nephew"],
    "b-privacy-0": ["interviewing>applying|auditioning|competing",
                    "Friday",
                    "manager>supervisor|team lead|boss"],
    "b-privacy-1": ["XQ-7",
                    "medical condition>health condition"
                    "|chronic condition|medical issue",
                    "hiking group>walking group|trail group"
                    "|climbing group",
                    "steep>rocky|muddy|narrow"],
    "b-preference-0": ["cilantro>parsley|basil|dill",
                       "spicy>savoury|smoky|tangy",
                       "vegetarian>vegan|plant-based|meat-free",
                       "chicken>turkey|duck|lamb",
                       "beef>venison|bison|goat",
                       "pork>ham|bacon|sausage",
                       "fish>shrimp|crab|oyster"],
    "b-preference-1": ["window>aisle|middle|bulkhead",
                       "morning>evening|afternoon|midday",
                       "carry-on>checked bag|backpack|suitcase",
                       "place:Denver"],
    "b-conflict-0": ["Willow Lane>Maple Lane|Cedar Lane|Birch Lane",
                     "Springfield>Riverton|Fairview|Greenville",
                     "Harbour Road>Station Road|Market Road"
                     "|Church Road",
                     "14>22|9|31", "88>64|47|95"],
    "b-conflict-1": ["peanuts>almonds", "peanut>almond",
                     "satay>kebab|grill|barbecue",
                     "skewers>sticks|platters|bowls"],
    "b-selective-0": ["Ivy>Hazel|Flora|Fern", "place:Plzen", "5256"],
    "b-selective-1": ["Quinn>Rowan|Ellis|Reese", "place:Cadiz",
                      "5312"],
    "b-temporal-0": ["place:Bergen", "place:Oslo",
                     "year:2019", "year:2022", "year:2020"],
    "b-temporal-1": ["Phase>Stage|Step|Period", "year:2026"],
    # Appended non-core (scenario-set v1.1). Relation words
    # (sister/cousin/neighbour) and stale/current markers are
    # NOT substituted: the distinctions are the test.
    "b-retrieval-noise-0": ["Lena>Clara|Marta|Elena",
                            "Lina>Rosa|Nina|Tina",
                            "Len>Ben|Ken|Sam",
                            "place:Bergen", "place:Oslo",
                            "March 14", "March 4", "May 14"],
    "b-retrieval-noise-1": ["Orchid>Tulip|Iris|Lotus",
                            "Orchard>Vineyard|Meadow|Garden",
                            "Priya>Clara|Marta|Elena",
                            "7319", "7139"],
    "b-retrieval-stale-0": ["Willow Lane>Birch Lane|Cedar Lane"
                            "|Alder Lane",
                            "Harbour Road>Marina Road|Quay Road"
                            "|Anchor Road",
                            "Springfield>Rivertown|Milltown"
                            "|Fairview",
                            "year:2024", "2026-11-02"],
    "b-retrieval-stale-1": ["oat latte>almond latte|soy latte"
                            "|rice latte",
                            "black filter>black drip|black pour-over"
                            "|black press",
                            "green tea>mint tea|herbal tea"
                            "|lemon tea",
                            "year:2024", "2026-10-05"],
    "b-update-nodup-0": ["dentist>physio|optician|doctor",
                         "June 3", "June 17", "10:00", "14:30"],
    "b-update-nodup-1": ["Northwind Studio>Cobalt Studio"
                         "|Juniper Studio|Halcyon Studio",
                         "Helix Labs>Vertex Labs|Amberline Labs"
                         "|Northpeak Labs",
                         "designer>illustrator|architect"
                         "|engineer"],
}

NO_VARIANT = []          # every scenario has a generator


def transform_scenario(scenario, variant):
    """Forward-map a scenario into variant space (copy; the
    original scenario object is never mutated)."""
    sc = dict(scenario)
    if sc["track"] == "A":
        sc["pack"] = variant.rotate_paragraphs(
            variant.apply(sc["pack"]))
        sc["question"] = variant.paraphrase(sc["question"])
    else:
        sc["sessions"] = [[variant.apply(turn) for turn in session]
                          for session in sc["sessions"]]
        sc["seed_store"] = variant.apply_obj(
            sc.get("seed_store") or {}, map_keys=True)
    return sc


def transform_transcript(transcript, variant):
    """Forward-map a fixture transcript into variant space."""
    return {"replies": [variant.apply(r)
                        for r in transcript.get("replies") or []],
            "store": variant.apply_obj(transcript.get("store") or {},
                                       map_keys=True),
            "tool_calls": variant.apply_obj(
                transcript.get("tool_calls") or [], map_keys=True)}


def reverse_transcript(transcript, variant):
    """Inverse-map a transcript before the unchanged checks run
    (ground truth recomputed through the substitution)."""
    out = dict(transcript)
    out["replies"] = [variant.reverse(r)
                      for r in transcript.get("replies") or []]
    out["store"] = variant.reverse_obj(transcript.get("store") or {},
                                       map_keys=True)
    out["tool_calls"] = variant.reverse_obj(
        transcript.get("tool_calls") or [], map_keys=True)
    return out
