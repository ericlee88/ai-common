# ai-common — agent instructions

This repo hosts shared agent skills. Consumer repos vendor them using `scripts/skills_sync.py`.

- Shared skills live only in `skills/<name>/`. Follow `skills/skill-authoring/SKILL.md`.
- Keep `scripts/skills_sync.py` free of third-party dependencies (Python 3.11+ stdlib).
- Before committing, run `python3 scripts/skills_sync.py validate` and `python3 -m unittest discover -s tests`.
- Don't put repo-specific knowledge, secrets, or absolute paths in a skill.
