# Intake, Access and Baseline (Phases 0-1)

Target: within ten business days know the business, hold the data access, have a baseline the client trusts, and know whether anything is on fire.

## 1. Intake interview

Ask only what you cannot infer from the site, Search Console and public sources. Record answers in `PROJECT.md`.

- **Economics**: what a conversion is worth (e-commerce: AOV x margin; lead gen: close rate x deal value; publishers: RPM). Without this, prioritization is guesswork.
- **Revenue lines**: the 3-5 products, services or categories that matter most, and their margin. These define the money pages.
- **Goal translation**: turn the client's words ("rank higher", "more CTR") into measurable targets: non-branded clicks to money pages, organic conversions, CTR at stable positions, AI share of voice. Agree the time horizon and what "success at 6 and 12 months" means for the sponsor.
- **Constraints**: developer capacity and release cadence, CMS and stack, legal or regulatory limits (YMYL, health, finance, alcohol), brand rules, content production capacity, approval chain, budget for content, PR and tools.
- **History**: previous agencies, migrations and redesigns (with dates), manual actions, traffic drops (dates), link buying, mass AI content, domain changes. Dates matter more than opinions: they become annotations.
- **Competitors**: business competitors (who wins deals) vs SERP competitors (who ranks for the money queries). They are often different; the second list drives SEO strategy.
- **Markets**: countries, languages, cities; seasonality; offline factors (stores, events, TV campaigns that move brand demand).

## 2. Access checklist (request on day 1)

| System | Level needed | Why | If missing |
|---|---|---|---|
| Search Console | Domain property, Full user (Owner to set up bulk export) | Core performance and indexing data | Blocker |
| GA4 | Viewer or Analyst; Editor for annotations and channel fixes | Conversions, landing pages, AI referrals | Blocker for outcome KPIs |
| Google Tag Manager | Read (publish only with approval) | Tracking QA | Medium |
| Bing Webmaster Tools | Admin or read | Bing index, IndexNow, AI Performance citations | Medium (high if ChatGPT/Copilot visibility matters) |
| Google Business Profile | Manager | Local SEO | Blocker for local |
| Merchant Center | Standard | Free listings, product data for Shopping and AI Mode | Blocker for e-commerce |
| CMS | Staging edit, production read | Implementation and QA | Slows execution |
| Code repository | Read, branch and pull request rights | Technical fixes by the engineering agent | Slows technical work |
| CDN / WAF (for example Cloudflare) | Read | Bot blocking, caching, redirects at the edge | Risk of invisible AI-bot blocks |
| Server or CDN logs | 60-90 days export | Crawl analysis, AI bot activity | Lower confidence in crawl findings |
| Google Ads | Read | Search terms, message testing for titles | Optional |
| Rank tracker, Ahrefs or Semrush | Seat or export | Competitive and keyword data | Use exports or estimates |
| BigQuery project | Editor for the export dataset | Search Console bulk export at full granularity | Lose granular history |

Day-1 actions with compounding value:

- Enable Search Console bulk data export to BigQuery. It is not retroactive and the UI keeps only 16 months, so every week of delay is lost data.
- Start the project `CHANGELOG.md` and pre-fill known algorithm updates from `freshness.md`.
- Start daily rank tracking (mobile and desktop, target locations) for the priority keyword set. Search Console average position is not a rank tracker.
- Record an AI-visibility baseline with the prompt panel (`ai-search.md`) before any GEO work starts.
- Save a baseline crawl (`scripts/site_audit.py`) for before/after comparisons.

## 3. Baseline data pull

**Search Console**: last 16 months, daily, with dimensions date, query, page, country, device and search appearance. Prefer the API or BigQuery: UI exports cap at 1,000 rows per table and cannot combine query with page. The API returns up to 25,000 rows per request (page through with `startRow`).

Know what the data hides:
- Rare queries are anonymized: query-level tables never sum to the chart totals. This is normal.
- Average position is an impression-weighted mean across everything in the filter. Site-level movements often reflect query mix, not rankings. Always segment.
- The September 2025 `num=100` change is a data break for impressions and average position.
- AI Overview and AI Mode impressions and clicks are inside the Web totals; use the Generative AI report to see them separately (`freshness.md`).

**Segments** (store definitions in `PROJECT.md` so every script and report uses the same ones):
- Brand regex: brand name, misspellings, product names, domain, founders, spelling and diacritic variants (for example `é/e`, `ß/ss`, `ı/i`). Pass it to the scripts with `--brand`. Use the Search Console branded filter when the property has it.
- Page types: regex per template (product, category, article, location, tool, support). Business priority 1-5 per type.
- Money pages: regex or list of URLs that drive revenue.

**GA4**: organic sessions, engaged sessions, key events and revenue by landing page; AI-referral segment (regex in `measurement-reporting.md`). Check that key events are configured and deduplicated.

**Annotations**: algorithm updates, site releases, redesigns, migrations, tracking changes, consent-banner launches (GA4 data loss), seasonality, PR spikes, outages.

Run in the first week:
- `gsc_opportunities.py` on the last 90 days (query x page export) with the brand regex.
- `gsc_compare.py` for last 90 days vs previous 90 days and vs the same period last year.
- `site_audit.py` on the site (limit to 500-2,000 URLs first; sample templates).
- `ai_access_check.py` on the homepage and one URL per key template.

## 4. Baseline scorecard (copy into PROJECT.md)

| Metric | Value | Period | Source |
|---|---|---|---|
| Organic clicks: total / non-branded | | last 90 days | Search Console |
| Impressions: total / non-branded | | | Search Console |
| Non-branded CTR by position bucket (1-3, 4-10, 11-20) | | | gsc_opportunities |
| Priority keywords in top 3 / top 10 | | | Rank tracker |
| Valid indexed pages vs submitted; share of money pages indexed | | | Page indexing report |
| Core Web Vitals pass rate (mobile, origin and key templates) | | 28 days | CrUX |
| Organic key events and revenue | | | GA4 |
| AI Overview and AI Mode impressions, clicks | | | Generative AI report |
| AI share of voice: mention rate, citation rate | | | Prompt panel |
| Brand demand: branded impressions trend | | 16 months | Search Console |
| Relevant referring domains | | | Third-party tool |

## 5. Data-trust checks

- Search Console and GA4 never match: different counting, consent mode, bots, redirects and attribution. Use each for what it measures and explain the gap once.
- If GA4 organic sessions fall while GSC clicks hold, check consent, tagging, attribution, search-engine mix and landing-page availability.
- Payment gateways, cross-domain journeys and self-referrals can steal organic attribution; check the referral list.
- If impressions drop and average position improves around September 2025, compare devices, query coverage, clicks and site changes before attributing it to `num=100`.
- New properties or URL-prefix properties may miss subdomains or protocols; prefer the Domain property.

## 6. First-week fire drill

Check in this order and escalate immediately if found:

1. Manual actions and security issues reports.
2. robots.txt blocking important paths, or returning 5xx (Google pauses crawling).
3. Site-wide `noindex`, canonical or hreflang errors on money templates.
4. Money pages returning non-200, soft 404s, or redirect loops.
5. Spikes of 5xx or slow responses in Crawl Stats.
6. Indexed staging or development hosts (`site:` searches).
7. Hacked or injected spam pages (Search Console queries in foreign languages or spam niches, `site:` searches for spam terms).
8. Expired or misconfigured TLS, mixed host variants without redirects.
9. WAF or bot protection blocking Googlebot, Bingbot or AI search bots (`ai_access_check.py`, CDN logs).
