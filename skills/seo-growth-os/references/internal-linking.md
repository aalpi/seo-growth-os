# Internal Linking and Site Architecture

Internal links do four jobs: discovery (crawlers find URLs), equity (PageRank flows from strong pages to others), context (anchors and surrounding text tell engines what the target is about), and user journeys (people reach money pages). It is the cheapest lever fully under the site owner's control.

## Principles

- **Link from where the authority is to where the money is.** Pages with the most external backlinks and internal links (home, popular guides, PR assets) should link contextually to priority commercial pages.
- **Depth**: money pages within three clicks of the homepage; nothing important deeper than four.
- **Descriptive anchors**: use the words a searcher would use for the target ("men's trail running shoes", not "click here"). Vary naturally; avoid exact-match anchors on every link sitewide.
- **One URL per intent**: all internal links to an intent point to the same canonical URL. Mixed linking to variants splits signals and causes cannibalization.
- **Link to final URLs**: no internal links to redirects, 404s, non-canonical or `noindex` URLs.
- **Do not nofollow internal links**: it wastes equity rather than "sculpting" it.
- **Navigation is not enough**: sitewide menus and footers carry little contextual weight per link. Mega-menus with hundreds of links dilute; keep primary navigation focused on the top categories and use contextual links for depth.

## Architecture patterns

- **Hub and spoke (topic clusters)**: a hub page targets the broad topic and links to every spoke; each spoke links back to the hub and to sibling spokes where genuinely relevant.
- **E-commerce**: Home -> category -> subcategory -> product, plus crosslinks between related categories, "popular searches" blocks with curated, indexable facet pages, and product-to-category links in breadcrumbs.
- **Local and multi-location**: Home -> locations hub -> city -> location page, with service pages linking to the relevant locations.
- **Publishers**: topic pages and author pages as hubs; related-article modules driven by taxonomy, not recency only.
- **Breadcrumbs** with `BreadcrumbList` markup on every templated page.
- **HTML sitemaps or A-Z indexes** help very large sites expose deep pages.

## Audit procedure

1. Crawl with `scripts/site_audit.py --priority-pattern "<money-page regex>"`. Use `pages.csv` columns `depth`, `inlinks`, `internal_pagerank`, `in_sitemap`.
2. Compare internal PageRank rank against business priority: money pages should sit near the top. Pages with high internal PageRank but no business value (tags, archives, legal pages linked sitewide) are equity sinks to reduce.
3. List orphans (in sitemaps or getting traffic but with zero internal inlinks) and pages deeper than four clicks.
4. List internal links to redirects or errors (`issues.csv`), and update them at the source template.
5. For striking-distance pages (`gsc_opportunities.py`, positions 4-20), check how many contextual internal links they receive from relevant, strong pages. This is often the fastest ranking lift available.

## Fast plays

- **Striking-distance boost**: for each target page, add 3-10 contextual links from relevant pages with high internal PageRank or backlinks, using descriptive anchors. Log the change and measure position 2-6 weeks later.
- **New content launch**: link every new page from its hub and from 3-5 relevant older pages within 24 hours of publishing.
- **Equity reclamation**: redirect or consolidate old pages with backlinks into relevant live pages; fix internal links pointing to them.
- **Template modules**: related products or articles generated from taxonomy and co-purchase data, with crawlable `<a href>` links in the HTML (not injected after interaction).

## Deliverable

A link plan table: source URL, target URL, anchor text, placement (paragraph or module), rationale (equity or relevance), owner, date shipped. Log shipped batches in `CHANGELOG.md`.
