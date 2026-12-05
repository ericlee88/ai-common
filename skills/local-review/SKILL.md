---
name: local-review
description: Adversarial multi-agent code review of local changes. Parallel reviewer subagents each attack the diff from one angle (concurrency, correctness/reliability, bug hunting, security, performance, API/compat, tests, maintainability/prose, style/best practice). Independent skeptic subagents then try to refute every finding, and a planner consolidates the result and runs targeted follow-up rounds until the findings converge. Use whenever the user asks for /local-review, a "deep", "thorough", "adversarial" or "multi-angle" review, wants a diff, branch, commit range, PR or set of files reviewed before pushing or merging, or wants findings cross-checked and confirmed rather than a quick skim.
---

# Local review: adversarial, multi-angle, convergent

You are the **planner**. You don't review code yourself at first. You scope the
change, send angle reviewers out in parallel, have every finding attacked by
skeptics, merge what survives, and decide whether another round is worth it.

This works because each angle reviewer is narrow and motivated to find problems
(high recall), and each skeptic is motivated to make problems disappear (high
precision). A finding that survives someone actively trying to kill it is
probably real. A finding nobody could reproduce or refute is shown as disputed,
never as confirmed.

## Invocation

`/local-review [target] [--angles a,b,...] [--rounds N] [--quick] [--min-severity low|medium|high]`

- **target**: nothing (default) = uncommitted changes plus the commits on this
  branch since it left the default branch. Otherwise a commit range (`A..B`), a
  branch, a PR number, or paths.
- `--quick`: one round, at most 4 angles, one skeptic per finding.
- `--rounds`: maximum number of rounds. Default 3.

## Step 0: Scope and context (planner, inline)

1. Resolve the diff. Default: `git merge-base HEAD origin/<default>`, then
   `git diff <base>` plus untracked files. Record the base SHA so every agent
   reviews exactly the same thing.
2. Size it: files, lines changed, languages. Read the diff yourself, skimming is
   fine, so you can brief agents and later judge disputes.
3. Gather the house rules that agents will need:
   - Repo instructions: `CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING.md`.
   - Style guides: this skill's `references/style/*.md` (shared guides kept in
     ai-common), then the repo's own `.agents/review/style/*.md` or
     `docs/style*.md`. Where they conflict, the repo's guide wins.
4. Create a work dir outside the repo, e.g.
   `${TMPDIR:-/tmp}/local-review/<repo>-<shortsha>-<timestamp>/`, and keep
   `ledger.json` there (format in `references/protocol.md`). The ledger is what
   makes later rounds incremental instead of repeats.

## Step 1: Pick angles

Read `references/angles.md` for each angle's mandate and when it applies. The
core set always runs: **correctness-reliability**, **bug-hunter**,
**maintainability**, **style**. Add the conditional angles the diff calls for:

| Angle | Add when the diff touches |
|---|---|
| concurrency | threads, async/await, locks, goroutines, shared mutable state, queues, retries, file/DB races |
| security | input parsing, auth, secrets, shell/SQL/HTML construction, deserialization, file paths, network |
| performance | loops over data, I/O in loops, queries, allocation-heavy code, caching, hot paths |
| api-compat | public functions/CLI flags/config/schemas/wire formats/migrations |
| tests | any behaviour change (skip only for docs-only diffs) |

Say which angles you picked, and why you skipped any, in one line to the user before spawning.
For a very large diff (over ~1500 changed lines), split it by area and give each
angle reviewer one area, rather than one reviewer the whole thing.

## Step 2: Find (parallel)

Spawn **one subagent per angle, all in the same turn**, using the finder brief
in `references/protocol.md`. Give each one: the base SHA and target, the angle's
section from `references/angles.md`, the relevant style guides (for style and
maintainability), the repo instructions, and the work-dir path to write
`findings-r<round>-<angle>.json`.

Finders should report anything plausible, with a concrete failure scenario and
`file:line` evidence. Filtering is the skeptics' job. A finder that self-censors
loses recall that we can't get back later.

## Step 3: Cross-validate (adversarial, parallel)

Merge the finder outputs into the ledger. Then deduplicate: the same root cause
at the same location counts as one finding, and you keep every angle that
reported it (independent discovery is evidence too).

Then spawn skeptics, all in one turn, using the skeptic brief in
`references/protocol.md`. Each finding gets two independent attempts by default
(one with `--quick`):

- **Refuter**: tries to prove the finding false. Finds the guard, the caller
  that never passes that input, the lock, the test that covers it, or the spec
  that allows it. It must cite code. "Seems fine" is not a refutation.
- **Reproducer**: tries to prove it true by building the failing input or
  interleaving, writing and running a scratch test, or tracing the exact path.
  Scratch tests go in the work dir, never in the repo.

Give the skeptics batches of about 6–10 findings grouped by file, so they share
context. A skeptic never validates findings from its own angle's finder.
Rotate angles, so that for example a concurrency finding is attacked by the
correctness and bug-hunter perspectives.

Apply the verdict rules (`references/protocol.md`):
**confirmed** (reproduced, or traced concretely and not refuted) ·
**rejected** (refuted with a code citation and not reproduced) ·
**disputed** (the two skeptics disagree, or neither could settle it).
For style and maintainability, "confirmed" means the guide citation checks out and
the cost is real, not a matter of taste. Downgrade a finding that is taste only to `nit`.

## Step 4: Consolidate and decide (planner)

1. Judge the **disputed** findings yourself where a careful read of the code can
   settle them. Otherwise carry them into the next round as targeted questions.
2. Look for **patterns**: a confirmed bug often has siblings (the same mistake in
   other call sites, the other branch, the mirror function).
3. Decide whether to run another round. Run one when, and only when, at least
   one of these holds:
   - new **confirmed** findings of severity ≥ medium appeared this round (the
     area isn't exhausted yet);
   - disputes ≥ medium remain that another targeted pass could settle;
   - a confirmed finding points to likely siblings that nobody checked;
   - an angle came back empty on code that clearly falls in its remit (it
     probably didn't look).

   Stop when the round produced no new confirmed findings ≥ `--min-severity`
   (default `medium`), when you reach `--rounds`, or when the remaining disputes
   come down to intent that only the user can resolve (ask them instead).
4. Tell the user in one line what you're doing: "Round 2: 3 disputes, 1 sibling
   hunt, concurrency + bug-hunter only."

## Step 5: Incremental rounds

Later rounds are **narrow**. Only the angles that are needed are re-run, and
each gets the **ledger summary** (every finding with its status), so it doesn't
re-report known items, plus a specific **focus**: the disputes to settle,
the siblings to hunt, the files it didn't cover. New findings go through the
same skeptic pass. Confirmed and rejected items are never re-litigated unless
new evidence turns up.

## Step 6: Report

Write `report.md` in the work dir and show it to the user, using the template in
`references/protocol.md`:
- Summary: verdict (ship / fix first / needs discussion), counts by severity, rounds run,
  and whether the findings converged or stopped at the round limit.
- Confirmed findings, most severe first, each with `file:line`, the failure
  scenario, the evidence (repro, trace or guide citation), the angles that found
  it, and a suggested fix.
- Disputed findings, each with both sides in a sentence, plus the question for the user.
- Rejected findings, collapsed and one line each. The user should see what was
  considered and why it was dropped. This is how they come to trust the review.
- Coverage: angles run per round, files reviewed, and anything not reviewed.

Don't edit the user's code during the review. At the end, offer to fix the
confirmed findings.

## Without subagents

If you can't spawn subagents (some harnesses can't), run the same protocol
sequentially in context. Do each angle as a separate pass with its own written
findings, then a separate skeptic pass per finding that argues against your own
earlier conclusions. Write the passes down before judging them. Say in the
report that the passes were not independent.
