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

### Mapping tiers to your tool

Tiers are deliberately abstract, because model names change every few months.
Below are **examples as of December 2026**. Check the tool's own model list (e.g.
`/model`) before you rely on a name, and map by capability: *deep* = the
strongest reasoning model available, *standard* = the mid-tier workhorse,
*fast* = the small, cheap one.

| Tool | deep | standard | fast | How to set it per worker |
|---|---|---|---|---|
| **Claude Code** | `opus` (Claude Opus 5.5) | `sonnet` (Claude Sonnet 5.5) | `haiku` (Claude Haiku 5.5) | Agent/Task tool: `model: "opus"`, `effort: "high"` (levels `low`/`medium`/`high`/`xhigh`/`max`) |
| **Codex** (CLI/IDE) | `gpt-5.5`, reasoning `high` or `xhigh` | `gpt-5.5` or `gpt-5.4`, reasoning `medium` | `gpt-5.4-mini` / `gpt-5-codex-mini`, reasoning `low` | `model` plus `model_reasoning_effort` in `~/.codex/config.toml` or a profile, or `codex -m <model> -c model_reasoning_effort=high` |
| **Antigravity** (agy) | Gemini 4 Neon or Carbon, or Claude Opus 5.5, thinking High | Gemini 4 Hydrogen or Gemini 3.1 Pro, or Claude Sonnet 5.5, thinking Medium | Gemini 3.8 Flash, thinking Low | Model selector plus Low/Medium/High thinking; subagent tiers `pro` / `flash` / `inherit` |

Notes:
- **Claude Code**: this skill asks for per-role effort explicitly, which is what
  permits setting `effort`. Avoid `max` and `xhigh` for workers unless the user asked
  for `--budget high`; `high` is enough for deep roles. Use a general-purpose agent
  type, because workers must write their JSON file; read-only agent types can't
  (see "File access" below).
- **Codex**: if your Codex build can't spawn subagents, use the sequential or
  in-context mode below. Don't start `codex exec` processes as workers (see
  "What counts as a worker").
- **Antigravity**: where per-subagent choice is limited to `pro`/`flash`/`inherit`, map
  deep → `pro`, standard → `inherit` (or `pro` when the session model is Flash),
  fast → `flash`. Claude models in Antigravity may need an admin to enable
  them and use a separate quota. If one is refused, use the Gemini equivalent.
- **Any other tool**: use whatever per-agent model and reasoning-effort controls the
  spawn mechanism offers. If models can't be set per worker, everything inherits
  the session model. Keep the role briefs anyway, and add one line to the report
  saying tiers weren't applied.
- Don't upgrade past what the user's plan or organization allows. If a tier is
  refused or a name doesn't exist, fall back to the nearest tier you have, and note
  it in the report.
- If the user names models (`--models deep=X,standard=Y,fast=Z`), those win over this table.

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
