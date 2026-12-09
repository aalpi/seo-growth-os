#!/usr/bin/env python3
"""Find CTR and ranking opportunities in a Google Search Console export.

Builds the site's own expected-CTR curve from non-branded rows and writes:
  ctr_curve.csv / ctr_curve.json  the curve by position bucket (json feeds opportunity_forecast.py)
  ctr_underperformers.csv        rows whose CTR is well below the curve at their position
  striking_distance.csv          rows ranking 4-20 with the clicks they would gain at the target position
  cannibalization.csv            queries where several pages split impressions (needs query + page)
  pages_summary.csv              page totals with opportunity sums (needs page)
  summary.md                     the findings in readable form

Best input: an API or BigQuery export with query AND page per row. A UI export (the Queries or
Pages table) also works with fewer outputs. Accepts CSV (comma, semicolon or tab), the CSV zip that
Search Console downloads, or XLSX, with English or Turkish headers.

Examples:
  python gsc_opportunities.py gsc_query_page.csv --brand "acme|akme" --out out/gsc
  python gsc_opportunities.py "Performance-on-Search.zip" --table query --brand acme
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seo_common as sc  # noqa: E402


def percentile(values: list[float], q: float):
    if not values:
        return None
    v = sorted(values)
    k = (len(v) - 1) * q
    lo, hi = math.floor(k), math.ceil(k)
    if lo == hi:
        return v[int(k)]
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


def build_curve(rows, min_impr_row, min_rows, min_bucket_impr):
    by_bucket = defaultdict(list)
    for r in rows:
        b = sc.bucket_of(r["position"])
        if b:
            by_bucket[b].append(r)
    curve, previous = [], None
    for b in sc.BUCKETS:
        items = by_bucket.get(b, [])
        clicks = sum(r["clicks"] for r in items)
        impressions = sum(r["impressions"] for r in items)
        eligible = [r["ctr"] for r in items if r["impressions"] >= min_impr_row]
        weighted = clicks / impressions if impressions else None
        p75 = percentile(eligible, 0.75)
        enough = len(eligible) >= min_rows and impressions >= min_bucket_impr and weighted is not None
        expected = weighted if enough else sc.DEFAULT_CTR_CURVE[b]
        if previous is not None:
            expected = min(expected, previous)  # CTR should not rise as position worsens
        benchmark = max(p75, expected) if enough and p75 is not None else expected
        previous = expected
        curve.append({
            "bucket": b, "rows": len(items), "eligible_rows": len(eligible), "impressions": impressions,
            "clicks": clicks, "weighted_ctr": weighted, "p75_ctr": p75, "expected_ctr": expected,
            "benchmark_ctr": benchmark, "source": "site" if enough else "fallback",
        })
    return curve


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", help="Search Console export (CSV, CSV zip or XLSX)")
    ap.add_argument("--table", choices=["query", "page"], help="Which table to read from a multi-table zip or XLSX")
    ap.add_argument("--brand", help="Regex for branded queries, e.g. 'acme|akme|acme store'")
    ap.add_argument("--device", help="Keep only rows whose device contains this text (if the export has devices)")
    ap.add_argument("--country", help="Keep only rows whose country contains this text")
    ap.add_argument("--min-impressions", type=int, default=100, help="Minimum impressions for an opportunity row (default 100)")
    ap.add_argument("--tolerance", type=float, default=0.3, help="Flag CTR below expected x (1 - tolerance) (default 0.3)")
    ap.add_argument("--max-position", type=float, default=20, help="Max position for CTR underperformers (default 20)")
    ap.add_argument("--sd-min", type=float, default=4, help="Striking distance: min position (default 4)")
    ap.add_argument("--sd-max", type=float, default=20, help="Striking distance: max position (default 20)")
    ap.add_argument("--target-position", type=float, default=3, help="Striking distance target position (default 3)")
    ap.add_argument("--cannibal-share", type=float, default=0.15, help="Min impression share per competing page (default 0.15)")
    ap.add_argument("--cannibal-min-impressions", type=int, default=100, help="Min total query impressions (default 100)")
    ap.add_argument("--curve-min-row-impressions", type=int, default=20)
    ap.add_argument("--curve-min-rows", type=int, default=15)
    ap.add_argument("--curve-min-bucket-impressions", type=int, default=500)
    ap.add_argument("--top", type=int, default=15, help="Rows per table in summary.md (default 15)")
    ap.add_argument("--out", default="gsc-opportunities", help="Output folder (default ./gsc-opportunities)")
    args = ap.parse_args(argv)

    records, mapping, description = sc.load_gsc(args.input, args.table, args.device, args.country)
    if not records:
        raise SystemExit("No rows with impressions found.")
    if "position" not in mapping:
        raise SystemExit("The export has no position column; CTR analysis needs position.")
    keys = tuple(k for k in ("query", "page") if k in mapping)
    if not keys:
        raise SystemExit("CTR opportunities require a query or page column.")
    rows = sc.aggregate(records, keys)
    is_brand = sc.brand_matcher(args.brand)
    segmented = bool(args.brand and "query" in keys)
    curve_segment = "non-branded" if segmented else "unsegmented"
    for r in rows:
        r["branded"] = is_brand(r["query"]) if segmented and r.get("query") else None
    nonbrand = [r for r in rows if r["position"] is not None and (not segmented or r["branded"] is False)]
    branded = [r for r in rows if r["branded"] and r["position"] is not None]

    curve = build_curve(nonbrand, args.curve_min_row_impressions, args.curve_min_rows,
                        args.curve_min_bucket_impressions)
    brand_curve = {c["bucket"]: c for c in build_curve(branded, args.curve_min_row_impressions, 5, 100)}
    cmap = {c["bucket"]: c for c in curve}
    for c in curve:
        c["branded_weighted_ctr"] = brand_curve[c["bucket"]]["weighted_ctr"]

    # CTR underperformers
    under = []
    for r in nonbrand:
        if r["impressions"] < args.min_impressions or r["position"] > args.max_position:
            continue
        c = cmap[sc.bucket_of(r["position"])]
        if r["ctr"] < c["expected_ctr"] * (1 - args.tolerance):
            under.append({**r, "bucket": c["bucket"], "expected_ctr": c["expected_ctr"],
                          "benchmark_ctr": c["benchmark_ctr"],
                          "gain_to_expected": r["impressions"] * (c["expected_ctr"] - r["ctr"]),
                          "gain_to_p75": r["impressions"] * (c["benchmark_ctr"] - r["ctr"])})
    under.sort(key=lambda x: -x["gain_to_expected"])

    # Striking distance
    expected_curve = {c["bucket"]: c["expected_ctr"] for c in curve}
    target_ctr = sc.ctr_for_position(args.target_position, expected_curve)
    striking = []
    for r in nonbrand:
        if r["impressions"] < args.min_impressions or not (args.sd_min <= r["position"] <= args.sd_max):
            continue
        est = r["impressions"] * target_ctr
        striking.append({**r, "target_position": args.target_position, "target_ctr": target_ctr,
                         "est_clicks_at_target": est, "click_gain": max(0.0, est - r["clicks"]),
                         "lower_bound": "yes" if r["position"] > 10 else "no"})
    striking.sort(key=lambda x: -x["click_gain"])

    # Cannibalization (query + page needed)
    cannibal = []
    if keys == ("query", "page"):
        by_query = defaultdict(list)
        for r in rows:
            if r["query"] and not r["branded"]:
                by_query[r["query"]].append(r)
        for q, items in by_query.items():
            total = sum(i["impressions"] for i in items)
            if total < args.cannibal_min_impressions or len(items) < 2:
                continue
            competing = [i for i in items if i["impressions"] / total >= args.cannibal_share]
            if len(competing) < 2:
                continue
            competing.sort(key=lambda i: (-i["clicks"], -i["impressions"]))
            cannibal.append({
                "query": q, "total_impressions": total, "total_clicks": sum(i["clicks"] for i in items),
                "pages": len(competing), "primary_page": competing[0]["page"],
                "competing_pages": [f"{i['page']} ({i['impressions'] / total:.0%} impr, pos "
                                    f"{(i['position'] or 0):.1f}, {i['clicks']} clicks)" for i in competing],
            })
        cannibal.sort(key=lambda x: -x["total_impressions"])

    # Page summary
    pages = []
    if "page" in keys:
        acc = {}
        for r in rows:
            p = acc.setdefault(r["page"], {"page": r["page"], "clicks": 0, "impressions": 0, "pos_sum": 0.0,
                                           "pos_impr": 0, "queries": 0, "branded_clicks": 0, "top_query": "",
                                           "_top": (-1, -1), "ctr_gain": 0.0, "striking_gain": 0.0,
                                           "total_opportunity": 0.0, "classified_clicks": 0})
            p["clicks"] += r["clicks"]
            p["impressions"] += r["impressions"]
            if r["position"] is not None:
                p["pos_sum"] += r["position"] * r["impressions"]
                p["pos_impr"] += r["impressions"]
            p["queries"] += 1 if r.get("query") else 0
            p["branded_clicks"] += r["clicks"] if r["branded"] else 0
            if r["branded"] is not None:
                p["classified_clicks"] += r["clicks"]
            if r.get("query") and (r["clicks"], r["impressions"]) > p["_top"]:
                p["_top"], p["top_query"] = (r["clicks"], r["impressions"]), r["query"]
        ctr_by_row = {(u["page"], u.get("query")): u["gain_to_expected"] for u in under}
        for u in under:
            acc[u["page"]]["ctr_gain"] += u["gain_to_expected"]
            acc[u["page"]]["total_opportunity"] += u["gain_to_expected"]
        for s in striking:
            acc[s["page"]]["striking_gain"] += s["click_gain"]
            previous_gain = ctr_by_row.get((s["page"], s.get("query")), 0.0)
            acc[s["page"]]["total_opportunity"] += max(0.0, s["click_gain"] - previous_gain)
        for p in acc.values():
            p["position"] = p["pos_sum"] / p["pos_impr"] if p["pos_impr"] else None
            p["ctr"] = p["clicks"] / p["impressions"] if p["impressions"] else 0.0
            p["branded_click_share"] = (p["branded_clicks"] / p["clicks"]
                                        if p["clicks"] and p["classified_clicks"] == p["clicks"] else None)
            pages.append(p)
        pages.sort(key=lambda x: -x["total_opportunity"])

    # Write outputs
    out = sc.ensure_dir(args.out)
    sc.write_csv(out / "ctr_curve.csv", curve, ["bucket", "rows", "eligible_rows", "impressions", "clicks",
                                                "weighted_ctr", "p75_ctr", "expected_ctr", "benchmark_ctr",
                                                "source", "branded_weighted_ctr"])
    (out / "ctr_curve.json").write_text(json.dumps({
        "generated": date.today().isoformat(), "input": description, "segment": curve_segment,
        "expected_ctr": {c["bucket"]: c["expected_ctr"] for c in curve},
        "source": {c["bucket"]: c["source"] for c in curve},
    }, indent=2), encoding="utf-8")
    base_cols = [k for k in keys] + ["clicks", "impressions", "ctr", "position"]
    sc.write_csv(out / "ctr_underperformers.csv", under, base_cols + ["bucket", "expected_ctr", "benchmark_ctr",
                                                                      "gain_to_expected", "gain_to_p75"])
    sc.write_csv(out / "striking_distance.csv", striking, base_cols + ["target_position", "target_ctr",
                                                                       "est_clicks_at_target", "click_gain",
                                                                       "lower_bound"])
    if keys == ("query", "page"):
        sc.write_csv(out / "cannibalization.csv", cannibal, ["query", "total_impressions", "total_clicks", "pages",
                                                             "primary_page", "competing_pages"])
    if pages:
        sc.write_csv(out / "pages_summary.csv", pages, ["page", "clicks", "impressions", "ctr", "position",
                                                        "queries", "top_query", "branded_click_share",
                                                        "ctr_gain", "striking_gain", "total_opportunity"])

    def totals(subset):
        c = sum(r["clicks"] for r in subset)
        i = sum(r["impressions"] for r in subset)
        pw = sum((r["position"] or 0) * r["impressions"] for r in subset if r["position"] is not None)
        pi = sum(r["impressions"] for r in subset if r["position"] is not None)
        return {"clicks": c, "impressions": i, "ctr": c / i if i else 0.0, "position": pw / pi if pi else None}

    seg_rows = [{"segment": "All", **totals(rows)}]
    if args.brand and "query" in keys:
        seg_rows += [{"segment": "Non-branded", **totals([r for r in rows if r["branded"] is False])},
                     {"segment": "Branded", **totals([r for r in rows if r["branded"]])}]
        unknown = [r for r in rows if r["branded"] is None]
        if unknown:
            seg_rows.append({"segment": "Unclassified", **totals(unknown)})
    gain_exp = sum(u["gain_to_expected"] for u in under)
    gain_p75 = sum(u["gain_to_p75"] for u in under)
    gain_sd = sum(s["click_gain"] for s in striking)
    site_buckets = sum(1 for c in curve if c["source"] == "site")
    label = " + ".join(keys)

    md = [f"# Search Console opportunities: {description}", "",
          f"Generated {date.today().isoformat()} by gsc_opportunities.py. Rows analysed: {len(rows):,} "
          f"(aggregated by {label}). Brand regex: `{args.brand or 'not set'}`.", "",
          "## Bottom line", "",
          f"- CTR underperformers: {len(under):,} rows; about **+{gain_exp:,.0f} clicks** per export period if they "
          f"reach the site's expected CTR, about +{gain_p75:,.0f} at the 75th-percentile benchmark.",
          f"- Striking distance (positions {args.sd_min:g}-{args.sd_max:g}): {len(striking):,} rows; about "
          f"**+{gain_sd:,.0f} clicks** per period at position {args.target_position:g} (page-two rows are lower bounds).",
          f"- Cannibalization candidates: {len(cannibal):,} queries." if keys == ("query", "page") else
          "- Cannibalization: needs an export with query and page in the same rows.",
          *(["- Page-only export: each row averages many queries, so position-based gains are indicative only. "
             "Use a query + page export (Search Console API, Looker Studio or bulk export) for actionable rows."]
            if keys == ("page",) else []),
          f"- CTR curve: {site_buckets} of {len(curve)} position buckets have enough data for a site-specific value; "
          "the rest use the conservative fallback.", "",
          "## Totals", "",
          sc.md_table(seg_rows, [("segment", "Segment"), ("clicks", "Clicks"), ("impressions", "Impressions"),
                                 ("ctr", "CTR"), ("position", "Avg pos")]),
          f"## Site CTR curve ({curve_segment})", "",
          sc.md_table(curve, [("bucket", "Position"), ("eligible_rows", "Rows"), ("impressions", "Impressions"),
                              ("weighted_ctr", "Weighted CTR"), ("p75_ctr", "P75 CTR"),
                              ("expected_ctr", "Expected CTR used"), ("branded_weighted_ctr", "Branded CTR"),
                              ("source", "Source")], limit=len(curve)),
          "## Top CTR underperformers", "",
          sc.md_table(under, [(k, k.title()) for k in keys] + [("impressions", "Impr"), ("ctr", "CTR"),
                                                               ("position", "Pos"), ("expected_ctr", "Expected CTR"),
                                                               ("gain_to_expected", "+Clicks")], args.top),
          "## Top striking-distance rows", "",
          sc.md_table(striking, [(k, k.title()) for k in keys] + [("impressions", "Impr"), ("position", "Pos"),
                                                                  ("clicks", "Clicks"), ("click_gain", "+Clicks"),
                                                                  ("lower_bound", "Lower bound")], args.top)]
    if keys == ("query", "page"):
        md += ["## Cannibalization candidates", "",
               sc.md_table([{**c, "competing_pages": "; ".join(c["competing_pages"])} for c in cannibal],
                           [("query", "Query"), ("total_impressions", "Impr"), ("pages", "Pages"),
                            ("competing_pages", "Competing pages")], args.top)]
    if pages:
        md += ["## Pages with the largest combined opportunity", "",
               sc.md_table(pages, [("page", "Page"), ("clicks", "Clicks"), ("impressions", "Impr"), ("ctr", "CTR"),
                                   ("position", "Pos"), ("ctr_gain", "+CTR clicks"),
                                   ("striking_gain", "+Rank clicks")], args.top)]
    md += ["## How to use this", "",
           "- Page total_opportunity sums the larger modeled gain for each query/page. The two scenario columns overlap.",
           "- Gains are per export period and assume positions hold; treat them as ranges, not promises.",
           "- Before rewriting, open the live SERP for each top row and classify it (references/ctr-serp.md section 2). "
           "Low CTR at high positions often means an AI Overview, ads or a local pack, not a weak title.",
           "- AI Overview and AI Mode citations count as impressions at the Overview's position; cross-check "
           "with the Search Console Generative AI report.",
           "- Feed ctr_curve.json to opportunity_forecast.py for scenario forecasts.", ""]
    (out / "summary.md").write_text("\n".join(md), encoding="utf-8")

    print(f"Read {description}: {len(records):,} rows -> {len(rows):,} {label} rows")
    print(f"CTR underperformers: {len(under):,} (+{gain_exp:,.0f} clicks to expected)")
    print(f"Striking distance: {len(striking):,} (+{gain_sd:,.0f} clicks at position {args.target_position:g})")
    if keys == ("query", "page"):
        print(f"Cannibalization candidates: {len(cannibal):,}")
    print(f"Outputs written to {out.resolve()}")


if __name__ == "__main__":
    main()
