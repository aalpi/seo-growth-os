# SEO Experimentation

Testing turns opinions into evidence and protects the client from changes that hurt. SEO tests differ from CRO tests: you cannot split users, so you split pages (or time), and Google must recrawl before an effect appears.

## Choose the method

| Situation | Method |
|---|---|
| Many similar pages on one template (100+), enough traffic | **Split test by pages**: randomly assign pages to control and variant, stratified by traffic; change only the variant |
| A handful of important pages | **Pre/post with controls**: compare the changed pages against similar unchanged pages over the same dates |
| One sitewide change (for example a template rebuild) | **Interrupted time series** against a forecast built from history and control segments (for example Bayesian structural time series such as CausalImpact) |
| Snippet test on one page | Pre/post at stable position; treat as directional evidence only |

## Design rules

- **Hypothesis** in the form: "Changing X on pages Y will increase metric Z by about N% because W."
- **Primary metric**: clicks (non-branded where possible). Secondary: CTR at comparable positions, impressions, position. Guardrails: conversions, engagement.
- **Buckets**: randomize pages; check pre-period parity (control and variant tracked each other for 4-8 weeks).
- **Duration**: at least 2-4 weeks after Google has recrawled the changed pages (confirm with URL Inspection or logs), longer for low-traffic pages. Avoid core-update windows; if one lands mid-test, extend or rerun.
- **Minimum detectable effect**: low-traffic templates cannot detect small effects; aggregate more pages or test bigger changes.
- **Analysis**: difference-in-differences on daily clicks (log-transform to reduce skew), or the ratio of variant to control against its pre-period ratio, with a confidence interval. Report effect size with uncertainty, not only "won" or "lost".
- **One change per test**; document everything in `templates/experiment-log.md` and `CHANGELOG.md`.

## Good candidates

Title and description formulas, structured data additions, intro answer blocks, comparison tables, FAQ sections, internal link modules, content length or depth changes, image changes, page-speed improvements, removal of boilerplate.

## Decision rules

- Positive and significant: roll out to the template, then monitor for four weeks.
- Neutral: keep only if it has other benefits (UX, brand, maintenance); otherwise revert.
- Negative: revert, log the learning, and share it so the team does not repeat it.
