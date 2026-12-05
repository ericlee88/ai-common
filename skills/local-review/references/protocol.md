# Protocol: briefs, ledger, verdicts, report

## Finding format (find phase)

Each reviewer writes a JSON array to `r<round>-<angle>-find.json`:

```json
[{
  "angle": "concurrency",
  "title": "reserved_total updated outside the lock",
  "file": "inventory/store.py", "line": 23,
  "severity": "high",
  "scenario": "Two reserve() calls on the 16-worker pool both read reserved_total=5 and both write 6; one reservation is lost from the total.",
  "evidence": "store.py:23 `self.reserved_total += qty` runs after the `with self._lock` block ends (store.py:18-22); handlers submit to ThreadPoolExecutor (server.py:14).",
  "suggested_fix": "Move the increment inside the locked block.",
  "confidence": "high"
}]
```

## Cross-refute format

Each reviewer writes `r<round>-<angle>-xref.json`, with one entry per finding it was shown:

```json
[{"id": "F4", "stance": "refute|endorse|conflict|abstain",
  "note": "Cache fill is inside `with self._lock` (store.py:27-30); no unsynchronized access.",
  "evidence": "store.py:27-30",
  "severity_adjust": null,
  "conflicts_with": null}]
```

`conflicts_with` names the finding ID, or describes the angle concern, that the suggested fix collides with.

## Respond format

Each reviewer writes `r<round>-<angle>-resp.json`, with one entry per finding it authored:

```json
[{"id": "F4", "action": "uphold|amend|retract",
  "answer": "Agreed: the fill happens under the lock. Retracting.",
  "amended": null}]
```

`amended` holds the changed fields (severity, scenario, suggested_fix, ...) when the action is `amend`.

## Ledger (`ledger.json`, the planner owns it)

```json
{
  "base": "<sha>", "target": "<what was reviewed>", "round": 1,
  "panel": {"concurrency": "<agent id>", "bug-hunter": "<agent id>"},
  "findings": [{
    "id": "F1", "round_found": 1, "angles": ["concurrency", "bug-hunter"],
    "title": "...", "file": "...", "line": 23, "severity": "high",
    "scenario": "...", "evidence": "...", "suggested_fix": "...",
    "xref": [{"by": "correctness-reliability", "stance": "endorse", "note": "..."}],
    "response": {"action": "uphold", "answer": "..."},
    "status": "confirmed | rejected | disputed | pending",
    "resolution": "planner's note when arbitrated or trade-off decided"
  }],
  "rounds": [{"n": 1, "panel": ["..."], "new_confirmed": 2, "decision": "stop: converged"}]
}
```

The ledger summary for later rounds has one line per finding:
`F1 [confirmed/high] store.py:23 reserved_total outside lock`.

## Briefs

### Find brief

> You are the **{angle}** reviewer on an adversarial review panel. Your lens:
> {angle section from angles.md}
>
> Target: {target} at base `{sha}`; see it with `{diff command}`. Read the
> surrounding code, callers and tests as needed; bugs often sit just outside the diff.
> House rules: {paths}. Style guides: {paths} (style and maintainability reviewers only).
> {Round ≥2: Known findings, which you shouldn't re-report: {ledger summary}. Focus: {focus}.}
>
> Report everything plausible from your angle, each with a concrete failure
> scenario and `file:line` evidence. Later, the other reviewers will try to
> refute your findings, and you'll get the chance to defend, amend or retract
> them, so favour recall now. Don't edit the repo. Write a JSON array in the
> finding format to `{path}`, then reply with a count and a short list of what you checked.

### Cross-refute brief

> Here are the other reviewers' findings (not yours): {findings}. Judge each
> one from your **{angle}** perspective: `refute` (cite the code or guide that
> shows it's wrong or harmless), `endorse` (agree; add evidence or a severity
> change if you have it), `conflict` (its fix clashes with your angle or with
> one of your findings; state the trade-off and set `conflicts_with`), or
> `abstain` (outside your competence; don't guess).
> Be honest in both directions. A wrong refutation hides a real bug, and a wrong
> endorsement wastes the user's time. Read the code before judging; a stance
> without a citation counts as abstain. Write `{path}`.

### Respond brief

> Here is what the panel said about your findings: {xref entries per finding}.
> For each of your findings choose `uphold` (answer every refutation with
> specific counter-evidence), `amend` (change severity, scope, scenario or fix,
> for example to reconcile a conflict), or `retract`. Retract when the critics
> are right; that is the point of this phase, and defending a wrong finding
> costs the user more than dropping it. Write `{path}`.

## Verdict rules (planner)

Apply after the respond phase, using the amended finding where there is one.

| Response | Panel | Status |
|---|---|---|
| retract | any | **rejected** (retracted) |
| uphold/amend | no standing refutations (all endorse, conflict or abstain) | **confirmed** |
| uphold/amend | refuted, and the answer rebuts every refutation with evidence | **disputed**, then the planner arbitrates by reading the cited code |
| uphold/amend | refuted, and the answer doesn't address the refutation | **rejected** |
| uphold/amend | only abstentions (nobody could judge it) | the planner checks it; **confirmed** only if the evidence is a concrete trace |

When the planner arbitrates, it records a one-line reason in `resolution`.
Severity: the author's amended severity, unless endorsers gave concrete evidence that it's worse.
Conflicts: keep both findings, record the planner's recommendation in
`resolution`, and list them under Trade-offs in the report.

## Report template

```markdown
# Local review: <target> (base <sha>)

**Verdict:** fix first | ship | needs discussion · <n> confirmed (<c> critical, <h> high, <m> medium, <l> low) · <d> disputed · <r> rejected/retracted
**Rounds:** <k> (<converged | stopped at limit>) · Panel: <angles>

## Confirmed
### [high] <title> (`file:line`) (found by: concurrency; endorsed by: bug-hunter, correctness)
<failure scenario>
**Evidence:** <trace / citation>
**Fix:** <suggestion, as amended>

## Trade-offs
- **<F2 vs F5: cache vs simplicity>**: <one line on each side>. **Recommendation:** <choice and why>

## Disputed (needs your call)
- **<title>** (`file:line`): for: <one line>; against: <one line>. Question: <what decides it>

## Rejected / retracted
<details><summary><r> findings considered and dropped</summary>

- <title> (`file:line`): <retracted by author | refuted by X: reason>
</details>

## Coverage
Round 1: <panel> · Round 2: <panel + focus> · Not reviewed: <anything skipped and why>
```
