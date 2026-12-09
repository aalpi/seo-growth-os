# Operating Model: Cadence, Tickets, QA and Multi-Agent Collaboration

Great SEO strategy fails without execution discipline. This is how work moves from insight to shipped change to measured result.

## Cadence

| Rhythm | What happens |
|---|---|
| Two-week sprints | Plan from the prioritized backlog; each item has an owner and acceptance criteria |
| Weekly 30-minute sync | Blockers, releases, anomalies, decisions needed |
| Monthly | Performance report, freshness protocol, backlog re-prioritization |
| Quarterly | Business review, forecast vs actual, strategy refresh |

## RACI (typical)

| Activity | SEO Director (agent) | Engineering (agent or client devs) | Content team | Client sponsor |
|---|---|---|---|---|
| Strategy and priorities | R/A | C | C | A (approves targets) |
| Technical tickets | R (spec, QA) | R (build) | - | I |
| Content briefs and edits | R | - | R (write) | C (approves claims) |
| Production releases | C (SEO QA) | R | - | A |
| Reporting | R | C (data pipelines) | I | I |

## Ticket standard

Use `templates/dev-ticket.md`. A ticket is ready when an engineer can build it without asking: user story, evidence, scope (URLs or templates), exact requirements, testable acceptance criteria, SEO QA steps, rollout and monitoring plan, rollback.

Definition of done for SEO work: shipped to production, verified against the acceptance criteria on production, logged in `CHANGELOG.md` with date and scope, measurement check date set in `TASKS.md`.

## Pre-release SEO QA checklist

- Status codes and redirects for changed URLs; no new chains.
- Robots meta, X-Robots-Tag, robots.txt unchanged unless intended.
- Canonical, hreflang and pagination intact.
- Titles, descriptions, H1 present and as specified.
- Structured data valid and matching visible content.
- Internal links in the HTML (not only after interaction); no links to staging hosts.
- Core Web Vitals not regressed on the changed templates (lab check plus field monitoring after release).
- Analytics tags and key events firing.

## Multi-agent collaboration (for example Claude Code, Codex and specialist subagents)

When several AI agents share a workspace, files are the only reliable channel.

- **Single source of truth**: `PROJECT.md` (context), `TASKS.md` (work and handoffs), `DECISIONS.md` (choices), `CHANGELOG.md` (site changes).
- **Claim before work**: set owner and status on the task. Never work on a task another agent holds in progress.
- **One writer per file at a time**; leave notes instead of editing a file someone else is working on.
- **Handoff note** at the end of every session: what was done, files changed, how to verify, open questions, next step, addressed to the next owner (an agent such as `@claude` or `@codex`, or a person).
- **Cross-review**: the agent that did not lead the work reviews it before the user treats it as final. Strategy and SEO logic are reviewed for correctness; code and data pipelines are reviewed for SEO accuracy of their outputs.
- **Disagreements** go to `DECISIONS.md` with options and evidence; the user decides.
- **Default split**: the strategist agent leads analysis, prioritization, content and reporting; the engineering agent leads scripts, data pipelines, automation, tests and code changes in client repositories. Either can do both when the user asks.

## Specialist roles

Parallelize independent streams with the briefs in `roles/`. Typical full-audit run: technical auditor, SERP/CTR specialist, content strategist and AI-visibility analyst in parallel; data analyst for baseline and forecast; the Director synthesizes and prioritizes; the quality reviewer checks the draft before delivery.
