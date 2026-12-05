# ai-common

One home for agent skills shared across repos and harnesses. Skills are
written once here and **vendored** into each consumer repo, with a lock file
that records where each copy came from. That way every repo still works
offline and in fresh cloud VMs, and drift is easy to spot.

## Layout

```
skills/<name>/SKILL.md        canonical shared skills (+ optional scripts/, references/, assets/)
scripts/skills_sync.py        list / validate / install / sync / check / remove (stdlib only, Python 3.11+)
tests/                        unittest suite for the sync tool
```

What a consumer repo ends up with:

```
.agents/skills/<name>/                vendored copy (commit it)
.agents/skills/ai-common.lock.json    source URL, commit, and content hash for each skill
.claude/skills/<name> -> ../../.agents/skills/<name>   relative symlink for Claude Code
```

This follows the `.agents/skills` + relative-symlink convention used in
`agent-context`, so repo-owned skills (for example `agent-context`) sit next to
shared ones. The tool never overwrites a skill it did not install.

## Usage

```bash
git clone https://github.com/ericlee88/ai-common ~/ai-common
S=~/ai-common/scripts/skills_sync.py

python3 $S list                         # what's hosted here
python3 $S install path/to/repo         # vendor all skills (or: -s name -s name)
python3 $S install --user               # user-level: ~/.agents/skills + ~/.claude/skills
python3 $S sync path/to/repo            # pull newer versions of the skills that are installed
python3 $S check path/to/repo           # exits 1 on MISSING / EDITED / STALE / ORPHANED / UNLINKED
python3 $S remove path/to/repo -s name
```

`sync` refuses to overwrite a vendored skill that has local edits. Upstream the
edit here first, or pass `--force` to throw it away.

### Checking for drift in a consumer's CI (optional)

```yaml
- uses: actions/checkout@v4
  with: { repository: ericlee88/ai-common, path: .ai-common, token: ${{ secrets.AI_COMMON_TOKEN }} }
- run: python3 .ai-common/scripts/skills_sync.py check .
```

## Adding or changing a skill

See [`skills/skill-authoring/SKILL.md`](skills/skill-authoring/SKILL.md). In short:
the directory name must equal the frontmatter `name`, a `description` is required,
no symlinks, and `python3 scripts/skills_sync.py validate` plus the tests must pass
(CI runs both).
