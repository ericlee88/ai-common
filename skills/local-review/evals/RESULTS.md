# Eval results: real PRs

Each `pr-*` case replays a merged PR that a later PR had to fix. The review runs on a branch with
only that PR squashed onto its base, so the fix can't leak in. **Recall** means the review reports
the bug that the fix PR fixed. **Precision** means its confirmed findings at medium or above are
real. Harness: headless `claude -p` on Opus, with the skill loaded as a plugin (with_skill) or
without it (baseline, one agent with the same prompt). Costs are list prices.

| Iter | Case | Arm | Recall | Precision | Cost | Time (s) | Note |
|---|---|---|---|---|---:|---:|---|
| 3 | pr-mindroom-runtimepaths | with_skill | ❌ | ✅ | $7.60 | 630 |  |
| 3 | pr-mindroom-runtimepaths | without_skill | ❌ | ✅ | $1.78 | 3406 |  |
| 3 | pr-orca-screencast-race | with_skill | ✅ | ✅ | $18.80 | 1333 |  |
| 3 | pr-orca-screencast-race | without_skill | ✅ | ✅ | $3.19 | 422 |  |
| 3 | pr-sqlglot-teradata-title | with_skill | ✅ | ✅ | $3.85 | 474 |  |
| 3 | pr-sqlglot-teradata-title | without_skill | ✅ | ✅ | $0.44 | 130 |  |
| 4 | pr-argus-loop-supervision | with_skill | ✅ | ✅ | $6.83 | 619 |  |
| 4 | pr-argus-loop-supervision | without_skill | ✅ | ✅ | $1.03 | 359 |  |
| 4 | pr-mindroom-runtimepaths | with_skill | ✅ | — | $6.21 | 487 | partial run: cut off by the usage limit after the owner phase; graded from WORKDIR ledger |
| 4 | pr-relay-query-guard | with_skill | ✅ | ✅ | $7.75 | 675 |  |
| 4 | pr-relay-query-guard | without_skill | ✅ | ✅ | $1.19 | 385 |  |
| 4 | pr-skrub-default-score | with_skill | ✅ | ✅ | $7.65 | 991 |  |
| 4 | pr-skrub-default-score | without_skill | ✅ | ✅ | $1.36 | 767 |  |

**with_skill** (complete runs, n=6): recall 5/6, mean cost $8.75, mean time 787 s

**without_skill** (complete runs, n=6): recall 5/6, mean cost $1.50, mean time 912 s

The mean time for the baseline is skewed by one mindroom run that ran the full test suite (3406 s).

## What this shows (December 2026)

- **Recall is no better than a single Opus review** on these cases; both missed only mindroom,
  whose bug was mostly already present on main. The skill costs about 6× more.
- **The skill adds depth**: 1–3 extra real medium or high findings per PR that the baseline
  missed. Examples: relay's transaction-leak wedge and its SQLite write lock; skrub's stale
  scorer kwargs and a missing `score()` method hidden as NaN; sqlglot's silent `FROM f(title)`
  mis-parse; orca's dropped taps.
- **The skill adds noise**: 10–17 low findings per report. From 0.3.0 the report lists them one
  line each.
- **Probes matter.** Baselines settled questions by running code. After probes were added
  (fa79070), skill runs cited base-vs-head probes (relay, skrub, argus, mindroom). On mindroom,
  a probe let the owner scope the RuntimePaths finding correctly.

## Changes driven by these runs
- c394079: a combined quality finder, at most 10 findings per finder, and severity
  calibration (iteration 2: orca produced 42 quality findings).
- fa79070: probes on head vs `WORKDIR/base` (iteration 3: mindroom finders grepped instead of running code).
- 96ad6d5: narrower deep-tier refuters, work budgets, one-finder sibling hunts (iteration 3: orca $18.80, 94% Opus).
- 0.3.0: low and nit findings listed one line each in the report.
