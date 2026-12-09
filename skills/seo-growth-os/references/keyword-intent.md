# Demand, Intent and Topical Authority

Goal: a prioritized demand universe mapped to one best page per intent, organized into topics where the site can become the most complete and trusted source.

## 1. Build the demand universe

Sources, in order of trust:
1. **Search Console** (the site's own demand): queries with impressions but few clicks, queries ranking 8-30, question queries, queries where the ranking URL is the wrong page type.
2. **Business inputs**: product catalog, service list, sales and support questions, site-search logs, customer reviews, call transcripts. They reveal language that tools miss.
3. **Keyword tools** (Ahrefs, Semrush, Google Keyword Planner): volumes, difficulty, competitor gaps. Record the source and date of every volume; never invent volumes.
4. **SERP mining**: People Also Ask, related searches, autocomplete, "Discussions and forums", video results.
5. **Conversational demand**: the prompts people ask AI assistants are longer and situational ("best X for Y under Z", "is X worth it for", "X vs Y for"). AI Mode decomposes queries into many sub-queries (query fan-out), so covering the sub-questions of a topic increases the chance of being retrieved.

Zero- or low-volume keywords still matter when they are high-intent or part of a topic you must cover; tools under-report long-tail demand.

## 2. Classify intent from the SERP, not from the keyword

For each priority keyword, look at the live top results in the target market and device and record the "3 Cs":
- **Content type**: product page, category, article, tool, video, local pack, forum.
- **Content format**: list, guide, comparison, review, landing page, calculator.
- **Content angle**: cheapest, best, for beginners, current year, near me, for a specific audience.

Intent labels: know (informational), do (transactional), buy-research (commercial investigation), go (navigational), visit (local). If the SERP is mixed, intent is fractured: match the majority of the top five or build both page types and link them.

## 3. Cluster by SERP overlap

Keywords whose top-10 results share three or more URLs usually belong on the same page; one or two shared URLs suggest sibling pages in the same hub; none means separate topics. Tune the threshold per vertical. One primary page per cluster prevents cannibalization.

## 4. Prioritize

Score each cluster 1-5 on four dimensions:

| Dimension | What raises the score |
|---|---|
| Business value | Close to conversion, high margin, strategic product |
| Demand | Combined volume of the cluster, trend, seasonality fit |
| Winnability | Current position 4-20, topical authority already present, weaker competitors, content gap you can fill with unique value |
| Click potential | Few ads, rich results available to you, no dominant AI Overview for informational queries, local or shopping features you can enter |

Priority = 0.35 x Business value + 0.20 x Demand + 0.25 x Winnability + 0.20 x Click potential. Adjust weights per client and record the choice in `DECISIONS.md`. Use `scripts/opportunity_forecast.py` to turn the top clusters into click and revenue scenarios.

## 5. Topical map

- **Hub**: the broad topic page (category, pillar guide, service).
- **Spokes**: one page per sub-intent, linked to and from the hub.
- **Coverage**: list the entities, attributes, questions and comparisons a complete source would cover; score current coverage per cluster and close gaps in order of priority.
- **Information gain**: for every planned page, state what it adds that the current top results do not (first-party data, expert experience, tools, original visuals, deeper comparisons). No unique contribution means no page.
- **Inventory mapping**: map every existing URL to a cluster with an action: keep, improve, merge (301), redirect, noindex or remove (see `content-eeat.md`).

## 6. Competitive intelligence

- **SERP competitors per cluster**: the domains that appear most often in the top 10 across the cluster's keywords; they differ from business competitors (marketplaces, publishers, forums, government sites).
- **Visibility share**: sum over keywords of (volume x expected CTR at their position) divided by total volume, per domain. Track yours monthly against the top five.
- **Content gap**: keywords where two or more competitors rank top 10 and you are absent or beyond 20.
- **Why they win**: format fit, depth, freshness, page experience, internal links, authority of the ranking page (referring domains), brand demand, rich results. Copy the lesson, not the content.

## 7. Language-specific patterns

Every language has its own query habits. Before clustering, record these for each target language in `PROJECT.md`: common modifiers, spelling and diacritic variants, inflected forms and local seasonality. Turkish is a worked example of the notes to keep:

- Common modifiers: "nedir", "nasıl", "ne işe yarar", "fiyatları", "fiyat", "kaç TL", "en iyi", "yorumları", "şikayet", "nereden alınır", "yakınımdaki", "en ucuz", "indirim", "kampanya", "vs" or "mı ... mı" comparisons, city and district names.
- Turkish is agglutinative: "ayakkabı", "ayakkabılar", "ayakkabıları", "ayakkabısı" are one concept. Engines handle stemming, but titles and headings should use the form with the most demand (check Search Console and tools).
- People often type without Turkish characters ("ayakkabi", "cocuk"). Google usually maps both; verify in Search Console and include the correctly spelled form on the page.
- Seasonality anchors: Ramazan and Kurban Bayramı (dates move each year), Black Friday / "Efsane Cuma" / "Muhteşem Cuma", Yılbaşı, back to school ("okula dönüş"), summer travel.

## Deliverable

`templates/keyword-universe.csv`: one row per keyword with cluster, intent, volume and source, SERP features, current rank and URL, target URL, priority. Summarize the top clusters with forecast ranges in the strategy document.
