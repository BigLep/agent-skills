---
name: review-lenses
description: Specialist review lenses (unit tests, dependencies, anorth's review themes, docs): which exist, where each lives, and which a change set should get. Use when choosing reviews for a diff, branch or PR, or when ship-pr or review-pr reach their review step.
---

# Review lenses

A **lens** is a review standard in one file. A lens reviewer follows that file and reports only what it covers, so it reads one concern deeply where the general reviewers read for everything. [LENSES.md](LENSES.md) is the registry: every lens, its triggers, its lens file, its install command and its cost.

## List

When the user asks which lenses exist, show each registry entry: name, what it catches, triggers, lens file, install command, cost, and status (available, planned, or not runnable and why). For the anorth themes, list each theme from the list the registry points to.

## Propose

Given a change set (`base...head`, a PR, or a diff):

1. Read the diff: the changed paths and the hunks.
2. Read [LENSES.md](LENSES.md) and the anorth theme list it points to.
3. Decide each lens. A path trigger matches on changed paths. A judged trigger (every anorth theme) matches on what the hunks do, not on file names; cite the line that set it off. When lenses that overlap both trigger (the registry's "Compare with"), propose both so their findings can be compared. When `dependency-review` triggers, check `command -v depsound`; without it, report the lens as not runnable. A lens proposed in place of a planned one gets its own line, like any other.
4. Write the proposal:

   ```
   Lenses for main...my-branch (14 files):
   - unit-test-quality on Codex: 3 test files (src/a.test.ts, ...). Cost: medium.
   - anorth/tests on Codex: src/a.test.ts:12 adds a fixture builder; alongside unit-test-quality, to compare. Cost: low.
   - anorth/concurrency on Codex: src/pool.ts:40 adds a cache shared by two workers. Cost: low.
   - anorth/comments on Codex: docs/setup.md changed; docs-reviewer, the docs lens, is planned, not available. Cost: low.
   - Not runnable: dependency-review (package.json changed) needs [depsound](https://github.com/rvagg/depsound): `go install github.com/rvagg/depsound/cmd/depsound@latest`.
   Not proposed: anorth/naming, anorth/style, anorth/api-shape, ...
   Add or drop lenses, or name the agents for any lens.
   ```

Done when every lens is proposed with its reason, reported as not runnable with why, or named under "Not proposed". The caller decides what runs without an answer.

A trigger you notice later (in new commits, while fixing findings, or while discussing the user's annotations) gets a lens proposed then, with its reason.

## Agent assignment

- The general reviewers stay where the caller puts them.
- Each lens runs once by default:
  - **ship-pr:** on the other agent from the one that wrote the code, whichever agent runs ship-pr: Codex when Claude wrote it, Claude when Codex did.
  - **review-pr:** on Claude: a background subagent when you are Claude, otherwise an Orca worker.
- The user can name agents for any lens, several at once ("unit-test-quality on Codex and Claude"). Each named agent runs it; deduplicate their findings like the general reviewers'.

## Lens reviewer brief

A lens reviewer gets the caller's reviewer brief, plus these lens lines. They narrow the brief's scope to the lens; the brief's report format still applies.

> Apply the rules and checks in `<lens file>`, and report only what it covers. Report in this brief's format, tag each finding `[<lens name>]`, and end as the brief says to end. Put the lens file's per-item evidence (such as unit-test-quality's "would fail if" line) inside the findings; skip its own report layout, overall verdicts, recommendations and follow-up offers. If you cannot read the lens file, report that and stop.

For `dependency-review`, add: "Outside the checkout, you may write what the lens file's own boundary allows (its review store, depsound's caches, temporary review inputs). The checkout, Git state and GitHub stay read-only."

## Merging

Lens findings join the caller's merge and converge steps, keeping their `[<lens name>]` tag. A finding raised by several reviewers is listed once, in the first group that applies, with every tag. When overlapping lenses both ran, add one line comparing them: which findings both raised, which only one raised.

## Installing

Only lenses in the registry are ever installed, each with its own registry command (`--skill <name>`, never a whole repo), and only after the user says yes. A lens whose reviewer could not read its file leaves the review until the user decides: install it with that command and dispatch it again, or drop it. Until then it does not block convergence. Planned lenses are never installed, and neither are binaries a lens requires.
