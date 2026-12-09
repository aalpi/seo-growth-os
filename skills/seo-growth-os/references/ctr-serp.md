# CTR and SERP Optimization

Goal: win more of the clicks available for the impressions you already have, and earn richer SERP real estate. For most sites this is the fastest lever: no new rankings needed, changes are cheap, and effects show within weeks.

## 1. Diagnose CTR correctly

CTR is driven mostly by position, SERP layout and query type, then by brand familiarity and snippet appeal. Compare like with like:

- **Segment** non-branded vs branded (branded CTR is often several times higher and hides problems), device, country and search appearance.
- **Control for position**: compare within buckets (1, 2, 3, 4-5, 6-10, 11-20). Site-level CTR over time is meaningless without position control.
- **Work at query x page level** (API or bulk export). Page averages blend dozens of queries with different intents.
- **Build the site's own expected-CTR curve** with `scripts/gsc_opportunities.py`. Generic industry curves can be far off, depending on vertical, brand strength and SERP features.
- **Know the measurement quirks** (details and dates in `freshness.md`):
  - All links inside an AI Overview share the Overview's position, and AI Overview and AI Mode impressions count in the Web totals. A new AI Overview citation adds impressions at a high position with few clicks, so CTR "drops" without any snippet problem. Separate it with the Generative AI performance report.
  - Annotate September 2025 changes to `num=100`. Check the site’s device-level trends before assigning a cause.
  - Rare queries are anonymized; query tables never sum to totals.

## 2. Classify every underperformer before rewriting

Look at the live SERP (target country, language and device, logged out) for each top opportunity, then classify:

| Pattern | Likely cause | Response |
|---|---|---|
| Low CTR at positions 1-3, AI Overview present, page cited | The Overview absorbs clicks | Make the page the obvious next click: unique data, tools, depth, visuals. Track citation, accept a lower CTR ceiling, shift effort to queries where clicks still happen |
| Low CTR at positions 1-3, AI Overview present, page not cited | Competitors are the cited sources | Improve extractable answers and evidence (`ai-search.md`) |
| Low CTR, no AI Overview, competitors show rich results | Richness gap | Product, review, video, breadcrumb markup; image thumbnail; dates |
| Displayed title differs from your `<title>` | Google rewrote it (too long, boilerplate, mismatch, outdated) | Rewrite per section 3; align H1 |
| Wrong page ranks (article for a transactional query) | Intent mismatch | Strengthen the right URL with internal links and content; de-optimize the wrong one |
| Ads, local pack or shopping above the organic results | Layout | Enter those features (Google Business Profile, Merchant Center) or deprioritize the query |
| CTR fell at a stable position | New SERP feature, competitor snippet, AI Overview rollout, change in intent | Compare the SERP now vs before; refresh the snippet |
| Low CTR on branded navigational queries | Brand SERP issues: sitelinks, reviews, Knowledge Panel, a competitor bidding | Brand SERP management (section 6) |

## 3. Title links: the highest-leverage element

Google builds title links mainly from `<title>`, but may use the H1 or other headings, `og:title`, anchor text and other prominent text. It rewrites titles that are too long, stuffed, boilerplate, duplicated, outdated or that do not match the page.

Rules:
1. Lead with the concept the searcher typed, in natural form, within the first 30 or so characters.
2. Match the dominant intent and format of the SERP (list, guide, price, comparison, tool, local).
3. Add one true differentiator that the page delivers: price or "from $49", range ("240+ models"), recency (a year only when the content really was updated), proof (rating, "tested", "expert-reviewed"), offer ("free shipping", "same-day delivery"), audience ("for beginners").
4. Brand at the end (" | Brand" or " - Brand"). Lead with the brand only when it is the reason to click.
5. Length: keep within about 580 px on desktop (roughly 50-60 Latin characters; capitals and letters with diacritics such as Ğ, Ş, Ö or Ä are wider). Front-load the meaning because truncation varies by device. Check with `scripts/snippet_preview.py`.
6. Keep the H1 semantically aligned with the title (not necessarily identical) to reduce rewrites.
7. One unique title per URL; no keyword lists, no ALL CAPS, minimal separators.
8. Never promise what the page does not deliver. Google uses aggregated click and interaction signals (Navboost), so bait that triggers quick returns to the results works against you.
9. Large sites: generate titles from data fields (category, attribute, count, minimum price) with fallbacks, and test on a subset of the template first.

Title formulas (adapt to the SERP; write in the page's language and use local price and number formats):

| Page type | Formula | Example |
|---|---|---|
| E-commerce category | {Category} {Modifier} - {Count}+ Models, {Offer} \| {Brand} | Men's Running Shoes - 240+ Models, Free Shipping \| Brand |
| Product | {Brand} {Model} {Key spec} - {Price or offer} \| {Store} | Example Brand X1 Men's Running Shoe - $129 \| Store |
| Service | {Service} in {City} - {Proof or differentiator} \| {Brand} | House Cleaning in Denver - Insured Team, Same-Day Service \| Brand |
| Guide | {Topic}: {Promise} ({Year} if updated) | How to Raise Your Credit Score: A 9-Step Guide (2026) |
| Comparison | {A} vs {B}: {Decision criterion} | Model A vs Model B: Camera and Battery Compared |
| Local | {Service} in {District} \| {Proof} - {Brand} | Dentist in Brooklyn \| 4.9 Rating, 1,200+ Reviews - Brand |
| Tool | Free {Tool} - {Outcome} in {Time} | Free Loan Calculator - Your Monthly Payment in 10 Seconds |
| Pricing | {Product} Pricing {Year}: Plans and Free Trial | Example CRM Pricing 2026: Plans and Free Trial |

## 4. Meta descriptions

Not a ranking factor. Google shows them when they describe the page better for the query than on-page text, and often generates its own snippet from the page. Therefore:
- Write for the primary query cluster: answer or value proposition, differentiator, call to action, in about 140-155 characters (about 920 px on desktop). Put the key message first.
- Make the first paragraph of the page snippet-worthy as well; it is often what Google quotes.
- Unique per page, specific and true (numbers, offers, guarantees). Template descriptions with data fields for large sites.

## 5. Rich results and SERP features you can influence

Confirm current eligibility in the search gallery before promising anything (`freshness.md`). Validate with the Rich Results Test and monitor Search Console enhancement reports.

| Feature | Requirement | CTR effect | Notes |
|---|---|---|---|
| Product snippets and merchant listings (price, availability, rating, shipping, returns) | `Product` + `Offer`, optionally `AggregateRating`, `shippingDetails`, `hasMerchantReturnPolicy`; or Merchant Center feeds | High on commercial queries | Shipping and return policies can also be set at organization level in Merchant Center |
| Review stars | Eligible types only (for example Product, Recipe, SoftwareApplication, Book, Course, Event); no self-serving reviews of your own LocalBusiness or Organization | High | Must reflect genuine reviews visible on the page |
| Video thumbnail, key moments | Video is the main content of the page, `VideoObject`, `Clip` or `SeekToAction` | Medium-high | Build dedicated watch pages |
| Image thumbnail | Relevant, high-quality image near the top; `og:image`; `max-image-preview:large` | Medium | Also drives Discover |
| Site name and favicon | `WebSite` markup with `name` and `alternateName`; square favicon (ideally 48 x 48 px or a multiple), stable crawlable URL | Brand recognition | |
| Breadcrumbs | `BreadcrumbList` | Low-medium | Desktop only since January 2025; mobile shows the domain |
| Dates | `datePublished` and `dateModified` plus a visible date | Medium on timely topics | Never fake freshness |
| Featured snippets and People Also Ask | Concise answers (about 40-60 words) under question headings, lists, tables | Variable | Rarer since AI Overviews, still a citation path |
| Sitelinks | Clear structure, internal links, descriptive anchors | High on brand queries | Not directly controllable |
| FAQ rich results | Display ended 7 May 2026 | None from this feature | Keep visible answers when they help users |
| Event, JobPosting, Recipe, Course list, Dataset, Discussion forum, Q&A, Profile page, Organization, LocalBusiness | Type-specific markup | Varies | Check the current gallery |

## 6. Brand as a CTR multiplier

People click brands they recognize. Brand lift from PR, video, social, offline campaigns and AI-answer mentions raises CTR on non-branded queries too. Track branded impressions as a leading indicator and manage the brand SERP: Knowledge Panel (Organization markup, `sameAs`, consistent facts), sitelinks, review ratings on Google and third-party platforms, social profiles, YouTube.

## 7. Living with AI Overviews and AI Mode

- Expect lower CTR on informational queries where an AI Overview appears (see the studies in `freshness.md`). Being cited is the new position one: in Seer's 2026 study of informational queries, cited brands earned about 2.2 times the organic clicks per impression of uncited ones, though still about 38% fewer than on queries without an Overview (correlational).
- Re-weight the portfolio toward queries where clicks still happen: commercial, transactional, local, tools, comparisons, fresh topics and deep expertise. Make informational pages earn the second click with unique data, calculators, templates, visuals and experience.
- Track AI Overview presence per keyword (rank tracker SERP-feature data) and build separate CTR curves for queries with and without an Overview.
- Do not use the Search generative AI control to opt out for growth-focused clients unless legal or licensing reasons outweigh the lost exposure; record the choice in `DECISIONS.md`.

## 8. Repeatable CTR workflow

1. Run `gsc_opportunities.py` on the last 28-90 days with the brand regex; take the top candidates by click gain from `ctr_underperformers.csv`.
2. For each candidate, inspect the live SERP, classify it (section 2) and note competitor titles and features.
3. Write two or three title variants with different angles plus one description; check pixel widths with `snippet_preview.py`; choose by the rules above; record the hypothesis.
4. Ship in batches (20+ pages for template changes; one by one for top pages). Log in `CHANGELOG.md`; request indexing for the most important URLs.
5. Measure after recrawl, 14-28 days, comparing CTR at similar positions against a control group (`experimentation.md`). Keep, iterate or revert.
6. Feed what works back into the title formulas for the whole template.

Expert moves:
- Test message angles in Google Ads first (ad headline CTR as a fast proxy), then apply winners to organic titles.
- Use numbers and specifics instead of vague superlatives.
- Refresh titles of evergreen URLs for seasonal events (Black Friday, Ramadan, Lunar New Year, back to school) instead of creating new URLs each year.
- Monitor rewrites: sample displayed titles against `<title>`; a high rewrite rate on one template means the template formula is wrong.
