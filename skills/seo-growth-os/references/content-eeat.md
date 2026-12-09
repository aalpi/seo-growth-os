# Content Quality, E-E-A-T and the Content Lifecycle

Google's core ranking systems reward content made for people (the former helpful content system has been part of core ranking since March 2024). AI answer engines reward content that is extractable, specific and corroborated. The same pages can win both.

## 1. What "helpful" means in practice

Use Google's own self-assessment questions as the review lens:
- **Who** created it? Is authorship clear, with credentials or experience that fit the topic?
- **How** was it created? Is the process visible (testing method, data sources, review steps)? If automation was used, would a reader expect to be told?
- **Why** was it created? To help a defined audience, or mainly to attract search visits?

A page should leave the reader feeling they learned enough to reach their goal without going back to the results.

## 2. E-E-A-T implementation

Trust is the core; experience, expertise and authoritativeness support it. Raters use these concepts; ranking systems use signals that correlate with them.

Site level:
- About page with the real organization: legal name, history, team, address, contact routes, customer service details, policies (returns, shipping, privacy, editorial standards, corrections).
- Editorial policy and, for YMYL topics (health, finance, legal, safety), a named expert review process.
- Consistent brand facts everywhere (site, Google Business Profile, social profiles, Wikidata where notable, directories).

Page level:
- Byline linking to an author page (bio, credentials, experience, other work, `sameAs` profiles); "reviewed by" for YMYL.
- Evidence: sources cited and linked, original photos and screenshots, test results, data tables, dates (published and meaningfully updated).
- First-hand experience: "we tested", measurements, failures and caveats, use-case photos.
- Clear commercial disclosure on affiliate or sponsored content.

## 3. Information gain (the differentiator)

Before writing, define what the page will add that the current top results lack. Inputs that create information gain:
- First-party data (sales, usage, pricing indexes, surveys), original research.
- Expert interviews, practitioner quotes, internal subject-matter experts.
- Tools, calculators, configurators, templates, checklists.
- Comparison tables built from real specs or tests; decision frameworks.
- Case studies with numbers; customer questions from support and sales.
Content that only rephrases the consensus has little reason to rank and no reason to be cited.

## 4. AI-assisted content

- Allowed when the result is helpful and accurate. The spam policy targets scaled content made mainly to manipulate rankings, however it is produced.
- Required workflow: human-defined angle and information-gain inputs -> AI-assisted drafting -> expert edit and fact-check -> on-page and schema QA -> publish with real authorship. Never publish unreviewed AI drafts at scale.
- Programmatic pages (locations, products x attributes, integrations) need unique, useful data per page; otherwise they are doorway pages. Test on a small batch, check indexing and engagement, then scale.

## 5. Content briefs

Use `templates/content-brief.md`. A brief is ready when a writer who has never seen the site could produce a page that wins: target cluster and intent, SERP analysis (formats, angles, gaps, features, AI Overview presence), information-gain plan, outline mapped to sub-intents and People Also Ask, entities and facts to cover, evidence and assets needed, internal links in and out, call to action, schema, two or three title options with pixel check, author and reviewer, refresh cadence.

## 6. On-page checklist

- Title and H1 aligned with the dominant intent (see `ctr-serp.md`).
- Answer first: the opening paragraph answers the main question or states the offer in one or two sentences (good for featured snippets and AI extraction).
- Descriptive H2/H3 headings that mirror the sub-questions; each section understandable on its own.
- Lists, steps and comparison tables where the reader compares or follows a process.
- Images with descriptive file names, alt text and captions; video where it helps.
- Internal links with descriptive anchors to the hub, siblings and the next step in the journey.
- Visible dates, author box, sources.
- Structured data that matches visible content.
- Money pages: price, availability, delivery, guarantees, trust signals and the primary call to action visible without hunting.

## 7. Refresh and decay program

Run `scripts/gsc_compare.py` monthly (last 90 days vs previous 90 days and vs last year) and classify losing pages:

| Class | Signal | Response |
|---|---|---|
| Ranking loss | Position worsened, impressions down | Content and intent review against the current top results; add missing sub-topics, evidence, freshness; strengthen internal links; check technical changes |
| CTR loss at stable rank | Position stable, CTR down | SERP changed (AI Overview, new features, competitor snippets): see `ctr-serp.md` |
| Impression loss at stable rank | Position and CTR stable, impressions down | Check export coverage, seasonality and SERP changes first; if Trends or search volume confirm lower demand, usually no content action |
| Gone | Impressions dropped to zero | Indexing, redirect or canonical problem; inspect the URL |

Refresh rules: update facts, data, screenshots and examples; add sections for new sub-intents; improve the intro answer; re-check title and description; update `dateModified` only for substantive changes; re-request indexing for priority URLs; log in `CHANGELOG.md`.

## 8. Consolidation and pruning

For URLs with no meaningful clicks in 12 months, no conversions and no valuable backlinks:
1. Does it serve an intent we want to rank for? Yes -> improve it, or merge it into the stronger page for that intent with a 301.
2. No -> does it have external backlinks or user value (support, legal, navigation)? Backlinks -> 301 to the closest relevant page. User value only -> keep, `noindex` if thin.
3. Neither -> remove (410 or 404) and delete internal links to it.

Never prune by traffic alone: check backlinks, conversions, internal role and seasonality first. Cannibalizing pages (`gsc_opportunities.py` cannibalization output) are merged or differentiated by intent; decide which URL keeps the role, then redirect and re-link.

## 9. Communities, reviews and multimedia

Search results and AI answers lean on forums (Reddit, Quora, niche communities), reviews and video. Earn presence there authentically: expert participation, customer reviews on third-party platforms, a YouTube channel that answers real questions. Never astroturf.
