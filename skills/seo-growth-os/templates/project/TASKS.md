# Tasks: {{CLIENT_NAME}}

Status values: `todo`, `in progress`, `review`, `blocked`, `done`. Owners: `@lead` (the person accountable for the engagement), `@strategist` (analysis, content and reporting), `@engineer` (crawls, data and code), `@client`, or a named person or agent (for example `@claude` or `@codex`).

Rules: claim a task (owner and status) before you start; never work on a task someone else holds `in progress`; one writer per file at a time; finish every session with a handoff note; whoever did not lead a task reviews it before the lead treats it as final.

## Board

| ID | Task | Owner | Status | Bucket | Due | Acceptance criteria |
|---|---|---|---|---|---|---|
| P-001 | Fill PROJECT.md sections 1-5 (intake interview) | @lead | todo | Fix now | | Goal translated into KPIs; brand regex and page types agreed |
| P-002 | Grant Search Console and GA4 access; enable bulk export to BigQuery | @client | todo | Fix now | | Access confirmed in PROJECT.md section 5 |
| P-003 | First-week fire drill (intake-baseline.md section 6) | @strategist | todo | Fix now | | Each check marked pass or fail with evidence; failures escalated |
| P-004 | Baseline crawl and AI-crawler access check | @engineer | todo | Foundations | | `data/processed/<date>-site-audit/` and `<date>-ai-access/` saved; anomalies listed |
| P-005 | Search Console baseline: gsc_opportunities (90 days) and gsc_compare (vs previous 90 days and vs last year) | @strategist | todo | Foundations | | Outputs saved; scorecard in PROJECT.md section 6 filled |
| P-006 | AI-visibility baseline with the prompt panel | @strategist | todo | Foundations | | Panel of 50+ prompts run 3 times; mention and citation rates recorded |
| P-007 | Audit report draft (templates/audit-report.md) | @strategist | todo | | | Every recommendation meets the quality bar in SKILL.md |
| P-008 | Cross-review of the audit (data accuracy and SEO logic) | @engineer | todo | | | Review notes resolved or logged in DECISIONS.md |
| P-009 | 90-day roadmap and forecast | @strategist | todo | | | Sponsor agrees targets and resourcing |

## Handoff notes (newest first)

### {{DATE}} @owner -> @next-owner
- Done:
- Files changed:
- How to verify:
- Open questions:
- Next step:
