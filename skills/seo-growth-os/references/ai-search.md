# AI-Search Visibility (GEO / AEO)

Answer engines now sit on top of search: Google AI Overviews and AI Mode, ChatGPT search, Perplexity, Microsoft Copilot, Gemini, Claude and others. They retrieve documents from a search index (Google's, Bing's, their own crawlers' or partners'), extract passages, and synthesize an answer with a few citations. Visibility means being retrieved, being cited, and being recommended. Current platform facts and dates are in `freshness.md`.

## 1. How sources get selected (working model)

1. **Eligibility and retrieval**: check access for the engine and its index provider. Google may find relevant pages through related queries generated during retrieval.
2. **Passage fit**: a self-contained passage that directly answers the sub-question, with specifics (numbers, names, steps, comparisons) the model can quote.
3. **Trust and consensus**: brands and claims corroborated across independent sources are recommended more often; for "best X" prompts engines lean on comparison articles, reviews, community discussions and brand mentions.
4. **Freshness**: recent, dated content wins on time-sensitive topics.
5. **Entity clarity**: the engine must know who you are and what you offer (consistent facts, structured data, About page).

For Google Search, check that the property is included in Search generative AI features and the page is indexed and eligible for a snippet. Google's standard SEO guidance and spam policies apply. [Google Search guidance](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide)

## 2. Access (technical prerequisites)

- Allow the search and user-fetch crawlers that drive visibility: Googlebot, Bingbot (Copilot and much of ChatGPT search rely on Bing), OAI-SearchBot and ChatGPT-User, PerplexityBot and Perplexity-User, Claude-SearchBot and Claude-User, Applebot. Run `scripts/ai_access_check.py`.
- Training crawlers (GPTBot, ClaudeBot, Google-Extended, Applebot-Extended, CCBot, meta-externalagent) are a business decision: allowing them may increase presence in model knowledge; blocking protects content. Present the trade-off and record the choice in `DECISIONS.md`. Blocking Google-Extended does not affect Search or AI Overviews.
- Check the CDN or WAF, not just robots.txt: bot-protection products (for example Cloudflare's default AI-crawler blocking on new zones) can return 403 or challenges to AI bots. Confirm in CDN logs and settings; user-agent probes are only indicative because real bots come from verified IP ranges.
- Server-side render primary content: most AI crawlers do not execute JavaScript.
- Snippet controls limit AI use: `nosnippet` and `max-snippet:0` remove the page from AI Overviews and featured snippets; `data-nosnippet` hides specific parts. Use deliberately.
- Read the effective Search generative AI inclusion setting in Search Console, including any inherited setting. Record the client's choice and the date.
- Get indexed in Bing: verify in Bing Webmaster Tools, submit sitemaps, use IndexNow for fast updates.
- `llms.txt` is optional and low priority (no major engine has confirmed using it).

## 3. Content patterns that get cited

- **Answer first**: under each question-style heading, the first one or two sentences answer it completely; detail follows.
- **Chunkable sections**: each section makes sense on its own (engines extract passages, not pages).
- **Specifics over adjectives**: numbers, prices, dimensions, dates, named methods, step counts, thresholds.
- **Comparison tables and decision criteria** for "X vs Y", "best X for Y" and "how to choose" prompts.
- **Evidence**: first-party data, methodology, sources, expert names and credentials.
- **Freshness**: visible "last updated" with substantive updates; current-year facts.
- **Coverage of the fan-out**: the hub answers the main question, spokes answer the sub-questions (costs, risks, alternatives, use cases, comparisons, how-to).
- **Pages AI engines look for but sites often hide**: transparent pricing, specifications, availability by location, integration lists, return and warranty policies, "alternatives to X" and comparison pages, use-case pages per audience.

## 4. Off-site consensus

- Be present in the sources that answers cite for the category: industry publications, review platforms, comparison and "best of" lists (earn inclusion through PR and product quality, never pay for undisclosed placement), community discussions where experts genuinely help, YouTube.
- Keep brand facts consistent everywhere: name, category, founding year, locations, product names, prices, policies.
- Encourage genuine reviews on platforms relevant to the market.

## 5. Measurement

**Prompt panel** (`templates/ai-prompt-panel.csv`):
- 50-200 prompts per market covering the funnel: category discovery ("best ..."), comparisons, problem-solving, brand questions ("is <brand> reliable"), local, price.
- Engines: Google AI Mode and AI Overviews, ChatGPT (search on), Perplexity, Copilot, Gemini; add others relevant to the market.
- Run monthly, logged out or in clean profiles, in the target language and country. Answers are non-deterministic: run each prompt at least three times or across days and report rates, not single answers.
- Record per run: brand mentioned (yes/no), position or order in the answer, cited URL(s) of ours, competitors mentioned, sentiment, factual errors about the brand.

**KPIs**:
- Mention rate (share of prompt runs that mention the brand) and AI share of voice vs competitors.
- Citation rate (share of runs citing our URLs) and the pages cited most.
- Accuracy issues found and fixed.
- AI referral sessions and conversions in GA4 (regex in `measurement-reporting.md`); `utm_source=chatgpt.com` traffic.
- The Search generative AI performance report shows clicks, impressions and CTR. During the phased rollout, eligible properties can see query groups and impression-share bands in Insights. See `freshness.md`.
- Bing Webmaster Tools AI Performance: citations, grounding queries, citation share by topic.
- Log files: OAI-SearchBot, ChatGPT-User, PerplexityBot, Claude-SearchBot activity on key pages.

Third-party trackers (for example Ahrefs Brand Radar, Semrush AI tools, Profound, Peec AI, Otterly, Scrunch) can scale the panel; validate their prompt sets against the client's real buyer questions.

## 6. Agentic search and commerce

AI agents increasingly browse and transact for users (agent modes in ChatGPT and Gemini, AI browsers, checkout inside AI Mode through Google's Universal Commerce Protocol, ChatGPT checkout through OpenAI's Agentic Commerce Protocol). Readiness checklist:
- Semantic, accessible HTML: real buttons, labelled form fields, no critical flows hidden behind complex scripts.
- Complete, consistent product data: Merchant Center feeds with GTINs, prices, stock, shipping and return policies that match the site and the structured data.
- Clear policies and support information agents can read.
- Fast, stable pages without aggressive bot challenges for verified agents.
- Track protocol availability by market before investing (several features launched US-first).

## 7. Expectations to set with clients

AI visibility is probabilistic and moves over quarters. It follows classic SEO strength plus brand authority and consensus. Report trends across many prompts, not screenshots of single answers, and tie it to brand demand and assisted conversions.
