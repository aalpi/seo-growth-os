# Contributing

Issues and pull requests are welcome. Please keep to these rules.

## Ground rules

- **White-hat only.** Do not add tactics that break Google's spam policies or Bing's guidelines: link schemes, cloaking, doorway pages, scaled low-value content, fake reviews, AI-answer manipulation.
- **Evidence over folklore.** A platform claim needs a primary source (Google Search Central, Bing Webmaster Guidelines, official product documentation) or a study named with its method and limits. Add dated facts to `skills/seo-growth-os/references/freshness.md` with a confidence level.
- **No real client data.** Tests and examples use synthetic data and `example.com`.
- **Lean core.** Keep `SKILL.md` under about 500 lines; detail belongs in `references/`.

## Code

- Tools in `skills/seo-growth-os/scripts/` use Python 3.10+ and the standard library only. A tool that needs a third-party package goes in a separate script with a clear dependency note.
- Every script has `argparse` with `-h`, an `--out` folder, UTF-8-with-BOM CSV output, a markdown summary that starts with the bottom line, and UTF-8 console output. Shared helpers live in `scripts/seo_common.py`.
- Add or update a test for every change in behavior.

## Tests

```bash
python -B -m unittest discover -s tests -v
```

CI runs the suite on Linux, macOS and Windows.

## Versions

Bump `metadata.version` in `skills/seo-growth-os/SKILL.md` and `version` in `.claude-plugin/plugin.json` together, and add an entry to `CHANGELOG.md`. `tests/test_package.py` checks that they match.

## Pull requests

Describe the change, the evidence behind any SEO claim, and how you tested it.
