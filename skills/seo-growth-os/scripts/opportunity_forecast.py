#!/usr/bin/env python3
"""Scenario forecast for organic clicks, conversions and value from a keyword plan.

Input CSV columns (English or Turkish headers): keyword, volume (monthly searches), current_position
(blank if not ranking), target_position, optional cluster, aio (yes/no: AI Overview on the SERP),
cvr (conversion rate as 0.02 or 2%), value (per conversion).

Method: CTR by position from the site's curve (--curve ctr_curve.json from gsc_opportunities.py) or
a conservative default; CTR multiplied by --aio-multiplier where an AI Overview appears; three
scenarios (conservative: target missed by 2 positions, 50% of keywords succeed; base: target reached,
70%; aggressive: one position better, 90%); S-curve ramp-up, faster for pages already in the top 20.

Outputs (in --out): forecast_keywords.csv, forecast_monthly.csv, forecast_clusters.csv, forecast_summary.md

Example:
  python opportunity_forecast.py plan.csv --curve out/gsc/ctr_curve.json --cvr 0.02 --value 1500 --currency USD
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

ALIASES = {
    "keyword": ["keyword", "query", "anahtar kelime", "sorgu"],
    "volume": ["volume", "search volume", "monthly volume", "avg. monthly searches", "avg monthly searches",
               "hacim", "arama hacmi", "aylik hacim", "aylik arama hacmi", "ortalama aylik arama"],
    "current_position": ["current_position", "current position", "current_rank", "current rank", "position",
                         "mevcut pozisyon",
                         "mevcut konum", "mevcut sira", "pozisyon", "konum", "sira"],
    "target_position": ["target_position", "target position", "target rank", "hedef pozisyon", "hedef konum",
                        "hedef sira", "hedef"],
    "cluster": ["cluster", "topic", "kume", "konu"],
    "aio": ["aio", "aio_present", "ai overview", "ai_overview", "ai bakisi"],
    "cvr": ["cvr", "conversion rate", "donusum orani"],
    "value": ["value", "value per conversion", "deger", "donusum degeri"],
}
SCENARIOS = {"conservative": (2, 0.5), "base": (0, 0.7), "aggressive": (-1, 0.9)}


def ramp(month, mid, k=1.0):
    logistic = lambda m: 1.0 / (1.0 + math.exp(-k * (m - mid)))  # noqa: E731
    l0 = logistic(0)
    return max(0.0, (logistic(month) - l0) / (1 - l0))


def truthy(value):
    return sc.fold(value) in {"yes", "y", "true", "1", "evet", "var", "x"}


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", help="Keyword plan CSV/XLSX")
    ap.add_argument("--curve", help="ctr_curve.json from gsc_opportunities.py")
    ap.add_argument("--cvr", type=float, default=0.02, help="Default conversion rate (default 0.02)")
    ap.add_argument("--value", type=float, default=0.0, help="Default value per conversion (0 = skip value)")
    ap.add_argument("--currency", default="")
    ap.add_argument("--months", type=int, default=12)
    ap.add_argument("--aio-multiplier", type=float, default=0.5,
                    help="CTR multiplier where an AI Overview appears (default 0.5)")
    ap.add_argument("--out", default="forecast")
    args = ap.parse_args(argv)

    curve = None
    if args.curve:
        curve = json.loads(Path(args.curve).read_text(encoding="utf-8")).get("expected_ctr")
    header, raw, description = sc.read_table(args.input)
    folded = {sc.fold(h): h for h in header}
    cols = {k: next((folded[a] for a in v if a in folded), None) for k, v in ALIASES.items()}
    if not cols["keyword"] or not cols["volume"] or not cols["target_position"]:
        raise SystemExit(f"Need keyword, volume and target_position columns. Found: {header}")

    keywords, skipped = [], []
    for r in raw:
        kw = (r.get(cols["keyword"]) or "").strip()
        volume = sc.parse_number(r.get(cols["volume"]), "amount")
        target = sc.parse_number(r.get(cols["target_position"]), "float")
        if not kw or not volume or not target:
            if kw:
                skipped.append(kw)
            continue
        volume = int(round(volume))
        current = sc.parse_number(r.get(cols["current_position"]), "float") if cols["current_position"] else None
        aio = truthy(r.get(cols["aio"])) if cols["aio"] else False
        cvr = sc.parse_number(r.get(cols["cvr"]), "pct") if cols["cvr"] else None
        value = sc.parse_number(r.get(cols["value"]), "amount") if cols["value"] else None
        mult = args.aio_multiplier if aio else 1.0
        cur_ctr = sc.ctr_for_position(current, curve) * mult if current else 0.0
        rec = {"keyword": kw, "cluster": (r.get(cols["cluster"]) or "").strip() if cols["cluster"] else "",
               "volume": volume, "current_position": current, "target_position": target, "aio": "yes" if aio else "no",
               "cvr": cvr if cvr is not None else args.cvr, "value": value if value is not None else args.value,
               "current_clicks": volume * cur_ctr, "mid": 2.5 if current and current <= 20 else 5.0}
        for name, (offset, attainment) in SCENARIOS.items():
            achieved = max(1.0, target + offset)
            if current and achieved >= current:
                inc = 0.0
            else:
                inc = max(0.0, volume * (sc.ctr_for_position(achieved, curve) * mult - cur_ctr)) * attainment
            rec[f"inc_{name}"] = inc
        keywords.append(rec)
    if not keywords:
        raise SystemExit("No usable rows (need keyword, volume and target position).")

    monthly = []
    for m in range(1, args.months + 1):
        row = {"month": m}
        for name in SCENARIOS:
            clicks = sum(k[f"inc_{name}"] * ramp(m, k["mid"]) for k in keywords)
            conv = sum(k[f"inc_{name}"] * ramp(m, k["mid"]) * k["cvr"] for k in keywords)
            val = sum(k[f"inc_{name}"] * ramp(m, k["mid"]) * k["cvr"] * k["value"] for k in keywords)
            row.update({f"{name}_clicks": clicks, f"{name}_conversions": conv, f"{name}_value": val})
        monthly.append(row)

    clusters = defaultdict(lambda: {"keywords": 0, "volume": 0, "current_clicks": 0.0, "inc_conservative": 0.0,
                                    "inc_base": 0.0, "inc_aggressive": 0.0})
    for k in keywords:
        c = clusters[k["cluster"] or "(none)"]
        c["keywords"] += 1
        c["volume"] += k["volume"]
        for f in ("current_clicks", "inc_conservative", "inc_base", "inc_aggressive"):
            c[f] += k[f]
    cluster_rows = sorted(({"cluster": n, **v} for n, v in clusters.items()), key=lambda x: -x["inc_base"])

    out = sc.ensure_dir(args.out)
    sc.write_csv(out / "forecast_keywords.csv", sorted(keywords, key=lambda x: -x["inc_base"]),
                 ["keyword", "cluster", "volume", "current_position", "target_position", "aio", "cvr", "value",
                  "current_clicks", "inc_conservative", "inc_base", "inc_aggressive"])
    mcols = ["month"] + [f"{s}_{m}" for s in SCENARIOS for m in ("clicks", "conversions", "value")]
    sc.write_csv(out / "forecast_monthly.csv", monthly, mcols)
    sc.write_csv(out / "forecast_clusters.csv", cluster_rows, ["cluster", "keywords", "volume", "current_clicks",
                                                              "inc_conservative", "inc_base", "inc_aggressive"])

    def at(month, field):
        return monthly[min(month, args.months) - 1][field]

    scen_rows = []
    for name in SCENARIOS:
        r = {"scenario": name}
        for m in (3, 6, 12):
            if m <= args.months:
                r[f"m{m}"] = at(m, f"{name}_clicks")
        r["cum_clicks"] = sum(x[f"{name}_clicks"] for x in monthly)
        r["cum_conv"] = sum(x[f"{name}_conversions"] for x in monthly)
        r["cum_value"] = sum(x[f"{name}_value"] for x in monthly)
        scen_rows.append(r)
    cur = args.currency
    columns = [("scenario", "Scenario")] + [(f"m{m}", f"Month {m} clicks/mo") for m in (3, 6, 12) if m <= args.months] + \
              [("cum_clicks", f"{args.months}-month clicks"), ("cum_conv", "Conversions")]
    if any(k["value"] for k in keywords):
        columns.append(("cum_value", f"Value {cur}".strip()))
    md = [f"# Organic opportunity forecast: {description}", "",
          f"Generated {date.today().isoformat()} by opportunity_forecast.py for {len(keywords)} keywords "
          f"(total monthly volume {sum(k['volume'] for k in keywords):,}). Incremental to today's modeled clicks "
          f"({sum(k['current_clicks'] for k in keywords):,.0f}/month).", "",
          *([f"Skipped {len(skipped)} rows without a numeric volume or target position "
             f"(e.g. {', '.join(skipped[:3])}); ranges such as '1K - 10K' need a single number.", ""]
            if skipped else []),
          "## Scenarios (incremental)", "", sc.md_table(scen_rows, columns, limit=3),
          "## Top clusters (incremental clicks per month at full ramp)", "",
          sc.md_table(cluster_rows, [("cluster", "Cluster"), ("keywords", "Keywords"), ("volume", "Volume"),
                                     ("inc_conservative", "Conservative"), ("inc_base", "Base"),
                                     ("inc_aggressive", "Aggressive")], 15),
          "## Assumptions", "",
          f"- CTR curve: {'site curve from ' + args.curve if args.curve else 'conservative default curve'}.",
          f"- AI Overview present: CTR x {args.aio_multiplier} (based on 2025-2026 studies; adjust per market).",
          "- Scenarios: conservative = target missed by 2 positions and 50% of keywords succeed; base = target reached "
          "by 70%; aggressive = one position better, 90%.",
          "- Ramp-up: S-curve reaching half of the effect in month 2.5 for pages already in the top 20 and month 5 "
          "for new or weak pages.",
          f"- Conversion rate default {args.cvr:.2%}; value per conversion {args.value:,.0f} {cur} unless set per row.",
          "- A forecast is a planning range, not a promise. Re-forecast quarterly with actuals.", ""]
    (out / "forecast_summary.md").write_text("\n".join(md), encoding="utf-8")
    for r in scen_rows:
        print(f"{r['scenario']:<13} {args.months}-month incremental clicks: {r['cum_clicks']:,.0f}")
    print(f"Outputs written to {out.resolve()}")


if __name__ == "__main__":
    main()
