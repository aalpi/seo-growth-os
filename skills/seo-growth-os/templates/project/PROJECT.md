# {{CLIENT_NAME}}: organic search program

| Field | Value |
|---|---|
| Slug | {{SLUG}} |
| Domain | {{DOMAIN}} |
| Primary market | {{MARKET}} |
| language | {{LANGUAGE}} |
| Started | {{DATE}} |
| Phase | 0 Intake |
| Sponsor (decision maker) | |
| Day-to-day contact | |
| Last updated | {{DATE}} by @ |

Single source of truth for this client. Every agent reads this file first in every session and updates section 9 before finishing. Write client-facing text in the `language` above; keep standard SEO terms in English.

## 1. Business brief

- What the business sells, to whom, through which channels:
- Economics (value of one conversion: AOV x margin, close rate x deal value, or RPM):
- Revenue lines that matter most (3-5, with margin or priority):
- The client's goal in their own words (verbatim):
- Translated goal (measurable):

## 2. Goals and KPIs

North star: non-branded organic clicks to money pages (adjust if the business model needs another).

| KPI | Baseline | Target 6 months | Target 12 months | Source |
|---|---|---|---|---|
| Non-branded clicks to money pages | | | | Search Console |
| Non-branded CTR at stable positions (1-3, 4-10) | | | | gsc_opportunities.py |
| Priority keywords in top 3 / top 10 | | | | Rank tracker |
| Organic key events / revenue | | | | GA4 |
| AI share of voice (mention rate / citation rate) | | | | Prompt panel |

Guardrails (must not get worse): branded clicks, organic conversion rate, Core Web Vitals pass rate, indexed money pages.

## 3. Market, audience and competitors

- Countries, languages, cities:
- Search-engine share in the market (Google / Bing / Yandex / others):
- AI Overviews and AI Mode availability in the market and language:
- Seasonality and demand drivers:
- Business competitors (who wins deals):
- SERP competitors (who ranks for the money queries):
- Offline drivers of brand demand (TV, stores, events, PR):

## 4. Segments (every script and report uses these)

- Brand regex for `--brand` (brand, misspellings, products, domain; spelling and diacritic variants such as é/e, ß/ss, ı/i): ``
- Page types:

| Page type | URL regex | Business priority (1-5) |
|---|---|---|
| | | |

- Money pages (regex or list):
- Priority keyword set (file in `data/`):

## 5. Access and data sources

| System | Status | Level | Owner | Notes |
|---|---|---|---|---|
| Search Console (Domain property) | requested | Full user | | |
| Search Console bulk export to BigQuery | not started | Owner to enable | | Not retroactive: enable on day 1 |
| GA4 | requested | Viewer or Analyst | | |
| Bing Webmaster Tools | requested | Read | | |
| Google Tag Manager | requested | Read | | |
| CMS (staging edit, production read) | requested | | | |
| Code repository | requested | Branch + pull request | | |
| CDN / WAF | requested | Read | | AI-bot blocking settings |
| Server or CDN logs (60-90 days) | requested | Export | | |
| Merchant Center / Business Profile | n/a | | | |
| Rank tracker / Ahrefs / Semrush | | | | |

## 6. Baseline scorecard

Fill from `references/intake-baseline.md` section 4. Keep the period and source for every number.

| Metric | Value | Period | Source |
|---|---|---|---|
| Organic clicks: total / non-branded | | | |
| Impressions: total / non-branded | | | |
| Non-branded CTR by position bucket | | | |
| Priority keywords in top 3 / top 10 | | | |
| Indexed vs submitted; money pages indexed | | | |
| Core Web Vitals pass rate (mobile) | | | |
| Organic key events and revenue | | | |
| AI Overview and AI Mode impressions, clicks | | | |
| AI share of voice | | | |
| Brand demand trend | | | |
| Relevant referring domains | | | |

## 7. Constraints and stakeholders

- Developer capacity and release cadence:
- CMS and stack (rendering: SSR, CSR, hybrid):
- Legal, regulatory and brand rules (YMYL?):
- Content capacity and approval chain:
- Budget (content, digital PR, tools):

| Stakeholder | Role | Needs from us | Cadence |
|---|---|---|---|
| | | | |

## 8. History (dates become annotations in CHANGELOG.md)

| Date | Event | Source |
|---|---|---|
| | Migrations, redesigns, manual actions, traffic drops, agency changes, link buying, mass AI content | |

## 9. Status

- Phase:
- Done since last update:
- Next three actions:
- Blockers and asks (owner, date):
- Open risks:
