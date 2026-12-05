# Protocol: briefs, ledger, verdicts, report

## Finding format

Finders write a JSON array to `findings-r<round>-<angle>.json`:

```json
[{
  "angle": "concurrency",
  "title": "Counter increment races under concurrent requests",
  "file": "src/app/stats.py", "line": 42,
  "severity": "high",
  "scenario": "Two requests call record() at once; both read count=5, both write 6; one hit lost.",
  "evidence": "stats.py:40-43 read-modify-write on self.count with no lock; handler runs in ThreadPoolExecutor (server.py:88).",
  "suggested_fix": "Guard with self._lock or use an atomic counter.",
  "confidence": "medium"
}]
```

## Ledger (`ledger.json`, planner owns it)

```json
{
  "base": "<sha>", "target": "<what was reviewed>", "round": 2,
  "findings": [{
    "id": "F3", "round_found": 1, "angles": ["concurrency", "bug-hunter"],
    "title": "...", "file": "...", "line": 42, "severity": "high",
    "scenario": "...", "evidence": "...", "suggested_fix": "...",
    "status": "confirmed | rejected | disputed | pending",
    "verdicts": [{"by": "refuter/correctness", "result": "not_refuted", "note": "..."},
                 {"by": "reproducer/bug-hunter", "result": "reproduced", "note": "scratch test t_f3.py fails 9/10"}]
  }],
  "rounds": [{"n": 1, "angles": ["..."], "new_confirmed": 3, "decision": "continue: 2 disputes, sibling hunt for F3"}]
}
```

The ledger summary that goes to later rounds has one line per finding:
`F3 [confirmed/high] stats.py:42 counter race`.

## Finder brief (template)

> You are the **{angle}** reviewer in an adversarial code review. Review only
> through this lens: {angle section from angles.md}
>
> Target: {target} at base `{sha}`. See the diff with `{diff command}`. Read
> surrounding code, callers and tests as needed; the bug is often outside the diff.
> House rules: {paths to CLAUDE.md/AGENTS.md}. Style guides: {paths} (style and maintainability only).
> {Round ≥2: Known findings, which you shouldn't re-report: {ledger summary}. Focus: {focus}.}
>
> Report everything plausible. Skeptics will filter later, so favour recall, but
> each finding needs a concrete failure scenario and `file:line` evidence.
> Don't edit the repo. Write a JSON array in the finding format to `{path}`,
> then reply with a one-line count and the list of things you checked.

## Skeptic brief (template)

> You are a **{refuter|reproducer}** in an adversarial code review, with a
> **{angle}** background. Each finding below was reported by another reviewer.
> {Refuter: Your job is to prove each one false: find the guard, the invariant,
> the caller that never passes that input, the lock, the test that covers it.
> "Looks fine" doesn't count; cite `file:line`.}
> {Reproducer: Your job is to prove each one true: build the failing input or
> interleaving, or write and run a scratch test in `{workdir}/scratch/` (never in
> the repo), or trace the exact path with `file:line` at each step.}
> Be honest in both directions. A wrong rejection hides a real bug, and a wrong
> confirmation wastes the user's time.
>
> For each finding, append to `{path}` an object: `{"id", "result":
> "refuted|not_refuted|reproduced|not_reproduced|unclear", "note",
> "severity_adjust": null|"<new severity>"}`.

## Verdict rules

| Refuter | Reproducer | Status |
|---|---|---|
| not_refuted | reproduced | **confirmed** |
| not_refuted | not_reproduced / unclear | **confirmed** if the evidence is a concrete trace, else **disputed** |
| refuted | not_reproduced / unclear | **rejected** |
| refuted | reproduced | **disputed**. A repro usually beats an argument: check the repro is valid, then confirm |
| unclear | unclear | **disputed** |

With `--quick` (one skeptic): reproduced or not_refuted with a concrete trace means
confirmed; refuted means rejected; anything else is disputed.
Severity takes the lower of the finder's and the skeptics' adjustments, unless a
repro shows it's worse.

## Report template

```markdown
# Local review: <target> (base <sha>)

**Verdict:** fix first | ship | needs discussion · <n> confirmed (<c> critical, <h> high, <m> medium, <l> low) · <d> disputed · <r> rejected
**Rounds:** <k> (<converged | stopped at limit>) · Angles: <list>

## Confirmed
### [high] <title> (`file:line`) (found by: concurrency, bug-hunter)
<failure scenario>
**Evidence:** <repro / trace / guide section>
**Fix:** <suggestion>

## Disputed (needs your call)
- **<title>** (`file:line`): for: <one line>; against: <one line>. Question: <what decides it>

## Rejected
<details><summary><r> findings considered and dropped</summary>

- <title> (`file:line`): <why refuted>
</details>

## Coverage
Round 1: <angles> · Round 2: <angles + focus> · Not reviewed: <anything skipped and why>
```
