---
name: local-review
description: Adversarial multi-agent code review of local changes. A panel of reviewer subagents each attacks the diff from one angle (concurrency, correctness/reliability, bug hunting, security, performance, API/compat, tests, maintainability/prose, style/best practice), then tries to refute the other reviewers' findings. Each reviewer then updates or retracts its own findings in response, and a planner consolidates the result, resolves competing advice and runs incremental rounds until the findings converge. Use whenever the user asks for /local-review, a "deep", "thorough", "adversarial" or "multi-angle" review, wants a diff, branch, commit range, PR or set of files reviewed before pushing or merging, or wants findings cross-checked rather than a quick skim.
---

# Local review: adversarial, multi-angle, convergent

You are the **planner**. You don't review code yourself at first. You scope the
change, convene a panel of angle reviewers, run them through
**find → cross-refute → respond**, consolidate what survives, and decide whether
another round is worth it.

Why this shape: each reviewer is narrow and motivated to find problems in its
own angle (recall), and equally motivated to knock down weak findings from the
others (precision). Letting the authors answer their critics closes the loop.
Wrong findings get retracted, overstated ones get amended, and when two
reviewers give *competing advice* (for example performance says "add a cache"
and maintainability says "remove this cache"), both sides are on record so you
can settle the trade-off openly instead of leaving it as contradictory items.

## Invocation

`/local-review [target] [--angles a,b,...] [--rounds N] [--quick] [--min-severity low|medium|high]`

- **target**: nothing (default) = uncommitted changes, including untracked files, plus
  the commits on this branch since it left the default branch. Otherwise a commit range
  (`A..B`), a branch, a PR number, or paths.
- `--quick`: one round, at most 4 angles.
- `--rounds`: maximum number of rounds. Default 3.

## Step 0: Scope and context (planner, inline)

1. Resolve the diff. Default: `git merge-base HEAD origin/<default>` (or the local
   default branch), then `git diff <base>` plus untracked files. Record the base SHA
   so every reviewer sees exactly the same change.
2. Read the diff yourself, skimming is fine. You will brief reviewers and
   arbitrate disputes, so you need your own picture of it.
3. Gather house rules: `CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING.md`, and the style
   guides: this skill's `references/style/*.md` (shared), then the repo's own
   `.agents/review/style/*.md` or `docs/style*.md`. The repo's guides win on conflict.
4. Make a work dir outside the repo, e.g.
   `${TMPDIR:-/tmp}/local-review/<repo>-<shortsha>-<timestamp>/`, and keep
   `ledger.json` there (format in `references/protocol.md`). The ledger is the
   panel's shared record, and it is what makes later rounds incremental.

## Step 1: Pick the panel

Read `references/angles.md` for each angle's mandate. These always sit on the panel:
**correctness-reliability**, **bug-hunter**, **maintainability**, **style**. Add the
conditional angles the diff calls for:

| Angle | Add when the diff touches |
|---|---|
| concurrency | threads, async/await, locks, shared mutable state, queues, retries, file/DB races |
| security | input parsing, auth, secrets, shell/SQL/HTML construction, deserialization, file paths, network |
| performance | loops over data, I/O in loops, queries, caching, hot paths |
| api-compat | public functions, CLI flags, config, schemas, wire formats, migrations |
| tests | any behaviour change (skip only for docs-only diffs) |

Tell the user the panel in one line, including what you skipped and why. For a diff
over about 1500 changed lines, split it by area and give each reviewer that whole area
across all its angles, rather than dumping everything on everyone.

## Step 2: Find (parallel)

Spawn **one reviewer subagent per angle, all in the same turn**, with the
*find* brief from `references/protocol.md`. Note each reviewer's agent ID:
the same reviewer comes back for the next two phases, so it keeps its
understanding of the code. Each reviewer writes `r<round>-<angle>-find.json`.

Reviewers report everything plausible, each item with a concrete failure
scenario and `file:line` evidence. The cross-refute phase does the filtering, so
self-censoring here only loses recall.

Merge into the ledger and give the findings IDs (`F1`, `F2`, ...). Merge duplicates
(same root cause, same place) into one finding that keeps every angle that
reported it, since independent discovery counts as evidence.

## Step 3: Cross-refute (parallel)

Send every reviewer **all findings from the other reviewers** (never its own),
with the *cross-refute* brief. Continue the same agent, e.g. via `SendMessage` to its
ID. If your harness can't continue agents, re-spawn it with its own find file
and the ledger. For each finding, the reviewer answers from its own angle:

- **refute**: it's wrong, or not a problem. Must cite code (the guard, the lock,
  the caller that never passes that input, the test that covers it, the guide
  that allows it). "Looks fine" is not a refutation.
- **endorse**: agrees, optionally adding evidence or raising severity.
- **conflict**: the suggested fix clashes with this reviewer's angle or with one
  of its own findings (competing advice). It states the trade-off.
- **abstain**: outside its competence. Say so rather than guessing.

Every reviewer sees every other finding, so a finding is attacked from all the
angles that disagree with it. Write the results into the ledger.

## Step 4: Respond (parallel)

Send each reviewer the rebuttals, endorsements and conflicts against **its own**
findings, with the *respond* brief. For each one it must:

- **uphold**: keep it, and answer each refutation with specific counter-evidence;
- **amend**: change the severity, scope, scenario or suggested fix (often how a
  conflict gets resolved: a fix that satisfies both sides);
- **retract**: withdraw it. Retracting is a good outcome when the critics were
  right. Tell reviewers so, because a reviewer that never retracts is defending
  findings instead of judging them.

## Step 5: Consolidate and decide (planner)

1. Apply the verdict rules in `references/protocol.md` to give each finding a status:
   **confirmed**, **rejected** (retracted, or refuted without an answer),
   **disputed** (upheld against a refutation that is still standing).
2. Arbitrate the disputes by reading the code at the cited lines. You have both
   sides' evidence, so most disputes settle here. Carry a dispute into the next
   round only if it needs work you can't do inline.
3. Resolve **competing advice**: for each conflict that survived the response
   phase, pick a recommendation and explain the trade-off in a sentence. Ask the
   user only when it depends on intent or priorities you can't infer.
4. Look for **patterns**: a confirmed bug often has siblings (the same mistake at
   other call sites, the mirror function, the other branch).
5. Decide whether to run another round. Run one only when at least one of these holds:
   - this round produced new **confirmed** findings of severity ≥ `--min-severity`
     (default medium), which means the area isn't exhausted;
   - disputes ≥ that severity remain that a targeted pass could settle;
   - a confirmed finding points to likely siblings that nobody checked;
   - a reviewer came back empty on code that clearly falls in its remit.

   Otherwise stop. Also stop at `--rounds`, or when the remaining questions are
   about intent, which only the user can answer.
6. Tell the user in one line, e.g. "Round 2: sibling hunt for F3, 1 dispute;
   concurrency + bug-hunter only."

## Step 6: Incremental rounds

Re-run only the reviewers that are needed, continuing the same agents where
possible, with a **focus** (the siblings to hunt, the dispute to settle, the files
not covered) and the **ledger summary**, so known items aren't re-reported. New
findings go through the same cross-refute and respond phases. For those phases,
include every reviewer still on the panel, not only the ones that found something
this round, so each new finding still faces every angle. Confirmed and rejected
items are not re-argued unless new evidence appears.

## Step 7: Report

Write `report.md` in the work dir (and wherever the user asked) using the
template in `references/protocol.md`, and show it:
- Verdict (ship / fix first / needs discussion), counts by severity, rounds run,
  and whether the findings converged or stopped at the limit.
- Confirmed findings, most severe first: `file:line`, the scenario, the evidence,
  the angles that found or endorsed it, and the fix (as amended).
- Trade-offs: competing advice and the recommendation you made.
- Disputed findings, with both sides and the question for the user.
- Rejected and retracted findings, collapsed and one line each with the reason,
  so the user can see what was considered and dropped.
- Coverage: the panel for each round, and anything not reviewed.

Don't edit the user's code during the review. Offer to fix the confirmed findings at the end.

## Without subagents

If you can't spawn subagents, run the same phases in sequence. For each angle,
write its findings, then argue against each finding from every other angle, then
answer as the author. Write each pass down before judging it. Say in the report
that the panel was not independent.
