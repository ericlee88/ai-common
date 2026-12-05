# Runtime: models, effort, and running in different tools

## Model tier and effort per role

Spend capability where judgment is hard, and save it where the task is narrow.

| Role | Tier | Effort | Why |
|---|---|---|---|
| Planner | the session's model | as configured | It arbitrates; you're already running it |
| Finder: correctness-reliability, bug-hunter, concurrency, security | **deep** | high | Open-ended search; the bugs that matter are subtle |
| Finder: performance, api-compat, tests | standard | medium | A well-defined checklist plus reasoning |
| Finder: maintainability, style | standard | low–medium | Reading against guides; little deep reasoning |
| Refuter | standard | medium | Checking a specific cited claim is narrower than finding one |
| Refuter of a concurrency or security finding, or of anything ≥ high | **deep** | high | A wrong refutation of a serious bug costs the most |
| Low-severity batch judge | fast | low | Nits and low items; cheap to be wrong |
| Owner | **deep** | high | Contested findings are, by definition, the hard ones |

**`--budget`** shifts this table:
- `low`: deep → standard, and standard → fast for maintainability and style finders. Use for small diffs.
- `high`: every worker is deep with high effort. Use before risky merges.

If the user names models (e.g. `--models deep=X,standard=Y,fast=Z`), those win.

### Mapping tiers to your tool

- **Claude Code** (Agent/Task tool): pass `model` per spawn (deep = `opus`,
  standard = `sonnet`, fast = `haiku`) and `effort` (`low`/`medium`/`high`).
  This skill asks for per-role effort explicitly, which is what permits setting
  it. Use a general-purpose agent type, because workers must write their JSON
  file. Read-only agent types can't; see "File access" below.
- **Other tools**: use whatever per-agent model and reasoning-effort controls the
  spawn mechanism offers. If models can't be set per worker, everything inherits
  the session model. Keep the role briefs anyway, and add one line to the report
  saying tiers weren't applied.
- Don't upgrade past what the user's plan or organization allows. If a tier is
  refused, fall back one tier and note it in the report.

## Adapting to the tool

Check what you can do, then pick the matching mode.

**What counts as a worker.** Workers are subagents *inside this session*, started with
the tool's agent or task mechanism. Don't use mechanisms that start separate
sessions, cloud jobs or background CLI processes as workers: they have different
cost, permissions and lifetimes, and the user didn't ask for them. If those are all
you have, treat it as "no subagents". The same applies if you are yourself a
subagent with no spawn tool.

| Capability | Mode |
|---|---|
| Parallel subagents | As written: spawn each phase's workers in a single turn |
| Subagents, but one at a time | Same pipeline, sequentially. Order finders by tier: deep angles first |
| No subagents | **In-context fallback** (below) |
| Concurrency cap (e.g. at most K at once) | Spawn in waves of K; the ledger doesn't care about order |

**File access.** Workers read `WORKDIR/diff.patch` and `context.md`, so they don't
need git. If a worker can't write files, have it return the JSON as its final
message, then save it verbatim to the expected filename (e.g. with a shell
heredoc) without analysing it. The script does the reading.

**No Python 3.11+.** Do the ledger steps by hand, following the same rules
(`references/protocol.md` → "Verdict rules" and "Routing"). Keep the ledger as a
JSON or Markdown file in WORKDIR anyway, so the bookkeeping stays out of your head.

**In-context fallback** (no subagents): run each phase yourself as a separate,
written pass. Do each angle's find pass, then a refute pass per finding from the
routed angles, arguing against the finding, then an owner pass for anything
refuted. Write each pass to its file before starting the next, and run the
same ledger commands. Say in the report that the passes weren't independent,
since the main protection, separate contexts, is gone.

**Paths.** Resolve `SKILL_DIR` from where this skill was loaded. Never assume
`~/.claude/...`, because the same skill may be loaded from `~/.agents/skills`,
`~/.gemini/...` or elsewhere. Use `${TMPDIR:-/tmp}` (or `%TEMP%` on Windows)
for WORKDIR. Never put it in the repo.
