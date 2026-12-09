# Security policy

## Reporting a vulnerability

Report vulnerabilities privately through GitHub: open this repository's **Security** tab and choose **Report a vulnerability**. Please do not open a public issue for a security problem.

## Scope

- The Python tools in `skills/seo-growth-os/scripts/` (for example the crawler and robots.txt parsing), the installer in `tools/` and the plugin manifests in `.claude-plugin/`.
- Out of scope: the behavior of search engines, AI products and other third-party services.

## Data handling

The tools run on your machine. Only `site_audit.py` and `ai_access_check.py` use the network, and only to fetch the site you name. Never commit client data, credentials or tokens; `.gitignore` excludes `projects/` and the tools' default output folders.
