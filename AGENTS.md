# ai-common — agent instructions

This repo hosts shared agent skills. `ai-skills` (`scripts/ai_skills.py`) installs them per user:
one git checkout plus symlinks into each tool's skills folder. Nothing is copied into project repos.

- Shared skills live only in `skills/<name>/`. Follow `skills/skill-authoring/SKILL.md`.
- Keep `scripts/ai_skills.py` free of third-party dependencies (Python 3.11+ stdlib).
- Never let ai-skills modify a path it did not create (a real dir, or a foreign symlink).
- Before committing, run `python3 scripts/ai_skills.py validate` and `python3 -m unittest discover -s tests`.
- Don't put repo-specific knowledge, secrets, or absolute paths in a skill.
