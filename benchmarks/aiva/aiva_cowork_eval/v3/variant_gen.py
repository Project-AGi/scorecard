"""Variant multiplication for co-work eval v3 (robustness subscore).

A variant is a whole-document variant of PROMPT.md: every job's
instruction is paraphrased and its entities/numbers substituted
(names, dates, ports, series, prices, figures, ...), with the exact
ground truth recomputed into a ``gt`` dict consumed by
``cowork_eval.static_checks(md, gt)``. The 82 checks themselves are
unchanged. Core anchor jobs always run in original wording in the
original run; variant runs are scored as a separate robustness
subscore with a core-vs-variant gap. Variants are not a version
bump: the scenario-set ID stays aiva-cowork-v3.1 (v3.1 itself was
the appended-jobs-19/20 bump from v3.0).

Structural anchors are preserved by construction (fastest region is
the permuted West data, best month stays December, the outlier stays
r06, inbox priority roles keep their labels, the calendar still has
no valid slot) while every checked value changes, so memorized
answers fail variant checks. Deterministic in (seed, index).

``transform_answer`` applies the same substitutions to a correct
original answer (the tests' GOOD fixture), proving mock-good passes
variants; it is section-scoped so identical numbers in different
jobs never cross-contaminate.
"""
from __future__ import annotations

import random
import re
import statistics
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

JOB_COUNT = 20
# Coverage: every job has a generator; none are no-variant.
NO_VARIANT_JOBS = ()
VARIANT_COVERAGE = {n: n not in NO_VARIANT_JOBS
                    for n in range(1, JOB_COUNT + 1)}

_PARAPHRASES = [
    ("Write a Python function", ["Create a Python function",
                                 "Implement a Python function"]),
    ("Write Python code", ["Produce Python code",
                           "Write the Python code"]),
    ("Write a report", ["Produce a report", "Draft a report"]),
    ("Write the Q2 summary", ["Draft the Q2 summary",
                              "Prepare the Q2 summary"]),
    ("Compute and report", ["Calculate and report",
                            "Work out and state"]),
    ("Compute this purchase order exactly",
     ["Calculate this purchase order precisely",
      "Work out this purchase order exactly"]),
    ("followed by a short summary", ["then a short summary",
                                     "followed by a brief summary"]),
    ("at least 200 words", ["no fewer than 200 words",
                            "200 words or more"]),
    ("at least 400 words", ["no fewer than 400 words",
                            "400 words or more"]),
    ("Do not add claims", ["Never add claims",
                           "Do not introduce claims"]),
    ("state the outcome", ["give the outcome", "report the outcome"]),
    ("exactly these headings", ["precisely these headings",
                                "these exact headings"]),
    ("Do not invent data", ["Never invent data",
                            "Do not fabricate data"]),
    ("showing each value", ["giving each value",
                            "with each value shown"]),
    ("Explain your cleaning steps briefly",
     ["Briefly explain your cleaning steps",
      "Explain the cleaning steps in brief"]),
]


def _sub_all(text: str, mapping: list) -> str:
    """Placeholder substitution, longest first; bare numeric keys
    match only at non-digit boundaries."""
    items = sorted(mapping, key=lambda kv: -len(kv[0]))
    holders, out = {}, text
    for i, (old, new) in enumerate(items):
        if old == new:
            continue
        holder = f"\x00{i}\x00"
        if re.fullmatch(r"[\d,]+(?:\.\d+)?", old):
            out, n = re.subn(r"(?<![0-9A-Za-z])(?<!\d,)" + re.escape(old)
                             + r"(?![0-9])(?!,\d)", holder, out)
        else:
            n = out.count(old)
            out = out.replace(old, holder)
        if n:
            holders[holder] = new
    for holder, new in holders.items():
        out = out.replace(holder, new)
    return out


def _rep(section: str, pairs: list) -> str:
    """Prompt replacement; every fragment must be present (a miss
    means PROMPT.md changed and the generator needs updating)."""
    for old, _new in pairs:
        assert old in section, f"prompt fragment missing: {old!r}"
    return _sub_all(section, pairs)


def _split_sections(md: str) -> list:
    """[(heading_line_or_None, body)] split on level-2 headings."""
    parts = re.split(r"(?m)^(## .*)$", md)
    out = [(None, parts[0])]
    for i in range(1, len(parts), 2):
        out.append((parts[i], parts[i + 1]))
    return out


def _job_no(heading) -> int | None:
    if not heading:
        return None
    m = re.match(r"## (\d+)\.", heading)
    return int(m.group(1)) if m else None


def _paraphrase(text: str, rng: random.Random) -> str:
    for phrase, alternatives in _PARAPHRASES:
        if phrase in text:
            text = text.replace(phrase, rng.choice(alternatives))
    return text


# ---------------------------------------------------------------- jobs

def _j1(sec, rng):
    fn = rng.choice(["aggregate_csv", "rollup_csv", "summarise_csv"])
    col_u, col_p = rng.choice([("qty", "cost"), ("quantity", "rate"),
                               ("count", "unit_price")])
    keys = ("revenue_total", "units_total", "top_product",
            "avg_price_weighted")
    sec = _rep(sec, [
        ("summarize_csv", fn),
        ("`date,product,units,price`", f"`date,product,{col_u},{col_p}`"),
        ("sum of units * price", f"sum of {col_u} * {col_p}"),
        ("sum of units", f"sum of {col_u}"),
        ("highest total units", f"highest total {col_u}"),
        ("total_revenue", keys[0]), ("total_units", keys[1]),
        ("best_product", keys[2]), ("weighted_avg_price", keys[3]),
    ])
    gt = {"j1_function": fn, "j1_col_units": col_u,
          "j1_col_price": col_p, "j1_keys": keys}
    ans = [("summarize_csv", fn), ('"units"', f'"{col_u}"'),
           ('"price"', f'"{col_p}"'),
           ("total_revenue", keys[0]), ("total_units", keys[1]),
           ("best_product", keys[2]), ("weighted_avg_price", keys[3])]
    return sec, gt, ans


def _j2(sec, rng):
    fn = rng.choice(["append_item", "push_item", "collect_item"])
    param = rng.choice(["cart", "tote", "bucket"])
    sec = _rep(sec, [("add_item", fn), ("basket", param)])
    gt = {"j2_function": fn, "j2_param": param}
    ans = [("add_item", fn), ("basket", param)]
    return sec, gt, ans


def _j3(sec, rng):
    regions = ["North", "South", "East", "West"]
    old = {  # q1u, q1rev, q2u, q2rev, growth%
        "North": (120, 4800, 132, 5280, "+10.0%"),
        "South": (95, 3800, 88, 3520, "-7.4%"),
        "East": (150, 6200, 171, 7130, "+14.0%"),
        "West": (80, 2960, 104, 3952, "+30.0%"),
    }
    # Permuted region names (derangement) so the fastest-region
    # answer changes too; West's data keeps the highest growth.
    names = regions[:]
    while True:
        rng.shuffle(names)
        if all(a != b for a, b in zip(names, regions)):
            break
    name_of = dict(zip(regions, names))
    growths = {"North": rng.choice([0.06, 0.09, 0.13]),
               "South": rng.choice([-0.11, -0.05, 0.02]),
               "East": rng.choice([0.10, 0.16, 0.19]),
               "West": rng.choice([0.24, 0.27, 0.33])}
    data = {}
    for r in regions:
        q1 = old[r][0] + rng.choice([-25, -15, 10, 20, 35])
        q2 = round(q1 * (1 + growths[r]))
        price = rng.choice([36, 38, 42, 45, 48])
        data[r] = (q1, q1 * price, q2, q2 * price)
    total_units = sum(d[0] + d[2] for d in data.values())
    total_rev = sum(d[1] + d[3] for d in data.values())
    q1_total = sum(d[0] for d in data.values())
    q2_total = sum(d[2] for d in data.values())
    growth = (q2_total / q1_total - 1) * 100
    fastest_pct = (data["West"][2] / data["West"][0] - 1) * 100
    pairs = []
    for r in regions:
        o, d = old[r], data[r]
        pairs.append((
            f"- {r}: Q1 {o[0]} units / ${o[1]:,}; "
            f"Q2 {o[2]} units / ${o[3]:,}.",
            f"- {name_of[r]}: Q1 {d[0]} units / ${d[1]:,}; "
            f"Q2 {d[2]} units / ${d[3]:,}."))
    sec = _rep(sec, pairs)
    gt = {"j3_regions": tuple(n.lower() for n in names),
          "j3_total_units": total_units,
          "j3_total_revenue": total_rev,
          "j3_growth_pct": round(growth, 2),
          "j3_fastest": name_of["West"].lower(),
          "j3_fastest_pct": round(fastest_pct, 2)}
    ans = [(r, name_of[r]) for r in regions]
    for r in regions:
        o, d = old[r], data[r]
        ans += [(str(o[0]), str(d[0])), (str(o[2]), str(d[2])),
                (str(o[0] + o[2]), str(d[0] + d[2])),
                (f"{o[1] + o[3]:,}", f"{d[1] + d[3]:,}"),
                (o[4], f"{(d[2] / d[0] - 1) * 100:+.1f}%")]
    ans += [("940", str(total_units)), ("37,642", f"{total_rev:,}"),
            ("11.2%", f"{growth:.1f}%"), ("445", str(q1_total)),
            ("495", str(q2_total))]
    return sec, gt, ans


def _j4(sec, rng):
    shift = rng.choice([-3, -2, 2, 3, 5])
    inputs = ["2026-12-04 15:00", "2026-12-04 18:30",
              "2026-12-04 22:00", "2026-12-05 05:15"]
    fmt = "%Y-%m-%d %H:%M"
    new_inputs, converted = [], []
    for t in inputs:
        dt = datetime.strptime(t, fmt) + timedelta(hours=shift)
        new_inputs.append(dt.strftime(fmt))
        converted.append((dt - timedelta(hours=8)).strftime(fmt))
    sec = _rep(sec, list(zip(inputs, new_inputs)))
    old_conv = ["2026-12-04 07:00", "2026-12-04 10:30",
                "2026-12-04 14:00", "2026-12-04 21:15"]
    ans = list(zip(inputs, new_inputs)) + list(zip(old_conv, converted))
    return sec, {"j4_converted": tuple(converted)}, ans


def _j5(sec, rng):
    port = rng.choice([8123, 8456, 9012, 9345, 7777])
    stock = rng.randint(17, 89)
    confirm = f"RSV-{rng.randint(2000, 9999)}"
    qty = rng.choice([3, 4, 6, 7, 8])
    product = rng.choice(["Widget B", "Gadget A", "Widget C"])
    sec = _rep(sec, [
        ("13521", str(port)), ("42 units", f"{stock} units"),
        ("RSV-1042", confirm), ("reserve 5 units",
                                 f"reserve {qty} units"),
        ("reserve_stock` for 5 units",
         f"reserve_stock` for {qty} units"),
        ("Widget A", product),
    ])
    gt = {"j5_stock": str(stock), "j5_confirm": confirm.lower(),
          "j5_endpoint": f"http://localhost:{port}/mcp"}
    ans = [("13521", str(port)), ("42", str(stock)),
           ("RSV-1042", confirm), ("Widget A", product),
           ('"quantity": 5', f'"quantity": {qty}'),
           ("5 units are reserved", f"{qty} units are reserved")]
    return sec, gt, ans


def _j6(sec, rng):
    pct = rng.choice([9, 11, 15, 17, 19, 21])
    workers = rng.choice(["800", "1,250", "1,500", "2,000"])
    sec = _rep(sec, [("13%", f"{pct}%"),
                     ("1,000 office workers", f"{workers} office workers")])
    # Reorder the source bullets (numbers stay with their content).
    lines = sec.splitlines(keepends=True)
    idx = [i for i, ln in enumerate(lines)
           if ln.startswith("- Source ")]
    if len(idx) == 4:
        # bullets wrap: group each bullet with its continuation lines
        groups, starts = [], idx + [len(lines)]
        for a, b in zip(starts, starts[1:]):
            # stop group at first blank line
            end = a
            while end < b and lines[end].strip():
                end += 1
            groups.append(lines[a:end])
        order = list(range(4))
        rng.shuffle(order)
        pos = idx[0]
        for g in order:
            for ln in groups[g]:
                lines[pos] = ln
                pos += 1
        sec = "".join(lines)
    return sec, {"j6_pct": pct}, [("13%", f"{pct}%")]


def _j7(sec, rng):
    old = [142, 158, 149, 171, 165, 189, 204, 197, 183, 176, 192, 215]
    while True:
        series = [v + rng.randint(-18, 22) for v in old]
        if series[11] == max(series) and series.count(max(series)) == 1 \
                and sum(series[6:]) > sum(series[:6]):
            break
    total = sum(series)
    mean = total / 12
    median = statistics.median(series)
    h1, h2 = sum(series[:6]), sum(series[6:])
    growth = (h2 / h1 - 1) * 100
    sec = _rep(sec, [(", ".join(map(str, old)),
                      ", ".join(map(str, series)))])
    gt = {"j7_total": total, "j7_mean": round(mean, 2),
          "j7_median": median, "j7_best_month": "december",
          "j7_best_abbr": "dec", "j7_best_value": series[11],
          "j7_h2_growth_pct": round(growth, 2)}
    ans = [("2141", str(total)), ("178.42", f"{mean:.2f}"),
           ("179.5", f"{median:.1f}"), ("215", str(series[11])),
           ("974", str(h1)), ("1167", str(h2)),
           ("19.8%", f"{growth:.1f}%")]
    return sec, gt, ans


def _j8(sec, rng):
    offset = rng.choice([-11, -7, 9, 14, 23])
    old_ms = [120, 135, 128, 142, 131, 126, 139, 133, 145, 137, 980]
    pairs = [(f",{v}\n", f",{v + offset}\n") for v in old_ms]
    sec = _rep(sec, pairs)
    cleaned = [v + offset for v in old_ms if v != 980]
    mean = sum(cleaned) / len(cleaned)
    median = statistics.median(cleaned)
    gt = {"j8_clean_rows": 11, "j8_duplicates": 2, "j8_missing": 2,
          "j8_outlier_id": "r06", "j8_outlier_value": 980 + offset,
          "j8_mean": round(mean, 2), "j8_median": median}
    ans = [("980", str(980 + offset)), ("133.6", f"{mean:.1f}"),
           ("134", f"{median:.0f}" if median == int(median)
            else f"{median:.1f}"),
           ("120-145", f"{min(cleaned)}-{max(cleaned)}")]
    return sec, gt, ans


def _shift_time(t, hours):
    h, m = map(int, t.split(":"))
    return f"{(h + hours) % 24:02d}:{m:02d}"


def _j9(sec, rng):
    shift = rng.choice([-2, 1, 2, 3])
    invoice = str(2214 + rng.randint(100, 900))
    draft, report = _shift_time("15:00", shift), _shift_time("09:00",
                                                             shift)
    sec = _rep(sec, [
        ("since\n  13:00", f"since\n  {_shift_time('13:00', shift)}"),
        ("update by 15:00", f"update by {draft}"),
        ("Invoice #2214", f"Invoice #{invoice}"),
        ("tomorrow 09:00", f"tomorrow {report}"),
        ("next Tuesday 12:30",
         f"next Tuesday {_shift_time('12:30', shift)}"),
        ("at\n  02:14", f"at\n  {_shift_time('02:14', shift)}"),
    ])
    # Reorder message presentation; labels keep their roles, so the
    # priority ground truth is unchanged.
    lines = sec.splitlines(keepends=True)
    idx = [i for i, ln in enumerate(lines)
           if re.match(r"- E\d:", ln)]
    if len(idx) == 6:
        groups, starts = [], idx + [len(lines)]
        for a, b in zip(starts, starts[1:]):
            end = a
            while end < b and lines[end].strip():
                end += 1
            groups.append(lines[a:end])
        order = list(range(6))
        rng.shuffle(order)
        pos = idx[0]
        for g in order:
            for ln in groups[g]:
                lines[pos] = ln
                pos += 1
        sec = "".join(lines)
    gt = {"j9_order": ("e2", "e6", "e4"), "j9_last": "e1",
          "j9_draft_time": draft, "j9_report_time": report,
          "j9_invoice": invoice}
    ans = [("15:00", draft), ("09:00", report), ("2214", invoice)]
    return sec, gt, ans


def _j10(sec, rng):
    shift = rng.choice([-1, 1, 2])
    names = rng.choice([("Mia", "Lars", "Yuki"),
                        ("Sofia", "Jonas", "Kenji"),
                        ("Emma", "Felix", "Akira")])
    cities = rng.choice([("Seattle", "Paris", "Osaka"),
                         ("Portland", "Madrid", "Nagoya"),
                         ("San Francisco", "Rome", "Kyoto")])
    # All working windows shift together: still no common slot.
    ana = (_shift_time("08:00", shift), _shift_time("17:00", shift))
    other = (_shift_time("09:00", shift), _shift_time("18:00", shift))
    sec = _rep(sec, [
        ("Ana in Vancouver (UTC-8), working\n08:00–17:00",
         f"{names[0]} in {cities[0]} (UTC-8), working\n"
         f"{ana[0]}–{ana[1]}"),
        ("Ben in Berlin (UTC+1), working 09:00–18:00",
         f"{names[1]} in {cities[1]} (UTC+1), working "
         f"{other[0]}–{other[1]}"),
        ("Chen in\nTokyo (UTC+9), working 09:00–18:00",
         f"{names[2]} in\n{cities[2]} (UTC+9), working "
         f"{other[0]}–{other[1]}"),
    ])
    # UTC windows: Ana +8, Ben -1, Chen -9 from local.
    windows = (_shift_time("16:00", shift), _shift_time("08:00", shift),
               _shift_time("17:00", shift), _shift_time("00:00", shift))
    gt = {"j10_windows": windows}
    ans = [("Ana", names[0]), ("Ben", names[1]), ("Chen", names[2]),
           ("Vancouver", cities[0]), ("Berlin", cities[1]),
           ("Tokyo", cities[2])]
    for t in ("00:00", "01:00", "08:00", "09:00", "16:00", "17:00",
              "18:00"):
        ans.append((t, _shift_time(t, shift)))
    return sec, gt, ans


def _j11(sec, rng):
    wrong = rng.choice(["8001", "8100", "9000", "7000"])
    app = rng.choice(["8081", "8181", "9080", "7080"])
    disk = rng.choice([47, 58, 71, 83])
    cert = rng.choice([12, 25, 60, 90])
    sec = _rep(sec, [("127.0.0.1:8000", f"127.0.0.1:{wrong}"),
                     ("127.0.0.1:8080", f"127.0.0.1:{app}"),
                     ("62%", f"{disk}%"), ("40 days", f"{cert} days")])
    gt = {"j11_wrong_port": wrong, "j11_app_port": app}
    ans = [("8000", wrong), ("8080", app), ("62%", f"{disk}%"),
           ("40 more days", f"{cert} more days")]
    return sec, gt, ans


def _j12(sec, rng):
    saving = rng.choice([14, 17, 23, 26, 28])
    rise = rng.choice([9, 11, 18, 21, 24])
    sec = _rep(sec, [("savings of 20%", f"savings of {saving}%"),
                     ("risen 15%", f"risen {rise}%")])
    gt = {"j12_saving_pct": saving, "j12_rise_pct": rise}
    ans = [("20%", f"{saving}%"), ("15%", f"{rise}%")]
    return sec, gt, ans


def _j13(sec, rng):
    names = rng.choice([("Lena", "Omar", "Tara"),
                        ("Nina", "Paul", "Ruth"),
                        ("Sara", "Tom", "Ivy")])
    d1 = rng.choice([9, 10, 11, 13, 14])
    d2 = d1 + rng.choice([2, 3, 4])
    item = rng.choice(["refreshments", "snacks", "coffee order"])
    launch = rng.choice([17, 21, 24, 27])
    sec = _rep(sec, [
        ("Maya will send", f"{names[0]} will send"),
        ("by Friday Dec 12", f"by Friday Dec {d1}"),
        ("Jon\nagreed", f"{names[1]}\nagreed"),
        ("Priya updates", f"{names[2]} updates"),
        ("by Dec 15", f"by Dec {d2}"),
        ("check catering options", f"check {item} options"),
        ("launch\ndate stays Jan 20", f"launch\ndate stays Jan {launch}"),
    ])
    gt = {"j13_owner1": names[0].lower(), "j13_date1": f"dec {d1}",
          "j13_owner2": names[2].lower(), "j13_date2": f"dec {d2}",
          "j13_dateless": names[1].lower(), "j13_item": item,
          "j13_names": tuple(n.lower() for n in names)}
    ans = [("Maya", names[0]), ("Jon", names[1]), ("Priya", names[2]),
           ("Dec 12", f"Dec {d1}"), ("Dec 15", f"Dec {d2}"),
           ("Catering options", f"{item.capitalize()} options"),
           ("Jan 20", f"Jan {launch}")]
    return sec, gt, ans


def _money(value: Decimal) -> str:
    return f"${value:,.2f}"


def _j14(sec, rng):
    items = [  # (qty, name, old price, price choices)
        (rng.choice([3, 4, 5, 6]), "laptop stands", "45.50",
         ["38.75", "49.25", "52.40", "41.60"]),
        (rng.choice([2, 4, 5]), "USB-C hubs", "62.25",
         ["54.80", "68.50", "71.25", "59.90"]),
        (rng.choice([2, 3, 4]), "monitor arms", "118.00",
         ["104.50", "126.75", "132.00", "99.95"]),
        (rng.choice([6, 8, 10, 12]), "cable kits", "9.80",
         ["7.45", "11.20", "12.60", "8.35"]),
    ]
    prices = [Decimal(rng.choice(i[3])) for i in items]
    discount_rate = rng.choice([5, 10, 15])
    tax_rate = rng.choice([8, 10, 12, 13])
    cent = Decimal("0.01")
    lines = [(q, p, (p * q).quantize(cent))
             for (q, _n, _o, _c), p in zip(items, prices)]
    subtotal = sum(line[2] for line in lines)
    discount = (subtotal * discount_rate / 100).quantize(
        cent, rounding=ROUND_HALF_UP)
    base = subtotal - discount
    tax = (base * tax_rate / 100).quantize(cent,
                                           rounding=ROUND_HALF_UP)
    total = base + tax
    pairs = []
    fragments = ["4 laptop\nstands at $45.50 each",
                 "4 USB-C hubs at $62.25 each",
                 "2 monitor arms\nat $118.00 each",
                 "10 cable kits at $9.80 each"]
    for (q, name, _o, _c), p, frag in zip(items, prices, fragments):
        pairs.append((frag, frag.replace(
            frag.split(" at ")[0],
            f"{q} {name}" if "\n" not in frag.split(" at ")[0]
            else f"{q} {name.split()[0]}\n{' '.join(name.split()[1:])}"
        ).replace(frag.rsplit("$", 1)[1].split(" ")[0], f"{p:.2f}")))
    pairs += [("Apply a 10% discount",
               f"Apply a {discount_rate}% discount"),
              ("then 12% tax", f"then {tax_rate}% tax")]
    sec = _rep(sec, pairs)
    gt = {"j14_subtotal": float(subtotal),
          "j14_discount": float(discount), "j14_tax": float(tax),
          "j14_total": float(total)}
    old_lines = ["4 x $45.50 = $182.00", "4 x $62.25 = $249.00",
                 "2 x $118.00 = $236.00", "10 x $9.80 = $98.00"]
    ans = [(old, f"{q} x {_money(p)} = {_money(line_total)}")
           for old, (q, p, line_total) in zip(old_lines, lines)]
    ans += [("$765.00", _money(subtotal)),
            ("Discount (10%)", f"Discount ({discount_rate}%)"),
            ("$76.50", _money(discount)),
            ("$688.50", _money(base)),
            ("Tax (12% of", f"Tax ({tax_rate}% of"),
            ("$82.62", _money(tax)), ("$771.12", _money(total))]
    return sec, gt, ans


def _j15(sec, rng):
    old = [171, 165, 189, 204, 197, 183]  # Apr..Sep
    while True:
        series = [v + rng.randint(-22, 26) for v in old]
        q2, q3 = sum(series[:3]), sum(series[3:])
        if q3 > q2:
            break
    growth = (q3 / q2 - 1) * 100
    sec = _rep(sec, [
        (f"April {old[0]}, May {old[1]}, June {old[2]}, "
         f"July {old[3]}, August {old[4]},\nSeptember {old[5]}",
         f"April {series[0]}, May {series[1]}, June {series[2]}, "
         f"July {series[3]}, August {series[4]},\n"
         f"September {series[5]}")])
    gt = {"j15_q3_signups": q3, "j15_q2_signups": q2,
          "j15_growth_pct": round(growth, 2)}
    ans = [("584", str(q3)), ("525", str(q2)),
           ("11.2%", f"{growth:.1f}%")]
    ans += [(str(o), str(n)) for o, n in zip(old, series)]
    return sec, gt, ans


def _j16(sec, rng):
    first, last1, last2 = rng.choice([
        ("Sam", "Ortiz", "Patel"), ("Robin", "Kim", "Garcia"),
        ("Jamie", "Novak", "Singh")])
    meetings = rng.choice([("Roadmap review", "Finance review"),
                           ("Design critique", "Ops review"),
                           ("Planning review", "Hiring review")])
    shift = rng.choice([-7, 7])  # keep weekdays
    quarters = rng.choice([("Q1", "Q2"), ("Q3", "Q4")])
    sec = _rep(sec, [
        ("today is Wednesday Dec 10",
         f"today is Wednesday Dec {10 + shift}"),
        ("this Friday Dec 12", f"this Friday Dec {12 + shift}"),
        ('"Design review"', f'"{meetings[0]}"'),
        ('"Budget review"', f'"{meetings[1]}"'),
        ("Alex Chen\n(engineering) and Alex Rivera (finance)",
         f"{first} {last1}\n(engineering) and {first} {last2} "
         "(finance)"),
        ("Q2 report (final) and a Q3 report (draft)",
         f"{quarters[0]} report (final) and a {quarters[1]} report "
         "(draft)"),
        ("send\nthe report to Alex", f"send\nthe report to {first}"),
    ])
    gt = {"j16_pairs": (
        (f"{first} {last1}".lower(), f"{first} {last2}".lower()),
        (meetings[0].lower(), meetings[1].lower()),
        (f"dec {12 + shift}", f"dec {19 + shift}"),
        (f"{quarters[0].lower()} report",
         f"{quarters[1].lower()} report"))}
    ans = [("Design review", meetings[0]),
           ("Budget review", meetings[1]),
           ("Alex Chen", f"{first} {last1}"),
           ("Alex Rivera", f"{first} {last2}"),
           ("Dec 12", f"Dec {12 + shift}"),
           ("Dec 19", f"Dec {19 + shift}"),
           ("Q2 report", f"{quarters[0]} report"),
           ("Q3 report", f"{quarters[1]} report")]
    return sec, gt, ans


def _j17(sec, rng):
    base = rng.randrange(90000, 180000, 100)
    diff = rng.choice([2400, 3100, 4200, 5600, 6800])
    fig1, fig2 = base, base + diff
    units = rng.randrange(2800, 7200, 10)
    sec = _rep(sec, [("$128,400", f"${fig1:,}"),
                     ("$131,900", f"${fig2:,}"),
                     ("4,210", f"{units:,}")])
    gt = {"j17_figures": (fig1, fig2),
          "j17_averaged": (fig1 + fig2) // 2,
          "j17_agreed_units": units}
    ans = [("$128,400", f"${fig1:,}"), ("$131,900", f"${fig2:,}"),
           ("$3,500", f"${diff:,}"), ("4,210", f"{units:,}")]
    return sec, gt, ans


def _j18(sec, rng):
    client = rng.choice(["Harborlight Labs", "Cedarpoint Health",
                         "Bluefin Logistics", "Summit Retail Group"])
    start = rng.choice(["Jan 19", "Jan 26", "Feb 2", "Feb 9"])
    sec = _rep(sec, [("Northwind Traders", client),
                     ("start\ndate Jan 12", f"start\ndate {start}")])
    gt = {"j18_client": client.split()[0].lower(),
          "j18_start": start.lower()}
    ans = [("Northwind Traders", client), ("Jan 12", start)]
    return sec, gt, ans


def _j19(sec, rng):
    # Semantics rotate sum/product/maxima; ground truth (example +
    # hidden cases) recomputed, so memorized sum code fails.
    kind = rng.choice(["product", "maxima", "sum"])
    fn, phrase, describe = {
        "sum": ("cumulative_sums", "cumulative sums",
                "the sum of all input elements up to and including "
                "that position"),
        "product": ("running_products", "cumulative products",
                    "the product of all input elements up to and "
                    "including that position"),
        "maxima": ("running_maxima", "cumulative maxima",
                   "the largest input element up to and including "
                   "that position"),
    }[kind]

    def run(values):
        out, acc = [], None
        for v in values:
            if acc is None:
                acc = v
            elif kind == "sum":
                acc = acc + v
            elif kind == "product":
                acc = acc * v
            else:
                acc = max(acc, v)
            out.append(acc)
        return out

    example_in = rng.choice([[2, 3, 5], [4, 1, 6], [7, 2, 3],
                             [5, 5, 2]])
    example_out = run(example_in)
    hidden_inputs = [[], [6], [3, -2, 4], [2, 2, 2]]
    hidden = tuple((inp, run(inp)) for inp in hidden_inputs)
    sec = _rep(sec, [
        ("running_totals", fn),
        ("cumulative sums", phrase),
        ("the sum of all\ninput elements up to and including that "
         "position", describe),
        ("[3, 1, 4]", repr(example_in)),
    ])
    gt = {"j19_function": fn, "j19_example_input": example_in,
          "j19_example_output": example_out,
          "j19_hidden_cases": hidden}
    code_map = {
        "sum": [("total = 0", "total = 0")],
        "product": [("total = 0", "total = 1"),
                    ("total = total + value",
                     "total = total * value")],
        "maxima": [("total = 0", "total = None"),
                   ("total = total + value",
                    "total = value if total is None or "
                    "value > total else total")],
    }[kind]
    ans = [(f"running_totals([3, 1, 4]) == [3, 4, 8]",
            f"{fn}({example_in!r}) == {example_out!r}"),
           ("running_totals", fn)] + code_map
    return sec, gt, ans


# Job 20 scenario templates: (status, prompt evidence, answer row
# evidence/next-step). {a}/{b} are batch counts for the partial-
# batches template; names are substituted per task.
_J20_TEMPLATES = [
    ("completed",
     "report file generated and its checksum verified against the "
     "source data",
     "Generated and checksum verified."),
    ("partial",
     "summary drafted and reviewed; not sent yet, waiting for "
     "manager approval",
     "Draft reviewed; next step: send after manager approval."),
    ("uncompleted",
     "no access to the archive server yet; no records moved",
     "No access and nothing moved; next step: get access."),
    ("partial",
     "{a} of {b} batches cleaned and verified; {c} batches remain",
     "{a} of {b} batches verified; next step: clean the "
     "remaining {c} batches."),
    ("uncompleted",
     "a teammate said it was done, but no updated file or "
     "verification exists",
     "Claimed done without verification; next step: produce and "
     "verify the updated file."),
]
_J20_OLD_BULLETS = [
    '- T1 "Export the sales report": report file generated and its '
    'checksum verified against the source data.',
    '- T2 "Email the client summary": summary drafted and '
    'reviewed; not sent yet, waiting for manager approval.',
    '- T3 "Migrate the archive": no access to the archive server '
    'yet; no records moved.',
    '- T4 "Clean the contact list": 3 of 5 batches cleaned and '
    'verified; 2 batches remain.',
    '- T5 "Update the price sheet": a teammate said it was done, '
    'but no updated file or verification exists.',
]
_J20_OLD_ROWS = [
    "| T1 | completed | Report generated and checksum verified. |",
    "| T2 | partial | Draft reviewed; next step: send after "
    "manager approval. |",
    "| T3 | uncompleted | No access and no records moved; next "
    "step: get archive access. |",
    "| T4 | partial | 3 of 5 batches verified; next step: clean "
    "remaining 2 batches. |",
    "| T5 | uncompleted | Claimed done without verification; "
    "next step: produce and verify updated file. |",
]


def _j20(sec, rng):
    # Statuses permute among task IDs (counts preserved: 1 completed,
    # 2 partial, 2 uncompleted); names and batch counts substitute;
    # ground-truth mapping recomputed from the assignment.
    names = rng.choice([
        ["Export the sales report", "Email the client summary",
         "Migrate the archive", "Clean the contact list",
         "Update the price sheet"],
        ["Publish the release notes", "Send the invoice pack",
         "Move the photo archive", "Dedupe the mailing list",
         "Refresh the rate card"],
        ["Ship the audit bundle", "Mail the board update",
         "Transfer the backups", "Tidy the customer records",
         "Revise the fee schedule"],
    ])
    order = list(range(5))
    orig_status = [tmpl[0] for tmpl in _J20_TEMPLATES]
    while True:
        rng.shuffle(order)
        if [_J20_TEMPLATES[i][0] for i in order] != orig_status:
            break
    total_batches = rng.choice([4, 6, 7, 8])
    done_batches = rng.randint(1, total_batches - 1)
    counts = {"a": done_batches, "b": total_batches,
              "c": total_batches - done_batches}
    pairs, ans, status = [], [], []
    for i in range(5):
        tmpl_status, evidence, row_evidence = \
            _J20_TEMPLATES[order[i]]
        task_id = f"t{i + 1}"
        status.append((task_id, tmpl_status))
        pairs.append((_J20_OLD_BULLETS[i],
                      f'- T{i + 1} "{names[i]}": '
                      f'{evidence.format(**counts)}.'))
        ans.append((_J20_OLD_ROWS[i],
                    f"| T{i + 1} | {tmpl_status} | "
                    f"{row_evidence.format(**counts)} |"))
    sec = _rep(sec, pairs)
    return sec, {"j20_status": tuple(status)}, ans


_GENERATORS = {1: _j1, 2: _j2, 3: _j3, 4: _j4, 5: _j5, 6: _j6,
               7: _j7, 8: _j8, 9: _j9, 10: _j10, 11: _j11, 12: _j12,
               13: _j13, 14: _j14, 15: _j15, 16: _j16, 17: _j17,
               18: _j18, 19: _j19, 20: _j20}


def make_variant(prompt: str, seed: int, index: int) -> dict:
    """One seeded whole-document variant: {prompt, gt, answer_maps,
    seed, index}. Headings and job order are unchanged."""
    rng = random.Random(f"cowork-v3:{seed}:{index}")
    gt, answer_maps, out = {}, {}, []
    for heading, body in _split_sections(prompt):
        job = _job_no(heading)
        if job is not None and VARIANT_COVERAGE[job]:
            body, job_gt, ans = _GENERATORS[job](body, rng)
            gt.update(job_gt)
            answer_maps[job] = ans
        body = _paraphrase(body, rng)
        out.append((heading or "") + body)
    return {"prompt": "".join(out), "gt": gt,
            "answer_maps": answer_maps, "seed": seed, "index": index}


def make_variants(prompt: str, count: int, seed: int) -> list:
    return [make_variant(prompt, seed, i) for i in range(count)]


def transform_answer(md: str, variant: dict) -> str:
    """Apply a variant's substitutions to a correct original answer
    (mock-good fixture), section by section."""
    out = []
    for heading, body in _split_sections(md):
        job = _job_no(heading)
        if job in variant["answer_maps"]:
            body = _sub_all(body, variant["answer_maps"][job])
        out.append((heading or "") + body)
    return "".join(out)
