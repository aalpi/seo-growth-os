#!/usr/bin/env python3
"""Create a client project workspace from the skill's templates.

Creates <root>/projects/<slug>/ with PROJECT.md, TASKS.md, DECISIONS.md, CHANGELOG.md and the folders
data/raw (immutable exports), data/processed (script outputs) and deliverables (client-facing files).
Existing files are never overwritten.

Example:
  python new_project.py acme --domain www.acme.com --name "Acme" --language en --market US
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates" / "project"


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug", help="Short folder name: lowercase letters, digits, hyphens (e.g. acme)")
    ap.add_argument("--domain", default="example.com")
    ap.add_argument("--name", help="Client display name (default: slug)")
    ap.add_argument("--language", default="en", help="Deliverable language code such as en, de or tr (default en)")
    ap.add_argument("--market", default="",
                    help="Primary market or country code such as US, DE or TR (default: blank, set it in PROJECT.md)")
    ap.add_argument("--root", default=".", help="Workspace root that holds projects/ (default: current directory)")
    args = ap.parse_args(argv)

    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,62}", args.slug):
        raise SystemExit("Slug must be 2-63 characters: lowercase letters, digits and hyphens.")
    if not TEMPLATE_DIR.is_dir():
        raise SystemExit(f"Template folder missing: {TEMPLATE_DIR}")
    target = Path(args.root).resolve() / "projects" / args.slug
    values = {"{{SLUG}}": args.slug, "{{CLIENT_NAME}}": args.name or args.slug, "{{DOMAIN}}": args.domain,
              "{{LANGUAGE}}": args.language, "{{MARKET}}": args.market, "{{DATE}}": date.today().isoformat()}
    created, kept = [], []
    for sub in ("data/raw", "data/processed", "deliverables"):
        (target / sub).mkdir(parents=True, exist_ok=True)
    for template in sorted(TEMPLATE_DIR.glob("*.md")):
        dest = target / template.name
        if dest.exists():
            kept.append(dest.name)
            continue
        text = template.read_text(encoding="utf-8")
        for key, value in values.items():
            text = text.replace(key, value)
        dest.write_text(text, encoding="utf-8")
        created.append(dest.name)
    print(f"Project folder: {target}")
    print("Created: " + (", ".join(created) or "nothing new"))
    if kept:
        print("Kept existing: " + ", ".join(kept))
    print("Next: fill PROJECT.md sections 1-5 (intake), request access (references/intake-baseline.md), "
          "save raw exports in data/raw/.")


if __name__ == "__main__":
    main()
