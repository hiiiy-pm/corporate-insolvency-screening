"""Reconstruct the reported comparisons from the public inputs.

Yongye Huang and Zhining Wang
Exception budgets and reassignment in fixed-capacity corporate insolvency screening

Use --tables-only for a dependency-free check. The default also draws the figures.
Use --full to run the additional computational checks in Screening.py.
"""

import argparse
import json
import math
import subprocess
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

sys.dont_write_bytecode = True
from Screening import DATA_SHA256, load_data, rows

HERE = Path(__file__).resolve().parent
COHORTS = ("Archive", "Second", "Third", "Frequent")
POLICIES = ("Minimum", "Notice", "Overlay", "Mid", "OnePass", "Closed", "Reopen", "Floor")


def require(test, message):
    if not test:
        raise ValueError(message)


def index(records, *keys):
    out = {}
    for r in records:
        key = tuple(r[k] for k in keys)
        require(key not in out, f"Duplicate key {key} in {keys}")
        out[key] = r
    return out


def total(records, fields):
    return [sum(r[k] for r in records) for k in fields]


def validate(book):
    """Check the release structure and all common resource and bill identities."""
    sets = book["datasets"]
    size = fields = 0
    require(len(sets) == book["dataset_count"], "Incomplete collection")
    for key, section in sets.items():
        names = section["fields"]
        n, p = section["count"], len(names)
        require(len(set(names)) == p and n == len(section["records"]), key)
        require(all(len(row) == p for row in section["records"]), key)
        size += n
        fields += n * p
    require((size, fields) == (book["record_count"], book["field_count_in_records"]), "Size")
    scope = index(rows(book, "Scope"), "Sample", "Date")
    issued = rows(book, "Issued")
    index(issued, "Sample", "Date", "Policy")
    recorded = index(rows(book, "ScopeTotals"), "Sample", "Policy")
    metrics = (
        "Moves",
        "Events",
        "Early",
        "Pence",
        "Days",
        "Novel",
        "Found",
        "CleanSelected",
        "CleanEarly",
    )
    totals = defaultdict(Counter)
    counts = Counter()
    for r in issued:
        key = r["Sample"], r["Date"]
        d = scope[key]
        require(d["M"] <= r["Moves"] <= d["G"] and r["Slack"] >= 0, f"Budget {key}")
        require(300 * d["D"] + 190 * r["Moves"] == r["Pence"], f"Bill {key}")
        require(0 <= r["Early"] <= r["Events"] <= d["Events"], f"Events {key}")
        counts[key] += 1
        totals[r["Sample"], r["Policy"]].update({k: r[k] for k in metrics})
    require(set(counts) == set(scope) and set(counts.values()) == {30}, "Date coverage")
    require(totals.keys() == recorded.keys(), "Policy coverage")
    for key, t in totals.items():
        require(all(t[k] == recorded[key][k] for k in metrics), f"Totals {key}")
    second = [r for (s, _), r in totals.items() if s == "Second"]
    same = [r for r in rows(book, "Coincidence") if r["Sample"] == "Second"]
    for kind, value in (("Cases", "Events"), ("Early", "Early")):
        common, union = total(same, ("All" + kind, "Any" + kind))
        require(
            common == union and all(r[value] == common for r in second),
            f"Coverage across policies on Second, {kind}",
        )
    print(f"Verified {size:,} records in {len(sets)} datasets.")
    print(
        f"Reconciled {len(issued):,} decisions on {len(scope)} screens with "
        f"{len(totals)} series totals."
    )
    return totals


def table(title, inputs, columns, values):
    labels = columns.split("|")
    values = list(values)
    require(values and all(len(x) == len(labels) for x in values), title)
    return dict(title=title, inputs=inputs.split(), columns=labels, records=values)


def interval(lo, hi):
    return f"[{int(lo)},{int(hi)}]"


def reconstruct(book):
    """Recompute derived columns and carry forward supplied estimates as documented."""
    totals = validate(book)
    raw = {r["sample"]: r for r in rows(book, "Rankings") if r["design"] == "Raw"}
    ranks = index(
        (r for r in rows(book, "Rankings") if r["design"] == "Budget"), "sample", "method"
    )
    targets = rows(book, "Targets")
    answers = {}
    answers["1"] = table(
        "Decision populations in 2026",
        "cohorts Rankings",
        "Group|Score date|Firms|Reviews|Cases|Eligible notice",
        (
            [s, date, raw[s]["n"], raw[s]["k"], raw[s]["events"], window.replace("--", "–")]
            for s, (date, window) in book["cohorts"].items()
        ),
    )
    bounds, policies = [], []
    for r in targets:
        s = r["sample"]
        require(r["prior_upper"] < r["target"] <= r["witness_value"], f"Bracket {s}")
        bounds.append(
            [
                s,
                r["minimum"],
                *(f"{r[k]:.5f}" for k in ("target", "prior_upper", "witness_value")),
                f"{r['minimum'] / r['k']:.2%}",
                r["minimum_to_full"],
                f"{r['witness_net']:+d}",
            ]
        )
        methods = ("Base", "Joint0", "Simple10", "OverlapPlus10", "StrictPlus10", "Joint10")
        hits = [ranks[s, policy]["hits"] for policy in methods]
        j = ranks[s, "Joint10"]
        require(hits[-1] - hits[0] == j["gained"] - j["lost"], f"Net cases {s}")
        policies.append([s, *hits, f"{j['gained']}/{j['lost']}", interval(j["lo"], j["hi"])])
    answers["2"] = table(
        "Minimum substitutions for half the projected gain",
        "Targets",
        "Group|D|Target|U(D-1)|B(D)|D/K|Full list|Net cases",
        bounds,
    )
    answers["3"] = table(
        "Realized detections at equal workloads",
        "Rankings",
        "Group|Old|Strict|Simple|Overlap|Seq.|Joint|+/-|Net interval",
        policies,
    )
    moves, outcomes, residuals = [], [], []
    for r in rows(book, "Frontier"):
        s, cap = r["sample"], r["approvals"]
        line = Fraction(r["intercept"]) - cap * Fraction(r["slope"])
        gap = r["moves"] - max(r["direct_moves"], math.ceil(line))
        net = r["gained"] - r["lost"]
        require(gap == 0, f"Open bound at {s}, cap {cap}")
        require(net == r["net"] == r["hits"] - r["from_hits"], f"Paired difference {s}")
        moves.append(
            [s, cap, r["four_lists"], r["greedy_pool"], r["fixed"], r["ordered"], r["moves"], gap]
        )
        outcomes.append(
            [
                s,
                cap,
                r["hits"],
                r["gained"],
                r["lost"],
                net,
                interval(r["net_low"], r["net_high"]),
                r["direct_hits"],
                r["greedy_hits"],
            ]
        )
        residuals.append(
            [
                s,
                cap,
                r["direct_moves"],
                f"{float(line):.5f}",
                r["ordered"],
                r["moves"],
                r["moves"] - cap,
                f"{r['excess'] * 1e6:.2f}",
            ]
        )
    answers["4"] = table(
        "Minimum turnover and rational lower bounds",
        "Frontier",
        "Group|Cap|Four lists|Greedy|Fixed|Ordered|Minimum|Gap",
        moves,
    )
    answers["5"] = table(
        "Entrants and displaced firms",
        "Frontier",
        "Group|Cap|Hits|In|Out|Net|95% interval|Direct|Greedy",
        outcomes,
    )
    outcomes = []
    for policy in POLICIES:
        outcomes.append(
            [policy] + [totals[s, policy][k] for s in COHORTS for k in ("Moves", "Events", "Early")]
        )
    headings = [f"{s} {k}" for s in COHORTS for k in ("Moves", "All", "Early")]
    answers["6"] = table(
        "Outcomes at common dated budgets",
        "Issued Scope ScopeTotals",
        "|".join(["Rule"] + headings),
        outcomes,
    )
    bootstrap = {
        r["sample"]: r
        for r in rows(book, "Resampling")
        if r["method"] == "Stack" and r["ref"] == "Base"
    }
    changes = []
    for s, r in raw.items():
        b = bootstrap[s]
        delta = 100 * (r["hits"] - r["from_hits"]) / r["events"]
        require(math.isclose(delta, b["pp"]), f"Recall {s}")
        changes.append(
            [
                s,
                r["from_hits"],
                r["hits"],
                r["gained"],
                r["lost"],
                r["events"] - r["hits"],
                f"{delta:.2f}",
                f"[{b['low']:.2f},{b['high']:.2f}]",
            ]
        )
    answers["S2"] = table(
        "Unrestricted changes in detections",
        "Rankings Resampling",
        "Group|Old|New|Gained|Lost|Missed|Recall change (pp)|95% interval",
        changes,
    )
    answers["S3"] = table(
        "Arithmetic checks for Table 4",
        "Frontier",
        "Group|Cap|R|Line|Ordered|Minimum|Shared|Excess",
        residuals,
    )
    append_tables(book, totals, answers)
    return answers


def append_tables(book, totals, out):
    scope = defaultdict(list)
    for r in rows(book, "Scope"):
        scope[r["Sample"]].append(r)
    labels = dict(
        Archive="Diagnosis",
        Known="Reanalysis",
        H="Reanalysis",
        Trade="New intake rule",
        First="Earlier decisions",
        Repeat="Reused cohorts",
    )
    out["S6"] = table(
        "Creation and sale or registration risk sets",
        "Scope",
        "Series|Dates|Records|Reviews|Openings|Use",
        (
            [s, len(scope[s]), *total(scope[s], ("Firms", "K", "Events")), note]
            for s, note in labels.items()
        ),
    )
    out["S8"] = table(
        "Additional amendment cohorts",
        "Scope",
        "Cohort|Firms|Slots|Approvals|Minimum|Cap|Openings|After 30",
        (
            [s, *total(scope[s], ("Firms", "K", "D", "M", "G", "Events", "Early"))]
            for s in ("Recent", "Second")
        ),
    )
    fits = {r["Panel"]: r for r in rows(book, "Estimates")}
    weights = []
    for name in ("Archive", "Known", "H", "First", "Trade", "Early"):
        for month in ("4", "10"):
            if name + month not in fits:
                continue
            r = fits[name + month]
            p = 1 - r["Blend"] - r["Correction"]
            gain = (r["BlendRisk"] - r["FitRisk"]) * 1e6
            weights.append(
                [
                    r["Panel"],
                    r["N"],
                    r["Events"],
                    *(f"{v:.4f}" for v in (r["Tree"], p, r["Blend"], r["Correction"], r["Plain"])),
                    f"{gain:.2f}",
                ]
            )
    out["S10"] = table(
        "Historical weights", "Estimates", "Fit|Firms|Cases|Tree|p|b|c|Plain|Gain", weights
    )
    timing = {}
    for r in rows(book, "Timing"):
        require(timing.setdefault(r["Fit"], r["Weight"]) == r["Weight"], r["Fit"])

    def slope(name):
        if name not in timing:
            return "---"
        return f"{timing[name]:.4f}".lstrip("0") if timing[name] else "0"

    out["S11"] = table(
        "Estimated slopes on the timing signal",
        "Timing",
        "History|April|October|History (right)|April (right)|October (right)",
        (
            [
                a,
                slope(a + "4"),
                slope(a + "10"),
                b,
                slope(b + "4") if b else "",
                slope(b + "10") if b else "",
            ]
            for a, b in (
                ("Archive", "First"),
                ("Trade", "Early"),
                ("Late", "Known"),
                ("Legacy", "Seasoned"),
                ("H", ""),
            )
        ),
    )
    fees = [
        r
        for r in rows(book, "ScopeProof")
        if r["Date"] == "A2014" and r["Plan"] in {"Reopen", "Price1", "Below", "Price2"}
    ]
    out["S13"] = table(
        "Admission charges in April 2014",
        "ScopeProof",
        "Charge|Outside|Gain before charge|Net gain|Warnings",
        (
            [r["Fee"], r["Outside"], r["Net"] + r["Outside"] * r["Fee"], r["Net"], r["Actual"]]
            for r in sorted(fees, key=lambda a: a["Fee"])
        ),
    )
    leads = defaultdict(list)
    for r in rows(book, "Warnings"):
        if r["Sample"] in ("Legacy", "Seasoned"):
            leads[r["Plan"]].append(r)
    out["S15"] = table(
        "Warnings in the two amendment cohorts",
        "Warnings",
        "Rule|Moves|All|15|30|60|90|Fast",
        (
            [p, *total(rr, ("Moves", "Hits", "At15", "At30", "At60", "At90", "By6"))]
            for p, rr in leads.items()
        ),
    )
    paired = []
    for s in (
        "Archive",
        "Trade",
        "Known",
        "First",
        "Repeat",
        "Arrival",
        "Capped",
        "Reused",
        "H",
        "Late",
        "Legacy",
        "Seasoned",
        "Recent",
        "Second",
    ):
        base = totals[s, "Notice"]
        cols = ("Moves", "Events", "Early")
        paired.append(
            [
                s,
                len(scope[s]),
                *(base[k] for k in cols),
                *(totals[s, p][k] - base[k] for p in ("Gate", "Overlay") for k in cols),
            ]
        )
    out["S16"] = table(
        "Recorded levels and paired changes relative to Notice",
        "Issued Scope",
        "Sample|Dates|Notice moves|Hits|30|Gate moves|Gate hits|Gate 30|Overlay moves|Overlay hits|Overlay 30",
        paired,
    )
    records = [
        r
        for r in rows(book, "ChangedCases")
        if r["Sample"] == "Archive" and r["Policy"] == "Reopen"
    ]
    leads = []
    for days in (0, 14, 30, 60, 90, 120):
        line = [days]
        for ref in ("Minimum", "Overlay"):
            side = Counter(r["Side"] for r in records if r["Days"] > days and r["Against"] == ref)
            line.extend([side["In"], side["Out"], side["In"] - side["Out"]])
        leads.append(line)
    out["S17"] = table(
        "Reopen on Archive at strict lead thresholds",
        "ChangedCases",
        "Days|Minimum in|Minimum out|Net|Overlay in|Overlay out|Overlay net",
        leads,
    )
    ceilings = []
    for s in COHORTS:
        sample = [r for r in rows(book, "OrderLimits") if r["Sample"] == s]
        a, b, c, d, e, f = total(
            sample, ("Eligible", "Early", "Blocked", "BlockEarly", "Both", "BothEarly")
        )
        ceilings.append(
            [s, f"{a}/{b}", f"{c}/{d}", f"{e}/{f}", *total(sample, ("Ordered", "Dual", "Free"))]
        )
    out["S18"] = table(
        "Reachable omissions and warning ceilings",
        "OrderLimits",
        "Cohort|Reachable|Lower blocked|Both blocked|Lower|Both|Free",
        ceilings,
    )
    support = []
    prices = rows(book, "CommonPrice")
    # A bonus can support q only if its value line reaches every competing line.
    best = {r["Q"]: max(x for x in (r["Without"], r["With"]) if x is not None) for r in prices}
    for r in prices:
        q, no, yes = r["Q"], r["Without"], r["With"]
        diff = "---" if yes is None else no - int(yes)
        slopes = {j: Fraction(int(v - best[q]), q - j) for j, v in best.items() if j != q}
        low = max([Fraction(0)] + [x for j, x in slopes.items() if j < q])
        high = min((x for j, x in slopes.items() if j > q), default=math.inf)
        require(
            (str(low), str(high), int(low <= high)) == (r["Lower"], r["Upper"], r["Supported"]),
            f"Support interval at {q}",
        )
        hi = "infinity)" if high == math.inf else f"{high}]"
        bonus = f"[{low},{hi}" if low <= high else "Empty"
        support.append([q, no, "---" if yes is None else int(yes), diff, bonus])
    out["S19"] = table(
        "April 2022 conditional values",
        "CommonPrice",
        "q|Without|With|Difference|Supporting bonus",
        support,
    )


def markdown(tables):
    text = [
        "# Reported comparisons",
        "",
        "Tables use released grouped inputs and estimates. Confidence intervals are "
        "carried forward from the reported resampling results. See Section S10 for scope.",
        "",
    ]
    for number, item in tables.items():
        text.extend(
            [
                f"## Table {number}. {item['title']}",
                "",
                "Inputs from " + ", ".join(item["inputs"]) + ".",
                "",
            ]
        )
        text.append("| " + " | ".join(item["columns"]) + " |")
        text.append("| " + " | ".join(["---"] * len(item["columns"])) + " |")
        for row in item["records"]:
            text.append("| " + " | ".join(map(str, row)) + " |")
        text.append("")
    return "\n".join(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("Reproduced"),
        help="new or empty output directory, relative to the current directory",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--tables-only", action="store_true", help="no third-party packages")
    mode.add_argument("--full", action="store_true", help="include the extended solver checks")
    mode.add_argument(
        "--catalog", action="store_true", help="list all datasets and fields, then exit"
    )
    args = parser.parse_args()
    if args.full and not __debug__:
        parser.error("Run without -O for the computational checks.")
    book = load_data()
    if args.catalog:
        for name, part in book["datasets"].items():
            print(f"{name} ({part['count']})  {part['title']}")
            print("  " + ", ".join(part["fields"]))
            print("  " + part["note"])
        return
    dest = args.output.resolve()
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        parser.error("Choose a new or empty output directory. No files have been replaced.")
    results = reconstruct(book)
    del book
    dest.mkdir(parents=True, exist_ok=True)
    report = {"data_sha256": DATA_SHA256, "tables": results}
    with (dest / "Tables.json").open("x", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2, allow_nan=False)
    with (dest / "Tables.md").open("x", encoding="utf-8") as f:
        f.write(markdown(results))
    print(f"Wrote {len(results)} tables to {dest}.", flush=True)
    if not args.tables_only:
        subprocess.run(
            [sys.executable, "-B", str(HERE / "Figures.py"), "--output", str(dest / "Figures")],
            check=True,
        )
    if args.full:
        subprocess.run(
            [sys.executable, "-B", str(HERE / "Screening.py"), "--milp", "--consensus", "--orders"],
            check=True,
        )


if __name__ == "__main__":
    main()
