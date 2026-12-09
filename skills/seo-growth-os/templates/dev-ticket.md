# [SEO-###] [Short imperative title, e.g. "Return 404 for discontinued product URLs without a replacement"]

| Field | Value |
|---|---|
| Priority / bucket | P0-P3 / Fix now, Quick win, Big bet, Foundation |
| Lever | L1 Eligibility / L2 Relevance / L3 Authority / L4 SERP / L5 AI search |
| Requested by / owner | |
| Templates or URL patterns | |
| Target release | |

## User story

As a [search engine / user / AI crawler], I need [behavior] so that [outcome for the business].

## Evidence

- Data: [metric, source, period]
- Example URLs (3-5):
- Impact if not fixed: [clicks, revenue or risk, with range]

## Requirements

1. Exact behavior (status codes, tags, markup, copy, rules), including edge cases.
2. What must not change (other templates, tracking, existing redirects).

## Acceptance criteria (testable)

- [ ] Given [URL or condition], when [request or action], then [observable result].
- [ ] Rendered HTML contains [element] with [value] (check with URL Inspection or a rendering crawler).
- [ ] No new redirect chains, broken links or noindex on unaffected pages.

## SEO QA steps

1. Staging: crawl the affected templates with `site_audit.py` and compare with the production baseline.
2. Production: verify the acceptance criteria on 5 sample URLs; request recrawl for key URLs.
3. Log the release in `CHANGELOG.md` with date, scope and a check date.

## Rollout and monitoring

- Rollout plan (all at once, by section, behind a flag):
- Monitor: Search Console coverage and performance for the scope, server logs for Googlebot hits, error rates. Check dates: +7, +28 days.

## Rollback

How to revert, who can do it, and the trigger (for example, indexed pages in scope drop more than 10%).
