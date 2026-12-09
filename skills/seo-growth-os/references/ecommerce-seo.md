# E-commerce SEO

Category pages usually capture the high-volume commercial demand; product pages capture specific and long-tail demand; content captures research intent and feeds both with internal links.

## Category pages (money pages)

- One indexable category per real demand cluster (validate with keyword data). Merge near-duplicate categories.
- Server-rendered product grid with crawlable `<a href>` links to products; paginated URLs with self-canonicals.
- Short intro above the grid that states what the shopper gets (range, price span, delivery); deeper buying guidance and FAQs below the grid. Avoid boilerplate text stuffed with keywords.
- Links to subcategories and to curated popular filters; breadcrumbs with markup.
- Titles built from data (count, minimum price, offer) per `ctr-serp.md`.

## Faceted navigation

- Decide index rules per facet: index only combinations with real search demand and enough products (for example brand + category, color + category if searched); keep the rest crawl-controlled.
- Indexable facets get clean static URLs, unique titles, H1, intro and inclusion in sitemaps and internal links.
- Non-indexable facets: no crawlable links in bulk, `noindex` or canonical to the parent, robots.txt disallow for parameter patterns that never need indexing. Sorting, view modes, price sliders and session parameters are never indexable.
- Return 404 for empty or impossible combinations instead of empty 200 pages (soft 404).

## Product pages

- Unique descriptions (not the manufacturer's copy), specification tables, sizing and fit guidance, real photos and video, delivery and return information near the price, stock status, reviews and Q&A.
- Variants: one canonical product with selectable variants when demand is generic; separate indexable URLs per variant when variants are searched separately (for example a specific color). Use `ProductGroup` with `hasVariant`.
- Structured data: `Product`, `Offer`, `AggregateRating` and `Review`, shipping and return policy (see `structured-data.md`); keep it identical to visible data and the Merchant Center feed.

## Stock changes

| Situation | Action |
|---|---|
| Temporarily out of stock | Keep the page indexable with 200, mark availability `OutOfStock` or `BackOrder`, show restock date and alternatives |
| Permanently discontinued, clear successor | 301 to the successor or the closest product |
| Discontinued, no successor, page has links or traffic | 301 to the most relevant category; or keep an informative page with alternatives |
| Discontinued, no value | 410 |
| Seasonal products and campaign pages | Keep evergreen URLs (for example `/efsane-cuma/`) live all year and update them |

## Merchant Center and shopping surfaces

- Free listings power the Shopping tab, product knowledge panels and product data in AI Mode; feed quality affects visibility: GTINs, precise titles, attributes (color, size, material), high-quality images, accurate price and stock, shipping and return settings.
- Keep feed, structured data and landing page consistent (mismatches cause disapprovals).
- Use promotions, store ratings and loyalty annotations where available.
- Agentic checkout (Universal Commerce Protocol in AI Mode and Gemini) rolls out by market; prepare clean feeds and policies now (`ai-search.md`).

## Marketplace competition

Marketplaces (Amazon, eBay and regional leaders such as Allegro, Mercado Libre or Trendyol) dominate many head terms. Win with category depth and curation, brand and exclusivity, long-tail product and attribute demand, buying guides and comparisons, reviews and service quality signals, and brand demand created off-search.

## Site search and merchandising data

Internal search queries reveal demand and vocabulary; feed them into the keyword universe. Keep search result pages out of the index unless curated into real landing pages.
