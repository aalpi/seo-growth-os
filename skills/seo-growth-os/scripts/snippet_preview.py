#!/usr/bin/env python3
"""Check proposed titles and meta descriptions before they ship.

For each row: pixel width against Google's desktop limits (about 580 px titles, 920 px descriptions),
a truncated preview, and quality flags (query missing or not front-loaded, outdated year, too many
separators, capitals, duplicates, missing description).

Input CSV (headers in English or Turkish): url, title (or proposed_title), description (or
proposed_description), optional query, optional current_title. templates/title-meta-rewrites.csv
has the expected layout.

Outputs (in --out): snippet_check.csv, snippet_preview.md

Examples:
  python snippet_preview.py rewrites.csv --brand "Brand" --out out/snippets
  python snippet_preview.py --title "Men's Running Shoes - 240+ Models | Brand" --description "..." --query "men's running shoes"
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seo_common as sc  # noqa: E402

ALIASES = {
    "url": ["url", "page", "adres", "sayfa", "landing page"],
    "title": ["proposed_title", "proposed title", "new title", "yeni baslik", "onerilen baslik", "title",
              "baslik", "title tag"],
    "description": ["proposed_description", "proposed description", "new description", "yeni aciklama",
                    "onerilen aciklama", "description", "meta description", "aciklama"],
    "query": ["query", "primary query", "keyword", "sorgu", "anahtar kelime"],
    "current_title": ["current_title", "current title", "mevcut baslik"],
}
SEPARATORS = re.compile(r"\s[|\-–—:]\s|\s\|\s?")


def pick(header, names):
    folded = {sc.fold(h): h for h in header}
    for n in names:
        if n in folded:
            return folded[n]
    return None


def check(row, brand, year_now, dup_titles, dup_descs):
    title, desc, query = row.get("title") or "", row.get("description") or "", row.get("query") or ""
    t_px = sc.text_width_px(title, sc.TITLE_FONT_PX)
    d_px = sc.text_width_px(desc, sc.DESC_FONT_PX)
    flags = []
    if not title:
        flags.append("title missing")
    elif t_px > sc.TITLE_PX_LIMIT:
        flags.append("title truncates on desktop")
    elif t_px > sc.TITLE_PX_LIMIT - 30:
        flags.append("title near the limit")
    elif t_px < 250:
        flags.append("short title: room for a differentiator")
    if query and title:
        ft, tokens = sc.fold(title), [t for t in re.findall(r"\w+", sc.fold(query)) if len(t) > 2]
        missing = [t for t in tokens if t[: max(4, len(t) - 3)] not in ft]
        if missing:
            flags.append("query terms missing: " + ", ".join(missing))
        else:
            first = min((ft.find(t[: max(4, len(t) - 3)]) for t in tokens), default=0)
            if first > 30:
                flags.append("query not front-loaded")
    for y in re.findall(r"\b(20\d{2})\b", title + " " + desc):
        if int(y) < year_now:
            flags.append(f"outdated year {y}")
    if len(SEPARATORS.findall(title)) > 2:
        flags.append("too many separators")
    words = [w for w in re.findall(r"[^\W\d_]{3,}", title)]
    if words and sum(1 for w in words if w.isupper()) / len(words) > 0.3:
        flags.append("excessive capitals")
    if brand and title and sc.fold(title).startswith(sc.fold(brand)):
        flags.append("brand first (fine only if the brand is the reason to click)")
    if title and dup_titles[sc.fold(title)] > 1:
        flags.append("duplicate title")
    if not desc:
        flags.append("description missing: Google will generate one")
    else:
        if d_px > sc.DESC_PX_LIMIT:
            flags.append("description truncates on desktop")
        if len(desc) < 70:
            flags.append("short description")
        if dup_descs[sc.fold(desc)] > 1:
            flags.append("duplicate description")
    return {**row, "title_px": round(t_px), "title_chars": len(title), "desc_px": round(d_px),
            "desc_chars": len(desc), "title_preview": sc.truncate_to_px(title, sc.TITLE_PX_LIMIT, sc.TITLE_FONT_PX),
            "desc_preview": sc.truncate_to_px(desc, sc.DESC_PX_LIMIT, sc.DESC_FONT_PX),
            "flags": "; ".join(flags) or "ok"}


def breadcrumb(url):
    if not url:
        return "example.com"
    parts = urlsplit(url if "://" in url else "https://" + url)
    segs = [s for s in parts.path.split("/") if s]
    return " › ".join([parts.hostname or ""] + segs[:3])


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", nargs="?", help="CSV with url, title, description[, query]")
    ap.add_argument("--title")
    ap.add_argument("--description", default="")
    ap.add_argument("--query", default="")
    ap.add_argument("--url", default="")
    ap.add_argument("--brand", help="Brand name, to flag titles that start with it")
    ap.add_argument("--out", default="snippet-preview")
    args = ap.parse_args(argv)

    if args.input:
        header, raw, _ = sc.read_table(args.input)
        cols = {k: pick(header, v) for k, v in ALIASES.items()}
        if not cols["title"]:
            raise SystemExit(f"No title column found. Columns: {header}")
        rows = [{k: (r.get(c) or "").strip() if c else "" for k, c in cols.items()} for r in raw]
    elif args.title is not None:
        rows = [{"url": args.url, "title": args.title, "description": args.description, "query": args.query,
                 "current_title": ""}]
    else:
        raise SystemExit("Give a CSV file or --title.")

    dup_t = Counter(sc.fold(r["title"]) for r in rows if r["title"])
    dup_d = Counter(sc.fold(r["description"]) for r in rows if r["description"])
    year_now = date.today().year
    results = [check(r, args.brand, year_now, dup_t, dup_d) for r in rows]

    out = sc.ensure_dir(args.out)
    sc.write_csv(out / "snippet_check.csv", results, ["url", "query", "current_title", "title", "title_px",
                                                      "title_chars", "description", "desc_px", "desc_chars",
                                                      "flags", "title_preview", "desc_preview"])
    md = [f"# Snippet preview ({len(results)} rows)", "",
          f"Desktop limits used: title {sc.TITLE_PX_LIMIT} px at {sc.TITLE_FONT_PX} px Arial, description "
          f"{sc.DESC_PX_LIMIT} px at {sc.DESC_FONT_PX} px. Widths are approximations; Google may still rewrite.", ""]
    for i, r in enumerate(results, 1):
        md += [f"### {i}. {r['url'] or '(no URL)'}", ""]
        if r.get("current_title"):
            md.append(f"Current: {r['current_title']}  ")
        md += [f"**{r['title_preview'] or '(no title)'}**  ({r['title_px']} / {sc.TITLE_PX_LIMIT} px)  ",
               f"{breadcrumb(r['url'])}  ",
               f"{r['desc_preview'] or '(no description)'}  ({r['desc_px']} / {sc.DESC_PX_LIMIT} px)  ",
               f"Flags: {r['flags']}", ""]
    (out / "snippet_preview.md").write_text("\n".join(md), encoding="utf-8")
    flagged = sum(1 for r in results if r["flags"] != "ok")
    for r in results[:5]:
        print(f"{r['title_px']:>4} px | {r['title'][:70]} | {r['flags']}")
    print(f"{len(results)} rows, {flagged} with flags. Outputs written to {out.resolve()}")


if __name__ == "__main__":
    main()
