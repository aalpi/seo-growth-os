#!/usr/bin/env python3
"""Explain why clicks changed between two Search Console exports (period over period or year over year).

For every page, query or query+page in either period it reports clicks, impressions, CTR and position
for both periods and splits the click change exactly into:
  impression_effect = (impressions_now - impressions_before) x CTR_before
  ctr_effect        = (CTR_now - CTR_before) x impressions_now
  coverage_effect   = clicks of rows that exist in only one period (new or lost visibility)
The impression effect is observed, not a demand estimate: rankings, index coverage, SERP features and
anonymized rows move impressions too. The CTR curve models a position component. The remaining CTR
difference has no identified cause from these exports alone.
Each row is classified: new, gone, ranking loss, ranking gain, CTR loss at stable rank,
CTR gain at stable rank, impression loss at stable rank, impression gain at stable rank, or stable.

Outputs (in --out): compare_rows.csv, compare_classes.csv, summary.md

Examples:
  python gsc_compare.py --current last90.csv --previous prev90.csv --brand "acme" --out out/compare
  python gsc_compare.py --current 2026-q4.csv --previous 2025-q4.csv --dimension page --curve out/gsc/ctr_curve.json
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seo_common as sc  # noqa: E402

GUIDANCE = {
    "ranking loss": "Compare the page with the current top results (intent, depth, freshness), check technical "
                    "changes and internal links; see content-eeat.md section 7.",
    "CTR loss at stable rank": "Open the SERP: new AI Overview, ads, competitor rich results or a Google title "
                               "rewrite? See ctr-serp.md section 2.",
    "impression loss at stable rank": "Impressions fell while the average position held. Check export coverage, "
                                      "seasonality and SERP changes; call it lower demand only with independent "
                                      "evidence such as Trends or search volume.",
    "impression gain at stable rank": "Impressions rose while the average position held. Check export coverage "
                                      "and new SERP features; call it higher demand only with independent evidence.",
    "gone": "Check export completeness and filters, then inspect the URL and its canonical.",
    "new": "Check that both exports cover comparable rows before attributing new visibility.",
}


def load_period(path, args):
    records, mapping, description = sc.load_gsc(path, args.table, args.device, args.country)
    available = tuple(k for k in ("query", "page") if k in mapping)
    return records, available, description


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--current", required=True, help="Export for the recent period")
    ap.add_argument("--previous", required=True, help="Export for the comparison period")
    ap.add_argument("--dimension", choices=["auto", "page", "query", "query_page"], default="auto")
    ap.add_argument("--table", choices=["query", "page"], help="Table to read from multi-table zip or XLSX files")
    ap.add_argument("--brand", help="Regex for branded queries")
    ap.add_argument("--device")
    ap.add_argument("--country")
    ap.add_argument("--curve", help="ctr_curve.json from gsc_opportunities.py (default: built-in curve)")
    ap.add_argument("--min-impressions", type=int, default=50,
                    help="Rows need this many impressions in at least one period to be listed (default 50)")
    ap.add_argument("--pos-threshold", type=float, default=1.0,
                    help="Position change counted as a ranking move: max(this, 15%% of previous position)")
    ap.add_argument("--rel-threshold", type=float, default=0.2,
                    help="Relative change in CTR or impressions considered material (default 0.2)")
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--out", default="gsc-compare")
    args = ap.parse_args(argv)

    cur_records, cur_keys, cur_desc = load_period(args.current, args)
    prev_records, prev_keys, prev_desc = load_period(args.previous, args)
    common = tuple(k for k in ("query", "page") if k in cur_keys and k in prev_keys)
    if not common:
        raise SystemExit("The two exports share no query or page dimension.")
    keys = {"auto": common, "page": ("page",), "query": ("query",), "query_page": ("query", "page")}[args.dimension]
    if any(k not in common for k in keys):
        raise SystemExit(f"Dimension {keys} not available in both files (common: {common}).")

    curve = None
    if args.curve:
        curve = json.loads(Path(args.curve).read_text(encoding="utf-8")).get("expected_ctr")
    is_brand = sc.brand_matcher(args.brand)
    cur = {tuple(r[k] for k in keys): r for r in sc.aggregate(cur_records, keys)}
    prev = {tuple(r[k] for k in keys): r for r in sc.aggregate(prev_records, keys)}

    rows = []
    for key in set(cur) | set(prev):
        c, p = cur.get(key), prev.get(key)
        ic, ip = (c["impressions"] if c else 0), (p["impressions"] if p else 0)
        cc, cp = (c["clicks"] if c else 0), (p["clicks"] if p else 0)
        ctr_c, ctr_p = (cc / ic if ic else 0.0), (cp / ip if ip else 0.0)
        pos_c, pos_p = (c["position"] if c else None), (p["position"] if p else None)
        if ic and ip:
            impr_eff, ctr_eff, coverage = (ic - ip) * ctr_p, (ctr_c - ctr_p) * ic, 0.0
        else:
            impr_eff, ctr_eff, coverage = 0.0, 0.0, float(cc - cp)
        pos_part = 0.0
        if pos_c is not None and pos_p is not None and ic and ip:
            base = sc.ctr_for_position(pos_p, curve)
            if base > 0:
                pos_part = ctr_p * (sc.ctr_for_position(pos_c, curve) / base - 1) * ic
        row = dict(zip(keys, key))
        row.update({"clicks_now": cc, "clicks_before": cp, "clicks_change": cc - cp,
                    "impressions_now": ic, "impressions_before": ip, "ctr_now": ctr_c, "ctr_before": ctr_p,
                    "position_now": pos_c, "position_before": pos_p,
                    "position_change": (pos_c - pos_p) if pos_c is not None and pos_p is not None else None,
                    "impression_effect": impr_eff, "ctr_effect": ctr_eff, "coverage_effect": coverage,
                    "ctr_effect_from_position": pos_part,
                    "ctr_effect_residual": ctr_eff - pos_part,
                    "branded": "unknown"})
        if args.brand and row.get("query"):
            row["branded"] = "yes" if is_brand(row["query"]) else "no"
        row["class"] = classify(row, args.pos_threshold, args.rel_threshold)
        rows.append(row)

    listed = [r for r in rows if max(r["impressions_now"], r["impressions_before"]) >= args.min_impressions]
    listed.sort(key=lambda r: r["clicks_change"])
    total_change = sum(r["clicks_change"] for r in rows)
    total_impr = sum(r["impression_effect"] for r in rows)
    total_ctr = sum(r["ctr_effect"] for r in rows)
    total_pos = sum(r["ctr_effect_from_position"] for r in rows)
    total_cov = sum(r["coverage_effect"] for r in rows)
    clicks_now = sum(r["clicks_now"] for r in rows)
    clicks_before = sum(r["clicks_before"] for r in rows)

    classes = defaultdict(lambda: {"rows": 0, "clicks_change": 0})
    for r in rows:
        classes[r["class"]]["rows"] += 1
        classes[r["class"]]["clicks_change"] += r["clicks_change"]
    class_rows = sorted(({"class": k, **v} for k, v in classes.items()), key=lambda x: x["clicks_change"])

    out = sc.ensure_dir(args.out)
    cols = list(keys) + ["class", "branded", "clicks_now", "clicks_before", "clicks_change", "impressions_now",
                         "impressions_before", "ctr_now", "ctr_before", "position_now", "position_before",
                         "position_change", "impression_effect", "ctr_effect", "ctr_effect_from_position",
                         "ctr_effect_residual", "coverage_effect"]
    sc.write_csv(out / "compare_rows.csv", listed, cols)
    sc.write_csv(out / "compare_classes.csv", class_rows, ["class", "rows", "clicks_change"])

    pct = (total_change / clicks_before * 100) if clicks_before else 0.0
    md = [f"# Click change diagnosis: {cur_desc} vs {prev_desc}", "",
          f"Generated {date.today().isoformat()} by gsc_compare.py, dimension: {' + '.join(keys)}, "
          f"brand regex: `{args.brand or 'not set'}`.", "",
          "## Bottom line", "",
          f"- Clicks: {clicks_now:,} now vs {clicks_before:,} before ({total_change:+,}, {pct:+.1f}%).",
          f"- Impression effect (at the previous CTR): {total_impr:+,.0f} clicks.",
          f"- CTR effect: {total_ctr:+,.0f} clicks. Modeled position component {total_pos:+,.0f}, "
          f"unexplained remainder {total_ctr - total_pos:+,.0f}.",
          f"- Coverage effect (rows observed in only one export): "
          f"{total_cov:+,.0f} clicks.",
          "- Largest loss by class: " + (f"{class_rows[0]['class']} ({class_rows[0]['clicks_change']:+,} clicks)"
                                        if class_rows and class_rows[0]["clicks_change"] < 0 else "none") +
          "; largest gain by class: " + (f"{class_rows[-1]['class']} ({class_rows[-1]['clicks_change']:+,} clicks)"
                                         if class_rows and class_rows[-1]["clicks_change"] > 0 else "none") + ".",
          "- Impression, CTR and coverage effects sum to the click change. The impression effect is observed, "
          "not a demand estimate; confirm demand with independent evidence. Rows below the impression "
          "threshold are included in totals but not listed.", "",
          "## Change by class", "",
          sc.md_table(class_rows, [("class", "Class"), ("rows", "Rows"), ("clicks_change", "Click change")],
                      limit=len(class_rows))]
    if args.brand and "query" in keys:
        seg = []
        for flag, label in (("no", "Non-branded"), ("yes", "Branded"), ("unknown", "Unclassified")):
            sub = [r for r in rows if r["branded"] == flag]
            seg.append({"segment": label, "clicks_now": sum(r["clicks_now"] for r in sub),
                        "clicks_before": sum(r["clicks_before"] for r in sub),
                        "clicks_change": sum(r["clicks_change"] for r in sub)})
        md += ["## Branded vs non-branded", "",
               sc.md_table(seg, [("segment", "Segment"), ("clicks_now", "Now"), ("clicks_before", "Before"),
                                 ("clicks_change", "Change")])]
    show = [(k, k.title()) for k in keys] + [("class", "Class"), ("clicks_change", "Click change"),
                                             ("position_before", "Pos before"), ("position_now", "Pos now"),
                                             ("ctr_before", "CTR before"), ("ctr_now", "CTR now"),
                                             ("impressions_now", "Impr now")]
    gainers = sorted(listed, key=lambda r: -r["clicks_change"])
    md += ["## Biggest losses", "", sc.md_table([r for r in listed if r["clicks_change"] < 0], show, args.top),
           "## Biggest gains", "", sc.md_table([r for r in gainers if r["clicks_change"] > 0], show, args.top),
           "## What to do per class", ""]
    md += [f"- **{k}**: {v}" for k, v in GUIDANCE.items()]
    md += ["", "Check annotations (algorithm updates, releases, tracking changes) for the comparison window "
           "before concluding; see references/freshness.md.", ""]
    (out / "summary.md").write_text("\n".join(md), encoding="utf-8")

    print(f"Clicks {clicks_before:,} -> {clicks_now:,} ({total_change:+,}); impressions {total_impr:+,.0f}, "
          f"CTR {total_ctr:+,.0f} (position-driven {total_pos:+,.0f}), coverage {total_cov:+,.0f}")
    for c in class_rows:
        print(f"  {c['class']:<30} rows {c['rows']:>6,}  clicks {c['clicks_change']:+,}")
    print(f"Outputs written to {out.resolve()}")


def classify(r, pos_threshold, rel_threshold):
    ic, ip = r["impressions_now"], r["impressions_before"]
    if ip == 0 and ic > 0:
        return "new"
    if ic == 0 and ip > 0:
        return "gone"
    dpos = r["position_change"] or 0.0
    threshold = max(pos_threshold, 0.15 * (r["position_before"] or 0))
    if dpos >= threshold:
        return "ranking loss"
    if dpos <= -threshold:
        return "ranking gain"
    rel_impr = (ic - ip) / ip if ip else 0.0
    if r["ctr_before"] > 0:
        rel_ctr = (r["ctr_now"] - r["ctr_before"]) / r["ctr_before"]
    else:
        rel_ctr = 1.0 if r["ctr_now"] > 0 else 0.0
    ctr_moved, impr_moved = abs(rel_ctr) >= rel_threshold, abs(rel_impr) >= rel_threshold
    if ctr_moved and (not impr_moved or abs(r["ctr_effect"]) >= abs(r["impression_effect"])):
        return "CTR loss at stable rank" if rel_ctr < 0 else "CTR gain at stable rank"
    if impr_moved:
        return "impression loss at stable rank" if rel_impr < 0 else "impression gain at stable rank"
    return "stable"


if __name__ == "__main__":
    main()
