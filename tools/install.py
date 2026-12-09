#!/usr/bin/env python3
"""Install SEO Growth OS for Claude Code and Codex (standard library only).

Targets:
  claude  skill to ~/.claude/skills/seo-growth-os and the seven subagents to ~/.claude/agents/
  codex   skill to $CODEX_HOME/skills/seo-growth-os (default ~/.codex/skills)
  all     both (default)

With --project PATH the skill goes to PATH/.claude/skills and PATH/.agents/skills and the subagents to
PATH/.claude/agents, so it applies to that project only.

Examples:
  python tools/install.py
  python tools/install.py --target claude --project ~/work/example-site
  python tools/install.py --force        # update an existing install
  python tools/install.py --uninstall
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

NAME = "seo-growth-os"
SKILL = Path(__file__).resolve().parent.parent / "skills" / NAME
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")


def plan(target: str, project: str | None, home: Path, use_codex_home: bool) -> list[tuple[Path, Path]]:
    """Return (source, destination) pairs: the skill folder per agent, plus one file per subagent."""
    targets = {"claude", "codex"} if target == "all" else {target}
    roles = sorted((SKILL / "roles").glob("*.md"))
    if project:
        base = Path(project).expanduser().resolve()
        claude_skills, claude_agents = base / ".claude" / "skills", base / ".claude" / "agents"
        codex_skills = base / ".agents" / "skills"
    else:
        claude_skills, claude_agents = home / ".claude" / "skills", home / ".claude" / "agents"
        codex_home = os.environ.get("CODEX_HOME") if use_codex_home else None
        codex_skills = (Path(codex_home).expanduser() if codex_home else home / ".codex") / "skills"
    steps: list[tuple[Path, Path]] = []
    if "claude" in targets:
        steps.append((SKILL, claude_skills / NAME))
        steps += [(role, claude_agents / role.name) for role in roles]
    if "codex" in targets:
        steps.append((SKILL, codex_skills / NAME))
    return steps


def remove(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", choices=("claude", "codex", "all"), default="all",
                    help="Agent to install for (default all)")
    ap.add_argument("--project", help="Install into this project folder instead of your user folders")
    ap.add_argument("--force", action="store_true", help="Replace an existing install; use it to update")
    ap.add_argument("--uninstall", action="store_true", help="Remove the installed copies")
    ap.add_argument("--dry-run", action="store_true", help="Show what would change without changing anything")
    ap.add_argument("--home", help=argparse.SUPPRESS)  # test hook: stands in for the user's home folder
    args = ap.parse_args(argv)

    if not (SKILL / "SKILL.md").is_file():
        print(f"Skill folder not found: {SKILL}", file=sys.stderr)
        return 2
    home = Path(args.home).expanduser().resolve() if args.home else Path.home()
    done = skipped = 0
    for source, dest in plan(args.target, args.project, home, use_codex_home=not args.home):
        exists = dest.exists() or dest.is_symlink()
        if args.uninstall:
            if exists:
                print(f"remove   {dest}")
                if not args.dry_run:
                    remove(dest)
                done += 1
            continue
        if exists and not args.force:
            print(f"skip     {dest} (already there; use --force to update)")
            skipped += 1
            continue
        print(f"{'update' if exists else 'install':<8} {dest}")
        if not args.dry_run:
            if exists:
                remove(dest)
            dest.parent.mkdir(parents=True, exist_ok=True)
            if source.is_dir():
                shutil.copytree(source, dest, ignore=IGNORE)
            else:
                shutil.copy2(source, dest)
        done += 1

    action = "removed" if args.uninstall else "installed or updated"
    prefix = "Dry run, nothing changed. Would have " if args.dry_run else "Done: "
    print(f"{prefix}{action} {done} item(s), skipped {skipped}.")
    if done and not (args.uninstall or args.dry_run):
        print("Restart Claude Code or Codex to load the skill.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
