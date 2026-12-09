# SEO Growth OS

[![tests](https://github.com/aalpi/seo-growth-os/actions/workflows/tests.yml/badge.svg)](https://github.com/aalpi/seo-growth-os/actions/workflows/tests.yml)

**An evidence-based SEO and AI-search growth system for AI agents.** One skill, 17 expert playbooks, 7 dependency-free Python tools, 14 deliverable templates and 7 specialist subagents that help any website earn more impressions, clicks, CTR and qualified organic traffic across Google (classic results, AI Overviews, AI Mode), Bing and answer engines such as ChatGPT, Perplexity, Gemini and Copilot.

It runs in Claude Code (as a plugin or a skill), in Codex, and in any agent that reads the open Agent Skills format (`SKILL.md`).

> Version 1.2.0. Read [Known limitations](#known-limitations) before you run a live crawl.

## Why it exists

Generic SEO prompts produce generic checklists. SEO Growth OS makes your agent work like the growth director of a top search team:

- **Outcome over activity.** Work is tied to non-branded clicks to money pages, organic conversions and presence in AI answers, not to task counts.
- **Evidence or it is an assumption.** Every finding cites its source, example URLs and the metric. Estimates come with ranges. Search volumes, rankings and study results are never invented.
- **Decompose before you prescribe.** A click change is split into observed impression, CTR and row-coverage effects before anyone explains it.
- **Current platform knowledge.** A dated freshness register covers AI Overviews, AI Mode, AI crawlers, Search Console features and CTR studies, and the agent re-checks it before stating how a platform behaves.
- **Ruthless prioritization.** Impact × Confidence / Effort, with existing traffic protected first.
- **Safe by default.** White-hat only, change-controlled, no ranking guarantees.

## What's inside

| Component | Count | What it covers |
|---|---|---|
| `SKILL.md` | 1 | Operating core: doctrine, growth model, engagement workflow, routing for 16 request types, prioritization, quality bar |
| Playbooks (`references/`) | 17 | Technical SEO, internal linking, keyword and intent research, content and E-E-A-T, CTR and SERP features, structured data, authority and digital PR, AI search (GEO and AEO), local, e-commerce, international, migrations, measurement, experimentation, operating model, intake and baseline, freshness register |
| Tools (`scripts/`) | 7 + shared module | Search Console opportunity analysis, click-change decomposition, crawler, AI-crawler access check, snippet preview, forecasting, project scaffolding |
| Templates (`templates/`) | 14 | Audit report, 90-day roadmap, content brief, monthly report, developer ticket, experiment log, four CSV layouts, four project files |
| Specialist roles (`roles/`) | 7 | Technical auditor, content strategist, SERP/CTR specialist, AI-visibility analyst, authority strategist, data analyst, quality reviewer |

## Install

### Claude Code: plugin with the skill and seven subagents

In Claude Code:

```text
/plugin marketplace add aalpi/seo-growth-os
/plugin install seo-growth-os@seo-growth-os
```

From a terminal, run `claude plugin marketplace add aalpi/seo-growth-os` and then `claude plugin install seo-growth-os@seo-growth-os`. Plugin components are namespaced: the skill is `/seo-growth-os:seo-growth-os`, and the subagents are `seo-growth-os:seo-technical-auditor`, `seo-growth-os:seo-data-analyst` and so on.

### Codex

Ask Codex to use its built-in installer:

```text
$skill-installer install https://github.com/aalpi/seo-growth-os/tree/main/skills/seo-growth-os
```

The skill lands in `$CODEX_HOME/skills/seo-growth-os` (default `~/.codex/skills`). Restart Codex to load it, then invoke it with `$seo-growth-os`.

### Other agents: the skills CLI

```bash
npx skills add aalpi/seo-growth-os
```

Add `-g` to install for your user instead of the current project, and `-a <agent>` (for example `-a claude-code` or `-a codex`) to choose the agent. The CLI needs Node.js.

### Manual install (Python, any OS)

```bash
git clone https://github.com/aalpi/seo-growth-os.git
cd seo-growth-os
python tools/install.py
```

| Option | Effect |
|---|---|
| `--target claude` | Skill to `~/.claude/skills/seo-growth-os`, subagents to `~/.claude/agents/` |
| `--target codex` | Skill to `$CODEX_HOME/skills/seo-growth-os` (default `~/.codex/skills`) |
| `--target all` | Both (the default) |
| `--project PATH` | Install into one project instead (`.claude/skills`, `.claude/agents`, `.agents/skills`) |
| `--force` | Replace an existing install; use it to update |
| `--uninstall` | Remove the installed copies |
| `--dry-run` | Show what would change without changing anything |

Restart open agent sessions after you install or update.

## Quick start

Ask in plain language. The skill routes each request to the right playbooks, tools and templates.

- "Start a new SEO project for example.com. The brand is Example."
- "Here is a Search Console export. Find CTR opportunities and rewrite the titles of the 20 biggest ones."
- "Compare the last three months with the previous three. Why did clicks drop?"
- "Run a full SEO audit and build a 90-day roadmap."
- "Are we cited in AI Overviews and ChatGPT for our money queries? Check AI-crawler access too."

Client work lives in `projects/<slug>/`, which `new_project.py` creates: `PROJECT.md` (the single source of truth), `TASKS.md`, `DECISIONS.md`, `CHANGELOG.md`, `data/raw/` for untouched exports, `data/processed/` for tool outputs and `deliverables/`. Keep `projects/` out of version control, because it holds client data.

## How it works

### Growth model

Organic clicks = Σ over queries of (Demand × Visibility × CTR). Five levers move it:

| Lever | Question it answers |
|---|---|
| L1 Eligibility | Can engines crawl, render, index and trust every page that matters? |
| L2 Relevance | Do we own the best page for each intent in our demand universe? |
| L3 Authority | Do engines and people know and trust the brand? |
| L4 SERP attractiveness | When we are shown, do we win the click? |
| L5 Answer-engine presence | Are we cited and recommended in AI answers? |

### Engagement workflow

| Phase | Key outputs | Gate to pass |
|---|---|---|
| 0 Intake | `PROJECT.md`, access checklist | Goal translated into measurable KPIs; Search Console and GA4 access |
| 1 Baseline | Baseline scorecard, annotations, first-week fire drill | Branded/non-branded and page-type segments work |
| 2 Audit | Audit report with scored recommendations | Every item has evidence, a spec, an impact range and an owner |
| 3 Strategy | 90-day roadmap, forecast, KPI targets | The sponsor agrees targets and resourcing |
| 4 Sprints | Developer tickets, briefs, rewritten snippets, PR campaigns | Changes QA'd and logged |
| 5 Measure | Monthly report, experiment readouts, quarterly review | Next sprint re-prioritized on results |

Small requests skip the workflow but keep the doctrine.

### Prioritization and quality bar

Priority = Impact × Confidence / Effort, each scored 1-5. Work then falls into four buckets: **Fix now** (risks to existing traffic, whatever the score), **Quick wins**, **Big bets** and **Foundations**.

Every recommendation carries an ID, evidence, scope, the exact change, an expected impact range, effort and owner, a priority score, a validation method, and risk and rollback. Every client-facing document opens with a bottom line of at most five bullets, and a quality-review checklist runs before delivery.

## Tools

Python 3.10 or later, standard library only, so there is nothing to install. Every script explains itself with `-h`, writes UTF-8 CSV files (with a BOM, so Excel shows accented characters) and a markdown summary that starts with the bottom line. Search Console inputs can be UI exports (English or Turkish interface), API, Looker Studio or BigQuery exports, as CSV (comma, semicolon or tab separated), the ZIP file that Search Console downloads, or XLSX.

| Tool | What it does |
|---|---|
| `gsc_opportunities.py` | Fits a site-specific CTR curve; finds CTR underperformers, striking-distance rows (positions 4-20), cannibalization and the branded split; writes `ctr_curve.json` for the other tools |
| `gsc_compare.py` | Period-over-period or year-over-year diagnosis: reconciles the click change into observed impression, CTR and row-coverage effects and classifies every row (ranking loss, CTR loss at stable rank, impression loss at stable rank, new, gone and more) |
| `site_audit.py` | Polite crawler: status codes, redirects, indexability, canonicals, title and description pixel widths, headings, structured data, hreflang, internal PageRank, orphan pages and severity-ranked issues |
| `ai_access_check.py` | robots.txt verdicts for search, user-fetch and training crawlers (RFC 9309 matching), selective blocks, optional user-agent probes to spot WAF blocks, snippet controls, sitemap and llms.txt checks |
| `snippet_preview.py` | Pixel width, truncation preview and quality flags for proposed titles and descriptions |
| `opportunity_forecast.py` | Keyword-level scenario forecast (conservative, base, aggressive) for clicks, conversions and value, with ramp-up and an AI Overview adjustment |
| `new_project.py` | Scaffolds `projects/<slug>/` from the templates and never overwrites existing files |

Examples, run from the skill folder (`skills/seo-growth-os` in this repository):

```bash
python scripts/new_project.py acme --domain www.acme.com --name "Acme" --language en --market US
python scripts/gsc_opportunities.py queries_pages.csv --brand "acme|akme" --out out/gsc
python scripts/gsc_compare.py --current last90.csv --previous prev90.csv --brand "acme" --curve out/gsc/ctr_curve.json --out out/compare
python scripts/site_audit.py https://www.example.com --max-pages 500 --out out/crawl
python scripts/ai_access_check.py https://www.example.com --paths / /blog/ --out out/ai
python scripts/snippet_preview.py --title "Men's Running Shoes - 240+ Models | Brand" --description "Compare 240+ models with free returns."
python scripts/opportunity_forecast.py templates/keyword-universe.csv --curve out/gsc/ctr_curve.json --out out/forecast
```

In Git Bash on Windows, write path arguments without the leading slash (`blog/`) or set `MSYS_NO_PATHCONV=1`.

## Specialist agents

| Agent | Focus |
|---|---|
| `seo-technical-auditor` | Crawling, rendering, indexing, site architecture, Core Web Vitals, logs, migration QA, developer tickets |
| `seo-content-strategist` | Keyword and intent research, topical maps, content gaps, briefs, refresh, consolidation and pruning, E-E-A-T |
| `seo-serp-ctr-specialist` | CTR diagnosis, title and description rewrites, rich-result eligibility, SERP features, AI Overview effects |
| `seo-ai-visibility-analyst` | Mentions and citations in AI Overviews, AI Mode, ChatGPT, Perplexity, Copilot and Gemini; AI-crawler access |
| `seo-authority-strategist` | Link gap analysis, link-worthy assets, digital PR, brand and entity signals, backlink risk |
| `seo-data-analyst` | Search Console, GA4 and Bing data: baselines, segments, traffic-change diagnosis, anomalies, forecasts, KPI reports |
| `seo-quality-reviewer` | Final gate: evidence, accuracy, prioritization, currency of platform claims, policy compliance, clarity |

For a full audit, the technical, SERP/CTR, content and AI-visibility agents work in parallel, the director synthesizes and prioritizes, and the quality reviewer checks the draft. Claude Code runs them as subagents; other agents use the same files as role prompts.

## Safety and ethics

- **White-hat only.** Nothing that breaks Google's spam policies or Bing's guidelines: no link schemes, cloaking, doorway pages, scaled low-value content, fake reviews or AI-answer manipulation.
- **Change control.** No production change, robots.txt, noindex, canonical or redirect rule, removal request, disavow, outreach or publication without the site owner's explicit approval and a rollback plan.
- **Polite, authorized crawling.** Audit only sites you are authorized to audit, keep the default delays, never bypass CAPTCHAs or bot protection, and run user-agent probes only with permission.
- **Your data stays local.** Only `site_audit.py` and `ai_access_check.py` use the network, to fetch the site you name. Nothing is sent anywhere else.
- **No guarantees.** Forecasts are ranges with assumptions, never promises of rankings or traffic.

## Known limitations

- **Device and country filters** in the Search Console tools match substrings. Pass the exact value from your export (for example `--device mobile`), because a short country code can match several countries.
- **Crawler scope.** `site_audit.py` does not yet enforce every boundary for sitemap URLs and redirects to other origins, and it keeps crawling when robots.txt is unreachable (HTTP 429, 5xx or network errors). Before a live crawl, confirm robots access and the origins you are authorized to fetch. In the AI access report, treat a failed robots.txt fetch as unknown, not as allowed.
- **BigQuery exports.** Raw position totals are recognized only under their standard names (`sum_position`, `sum_top_position`); a renamed total would be read as an average position. Compute the average before you export: `SUM(sum_position) / SUM(impressions) + 1` for URL-level data, with `sum_top_position` for site-level data.
- **Opportunity totals.** The `gsc_opportunities.py` bottom line reports CTR upside and ranking upside as separate scenarios that overlap; do not add them. For a combined figure, use `total_opportunity` in the page summary, which counts the larger gain for each query and page.
- **AI Overview adjustment.** `opportunity_forecast.py` applies `--aio-multiplier` on top of `--curve`. A curve fitted on all of your queries already contains part of the Overview effect, so use `--aio-multiplier 1.0` with it unless the curve comes from queries without Overviews.
- **Platform facts expire.** The freshness register was last verified on 8 December 2026. Re-check facts before you rely on them.

## Repository layout

```text
.claude-plugin/          plugin.json and marketplace.json for Claude Code
skills/seo-growth-os/    the skill: SKILL.md, references/, scripts/, templates/, roles/, agents/openai.yaml, assets/
tests/                   end-to-end tests with synthetic data and a local test site
tools/install.py         cross-platform installer for Claude Code and Codex
.github/workflows/       CI on Linux, macOS and Windows
```

## Development

```bash
python -B -m unittest discover -s tests -v
```

The suite generates synthetic Search Console exports (English and Turkish headers, several encodings, ZIP and XLSX), starts a local test site and runs every tool end to end. See [CONTRIBUTING.md](CONTRIBUTING.md) for conventions and [CHANGELOG.md](CHANGELOG.md) for releases.

## License

[MIT](LICENSE).

Not affiliated with or endorsed by Google, Microsoft, OpenAI, Anthropic, Perplexity or any other company named here. Product names are trademarks of their owners.
