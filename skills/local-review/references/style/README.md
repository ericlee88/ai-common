# Shared style guides

The **style** and **maintainability** angles of `local-review` load every `*.md`
here (except this README), then the repo's own guides
(`.agents/review/style/*.md` or `docs/style*.md`), which win on conflict.

Conventions, so reviewers can cite precisely:
- One file per language or area (`general.md`, `python.md`, `shell.md`, ...).
- Each rule gets a stable ID heading, e.g. `### PY-3 Prefer pathlib`, and reviewers
  cite it as `python.md#PY-3`. Don't renumber; retire IDs instead.
- Each rule says **why** in one line, so reviewers can judge edge cases.
- Only include what a linter or formatter can't enforce. Name the tool for the rest.
