# International and Multilingual SEO

## Structure

| Option | Strength | Trade-off |
|---|---|---|
| ccTLDs (`example.de`) | Strong country signal, local trust | Authority split across domains; more operational overhead |
| Subfolders (`example.com/de/`) | Consolidated authority, simplest to run | Weaker country signal (use hreflang and localized content) |
| Subdomains (`de.example.com`) | Separate hosting possible | Authority partially split; rarely the best choice |

Default recommendation: subfolders on one strong domain, unless legal, brand or market reasons require ccTLDs.

## Rules

- Never auto-redirect by IP or browser language: Googlebot crawls mostly from the US and users travel. Offer a language or country selector and remember the choice.
- One language per URL; translate templates, navigation and structured data too.
- Localize, do not just translate: currency, units, payment methods, delivery and legal information, cultural references, local search vocabulary (keyword research per market, not translated keywords).
- Machine translation without expert review at scale can fall under scaled-content abuse and hurts conversions.
- Local authority: links and mentions from each market's media and organizations.
- Check each market's search landscape (StatCounter): Google dominates most markets; Yandex matters in Russia and has a minority share in Turkey; Naver in South Korea; Baidu in China; Seznam in Czechia.

## hreflang

- Use in HTML `<link>` tags, HTTP headers (for PDFs) or XML sitemaps (best for large sites).
- Every page lists itself and all alternates, and every alternate links back (return tags). Missing return tags make Google ignore the pair.
- Codes: ISO 639-1 language, optionally ISO 3166-1 alpha-2 region (`tr`, `tr-TR`, `en-GB`, `de-AT`). `en-UK` is invalid; use `en-GB`.
- Add `x-default` for the selector or global fallback page.
- Only between canonical, indexable 200 URLs; the canonical of each language version points to itself, never to another language.
- Validate after every release; hreflang breaks silently.

## Language-specific checks

For every target language, check slug transliteration, searches typed without diacritics, inflected forms, case handling in code, title pixel widths and local market facts. Turkish is a worked example:

- **URLs**: use ASCII slugs (ı->i, ğ->g, ü->u, ş->s, ö->o, ç->c) for robust sharing and logging; keep Turkish characters in visible text, titles and headings.
- **Search behavior**: users often type without Turkish characters ("cocuk ayakkabisi"); check both forms in Search Console and keep the correct spelling on the page.
- **Morphology**: suffixes create many surface forms of one concept; target the highest-demand form in titles and headings and let the text use natural variants.
- **Case-handling bugs**: the Turkish dotted and dotless i (`I/ı`, `İ/i`) breaks naive lowercasing in code (template slugs, regex filters, brand matching). Normalize explicitly in scripts and CMS logic.
- **Pixel widths**: Turkish capitals and characters with diacritics are wide; check titles with `snippet_preview.py`.
- **Market notes**: AI Overviews ("AI Bakışı") and AI Mode ("AI Modu") launched in Turkey on 18 February 2026 with a gradual rollout; marketplaces dominate many commercial head terms; mobile share is high, so mobile Core Web Vitals and mobile SERP layouts matter most.
