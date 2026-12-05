#!/usr/bin/env python3
"""Host and sync shared agent skills from ai-common into consumer repos.

Zero runtime dependencies (Python 3.11+ stdlib only).

Layout written into a consumer repo (or ~ with --user):

    .agents/skills/<name>/            vendored copy (canonical, committed)
    .claude/skills/<name>  ->         relative symlink to ../../.agents/skills/<name>
    .agents/skills/ai-common.lock.json  source commit + per-skill content hash

Commands:
    list                         show skills hosted in this repo
    validate                     check every skill's SKILL.md frontmatter
    install TARGET [SKILL ...]   vendor skills into TARGET (default: all)
    sync TARGET                  re-vendor every skill recorded in TARGET's lock
    check TARGET                 exit 1 if TARGET's skills are stale or locally edited
    remove TARGET SKILL ...      uninstall skills from TARGET
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
LOCK_NAME = "ai-common.lock.json"
VENDOR_REL = Path(".agents/skills")
# Harness directories that get a relative symlink to the vendored skill.
HARNESS_LINKS = (Path(".claude/skills"),)
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
IGNORED = {"__pycache__", ".DS_Store"}


# --------------------------------------------------------------------------- #
# Skill discovery & validation
# --------------------------------------------------------------------------- #
def parse_frontmatter(text: str) -> dict[str, str] | None:
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end == -1:
        return None
    meta: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if not line.strip() or line.startswith((" ", "\t", "#")):
            continue
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip()] = value.strip().strip("\"'")
    return meta


def validate_skill(path: Path) -> list[str]:
    errors: list[str] = []
    skill_md = path / "SKILL.md"
    if not NAME_RE.match(path.name):
        errors.append(f"{path.name}: directory name must be kebab-case [a-z0-9-], max 64 chars")
    if not skill_md.is_file():
        return errors + [f"{path.name}: missing SKILL.md"]
    meta = parse_frontmatter(skill_md.read_text(encoding="utf-8"))
    if meta is None:
        return errors + [f"{path.name}: SKILL.md must start with a --- frontmatter block"]
    if meta.get("name") != path.name:
        errors.append(f"{path.name}: frontmatter name {meta.get('name')!r} must equal directory name")
    desc = meta.get("description", "")
    if not desc:
        errors.append(f"{path.name}: frontmatter description is required")
    elif len(desc) > 1024:
        errors.append(f"{path.name}: description exceeds 1024 chars")
    for link in path.rglob("*"):
        if link.is_symlink():
            errors.append(f"{path.name}: symlinks are not allowed in skills ({link.relative_to(path)})")
    return errors


def hosted_skills() -> dict[str, Path]:
    if not SKILLS_DIR.is_dir():
        return {}
    return {
        p.name: p
        for p in sorted(SKILLS_DIR.iterdir())
        if p.is_dir() and not p.name.startswith((".", "_"))
    }


def description_of(path: Path) -> str:
    meta = parse_frontmatter((path / "SKILL.md").read_text(encoding="utf-8")) or {}
    return meta.get("description", "")


# --------------------------------------------------------------------------- #
# Hashing / provenance
# --------------------------------------------------------------------------- #
def tree_hash(path: Path) -> str:
    """Deterministic content hash of a skill directory (paths + bytes + exec bit)."""
    h = hashlib.sha256()
    for f in sorted(p for p in path.rglob("*") if p.is_file() and not set(p.parts) & IGNORED):
        rel = f.relative_to(path).as_posix()
        mode = "x" if os.access(f, os.X_OK) else "-"
        h.update(f"{rel}\0{mode}\0".encode())
        h.update(f.read_bytes())
        h.update(b"\0")
    return "sha256:" + h.hexdigest()


def source_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
            capture_output=True, text=True, check=True,
        )
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def source_url() -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(ROOT), "remote", "get-url", "origin"],
            capture_output=True, text=True, check=True,
        )
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return str(ROOT)


# --------------------------------------------------------------------------- #
# Lock file
# --------------------------------------------------------------------------- #
def lock_path(target: Path) -> Path:
    return target / VENDOR_REL / LOCK_NAME


def read_lock(target: Path) -> dict:
    p = lock_path(target)
    if p.is_file():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"source": source_url(), "skills": {}}


def write_lock(target: Path, lock: dict) -> None:
    p = lock_path(target)
    p.parent.mkdir(parents=True, exist_ok=True)
    lock["skills"] = dict(sorted(lock["skills"].items()))
    p.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- #
# Install / remove
# --------------------------------------------------------------------------- #
def _link(target: Path, name: str) -> None:
    vendored = target / VENDOR_REL / name
    for harness in HARNESS_LINKS:
        link = target / harness / name
        link.parent.mkdir(parents=True, exist_ok=True)
        rel = os.path.relpath(vendored, link.parent)
        if link.is_symlink() or link.exists():
            if link.is_symlink() and os.readlink(link) == rel:
                continue
            if link.is_dir() and not link.is_symlink():
                shutil.rmtree(link)
            else:
                link.unlink()
        link.symlink_to(rel, target_is_directory=True)


def install(target: Path, names: list[str], force: bool = False) -> int:
    skills = hosted_skills()
    names = names or list(skills)
    missing = [n for n in names if n not in skills]
    if missing:
        print(f"error: unknown skill(s): {', '.join(missing)}", file=sys.stderr)
        return 2
    lock = read_lock(target)
    lock["source"] = source_url()
    commit = source_commit()
    rc = 0
    for name in names:
        errs = validate_skill(skills[name])
        if errs:
            print("\n".join(f"error: {e}" for e in errs), file=sys.stderr)
            rc = 1
            continue
        dest = target / VENDOR_REL / name
        prev = lock["skills"].get(name)
        if dest.exists() and not force:
            if prev is None:
                print(f"skip {name}: {dest} exists and is not managed by ai-common (use --force)", file=sys.stderr)
                rc = 1
                continue
            if tree_hash(dest) != prev["hash"]:
                print(f"skip {name}: local edits detected in {dest} (upstream them, or use --force)", file=sys.stderr)
                rc = 1
                continue
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(skills[name], dest, ignore=shutil.ignore_patterns(*IGNORED))
        _link(target, name)
        new_hash = tree_hash(dest)
        state = "unchanged" if prev and prev["hash"] == new_hash else ("updated" if prev else "installed")
        lock["skills"][name] = {"commit": commit, "hash": new_hash}
        print(f"{state:9} {name}")
    write_lock(target, lock)
    return rc


def sync(target: Path, force: bool = False) -> int:
    lock = read_lock(target)
    names = list(lock["skills"])
    if not names:
        print(f"no ai-common skills recorded in {lock_path(target)}; use `install` first")
        return 0
    return install(target, names, force=force)


def remove(target: Path, names: list[str]) -> int:
    lock = read_lock(target)
    for name in names:
        for harness in HARNESS_LINKS:
            link = target / harness / name
            if link.is_symlink():
                link.unlink()
        dest = target / VENDOR_REL / name
        if dest.is_dir() and name in lock["skills"]:
            shutil.rmtree(dest)
        lock["skills"].pop(name, None)
        print(f"removed   {name}")
    write_lock(target, lock)
    return 0


def check(target: Path) -> int:
    """Report drift: local edits, stale vs upstream, missing links. Exit 1 on any."""
    lock = read_lock(target)
    hosted = hosted_skills()
    problems = 0
    for name, entry in lock["skills"].items():
        dest = target / VENDOR_REL / name
        if not dest.is_dir():
            print(f"MISSING   {name}: {dest} not found")
            problems += 1
            continue
        local = tree_hash(dest)
        if local != entry["hash"]:
            print(f"EDITED    {name}: local copy differs from lock (upstream changes to ai-common)")
            problems += 1
        if name not in hosted:
            print(f"ORPHANED  {name}: no longer hosted in ai-common")
            problems += 1
        elif tree_hash(hosted[name]) != entry["hash"]:
            print(f"STALE     {name}: ai-common has a newer version (run sync)")
            problems += 1
        for harness in HARNESS_LINKS:
            link = target / harness / name
            if not (link.is_symlink() and link.resolve() == dest.resolve()):
                print(f"UNLINKED  {name}: {link} does not point at {dest}")
                problems += 1
    if not problems:
        print(f"ok: {len(lock['skills'])} skill(s) in sync")
    return 1 if problems else 0


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="skills-sync", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    sub.add_parser("validate")

    def add_target(p: argparse.ArgumentParser) -> None:
        g = p.add_mutually_exclusive_group(required=True)
        g.add_argument("target", nargs="?", type=Path, help="consumer repo root")
        g.add_argument("--user", action="store_true", help="install into ~ (user-level skills)")

    p = sub.add_parser("install"); add_target(p)
    p.add_argument("--skill", "-s", action="append", default=[], dest="skills")
    p.add_argument("--force", action="store_true")
    p = sub.add_parser("sync"); add_target(p); p.add_argument("--force", action="store_true")
    p = sub.add_parser("check"); add_target(p)
    p = sub.add_parser("remove"); add_target(p)
    p.add_argument("--skill", "-s", action="append", required=True, dest="skills")

    args = ap.parse_args(argv)
    if args.cmd == "list":
        for name, path in hosted_skills().items():
            print(f"{name:28} {description_of(path)[:90]}")
        return 0
    if args.cmd == "validate":
        errs = [e for p in hosted_skills().values() for e in validate_skill(p)]
        print("\n".join(errs) if errs else f"ok: {len(hosted_skills())} skill(s) valid")
        return 1 if errs else 0

    target = (Path.home() if args.user else args.target).resolve()
    if not target.is_dir():
        print(f"error: {target} is not a directory", file=sys.stderr)
        return 2
    if args.cmd == "install":
        return install(target, args.skills, force=args.force)
    if args.cmd == "sync":
        return sync(target, force=args.force)
    if args.cmd == "check":
        return check(target)
    if args.cmd == "remove":
        return remove(target, args.skills)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
