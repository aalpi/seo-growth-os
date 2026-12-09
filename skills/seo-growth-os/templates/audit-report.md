# SEO and AI-search audit: [Client] ([domain])

[Date] · Prepared by [team] · Data window: [start] to [end] · Language: [project language]

## Bottom line

At most five bullets: what is happening, why, what we will do first, what we need from the client, expected effect (range and time frame).

-
-
-

## 1. Scope, data and method

| Item | Detail |
|---|---|
| Properties and markets | |
| Data sources | Search Console (API / bulk export / UI), GA4, crawl (`site_audit.py`, N URLs), logs, rank tracker, SERP sampling (device, location, date) |
| Period and comparisons | Last 90 days vs previous 90 days and vs same period last year |
| Segments | Brand regex, page types, money pages (see PROJECT.md section 4) |
| Annotations considered | Core and spam updates, releases, tracking changes in the window |
| Limits | What we could not check and why |

## 2. Performance snapshot

| Metric | Now | Previous | Change | Same period last year |
|---|---|---|---|---|
| Non-branded clicks | | | | |
| Non-branded impressions | | | | |
| Non-branded CTR | | | | |
| Branded clicks | | | | |
| Organic key events / revenue | | | | |
| AI Overview and AI Mode impressions (Generative AI report) | | | | |
| AI share of voice (prompt panel) | | | | |

Reconcile the click change using observed impressions, CTR and rows present in only one export. Identify the modeled position component. Cite independent evidence for any proposed cause.

## 3. Maturity scorecard

Score each lever 1-5 with one line of evidence. The gap between today and the 12-month target is the strategy.

| Lever | Today | 12-month target | Evidence |
|---|---|---|---|
| L1 Eligibility (crawl, render, index, speed) | | | |
| L2 Relevance (intent coverage, content quality) | | | |
| L3 Authority (links, brand, entity) | | | |
| L4 SERP attractiveness (CTR, rich results) | | | |
| L5 Answer-engine presence (AI citations, mentions) | | | |
| Measurement and operations | | | |

Rubric: **1 Ad hoc**: no reliable data, major blockers. **2 Reactive**: basics in place, fixes after problems appear. **3 Defined**: documented standards, regular audits, segments in reporting. **4 Managed**: prioritized roadmap, tests, forecasts vs actuals, release QA. **5 Leading**: category leader in visibility and AI share of voice, experimentation culture, SEO built into product and content processes.

## 4. Findings by lever

For each lever, the three to seven findings that matter most. Use this block for every finding:

### [ID, e.g. TECH-01]: [finding in one line]

- **Evidence**: metric, data source, example URLs (3-5), screenshot or file in `data/processed/`.
- **Why it matters**: which lever and how it limits clicks or revenue.
- **Recommendation**: exact change (spec, copy or rule) and scope (URLs or templates).
- **Expected impact**: range with rationale (for example "+300 to +700 non-branded clicks per month at stable demand"), time to impact.
- **Effort and owner**: person-days, team, dependencies.
- **Validation**: metric, method and check date.
- **Risk and rollback**:

## 5. Prioritized recommendations

Priority = Impact x Confidence / Effort (each 1-5). "Fix now" items lead regardless of score.

| ID | Recommendation | Lever | Bucket | Impact | Confidence | Effort | Score | Owner | Target date |
|---|---|---|---|---|---|---|---|---|---|
| | | | Fix now / Quick win / Big bet / Foundation | | | | | | |

## 6. Forecast

Scenario table from `opportunity_forecast.py` (conservative, base, aggressive) with assumptions: CTR curve source, AI Overview adjustment, ramp-up, attainment. State what has to be true for the base case.

## 7. Roadmap summary

First 30, 60 and 90 days (detail in the 90-day roadmap). Dependencies on the client.

## 8. Risks and asks

| Risk or ask | Owner | Needed by | Consequence if missing |
|---|---|---|---|
| | | | |

## Appendix

- A. Issue lists (`issues.csv`, `pages.csv`) and how to read them
- B. Opportunity tables (CTR underperformers, striking distance, cannibalization)
- C. AI-crawler access matrix and prompt-panel results
- D. Glossary of terms used in this report
