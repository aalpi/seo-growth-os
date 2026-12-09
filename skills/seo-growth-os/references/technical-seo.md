# Technical SEO

Purpose: make sure every page that matters can be discovered, crawled, rendered, indexed, consolidated to the right URL and served fast, and that low-value URLs do not waste crawl or dilute signals.

## Severity model (use in every audit)

| Severity | Definition | Response |
|---|---|---|
| P0 | Blocks crawling or indexing of money pages, causes traffic loss now, or is a security/legal risk | Fix within days; escalate |
| P1 | Material loss on important templates (wrong canonicals, broken internal links at scale, slow LCP on key templates) | Next sprint |
| P2 | Efficiency or quality problems (redirect chains, orphan pages, duplicate titles, thin facets) | Planned backlog |
| P3 | Hygiene (missing alt text, minor markup warnings) | Batch with other work |

Report each issue with: affected URL count, share of organic clicks affected, 3-5 example URLs, root cause (template, CMS setting, server rule), exact fix, owner, and how to verify.

## Audit procedure

1. **Search Console**: Page indexing (with reasons), Crawl Stats (host status, response codes, file types, Googlebot type), Core Web Vitals, HTTPS, Manual actions, Security issues, enhancement reports, Sitemaps. URL Inspection on 10-20 sample money pages: Google-selected vs user-declared canonical, rendered HTML, last crawl, mobile usability of the rendered page.
2. **Crawl** with `scripts/site_audit.py` (or Screaming Frog or Sitebulb when available; enable JavaScript rendering for JS-heavy sites and compare raw vs rendered).
3. **Reconcile four lists**: URLs in sitemaps, URLs found by crawling, URLs Google indexes or shows (Search Console pages), URLs that get organic landings (GA4). Mismatches reveal orphans, zombie pages, non-indexable URLs in sitemaps and indexed junk.
4. **Logs** when available (section below).
5. **Performance**: CrUX field data (PageSpeed Insights API or CrUX API) for the origin and each key template, then lab traces for the worst templates.
6. **Write tickets** with `templates/dev-ticket.md`.

## Crawling

- **robots.txt**: Google honours `allow`, `disallow`, `*` and `$`; the most specific (longest) matching rule wins and `allow` wins ties. `crawl-delay` is ignored by Google (Bing respects it). Content beyond 500 KiB is ignored. A 4xx response (other than 429) means "no restrictions"; persistent 5xx or 429 makes Google stop crawling the site: treat as P0. `noindex` in robots.txt is not supported. Never block CSS or JavaScript needed for rendering.
- **Blocking is not deindexing**: a URL disallowed in robots.txt can still be indexed (without content) if linked. To remove from the index use `noindex` (and leave the URL crawlable) or return 404/410.
- **Crawl budget** matters only for very large sites (around 1M+ URLs changing weekly), medium-large sites (10k+ URLs changing daily), or when many URLs sit in "Discovered - currently not indexed". Below that, focus on quality and internal links instead.
- **Infinite spaces**: calendars, sort orders, session IDs, tracking parameters, internal search results, faceted combinations. Control with consistent internal linking (link only to canonical forms), robots.txt disallow for parameters that never need indexing, and canonical tags for the rest. Google's faceted-navigation guidance: if facet URLs do not need to be indexed, prevent their crawling; if they do, use a consistent parameter order, return 404 for empty or nonsensical combinations, and avoid crawlable links to them in bulk.
- **Status codes**: 200 for content; 301/308 for permanent moves (consolidate signals), 302/307 only for genuinely temporary moves; 404 or 410 for removed content (410 is marginally faster); 503 with `Retry-After` for short maintenance only (long 503 periods lead to drops); never serve error pages with 200 (soft 404).
- **Googlebot limits**: it reads the first 15 MB of an HTML or supported text file; referenced resources are fetched separately with the same limit.
- **Mobile-first indexing** applies to all sites: content, links, structured data, metadata and media must be equivalent on the mobile version. Sites that do not work on mobile are not indexed.
- **IndexNow** notifies Bing, Yandex, Seznam, Naver and others instantly about changed URLs; Google does not use it. The Google Indexing API is officially only for JobPosting and livestream (BroadcastEvent) pages; do not use it for other content.
- **Staging**: protect with HTTP authentication or IP allow-lists; robots.txt alone does not keep linked staging URLs out of the index.

## Rendering and JavaScript

- Google renders with an evergreen Chromium after crawling; rendering can lag. Critical content, links, canonical, meta robots and structured data should be in the server response whenever possible (SSR, SSG or hybrid rendering). Dynamic rendering is a deprecated workaround.
- Most AI crawlers (OAI-SearchBot, ClaudeBot, PerplexityBot and similar) fetch HTML without executing JavaScript. Client-side-only content is invisible to them, so SSR is also a GEO requirement.
- Links must be `<a href="...">` with resolvable URLs. Google does not click buttons or rely on `onclick` handlers; fragment (`#`) routes are not separate URLs.
- Content loaded only after user interaction (tabs fetched on click, "load more" without paginated URLs) may not be indexed. Prefer content present in the DOM and paginated URLs behind infinite scroll.
- A `noindex` in the initial HTML stops rendering: removing it later with JavaScript does not work. Return real 404 status codes for missing routes in single-page apps (or add `noindex` server-side).
- Compare raw HTML vs rendered HTML (URL Inspection "View crawled page", or a headless browser). Large differences in word count, links or canonical are findings. `site_audit.py` reads raw HTML only and flags pages whose raw word count is suspiciously low.

## Indexing and canonicalization

- `rel=canonical` is a strong hint, not a directive. Google weighs redirects, canonicals, internal links, sitemaps, hreflang and HTTPS preference together. Make all of them point to the same URL.
- Canonical rules: absolute URLs; one canonical per page; self-referencing on indexable pages; never canonicalize to a URL that redirects, 404s, is `noindex` or is blocked; do not canonicalize paginated pages to page 1 (unless a view-all page exists); keep canonical consistent between raw and rendered HTML.
- Host and path variants (http/https, www/non-www, trailing slash, uppercase, `index.html`, tracking parameters) must 301 to one form, and internal links must use that form.
- Pagination: each page self-canonical, crawlable `<a href>` links between pages; Google no longer uses `rel=prev/next` but it does no harm.
- Internal site-search results: keep them out of the index (`noindex` or disallow) unless curated into real landing pages.

How to read Page indexing reasons:

| Reason | Meaning | Typical action |
|---|---|---|
| Crawled - currently not indexed | Google saw it and chose not to index: value, duplication or quality | Improve, consolidate or remove; check internal links and uniqueness |
| Discovered - currently not indexed | Known but not crawled yet: crawl priority, capacity or perceived low value | Strengthen internal links, clean low-value URLs, check server speed |
| Duplicate without user-selected canonical | Google picked a canonical for you | Add canonicals, consolidate duplicates |
| Duplicate, Google chose different canonical than user | Your signals conflict | Align redirects, links, sitemaps and canonicals; check content parity |
| Alternate page with proper canonical tag | Working as intended | None |
| Excluded by noindex | Check it is intentional | Remove noindex from pages that should rank |
| Soft 404 | Thin or error-like page served with 200 | Return 404/410 or add real content |
| Page with redirect | Redirecting URL | Update internal links and sitemaps to final URLs |
| Blocked by robots.txt | Disallowed | Confirm intent; use noindex if it must leave the index |
| Not found (404) | Missing | Redirect only URLs with links, traffic or a clear replacement |

## XML sitemaps

- Include only canonical, indexable URLs that return 200. Maximum 50,000 URLs and 50 MB uncompressed per file; use a sitemap index for more.
- `lastmod` must reflect significant content changes (Google uses it when it is consistently accurate). Google ignores `priority` and `changefreq`.
- Split by template (products, categories, articles) so Search Console coverage can be compared per type. Reference sitemaps in robots.txt and submit them in Search Console and Bing.
- Image and video sitemaps help media discovery; news sitemaps are for Google News publishers.

## Core Web Vitals and performance

Thresholds (75th percentile of field data, 28 days): LCP <= 2.5 s, INP <= 200 ms, CLS <= 0.1. Field data (CrUX) decides; lab data diagnoses. Treat Core Web Vitals as a quality and conversion lever with modest ranking weight: fix poor templates, do not chase perfect lab scores.

| Metric | Usual root causes | Fixes |
|---|---|---|
| LCP | Slow server or TTFB, render-blocking CSS/JS, late-discovered hero image, lazy-loaded LCP image, heavy images, client-side rendering | Cache and CDN, TTFB under 0.8 s, `fetchpriority="high"` and preload for the hero, never lazy-load the LCP element, AVIF/WebP with `srcset`, inline critical CSS, SSR |
| INP | Long main-thread tasks, heavy hydration, third-party tags, large DOM, expensive event handlers | Break up long tasks (yield to the main thread), defer non-critical JS, audit tag managers, reduce DOM size, debounce input handlers, move work off the main thread |
| CLS | Images, ads, embeds and banners without reserved space; web fonts swapping; content injected above existing content | Width and height or `aspect-ratio` on media, reserved slots for ads and banners, font metric overrides (`size-adjust`), animate with `transform` only |

Also check: intrusive interstitials on mobile, viewport meta, HTTPS everywhere with HSTS, mixed content, back/forward cache eligibility.

## Log file analysis

1. Collect 30-90 days of access logs (origin and CDN). Keep user agent, IP, URL, status, bytes, response time and timestamp.
2. Verify Googlebot by reverse DNS (`googlebot.com`, `google.com`) plus forward confirmation, or against Google's published IP ranges. Fake Googlebots are common. Do the same for Bingbot and AI crawlers where vendors publish IP ranges.
3. Measure: crawl share by template and status code; crawl frequency of money pages; crawl wasted on parameters, redirects and 404s; URLs crawled but not in sitemaps or not linked (orphans); time from publish or update to first crawl; AI search bot and user-fetch activity (OAI-SearchBot, ChatGPT-User, PerplexityBot, Claude-SearchBot) as a proxy for AI retrieval interest.
4. Turn findings into actions: block or de-link waste, fix redirects at the source, strengthen links to under-crawled money pages, fix server errors and slow endpoints.

## Media and other surfaces

- Images: use `<img>` with `src` (not CSS backgrounds) for indexable images, descriptive file names and `alt`, a relevant high-quality image near the top of the page, `max-image-preview:large` to allow large previews in Search and Discover.
- Video: a dedicated watch page where the video is the main content, `VideoObject` markup, an accessible thumbnail, optionally key moments (`Clip` or `SeekToAction`), and a video sitemap.
- PDFs are indexable; prefer HTML for content that should rank and convert.

## Security and spam hygiene

Monitor Manual actions and Security issues. Watch for injected spam pages, hacked redirects, user-generated spam, and third-party content hosted on the domain without close oversight (site reputation abuse). Keep CMS and plugins patched and audit user-generated areas.
