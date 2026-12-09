#!/usr/bin/env python3
"""Check whether search engines and AI crawlers can reach a site.

1. Reads robots.txt and evaluates it with Google-style matching for each crawler and path.
2. Optional --probe: requests each path with a browser user agent and with crawler user agents and
   compares the answers, to spot CDN/WAF blocks or challenges. Probes are indicative only: real
   crawlers come from verified IP ranges, so a WAF may block a spoofed agent and still allow the
   real bot (or the reverse). Confirm in CDN logs and bot settings.
3. Flags snippet controls that remove pages from AI Overviews (nosnippet, max-snippet:0, noindex)
   and checks sitemap and llms.txt presence.

Outputs (in --out): ai_access.csv, ai_access.md

Examples:
  python ai_access_check.py https://www.example.com --paths / /blog/ /products/example/ --out out/ai
  python ai_access_check.py https://www.example.com --probe
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seo_common as sc  # noqa: E402

# token, vendor, purpose, probe user agent (approximate), fallback token when no group matches
BOTS = [
    ("Googlebot", "Google", "search", "Mozilla/5.0 (Linux; Android 6.0.1; Nexus 5X Build/MMB29P) AppleWebKit/537.36 "
     "(KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)", None),
    ("Bingbot", "Microsoft", "search", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; bingbot/2.0; "
     "+http://www.bing.com/bingbot.htm) Chrome/124.0.0.0 Safari/537.36", None),
    ("OAI-SearchBot", "OpenAI", "search", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; "
     "OAI-SearchBot/1.0; +https://openai.com/searchbot", None),
    ("ChatGPT-User", "OpenAI", "user", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; "
     "ChatGPT-User/1.0; +https://openai.com/bot", None),
    ("GPTBot", "OpenAI", "training", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.1; "
     "+https://openai.com/gptbot", None),
    ("Claude-SearchBot", "Anthropic", "search", "Mozilla/5.0 (compatible; Claude-SearchBot/1.0; +https://www.anthropic.com)", None),
    ("Claude-User", "Anthropic", "user", "Mozilla/5.0 (compatible; Claude-User/1.0; +https://www.anthropic.com)", None),
    ("ClaudeBot", "Anthropic", "training", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ClaudeBot/1.0; "
     "+claudebot@anthropic.com)", None),
    ("PerplexityBot", "Perplexity", "search", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; "
     "PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)", None),
    ("Perplexity-User", "Perplexity", "user", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; "
     "Perplexity-User/1.0; +https://perplexity.ai/perplexity-user)", None),
    ("Applebot", "Apple", "search", "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) "
     "Version/17.0 Safari/605.1.15 (Applebot/0.1; +http://www.apple.com/go/applebot)", "googlebot"),
    ("DuckAssistBot", "DuckDuckGo", "search", "DuckAssistBot/1.2; (+http://duckduckgo.com/duckassistbot.html)", None),
    ("YandexBot", "Yandex", "search", "Mozilla/5.0 (compatible; YandexBot/3.0; +http://yandex.com/bots)", None),
    ("MistralAI-User", "Mistral", "user", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; "
     "MistralAI-User/1.0; +https://docs.mistral.ai/robots)", None),
    ("Google-Extended", "Google", "training token", None, None),
    ("Applebot-Extended", "Apple", "training token", None, None),
    ("CCBot", "Common Crawl", "training", "CCBot/2.0 (https://commoncrawl.org/faq/)", None),
    ("meta-externalagent", "Meta", "training", "meta-externalagent/1.1 "
     "(+https://developers.facebook.com/docs/sharing/webmasters/crawler)", None),
    ("Bytespider", "ByteDance", "training", "Mozilla/5.0 (Linux; Android 5.0) AppleWebKit/537.36 (KHTML, like Gecko) "
     "Mobile Safari/537.36 (compatible; Bytespider; spider-feedback@bytedance.com)", None),
    ("Amazonbot", "Amazon", "training", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Amazonbot/0.1; "
     "+https://developer.amazon.com/support/amazonbot) Chrome/119.0.6045.214 Safari/537.36", None),
]
BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/131.0.0.0 Safari/537.36")
CHALLENGE = re.compile(r"cf-chl|challenge-platform|just a moment|attention required|captcha|access denied|"
                       r"px-captcha|datadome|request unsuccessful|incapsula", re.I)
PURPOSE_NOTE = {
    "search": "Drives visibility in search and AI answers: keep allowed.",
    "user": "Fetches pages when a user asks an assistant: keep allowed for visibility.",
    "training": "Model training: business decision (exposure vs content protection).",
    "training token": "robots.txt token only (no separate crawler): controls AI training use.",
}


def snippet_flags(res) -> list[str]:
    flags = []
    headers = res.get("headers") or {}
    xrt = (headers.get("X-Robots-Tag") or "").lower()
    html = sc.decode_body(res.get("body") or b"", headers)[:300_000].lower() if res.get("body") else ""
    metas = " ".join(re.findall(r"<meta[^>]+name=[\"'](?:robots|googlebot)[\"'][^>]*>", html))
    combined = f"{xrt} {metas}"
    if "noindex" in combined or re.search(r"\bnone\b", combined):
        flags.append("noindex: page cannot appear in Search or AI Overviews")
    if "nosnippet" in combined:
        flags.append("nosnippet: excluded from snippets and AI Overviews")
    if re.search(r"max-snippet\s*:\s*0\b", combined):
        flags.append("max-snippet:0: excluded from snippets and AI Overviews")
    if "noai" in combined or "noimageai" in combined:
        flags.append("noai/noimageai: non-standard directive, ignored by major engines")
    if "data-nosnippet" in html:
        flags.append("data-nosnippet used on part of the page")
    return flags


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url", help="Site URL, e.g. https://www.example.com/")
    ap.add_argument("--paths", nargs="+", default=["/"], help="Paths to evaluate (default /)")
    ap.add_argument("--probe", action="store_true", help="Send live requests with crawler user agents")
    ap.add_argument("--probe-all", action="store_true", help="Also probe training crawlers")
    ap.add_argument("--delay", type=float, default=1.0, help="Seconds between probe requests (default 1.0)")
    ap.add_argument("--timeout", type=float, default=20)
    ap.add_argument("--out", default="ai-access")
    args = ap.parse_args(argv)

    start = sc.normalize_url(args.url)
    if not start:
        raise SystemExit(f"Invalid URL: {args.url}")
    parts = urlsplit(start)
    origin = f"{parts.scheme}://{parts.netloc}"
    paths = [p if p.startswith("/") else "/" + p for p in args.paths]

    robots_res, chain = sc.fetch_follow(f"{origin}/robots.txt", BROWSER_UA, timeout=args.timeout,
                                        accept="text/plain,*/*;q=0.8")
    status = robots_res["status"]
    robots_text = sc.decode_body(robots_res["body"], robots_res["headers"]) if status == 200 else ""
    robots = sc.RobotsTxt(robots_text)
    if status == 200:
        robots_state = f"HTTP 200, {len(robots_text.encode('utf-8')):,} bytes, {len(robots.groups)} groups"
    elif status and 400 <= status < 500:
        robots_state = f"HTTP {status}: Google treats this as no restrictions"
    elif status:
        robots_state = f"HTTP {status}: a persistent 5xx makes Google stop crawling (P0)"
    else:
        robots_state = f"unreachable ({robots_res['error']})"

    limiter = sc.RateLimiter(args.delay)
    baseline = {}
    if args.probe:
        for path in paths:
            limiter.wait()
            baseline[path] = sc.fetch(origin + path, BROWSER_UA, timeout=args.timeout)

    rows = []
    for token, vendor, purpose, ua, fallback in BOTS:
        tokens = [token] + ([fallback] if fallback else [])
        for path in paths:
            allowed, rule, group = robots.evaluate(tokens, path)
            row = {"bot": token, "vendor": vendor, "purpose": purpose, "path": path,
                   "robots": "allowed" if allowed else "BLOCKED", "matched_rule": rule, "group": group,
                   "probe_status": "", "probe_note": ""}
            if args.probe and ua and (purpose in ("search", "user") or args.probe_all):
                limiter.wait()
                res = sc.fetch(origin + path, ua, timeout=args.timeout)
                base = baseline.get(path) or {}
                row["probe_status"] = str(res["status"] or res["error"])
                notes = []
                if base.get("status") and res["status"] != base.get("status"):
                    notes.append(f"status differs from browser ({base.get('status')})")
                body = res.get("body") or b""
                if CHALLENGE.search(body[:200_000].decode("utf-8", "ignore")):
                    notes.append("challenge or block page markers")
                base_len = len(base.get("body") or b"")
                if base_len > 2000 and len(body) < 0.5 * base_len:
                    notes.append(f"body {len(body):,} bytes vs {base_len:,} for a browser")
                row["probe_note"] = "; ".join(notes)
            rows.append(row)

    extras = []
    for name, path in (("sitemap.xml", "/sitemap.xml"), ("llms.txt", "/llms.txt")):
        res, _ = sc.fetch_follow(origin + path, BROWSER_UA, timeout=args.timeout)
        extras.append({"file": name, "status": res["status"] or res["error"], "bytes": len(res["body"] or b"")})
    snippet_rows = []
    for path in paths:
        res = baseline.get(path) or sc.fetch(origin + path, BROWSER_UA, timeout=args.timeout)
        snippet_rows.append({"path": path, "status": res["status"], "flags": "; ".join(snippet_flags(res)) or "none"})

    out = sc.ensure_dir(args.out)
    sc.write_csv(out / "ai_access.csv", rows, ["bot", "vendor", "purpose", "path", "robots", "matched_rule", "group",
                                               "probe_status", "probe_note"])
    matrix = []
    for token, vendor, purpose, _, _ in BOTS:
        bot_rows = [r for r in rows if r["bot"] == token]
        verdicts = {r["path"]: r["robots"] for r in bot_rows}
        probed = [r for r in bot_rows if r["probe_status"]]
        anomalies = sum(1 for r in probed if r["probe_note"])
        probe = (f"{anomalies} anomalies" if anomalies else "ok") if probed else "not probed"
        matrix.append({"bot": token, "vendor": vendor, "purpose": purpose,
                       **{f"p{i}": verdicts[p] for i, p in enumerate(paths)}, "probe": probe})
    columns = [("bot", "Crawler"), ("vendor", "Vendor"), ("purpose", "Purpose")] + \
              [(f"p{i}", p) for i, p in enumerate(paths)] + ([("probe", "Probe")] if args.probe else [])
    probe_flags = [r for r in rows if r["probe_note"]]
    training_blocked = sorted({r["bot"] for r in rows if r["robots"] == "BLOCKED" and r["purpose"].startswith("training")})

    visibility = [r for r in rows if r["purpose"] in ("search", "user")]
    google_ok = {r["path"] for r in rows if r["bot"] == "Googlebot" and r["robots"] == "allowed"}
    google_blocked = sorted({r["path"] for r in rows if r["bot"] == "Googlebot" and r["robots"] == "BLOCKED"})
    selective = defaultdict(list)
    for r in visibility:
        if r["robots"] == "BLOCKED" and r["path"] in google_ok:
            selective[r["bot"]].append(r["path"])
    md = [f"# Search and AI crawler access: {origin}", "",
          f"Generated {date.today().isoformat()} by ai_access_check.py. robots.txt: {robots_state}. "
          f"Declared sitemaps: {len(robots.sitemaps)}.", "",
          "## Bottom line", ""]
    if selective:
        detail = "; ".join(f"{bot} on {', '.join(ps)}" for bot, ps in sorted(selective.items()))
        md.append(f"- **Selective visibility block**: {detail}. Googlebot may crawl these paths but these search or "
                  "answer-engine crawlers may not, so the pages cannot be cited there. Confirm it is deliberate.")
    if google_blocked:
        md.append(f"- Blocked for Googlebot too: {', '.join(google_blocked)}. Fine for private areas; a problem if "
                  "these paths should rank.")
    if not selective and not google_blocked:
        md.append("- robots.txt allows every search and user-fetch crawler on the tested paths.")
    md.append(f"- Training crawlers blocked: {', '.join(training_blocked) if training_blocked else 'none'} "
              "(a business decision; blocking Google-Extended does not affect Search or AI Overviews).")
    if args.probe:
        md.append(f"- Live probes: {len(probe_flags)} anomalies. " +
                  ("Confirm them in CDN/WAF logs and bot settings before acting." if probe_flags else
                   "No difference between crawler and browser responses."))
    else:
        md.append("- Live probes not run (add --probe to compare crawler and browser responses).")
    snippet_issues = [s for s in snippet_rows if s["flags"] != "none"]
    md.append(f"- Snippet controls: {len(snippet_issues)} of {len(snippet_rows)} tested paths carry directives "
              "that limit snippets or AI Overviews." if snippet_issues else
              "- No snippet-limiting directives on the tested paths.")
    md += ["", "## robots.txt verdict per crawler", "", sc.md_table(matrix, columns, limit=len(matrix)),
           *(["## Probe anomalies", "",
              sc.md_table(probe_flags, [("bot", "Crawler"), ("path", "Path"), ("probe_status", "HTTP"),
                                        ("probe_note", "Note")], limit=len(probe_flags))] if probe_flags else []),
           "## Snippet controls on tested paths", "",
           sc.md_table(snippet_rows, [("path", "Path"), ("status", "HTTP"), ("flags", "Flags")], limit=len(snippet_rows)),
           "## Other files", "",
           sc.md_table(extras, [("file", "File"), ("status", "HTTP"), ("bytes", "Bytes")]),
           "## Purpose of each crawler group", ""]
    md += [f"- **{k}**: {v}" for k, v in PURPOSE_NOTE.items()]
    md += ["- llms.txt is optional and low priority; no major engine has confirmed using it.",
           "- Robots tokens and user agents change; verify against vendor documentation (references/freshness.md).", ""]
    (out / "ai_access.md").write_text("\n".join(md), encoding="utf-8")

    print(f"robots.txt: {robots_state}")
    for bot, ps in sorted(selective.items()):
        print(f"Selective block: {bot} on {', '.join(ps)}")
    if google_blocked:
        print("Blocked for Googlebot too: " + ", ".join(google_blocked))
    if args.probe:
        print(f"Probe anomalies: {len(probe_flags)}")
    print(f"Outputs written to {out.resolve()}")


if __name__ == "__main__":
    main()
