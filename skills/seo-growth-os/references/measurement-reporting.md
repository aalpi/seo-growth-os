# Measurement, Forecasting and Executive Reporting

## 1. KPI tree

```
Business outcome (revenue, qualified leads, pipeline)
  <- Organic conversions and conversion rate by landing-page type
    <- Organic sessions and clicks (non-branded first)
      <- Impressions x CTR, by segment
        <- Visibility: rankings for priority clusters, AI citations, SERP features owned
          <- Drivers: technical health, content coverage and quality, authority, brand demand
```

Leading indicators (move first): indexed money pages, crawl health, priority keywords in top 10, striking-distance count, CTR at stable positions, AI mention and citation rate, relevant referring domains, branded impressions.
Lagging indicators (prove value): non-branded clicks to money pages, organic conversions and revenue, share of total revenue from organic.

North-star suggestion: non-branded organic clicks to money pages, with organic conversions as the business check. Add AI share of voice where AI answers influence the purchase.

## 2. Analytics setup

- GA4 Organic Search channel for Google, Bing, Yandex and others; verify key events and revenue; annotate consent-mode or banner changes.
- **AI referral segment**: a custom channel group or segment on session source matching:
  `(chatgpt\.com|chat\.openai\.com|perplexity\.ai|gemini\.google\.com|copilot\.microsoft\.com|claude\.ai|meta\.ai|grok\.com|chat\.deepseek\.com|chat\.mistral\.ai|you\.com|poe\.com)`
  plus `utm_source=chatgpt.com`. Clicks from AI Overviews and AI Mode arrive as google / organic; measure them with the Search Console Generative AI report instead.
- Search Console bulk export to BigQuery for unsampled, long-term query x page data; Looker Studio or BI dashboards on top.
- Rank tracking for the priority set, with SERP-feature capture (AI Overview present, cited or not, local pack, shopping, video).
- Project `CHANGELOG.md` as the single annotation source for every chart.

### Input checks for Search Console exports

Record the property, search type, dates, time zone, source table, aggregation dimensions, applied filters and row coverage with each export. Compare equivalent periods. Reconcile with a property-level total where available and record the size and cause of the gap. Anonymized queries and truncated results can leave part of the traffic unclassified.

For BigQuery URL-level exports, group by the intended dimensions and compute `SUM(sum_position) / SUM(impressions) + 1 AS avg_position` over rows with positive impressions. At property level use `sum_top_position`. Keep clicks and impressions additive within the chosen aggregation. Device and country filters require those columns in the input. Use an unsegmented label if the file lacks queries or a brand definition. For an eligible API property, record whether segmentation uses Google's `brandedClassification` or the project's regex. [Google bulk export examples](https://support.google.com/webmasters/answer/12917174) · [Search Analytics API update](https://developers.google.com/search/blog/2026/11/search-analytics-api-update)

## 3. Diagnosis of changes

Always decompose before explaining (`scripts/gsc_compare.py`):
- For rows present in both periods, click change = impression change × previous CTR + CTR change × current impressions. Add the click difference from rows observed in only one period to reconcile totals. The CSV field `impression_effect` measures the impression component; it is observed, not a demand estimate. Use trend, rank or coverage evidence for a causal diagnosis. The position component uses a modeled CTR curve.
- Then classify per page or query: ranking loss or gain, CTR change at stable rank, impression change at stable rank, gone or new.
- Compare year over year to remove seasonality; check annotations (updates, releases, tracking).
- Segment: branded vs non-branded, page type, device, country.

## 4. Forecasting and opportunity sizing

Method (implemented in `scripts/opportunity_forecast.py`):
1. Keyword set with monthly volume (source and date), current position, realistic target position, AI Overview presence, conversion rate and value.
2. CTR by position from the site's own curve (`gsc_opportunities.py` writes `ctr_curve.json`), falling back to a conservative default curve.
3. AI Overview adjustment: multiply CTR by a factor (default 0.5) where an Overview appears and you are unlikely to be cited.
4. Scenarios: conservative (target missed by two positions, 50% of keywords succeed), base (target reached, 70%), aggressive (one position better, 90%).
5. Ramp-up as an S-curve: faster for pages already ranking (positions <= 20), slower for new pages.
6. Output: clicks, conversions and value per month and per scenario, with assumptions printed.

Rules: always present ranges and assumptions; separate quick wins from structural growth; never present a forecast as a promise; revisit quarterly with actuals.

Typical time to impact: technical fixes 2-8 weeks after recrawl; snippet changes 1-4 weeks; refreshed content 1-3 months; new content 3-9 months; authority 6-12 months.

## 5. Reporting cadence

| Report | Audience | Content |
|---|---|---|
| Weekly pulse (internal) | Team | Anomalies, release QA, indexing issues, quick-win status |
| Monthly performance report | Client marketing lead | `templates/monthly-report.md`: BLUF, scorecard vs target and last year, diagnosis, work shipped, experiments, next month, asks |
| Quarterly business review | Executives | Business impact, forecast vs actual, strategy adjustments, investment asks |

Writing rules for executive audiences:
- BLUF first, five bullets maximum: what happened, why, what we are doing, what we need, expected effect.
- Outcomes before outputs; numbers with context (vs target, vs last year); every chart annotated.
- Explain drops honestly with the decomposition; never hide bad news.
- One clear ask per report when a decision is needed (developer time, content budget, approvals).

## 6. Data caveats to state when relevant

Average position mixes queries; anonymized queries are missing from query tables; Search Console and GA4 differ by design; the September 2025 `num=100` change broke impression trends; AI feature traffic sits inside Web totals; GA4 consent mode models part of the data; third-party volumes and traffic estimates can be off by large factors.
