# Migrations, Redesigns and Release Risk

Migrations are where organic traffic is most often lost. Treat any change of domain, protocol, CMS or platform, URL structure, templates, navigation, internationalization or site merges as a migration.

## Before launch

1. **Benchmark**: full crawl (`site_audit.py`), Search Console exports (16 months, query x page), rankings for the priority set, backlink targets (which URLs earn links), top landing pages and conversions, Core Web Vitals per template.
2. **URL inventory**: union of crawled URLs, sitemap URLs, Search Console pages with impressions, GA4 landing pages, URLs with external backlinks.
3. **Redirect map** (`templates/redirect-map.csv`): one-to-one to the most relevant new URL; no blanket redirects to the homepage; priority flags for high-traffic and high-link URLs. Avoid chains: old URLs go straight to final URLs; update existing redirects to the new targets.
4. **Parity checks on staging** (protected by authentication, not only robots.txt): content, titles, descriptions, headings, canonicals, hreflang, structured data, internal links, pagination, breadcrumbs, image alt text, robots meta. Compare staging crawl vs production crawl.
5. **Performance parity** or better for every key template.
6. **Analytics continuity**: tags, key events, cross-domain settings, Search Console verification for new hosts.
7. **Go/no-go meeting** with rollback criteria agreed.

## Launch day

- Deploy redirects together with the new site; test the full redirect map (status, single hop, correct target).
- Remove staging blocks from production (`noindex`, robots disallow, authentication) and check that staging rules did not leak to production.
- Submit new sitemaps (and keep old ones for a few weeks to speed up redirect discovery); use the Change of Address tool for domain moves.
- Crawl the new site immediately; inspect key URLs in Search Console.

## After launch

- Daily for two weeks, then weekly for two months: crawl errors, 404s with traffic or links, redirect issues, indexing of key templates, Crawl Stats, rankings and clicks by page type compared with the benchmark.
- Expect some fluctuation for a few weeks on large changes; sustained drops beyond that point to unresolved issues.
- Keep redirects in place for at least a year (indefinitely for URLs with backlinks).

## Release regression guard (every deploy)

Automate checks on a sample of key URLs per template: status code, `noindex`, canonical, title, H1, structured data presence, robots.txt hash, hreflang. Alert on unexpected changes. A sitewide `noindex` or a robots.txt `Disallow: /` pushed from staging to production is the classic catastrophic error.
