---
name: skill-authoring
description: Write, update, and upstream a shared agent skill in the ai-common repo. Use when creating a new reusable skill, editing a vendored skill under .agents/skills/ that carries an ai-common lock entry, or when `skills_sync.py check` reports EDITED or STALE skills.
---

# Authoring shared skills (ai-common)

Shared skills live **only** in `ai-common/skills/<name>/`. Consumer repos hold
vendored copies under `.agents/skills/<name>/` that are tracked in
`.agents/skills/ai-common.lock.json`. Never fix a shared skill in a consumer
repo alone: the next `sync` refuses to overwrite it, and every other repo
keeps the bug.

## Create a skill

1. `mkdir skills/<name>` — kebab-case, max 64 chars, must match `name:` below.
2. Write `skills/<name>/SKILL.md`:
   ```markdown
   ---
   name: <name>
   description: <what it does + when to use it; <=1024 chars; this is the trigger>
   ---

   # <Title>
   <concise instructions; push detail into references/*.md loaded on demand>
   ```
3. Optional: `scripts/` (executable helpers, stdlib-only), `references/`, `assets/`.
   No symlinks inside a skill.
4. `python3 scripts/skills_sync.py validate` and `python3 -m unittest discover -s tests`.

## Upstream an edit made in a consumer repo

1. `python3 <ai-common>/scripts/skills_sync.py check <repo>` → shows `EDITED <name>`.
2. Copy the changed files into `ai-common/skills/<name>/`, commit, push, merge.
3. Back in the consumer: `skills_sync.py sync <repo>` (now matches; lock updated).

## Keep skills portable

- Stdlib-only scripts; no repo-specific paths or secrets.
- Repo-specific knowledge belongs in that repo (e.g. its own `.agents/skills/`
  or `ctx` facts), not in ai-common.
