# Freshness Protocol and Volatile-Facts Register

Search changes every month. Stable principles live in the other references; anything tied to a platform release lives here with a date. Treat every row as "true as of the date shown".

## When to run it

- At kickoff (before the baseline), at every monthly report, and whenever a traffic change lines up with an unexplained date.
- Before telling a client how a platform behaves ("Google does X", "Search Console shows Y").

## How to run it (about 15 minutes)

1. Google Search Status Dashboard: list core, spam and other ranking updates since the last check and copy the ones inside the analysis window into the project `CHANGELOG.md`. https://status.search.google.com/
2. Google Search Central updates and blog: new features, deprecations, documentation changes. https://developers.google.com/search/updates and https://developers.google.com/search/blog
3. Structured data search gallery (what is still supported). https://developers.google.com/search/docs/appearance/structured-data/search-gallery
4. AI features documentation and the Search generative AI control help page. https://developers.google.com/search/docs/appearance/ai-features
5. Bing Webmaster blog (AI Performance report, AI controls, IndexNow). https://blogs.bing.com/webmaster
6. AI crawler documentation of each vendor (OpenAI, Anthropic, Perplexity, Google crawlers overview, Apple, Microsoft).
7. Market specifics: AI Overviews and AI Mode availability in the target country and language; search-engine market share (StatCounter) for the target country.

Update the register (or the project's copy in `PROJECT.md`). If you cannot browse, say which facts are unverified instead of presenting them as current.

## Register (last full verification: 2026-12-08)

Confidence: H = primary source confirmed, M = reliable secondary sources, L = single or conflicting sources.

### Google ranking updates (annotate these)

| Event | Dates | Conf. | Note |
|---|---|---|---|
| March 2026 core update | 27 Mar - 8 Apr 2026 | H | Global, all languages |
| May 2026 core update | 21 May - 2 Jun 2026 | H | Launched right after Google I/O 2026 |
| November 2026 core update | 10-24 Nov 2026 | H | Completion logged on the Search Status Dashboard |
| December 2026 core update | Preannounced 24 Nov 2026 for December | H | [Official notice](https://status.search.google.com/incidents/AXrqxXXdtSjj3672ux7X). Use the release date when Google publishes it. |
| Spam updates 2026 | March, June, August, September and December | H | September rollout began 24 Sep. December rollout began 8 Dec. [Ranking history](https://status.search.google.com/products/rGHU1u87FJnkP6W2GwMi/history) |
| Spam policies cover AI answers | May 2026 | M | Policies explicitly apply to AI Overviews and AI Mode |
| Potential measurement break around the September 2025 change to `num=100` | September 2025 | M | Inspect device-level impression, click and position trends in the property before attributing a change. |
| Helpful content folded into core ranking | March 2024 | H | No separate helpful content system |

### Google AI features

| Fact | Since | Conf. |
|---|---|---|
| AI Overviews and AI Mode live in Turkey and in Turkish (Gemini 3, gradual rollout); availability differs by market and language | 18 Feb 2026 | H |
| Google I/O 2026: Gemini 3.5 Flash is the default AI Mode model; redesigned multimodal search box; follow-up questions from AI Overviews continue into AI Mode | 19 May 2026 | H |
| AI Mode above 1 billion monthly users; AI Overviews above 2.5 billion monthly users (Google figures) | May 2026 | M |
| AI Mode is not the default Search experience for all queries (as of I/O 2026) | May 2026 | M |
| No special markup or file is required to appear in AI features; the site must be included in Search generative AI features, and the page must be indexed and snippet-eligible. Controls: `nosnippet`, `data-nosnippet`, `max-snippet`, `noindex` | 2025 | H |
| `Google-Extended` (robots token) controls use in Gemini apps and Vertex AI; it does not affect Search, AI Overviews or AI Mode | 2023 | H |

### Search Console

| Fact | Since | Conf. |
|---|---|---|
| Search generative AI performance reports for Search and Discover. Record the first available data point in the property and keep the two surfaces separate. [Google launch](https://developers.google.com/search/blog/2026/06/gen-ai-performance-reports) | 3 Jun 2026 launch, worldwide rollout by 31 Aug 2026 | H |
| Clicks and average CTR added to both Generative AI performance reports (Search and Discover). [Google announcement](https://developers.google.com/search/blog/2026/12/search-generative-ai-insights) | 1 Dec 2026 | H |
| No single-query dimension in those reports. A new Generative AI features card in Insights groups similar queries and shows the AI impression share in five bands (0-20% ... 80-100%) for groups above 100 impressions; the card rolls out gradually, to a global subset of properties first | 1 Dec 2026 | H |
| AI feature traffic is also counted in the standard Performance report under the Web search type; there is no AI Overviews filter there; links in one AI Overview share the Overview's position | 2025 | H |
| Search generative AI control (Settings > Search generative AI): opt out of AI Overviews, AI Mode and Discover AI features; not used as a ranking signal for the rest of Search; takes a few days; child properties can override the parent | All sites 31 Aug 2026 | H |
| Branded queries filter in Search Console and `brandedClassification` in the API for eligible properties. The same API update added the `webMultimodal` search type (Google Lens, Circle to Search, image uploads) and `filterLists` for multi-country and multi-device filters. [API announcement](https://developers.google.com/search/blog/2026/11/search-analytics-api-update) | UI Nov 2025, API 16 Nov 2026 | H |
| AI-powered report configuration | Dec 2025 | H |
| Bulk data export to BigQuery is not retroactive; the UI keeps 16 months | long-standing | H |

### Bing and Microsoft

| Fact | Since | Conf. |
|---|---|---|
| Bing Webmaster Tools AI Performance report: citations in Copilot and AI answers, page-level data, grounding queries; no clicks | Public preview Feb 2026 | H |
| AI Performance additions: intents, topics, citation share, compare | Jun 2026 | H |
| Separate AI controls for training vs grounding (plus a limited grounding option); temporary grounding controls for sites using NoArchive/NoCache scheduled for 15 Dec 2026 | Announced Oct 2026 | L (verify in Bing docs) |
| Copilot and ChatGPT search depend heavily on the Bing index; IndexNow speeds Bing discovery (Google does not use IndexNow) | long-standing | H |

### Page experience and SERP presentation

| Fact | Since | Conf. |
|---|---|---|
| Core Web Vitals thresholds unchanged: LCP <= 2.5 s, INP <= 200 ms, CLS <= 0.1 at the 75th percentile of field data. INP replaced FID in March 2024. Claims of 2026 tightening are unverified | 2024 | H |
| Breadcrumbs no longer shown in mobile results (domain only); still on desktop | Jan 2025 | H |
| Video features only when the video is the main content of the page | Dec 2023 | H |
| Google stopped showing FAQ rich results on 7 May 2026 and removed the documentation in June. HowTo rich results ended in 2023. [Search documentation updates](https://developers.google.com/search/updates) | May-Jun 2026 | H |
| Sitelinks search box removed | Nov 2024 | H |
| Phased out (June 2025): Book Actions, Course Info, ClaimReview, Estimated Salary, Learning Video, Special Announcement, Vehicle Listing | Jun 2025 | H |
| Google returned to paginated results (continuous scroll ended) | Jun 2024 | H |

### Click-through evidence (cite with source and date; these are correlational studies)

| Study | Finding | Conf. |
|---|---|---|
| Ahrefs, Feb 2026 update | For the top result on desktop, the observed Dec 2025 CTR was 1.57% against a modeled 3.73% without an Overview, a relative gap of about 58%. [Study](https://ahrefs.com/blog/ai-overviews-reduce-clicks-update/) | M |
| Seer Interactive, 24 Apr 2026 (53 brands, 5.47M queries, 2.43B impressions, Jan 2025 - Feb 2026) | Informational queries: cited brands earned about 120% more organic clicks per impression than uncited ones, yet about 38% fewer than queries without an AI Overview (Dec 2025 CTR: cited 0.95%, uncited 0.55%, no AIO 3.97%). Cited cohorts showed 2–5× the organic CTR of uncited ones during 2025. AIO status came from the latest SERP snapshot, applied to all months. CTR on AI Overview queries bottomed at 1.31% (Dec 2025) and recovered to 2.36% (Feb 2026). [Study](https://www.seerinteractive.com/insights/aio-impact-on-google-ctr-2026-update) | M |
| Pew Research Center, 22 Jul 2025 | Users clicked a traditional result in 8% of visits when an AI summary appeared vs 15% without one; links inside the summary were clicked in about 1% of visits | H |
| US v. Google testimony (2023) and the 2024 API documentation leak | Google uses aggregated click and interaction data (Navboost) in ranking | H |

### AI crawlers and access (verify tokens in vendor docs before editing robots.txt)

| Vendor | Search or index | User-initiated fetch | Training |
|---|---|---|---|
| Google | Googlebot (Search incl. AI Overviews and AI Mode) | Google-agents vary by product | Google-Extended (token only) |
| Microsoft | Bingbot (Bing and Copilot grounding) | - | Bing AI controls (2026) |
| OpenAI | OAI-SearchBot | ChatGPT-User | GPTBot |
| Anthropic | Claude-SearchBot | Claude-User | ClaudeBot |
| Perplexity | PerplexityBot | Perplexity-User | - |
| Apple | Applebot | - | Applebot-Extended (token only) |
| Others | YandexBot, DuckAssistBot | MistralAI-User | CCBot, meta-externalagent, Bytespider, Amazonbot |

- Cloudflare blocks AI crawlers by default on newly onboarded zones (since July 2025) and offers pay-per-crawl; check the zone's bot settings, because a WAF can block AI search bots even when robots.txt allows them. (M)
- ChatGPT adds `utm_source=chatgpt.com` to many outbound links, so the traffic is visible in GA4. (M)
- `llms.txt` is a proposal; Google has said it does not use it and no major engine has confirmed using it. Low priority. (M)

### Commerce

| Fact | Since | Conf. |
|---|---|---|
| Universal Commerce Protocol (UCP): open standard for agentic checkout; checkout on eligible product listings in AI Mode and Gemini for eligible US merchants; rolls out in phases | 11 Jan 2026 | H |
| UCP additions: Universal Cart; lodging and food flows (waitlist) | May 2026 (Google Marketing Live) | M |
| OpenAI Agentic Commerce Protocol / Instant Checkout in ChatGPT | Sep 2025 | M (check current availability per market) |
