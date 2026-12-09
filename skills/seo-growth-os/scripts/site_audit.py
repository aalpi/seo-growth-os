#!/usr/bin/env python3
"""Polite technical SEO crawler (standard library only, raw HTML, no JavaScript rendering).

Crawls breadth-first from a start URL, then checks sitemap URLs that links did not reach, and reports:
status codes, redirects and chains, indexability (meta robots, X-Robots-Tag, canonical), titles and
descriptions with SERP pixel widths, H1s, word count, structured data types, hreflang, images,
mixed content, click depth, inlinks, internal PageRank, orphans and robots.txt blocks.

Outputs (in --out): pages.csv, issues.csv, sections.csv, links.csv (with --save-links),
summary.json, audit_summary.md

Crawl only sites you are authorized to audit. Keep the default delay (0.5 s between requests)
or slow down for fragile servers.

Examples:
  python site_audit.py https://www.example.com --max-pages 500 --out out/crawl
  python site_audit.py https://www.example.com --priority-pattern "/(category|product)/" --exclude "[?&]sort="
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seo_common as sc  # noqa: E402

REDIRECTS = {301, 302, 303, 307, 308}
STATIC_EXT = re.compile(r"\.(?:jpe?g|png|gif|webp|avif|svg|ico|bmp|tiff?|css|js|mjs|json|xml|txt|pdf|zip|rar|7z|"
                        r"gz|mp4|webm|mov|avi|mp3|wav|woff2?|ttf|eot|otf|exe|dmg|apk|docx?|xlsx?|pptx?|csv)$", re.I)
HREFLANG_RE = re.compile(r"^(x-default|[a-z]{2,3}(-[a-z]{4})?(-([a-z]{2}|\d{3}))?)$", re.I)
SKIP_LINK = ("mailto:", "tel:", "javascript:", "data:", "#", "sms:", "whatsapp:")

ISSUES = {
    "robots_5xx": ("P0", "robots.txt returns 5xx (Google pauses crawling)"),
    "server_error": ("P0", "Server error (5xx) or no response"),
    "broken_internal": ("P1", "Internally linked URL returns 4xx"),
    "redirect_loop": ("P1", "Redirect loop"),
    "canonical_to_bad": ("P1", "Canonical target is not an indexable 200 page"),
    "noindex_in_sitemap": ("P1", "noindex page listed in a sitemap"),
    "possible_csr": ("P1", "Almost no text in raw HTML (possible client-side rendering)"),
    "title_missing": ("P1", "Missing title"),
    "redirect_chain": ("P2", "Redirect chain (2+ hops)"),
    "links_to_redirect": ("P2", "Internal links point to a redirect"),
    "sitemap_non200": ("P2", "Sitemap URL does not return 200"),
    "sitemap_canonicalized": ("P2", "Sitemap URL is canonicalized to another URL"),
    "sitemap_blocked": ("P2", "Sitemap URL blocked by robots.txt"),
    "orphan": ("P2", "Orphan page (in sitemap, no internal links found)"),
    "deep_page": ("P2", "Indexable page deeper than 4 clicks"),
    "duplicate_title": ("P2", "Duplicate title across indexable pages"),
    "multiple_canonicals": ("P2", "Multiple canonical tags"),
    "slow_response": ("P2", "Slow response (over 1.5 s)"),
    "invalid_jsonld": ("P2", "Invalid JSON-LD block"),
    "hreflang_invalid": ("P2", "Invalid hreflang code"),
    "hreflang_no_self": ("P2", "hreflang set without a self-reference"),
    "hreflang_no_return": ("P2", "hreflang alternate does not link back"),
    "mixed_content": ("P2", "HTTP resources on an HTTPS page"),
    "meta_refresh": ("P2", "Meta refresh redirect"),
    "no_viewport": ("P2", "Missing viewport meta tag"),
    "html_truncated": ("P2", "HTML larger than the download limit"),
    "googlebot_blocked": ("P3", "Linked URL blocked for Googlebot by robots.txt"),
    "title_long": ("P3", "Title likely truncated (over 580 px)"),
    "title_short": ("P3", "Very short title (under 200 px)"),
    "desc_missing": ("P3", "Missing meta description"),
    "desc_long": ("P3", "Meta description likely truncated (over 920 px)"),
    "duplicate_desc": ("P3", "Duplicate meta description"),
    "h1_missing": ("P3", "Missing H1"),
    "h1_multiple": ("P3", "Multiple H1 tags"),
    "thin": ("P3", "Thin content in raw HTML (under 150 words)"),
    "img_alt": ("P3", "Images without alt attribute"),
    "img_dims": ("P3", "Images without width and height (CLS risk)"),
    "nofollow_internal": ("P3", "Page links internally with rel=nofollow"),
    "no_lang": ("P3", "Missing html lang attribute"),
    "canonical_missing": ("P3", "Missing canonical tag"),
    "canonical_cross_domain": ("P3", "Canonical points to another domain"),
    "home_no_org_schema": ("P3", "Homepage lacks Organization or WebSite structured data"),
    "large_html": ("P3", "Large HTML document (over 2 MB)"),
}


class PageParser(HTMLParser):
    SKIP_TEXT = {"script", "style", "noscript", "template", "svg"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = None
        self.title = None
        self.meta_description = None
        self.meta_robots: list[str] = []
        self.canonicals: list[str] = []
        self.hreflang: list[tuple[str, str]] = []
        self.viewport = False
        self.base_href = None
        self.meta_refresh = None
        self.h1: list[str] = []
        self.h2_count = 0
        self.links: list[tuple[str, str, str]] = []
        self.images = 0
        self.images_no_alt = 0
        self.images_no_dims = 0
        self.insecure = 0
        self.scripts = 0
        self.jsonld: list[str] = []
        self.microdata: set[str] = set()
        self.text: list[str] = []
        self._skip = 0
        self._in_title = False
        self._title_buf: list[str] = []
        self._h1_depth = 0
        self._h1_buf: list[str] = []
        self._a_stack: list[list] = []
        self._in_jsonld = False
        self._jsonld_buf: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v if v is not None else "") for k, v in attrs}
        if "itemtype" in a:
            for t in a["itemtype"].split():
                self.microdata.add(t.rstrip("/").rsplit("/", 1)[-1])
        if tag == "html":
            self.lang = a.get("lang") or self.lang
        elif tag == "title" and self.title is None and self._skip == 0:
            self._in_title, self._title_buf = True, []
        elif tag == "meta":
            name = (a.get("name") or a.get("property") or "").lower()
            content = a.get("content", "")
            if name == "description" and self.meta_description is None:
                self.meta_description = " ".join(content.split())
            elif name in ("robots", "googlebot"):
                self.meta_robots.append(content.lower())
            elif name == "viewport":
                self.viewport = True
            if a.get("http-equiv", "").lower() == "refresh":
                self.meta_refresh = content
        elif tag == "link":
            rel = a.get("rel", "").lower().split()
            href = a.get("href", "")
            if "canonical" in rel:
                self.canonicals.append(href)
            if "alternate" in rel and a.get("hreflang"):
                self.hreflang.append((a["hreflang"], href))
            if "stylesheet" in rel and href.startswith("http://"):
                self.insecure += 1
        elif tag == "base" and a.get("href"):
            self.base_href = a["href"]
        elif tag == "a":
            self._a_stack.append([a.get("href"), a.get("rel", "").lower(), []])
        elif tag == "img":
            self.images += 1
            if "alt" not in a:
                self.images_no_alt += 1
            elif self._a_stack:
                self._a_stack[-1][2].append(" " + a["alt"] + " ")
            if not ("width" in a and "height" in a):
                self.images_no_dims += 1
            if (a.get("src") or "").startswith("http://"):
                self.insecure += 1
        elif tag in ("script", "iframe"):
            if tag == "script":
                self.scripts += 1
                if a.get("type", "").lower().strip() == "application/ld+json":
                    self._in_jsonld, self._jsonld_buf = True, []
            if (a.get("src") or "").startswith("http://"):
                self.insecure += 1
        elif tag == "h1":
            self._h1_depth += 1
            if self._h1_depth == 1:
                self._h1_buf = []
        elif tag == "h2":
            self.h2_count += 1
        if tag in self.SKIP_TEXT:
            self._skip += 1

    def handle_endtag(self, tag):
        if tag in self.SKIP_TEXT and self._skip > 0:
            self._skip -= 1
        if tag == "title" and self._in_title:
            self._in_title = False
            self.title = " ".join("".join(self._title_buf).split())
        elif tag == "script" and self._in_jsonld:
            self._in_jsonld = False
            self.jsonld.append("".join(self._jsonld_buf))
        elif tag == "h1" and self._h1_depth:
            self._h1_depth -= 1
            if self._h1_depth == 0:
                self.h1.append(" ".join("".join(self._h1_buf).split()))
        elif tag == "a" and self._a_stack:
            href, rel, parts = self._a_stack.pop()
            self.links.append((href, rel, " ".join("".join(parts).split())))

    def handle_data(self, data):
        if self._in_jsonld:
            self._jsonld_buf.append(data)
            return
        if self._in_title:
            self._title_buf.append(data)
        if self._h1_depth:
            self._h1_buf.append(data)
        for entry in self._a_stack:
            entry[2].append(data)
        if self._skip == 0:
            self.text.append(data)

    def close(self):
        super().close()
        while self._a_stack:
            href, rel, parts = self._a_stack.pop()
            self.links.append((href, rel, " ".join("".join(parts).split())))


def jsonld_types(blocks):
    types, errors = set(), 0
    for block in blocks:
        text = block.strip().replace("<![CDATA[", "").replace("]]>", "")
        if not text:
            continue
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            errors += 1
            continue
        roots = data if isinstance(data, list) else [data]
        for node in roots:
            if not isinstance(node, dict):
                continue
            graph = node.get("@graph")
            for item in (graph if isinstance(graph, list) else [node]):
                if isinstance(item, dict):
                    t = item.get("@type")
                    if isinstance(t, str):
                        types.add(t)
                    elif isinstance(t, list):
                        types.update(x for x in t if isinstance(x, str))
    return sorted(types), errors


class Auditor:
    def __init__(self, args):
        self.args = args
        self.start = sc.normalize_url(args.url)
        if not self.start:
            raise SystemExit(f"Invalid start URL: {args.url}")
        parts = urlsplit(self.start)
        self.origin = f"{parts.scheme}://{parts.netloc}"
        host = parts.hostname
        self.site_hosts = {host, host[4:] if host.startswith("www.") else "www." + host}
        self.ua = args.user_agent
        self.robots_token = args.user_agent.split("/")[0].strip().lower() or "*"
        self.limiter = sc.RateLimiter(args.delay)
        self.include = re.compile(args.include) if args.include else None
        self.exclude = re.compile(args.exclude) if args.exclude else None
        self.priority = re.compile(args.priority_pattern) if args.priority_pattern else None
        self.pages: dict[str, dict] = {}
        self.discovered: dict[str, int] = {}
        self.inlinks: Counter = Counter()
        self.nofollow_out: Counter = Counter()
        self.edges: list[tuple[str, str, bool]] = []
        self.link_rows: list[dict] = []
        self.blocked: Counter = Counter()
        self.sitemap_urls: list[str] = []
        self.sitemap_files: list[str] = []
        self.sitemap_errors: list[tuple[str, str]] = []
        self.robots = sc.RobotsTxt("")
        self.robots_status = None
        self.issues: list[dict] = []

    # -- helpers -----------------------------------------------------------
    def internal(self, url: str) -> bool:
        return urlsplit(url).hostname in self.site_hosts

    @staticmethod
    def path_of(url: str) -> str:
        p = urlsplit(url)
        return (p.path or "/") + (f"?{p.query}" if p.query else "")

    def queueable(self, url: str) -> bool:
        if not self.internal(url) or STATIC_EXT.search(urlsplit(url).path):
            return False
        if self.include and not self.include.search(url):
            return False
        if self.exclude and self.exclude.search(url):
            return False
        return True

    def robots_ok(self, url: str) -> bool:
        if self.args.ignore_robots:
            return True
        return self.robots.evaluate(self.robots_token, self.path_of(url))[0]

    def add_issue(self, code: str, url: str, detail: str = ""):
        severity, title = ISSUES[code]
        self.issues.append({"severity": severity, "code": code, "issue": title, "url": url, "detail": detail})

    # -- fetching ----------------------------------------------------------
    def fetch_page(self, url: str) -> dict:
        self.limiter.wait()
        res = sc.fetch(url, self.ua, timeout=self.args.timeout, max_bytes=self.args.max_bytes)
        headers = res["headers"] or {}
        content_type = (headers.get("Content-Type") or "").split(";")[0].strip().lower()
        rec = {"url": url, "status": res["status"], "error": res["error"] or "",
               "response_ms": round(res["elapsed_ms"]), "content_type": content_type,
               "x_robots_tag": headers.get("X-Robots-Tag") or "", "html_bytes": len(res["body"]),
               "truncated": res["truncated"], "is_html": False, "_links": []}
        location = headers.get("Location")
        if res["status"] in REDIRECTS and location:
            rec["redirect_to"] = sc.normalize_url(location, url) or location
        if res["status"] == 200 and "html" in content_type:
            parser = PageParser()
            try:
                parser.feed(sc.decode_body(res["body"], headers))
                parser.close()
            except Exception as exc:  # malformed markup should not stop the crawl
                rec["error"] = f"parse error: {exc}"
            base = urljoin(url, parser.base_href) if parser.base_href else url
            canonicals = [sc.normalize_url(c, base) for c in parser.canonicals if c.strip()]
            canonicals = [c for c in canonicals if c]
            internal_links, external = [], 0
            for href, rel, anchor in parser.links:
                if not href or href.strip().lower().startswith(SKIP_LINK):
                    continue
                target = sc.normalize_url(href, base)
                if not target:
                    continue
                if self.internal(target):
                    internal_links.append((target, "nofollow" in rel, anchor))
                else:
                    external += 1
            types, jsonld_errors = jsonld_types(parser.jsonld)
            title = parser.title
            desc = parser.meta_description
            rec.update({
                "is_html": True, "lang": parser.lang or "", "title": title,
                "title_len": len(title) if title else 0,
                "title_px": round(sc.text_width_px(title or "", sc.TITLE_FONT_PX)),
                "meta_description": desc or "",
                "desc_px": round(sc.text_width_px(desc or "", sc.DESC_FONT_PX)),
                "meta_robots": ", ".join(parser.meta_robots), "canonical": canonicals[0] if canonicals else "",
                "canonical_count": len(canonicals), "h1_count": len(parser.h1),
                "h1": parser.h1[0] if parser.h1 else "", "h2_count": parser.h2_count,
                "word_count": len(re.findall(r"\w+", " ".join(parser.text))), "scripts": parser.scripts,
                "outlinks_internal": len(internal_links), "outlinks_external": external,
                "schema_types": types, "jsonld_errors": jsonld_errors, "microdata_types": sorted(parser.microdata),
                "hreflang": [(h.lower(), sc.normalize_url(u, base) or u) for h, u in parser.hreflang],
                "viewport": parser.viewport, "meta_refresh": parser.meta_refresh or "",
                "images": parser.images, "images_no_alt": parser.images_no_alt,
                "images_no_dims": parser.images_no_dims, "insecure_resources": parser.insecure,
                "_links": internal_links,
            })
        return rec

    def collect_sitemaps(self, seeds: list[str]):
        queue, seen, urls = list(dict.fromkeys(seeds)), set(), []
        while queue and len(seen) < self.args.max_sitemaps and len(urls) < self.args.max_sitemap_urls:
            sm = queue.pop(0)
            if sm in seen:
                continue
            seen.add(sm)
            self.limiter.wait()
            res, _ = sc.fetch_follow(sm, self.ua, timeout=self.args.timeout, max_bytes=50_000_000,
                                     accept="application/xml,text/xml,*/*;q=0.8")
            if res["status"] != 200:
                self.sitemap_errors.append((sm, str(res["status"] or res["error"])))
                continue
            try:
                root = ET.fromstring(res["body"])
            except ET.ParseError:
                self.sitemap_errors.append((sm, "XML parse error"))
                continue
            local = lambda el: el.tag.rsplit("}", 1)[-1].lower()  # noqa: E731
            kind = local(root)
            for child in root:
                if local(child) not in ("url", "sitemap"):
                    continue
                for sub in child:
                    if local(sub) == "loc" and sub.text:
                        (queue if kind == "sitemapindex" else urls).append(sub.text.strip())
        self.sitemap_files = sorted(seen)
        self.sitemap_urls = list(dict.fromkeys(urls))[: self.args.max_sitemap_urls]

    # -- crawl ---------------------------------------------------------------
    def register(self, rec: dict, depth: int, queue_new: bool) -> list[str]:
        new = []
        for target, nofollow, anchor in rec.get("_links", []):
            self.inlinks[target] += 1
            if nofollow:
                self.nofollow_out[rec["url"]] += 1
            self.edges.append((rec["url"], target, nofollow))
            if self.args.save_links:
                self.link_rows.append({"source": rec["url"], "target": target, "anchor": anchor,
                                       "nofollow": "yes" if nofollow else "no"})
            if queue_new and target not in self.discovered and self.queueable(target):
                self.discovered[target] = depth + 1
                if self.robots_ok(target):
                    new.append(target)
                else:
                    self.blocked[target] += 1
        target = rec.get("redirect_to")
        if queue_new and target and target not in self.discovered and self.queueable(target) and self.robots_ok(target):
            self.discovered[target] = depth + 1
            new.append(target)
        return new

    def crawl(self):
        robots_res, _ = sc.fetch_follow(f"{self.origin}/robots.txt", self.ua, timeout=self.args.timeout,
                                        accept="text/plain,*/*;q=0.8")
        self.robots_status = robots_res["status"]
        if robots_res["status"] == 200:
            self.robots = sc.RobotsTxt(sc.decode_body(robots_res["body"], robots_res["headers"]))
        elif robots_res["status"] and robots_res["status"] >= 500:
            self.add_issue("robots_5xx", f"{self.origin}/robots.txt", f"HTTP {robots_res['status']}")
        if not self.args.no_sitemap:
            seeds = self.robots.sitemaps or [f"{self.origin}/sitemap.xml"]
            self.collect_sitemaps(seeds + (self.args.sitemap or []))
        frontier, depth = [self.start], 0
        self.discovered[self.start] = 0
        with ThreadPoolExecutor(max_workers=self.args.workers) as pool:
            while frontier and len(self.pages) < self.args.max_pages:
                batch = frontier[: self.args.max_pages - len(self.pages)]
                next_frontier = []
                for rec in pool.map(self.fetch_page, batch):
                    rec["depth"], rec["found_via"] = depth, "crawl"
                    self.pages[rec["url"]] = rec
                    next_frontier.extend(self.register(rec, depth, True))
                print(f"  depth {depth}: {len(batch)} fetched, {len(self.pages)} total", flush=True)
                frontier, depth = next_frontier, depth + 1
            budget = self.args.max_pages - len(self.pages)
            if budget > 0 and self.sitemap_urls:
                extra = []
                for u in self.sitemap_urls:
                    n = sc.normalize_url(u)
                    if n and n not in self.pages and self.queueable(n) and self.robots_ok(n):
                        extra.append(n)
                extra = list(dict.fromkeys(extra))[:budget]
                for rec in pool.map(self.fetch_page, extra):
                    rec["depth"], rec["found_via"] = None, "sitemap"
                    self.pages[rec["url"]] = rec
                    self.register(rec, 0, False)
                if extra:
                    print(f"  sitemap-only URLs checked: {len(extra)}", flush=True)

    # -- analysis ------------------------------------------------------------
    def analyze(self):
        pages = self.pages
        sitemap_set = {sc.normalize_url(u) for u in self.sitemap_urls}
        sitemap_set.discard(None)
        for url, rec in pages.items():
            rec["in_sitemap"] = "yes" if url in sitemap_set else "no"
            rec["inlinks"] = self.inlinks.get(url, 0)
            rec["blocked_for_googlebot"] = "no" if self.robots.evaluate("googlebot", self.path_of(url))[0] else "yes"
            rec["priority"] = "yes" if self.priority and self.priority.search(url) else ""
            if rec["status"] in REDIRECTS:
                hops, seen, cur, loop = 0, {url}, url, False
                while True:
                    r = pages.get(cur)
                    if not r or r["status"] not in REDIRECTS or not r.get("redirect_to"):
                        break
                    cur = r["redirect_to"]
                    hops += 1
                    if cur in seen:
                        loop = True
                        break
                    seen.add(cur)
                    if hops > 10:
                        break
                rec.update({"redirect_hops": hops, "redirect_final": cur, "redirect_loop": loop})

        # indexability
        for url, rec in pages.items():
            status = rec["status"]
            reason = ""
            if status is None:
                reason = f"no response ({rec['error']})"
            elif status in REDIRECTS:
                reason = f"redirect {status}"
            elif status != 200:
                reason = f"HTTP {status}"
            elif not rec["is_html"]:
                reason = "non-HTML"
            else:
                robots_meta = f"{rec.get('meta_robots', '')} {rec.get('x_robots_tag', '')}".lower()
                if "noindex" in robots_meta or re.search(r"\bnone\b", robots_meta):
                    reason = "noindex"
                elif rec.get("canonical") and rec["canonical"] != url:
                    reason = "canonicalized"
            rec["indexable"] = "yes" if not reason else "no"
            rec["indexability"] = reason or "indexable"
            if rec["is_html"]:
                c = rec.get("canonical")
                rec["canonical_status"] = "missing" if not c else ("self" if c == url else "other")

        self.compute_pagerank()
        self.find_issues()

    def compute_pagerank(self):
        nodes = [u for u, r in self.pages.items() if r["is_html"] and r["status"] == 200]
        if not nodes:
            return
        idx = {u: i for i, u in enumerate(nodes)}
        outs = defaultdict(set)
        for src, dst, nofollow in self.edges:
            if nofollow or src not in idx:
                continue
            target = self.pages.get(dst, {}).get("redirect_final", dst) if dst in self.pages else dst
            if target in idx and target != src:
                outs[idx[src]].add(idx[target])
        n, damping = len(nodes), 0.85
        pr = [1.0 / n] * n
        for _ in range(40):
            new = [(1 - damping) / n] * n
            dangling = sum(pr[i] for i in range(n) if i not in outs)
            for i, targets in outs.items():
                share = damping * pr[i] / len(targets)
                for j in targets:
                    new[j] += share
            if dangling:
                add = damping * dangling / n
                new = [v + add for v in new]
            pr = new
        top = max(pr)
        for u, i in idx.items():
            self.pages[u]["internal_pagerank"] = round(100 * pr[i] / top, 2)

    def find_issues(self):
        pages = self.pages
        home = sc.normalize_url(self.start)
        titles, descs = defaultdict(list), defaultdict(list)
        for url, rec in pages.items():
            s = rec["status"]
            if s is None or (s and s >= 500):
                self.add_issue("server_error", url, rec["error"] or f"HTTP {s}")
            elif 400 <= s < 500 and rec["inlinks"]:
                self.add_issue("broken_internal", url, f"HTTP {s}, linked from {rec['inlinks']} internal links")
            if s in REDIRECTS:
                if rec.get("redirect_loop"):
                    self.add_issue("redirect_loop", url, f"-> {rec.get('redirect_to')}")
                elif rec.get("redirect_hops", 0) >= 2:
                    self.add_issue("redirect_chain", url, f"{rec['redirect_hops']} hops -> {rec.get('redirect_final')}")
                if rec["inlinks"]:
                    self.add_issue("links_to_redirect", url, f"{rec['inlinks']} internal links -> {rec.get('redirect_to')}")
            if rec["in_sitemap"] == "yes":
                if s != 200:
                    self.add_issue("sitemap_non200", url, f"HTTP {s}")
                elif rec.get("indexability") == "noindex":
                    self.add_issue("noindex_in_sitemap", url)
                elif rec.get("indexability") == "canonicalized":
                    self.add_issue("sitemap_canonicalized", url, f"canonical -> {rec.get('canonical')}")
                if rec["inlinks"] == 0 and rec.get("found_via") == "sitemap" and s == 200:
                    self.add_issue("orphan", url)
            if rec["truncated"]:
                self.add_issue("html_truncated", url, f"over {self.args.max_bytes:,} bytes")
            if rec["response_ms"] > 1500 and s == 200:
                self.add_issue("slow_response", url, f"{rec['response_ms']} ms")
            if not rec["is_html"]:
                continue
            indexable = rec["indexable"] == "yes"
            title, desc = rec.get("title"), rec.get("meta_description")
            if not title:
                self.add_issue("title_missing", url)
            else:
                if rec["title_px"] > sc.TITLE_PX_LIMIT:
                    self.add_issue("title_long", url, f"{rec['title_px']} px: {title}")
                elif rec["title_px"] < 200:
                    self.add_issue("title_short", url, f"{rec['title_px']} px: {title}")
                if indexable:
                    titles[sc.fold(title)].append(url)
            if not desc:
                self.add_issue("desc_missing", url)
            else:
                if rec["desc_px"] > sc.DESC_PX_LIMIT:
                    self.add_issue("desc_long", url, f"{rec['desc_px']} px")
                if indexable:
                    descs[sc.fold(desc)].append(url)
            if rec["h1_count"] == 0:
                self.add_issue("h1_missing", url)
            elif rec["h1_count"] > 1:
                self.add_issue("h1_multiple", url, f"{rec['h1_count']} H1 tags")
            if rec["canonical_count"] > 1:
                self.add_issue("multiple_canonicals", url, f"{rec['canonical_count']} canonical tags")
            if rec["canonical_status"] == "missing" and s == 200:
                self.add_issue("canonical_missing", url)
            elif rec["canonical_status"] == "other":
                target = rec["canonical"]
                if not self.internal(target):
                    self.add_issue("canonical_cross_domain", url, f"-> {target}")
                elif target in pages and pages[target].get("indexable") != "yes":
                    self.add_issue("canonical_to_bad", url, f"-> {target} ({pages[target].get('indexability')})")
            if indexable:
                if rec["word_count"] < 50 and rec["scripts"] >= 1:
                    self.add_issue("possible_csr", url, f"{rec['word_count']} words, {rec['scripts']} scripts")
                elif rec["word_count"] < 150:
                    self.add_issue("thin", url, f"{rec['word_count']} words")
                if rec.get("depth") is not None and rec["depth"] > 4:
                    self.add_issue("deep_page", url, f"depth {rec['depth']}")
            if rec["jsonld_errors"]:
                self.add_issue("invalid_jsonld", url, f"{rec['jsonld_errors']} block(s)")
            if rec["insecure_resources"] and url.startswith("https://"):
                self.add_issue("mixed_content", url, f"{rec['insecure_resources']} http:// resources")
            if rec["meta_refresh"]:
                self.add_issue("meta_refresh", url, rec["meta_refresh"])
            if not rec["viewport"]:
                self.add_issue("no_viewport", url)
            if not rec["lang"]:
                self.add_issue("no_lang", url)
            if rec["images_no_alt"]:
                self.add_issue("img_alt", url, f"{rec['images_no_alt']} of {rec['images']}")
            if rec["images_no_dims"]:
                self.add_issue("img_dims", url, f"{rec['images_no_dims']} of {rec['images']}")
            if rec["html_bytes"] > 2_000_000:
                self.add_issue("large_html", url, f"{rec['html_bytes']:,} bytes")
            if rec["hreflang"]:
                codes = [h for h, _ in rec["hreflang"]]
                bad = [h for h in codes if not HREFLANG_RE.match(h)]
                if bad:
                    self.add_issue("hreflang_invalid", url, ", ".join(bad))
                if url not in {u for _, u in rec["hreflang"]}:
                    self.add_issue("hreflang_no_self", url)
                for _, alt in rec["hreflang"]:
                    other = pages.get(alt)
                    if other and other.get("is_html") and alt != url and url not in {u for _, u in other.get("hreflang", [])}:
                        self.add_issue("hreflang_no_return", url, f"{alt} does not reference this URL")
            if url == home and not ({"Organization", "WebSite"} & set(rec["schema_types"]) or
                                    any(t.endswith("Organization") or t in ("LocalBusiness", "Corporation")
                                        for t in rec["schema_types"])):
                self.add_issue("home_no_org_schema", url)
        for group in titles.values():
            if len(group) > 1:
                for u in group:
                    self.add_issue("duplicate_title", u, f"{len(group)} pages share this title")
        for group in descs.values():
            if len(group) > 1:
                for u in group:
                    self.add_issue("duplicate_desc", u, f"{len(group)} pages share this description")
        for source, count in self.nofollow_out.items():
            self.add_issue("nofollow_internal", source, f"{count} internal links marked nofollow on this page")
        sitemap_norm = {sc.normalize_url(u) for u in self.sitemap_urls}
        for u in sitemap_norm:
            if u and self.queueable(u) and not self.robots_ok(u):
                self.add_issue("sitemap_blocked", u)
        for target, count in self.blocked.items():
            if not self.robots.evaluate("googlebot", self.path_of(target))[0]:
                self.add_issue("googlebot_blocked", target, f"linked {count} times")

    # -- output ----------------------------------------------------------------
    def write(self):
        out = sc.ensure_dir(self.args.out)
        pages = sorted(self.pages.values(), key=lambda r: (r.get("depth") is None, r.get("depth") or 0, r["url"]))
        cols = ["url", "found_via", "depth", "status", "content_type", "redirect_to", "redirect_hops",
                "redirect_final", "indexable", "indexability", "canonical", "canonical_status", "meta_robots",
                "x_robots_tag", "title", "title_len", "title_px", "meta_description", "desc_px", "h1_count", "h1",
                "h2_count", "word_count", "inlinks", "outlinks_internal", "outlinks_external", "internal_pagerank",
                "schema_types", "microdata_types", "lang", "response_ms", "html_bytes", "in_sitemap",
                "blocked_for_googlebot", "images", "images_no_alt", "images_no_dims", "insecure_resources",
                "priority", "error"]
        sc.write_csv(out / "pages.csv", pages, cols)
        order = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
        self.issues.sort(key=lambda i: (order[i["severity"]], i["code"], i["url"]))
        sc.write_csv(out / "issues.csv", self.issues, ["severity", "code", "issue", "url", "detail"])
        if self.args.save_links:
            sc.write_csv(out / "links.csv", self.link_rows, ["source", "target", "anchor", "nofollow"])

        sections = defaultdict(lambda: {"pages": 0, "indexable": 0, "depth": [], "pr": [], "words": []})
        for r in pages:
            seg = "/" + (urlsplit(r["url"]).path.strip("/").split("/")[0] if urlsplit(r["url"]).path.strip("/") else "")
            s = sections[seg]
            s["pages"] += 1
            s["indexable"] += r.get("indexable") == "yes"
            if r.get("depth") is not None:
                s["depth"].append(r["depth"])
            if r.get("internal_pagerank") is not None:
                s["pr"].append(r["internal_pagerank"])
            if r.get("word_count") is not None:
                s["words"].append(r["word_count"])
        section_rows = [{"section": k, "pages": v["pages"], "indexable": v["indexable"],
                         "avg_depth": statistics.mean(v["depth"]) if v["depth"] else None,
                         "avg_internal_pagerank": statistics.mean(v["pr"]) if v["pr"] else None,
                         "median_words": statistics.median(v["words"]) if v["words"] else None}
                        for k, v in sections.items()]
        section_rows.sort(key=lambda x: -x["pages"])
        sc.write_csv(out / "sections.csv", section_rows, ["section", "pages", "indexable", "avg_depth",
                                                         "avg_internal_pagerank", "median_words"])

        statuses = Counter(str(r["status"]) for r in pages)
        html_ok = [r for r in pages if r["is_html"] and r["status"] == 200]
        indexable = [r for r in pages if r.get("indexable") == "yes"]
        issue_counts = Counter((i["severity"], i["code"]) for i in self.issues)
        examples = {}
        for i in self.issues:
            examples.setdefault(i["code"], i["url"])
        schema_counts = Counter(t for r in html_ok for t in r.get("schema_types", []))
        summary = {
            "start_url": self.start, "generated": datetime.now().isoformat(timespec="seconds"),
            "pages_crawled": len(pages), "html_200": len(html_ok), "indexable": len(indexable),
            "status_codes": dict(statuses), "robots_status": self.robots_status,
            "sitemap_files": self.sitemap_files, "sitemap_urls": len(self.sitemap_urls),
            "sitemap_errors": self.sitemap_errors,
            "issues": {f"{sev} {code}": n for (sev, code), n in sorted(issue_counts.items())},
            "schema_types": dict(schema_counts.most_common()),
            "avg_response_ms": round(statistics.mean(r["response_ms"] for r in pages)) if pages else None,
        }
        (out / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

        def count(prefix):
            return sum(n for code, n in statuses.items() if code.startswith(prefix))

        issue_rows = [{"severity": sev, "issue": ISSUES[code][1], "urls": n, "example": examples.get(code, "")}
                      for (sev, code), n in sorted(issue_counts.items(), key=lambda x: (x[0][0], -x[1]))]
        top_pr = sorted(html_ok, key=lambda r: -(r.get("internal_pagerank") or 0))
        words = [r["word_count"] for r in indexable if r.get("word_count") is not None]
        orphans = sum(1 for i in self.issues if i["code"] == "orphan")
        md = [f"# Technical SEO crawl: {self.start}", "",
              f"Generated {summary['generated']} by site_audit.py. Settings: max {self.args.max_pages} pages, "
              f"{self.args.delay}s delay, {self.args.workers} workers, robots.txt "
              f"{'ignored' if self.args.ignore_robots else 'respected'} (HTTP {self.robots_status}).", "",
              "## Health overview", "",
              sc.md_table([
                  {"m": "Pages crawled", "v": len(pages)},
                  {"m": "HTML pages returning 200", "v": len(html_ok)},
                  {"m": "Indexable pages", "v": len(indexable)},
                  {"m": "Redirects (3xx)", "v": count("3")},
                  {"m": "Client errors (4xx)", "v": count("4")},
                  {"m": "Server errors (5xx) or no response", "v": count("5") + statuses.get("None", 0)},
                  {"m": "Average response time (ms)", "v": summary["avg_response_ms"]},
                  {"m": "Median words on indexable pages", "v": statistics.median(words) if words else "n/a"},
                  {"m": "Sitemap files / URLs", "v": f"{len(self.sitemap_files)} / {len(self.sitemap_urls)}"},
                  {"m": "Orphan pages found via sitemaps", "v": orphans},
              ], [("m", "Metric"), ("v", "Value")], limit=20),
              "## Issues by severity", "",
              sc.md_table(issue_rows, [("severity", "Severity"), ("issue", "Issue"), ("urls", "URLs"),
                                       ("example", "Example")], limit=len(issue_rows) or 1),
              "## Internal PageRank: top pages", "",
              sc.md_table(top_pr, [("url", "URL"), ("internal_pagerank", "Internal PR"), ("inlinks", "Inlinks"),
                                   ("depth", "Depth")], 15)]
        if self.priority:
            pri = [r for r in html_ok if r.get("priority") == "yes"]
            ranked = {r["url"]: i + 1 for i, r in enumerate(top_pr)}
            for r in pri:
                r["pr_rank"] = ranked.get(r["url"])
            pri.sort(key=lambda r: r.get("pr_rank") or 10**9)
            md += ["## Priority pages (internal PageRank rank out of %d)" % len(top_pr), "",
                   sc.md_table(pri, [("url", "URL"), ("pr_rank", "PR rank"), ("internal_pagerank", "Internal PR"),
                                     ("inlinks", "Inlinks"), ("depth", "Depth"), ("indexable", "Indexable")], 25)]
        md += ["## Sections", "",
               sc.md_table(section_rows, [("section", "Section"), ("pages", "Pages"), ("indexable", "Indexable"),
                                          ("avg_depth", "Avg depth"), ("avg_internal_pagerank", "Avg internal PR")], 20),
               "## Structured data types (primary nodes)", "",
               sc.md_table([{"t": t, "n": n} for t, n in schema_counts.most_common()],
                           [("t", "Type"), ("n", "Pages")], 25),
               "## Limits of this crawl", "",
               "- Raw HTML only: JavaScript-rendered content and links are not seen. Compare with rendered HTML "
               "(URL Inspection or a rendering crawler) on JS-heavy templates.",
               f"- Limited to {self.args.max_pages} URLs; orphan detection only covers sitemap URLs that were checked.",
               "- Pixel widths approximate Google's desktop rendering (Arial metrics).",
               "- Severity follows references/technical-seo.md; confirm business impact with Search Console data.", ""]
        (out / "audit_summary.md").write_text("\n".join(md), encoding="utf-8")
        return out


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url", help="Start URL, e.g. https://www.example.com/")
    ap.add_argument("--max-pages", type=int, default=500, help="Maximum URLs to fetch (default 500)")
    ap.add_argument("--delay", type=float, default=0.5, help="Seconds between requests across all workers (default 0.5)")
    ap.add_argument("--workers", type=int, default=4, help="Parallel connections (default 4)")
    ap.add_argument("--timeout", type=float, default=20)
    ap.add_argument("--max-bytes", type=int, default=5_000_000, help="Max bytes read per page (default 5 MB)")
    ap.add_argument("--user-agent", default=sc.DEFAULT_UA)
    ap.add_argument("--include", help="Only crawl URLs matching this regex")
    ap.add_argument("--exclude", help="Skip URLs matching this regex")
    ap.add_argument("--priority-pattern", help="Regex for money pages, reported with their internal PageRank rank")
    ap.add_argument("--sitemap", action="append", help="Extra sitemap URL (repeatable)")
    ap.add_argument("--no-sitemap", action="store_true", help="Do not read sitemaps")
    ap.add_argument("--max-sitemaps", type=int, default=50)
    ap.add_argument("--max-sitemap-urls", type=int, default=50000)
    ap.add_argument("--ignore-robots", action="store_true", help="Crawl URLs disallowed by robots.txt (only with permission)")
    ap.add_argument("--save-links", action="store_true", help="Also write every internal link to links.csv")
    ap.add_argument("--out", default="site-audit", help="Output folder (default ./site-audit)")
    args = ap.parse_args(argv)
    auditor = Auditor(args)
    print(f"Crawling {auditor.start} (max {args.max_pages} pages, {args.delay}s delay)")
    auditor.crawl()
    auditor.analyze()
    out = auditor.write()
    sev = Counter(i["severity"] for i in auditor.issues)
    print(f"Pages: {len(auditor.pages)} | Issues: " + ", ".join(f"{k} {sev.get(k, 0)}" for k in ("P0", "P1", "P2", "P3")))
    print(f"Outputs written to {out.resolve()}")


if __name__ == "__main__":
    main()
