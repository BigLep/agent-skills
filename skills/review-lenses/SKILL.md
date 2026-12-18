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
3. Decide each lens. A path trigger matches on changed paths. A judged trigger (every anorth theme) matches on what the hunks do, not on file names; cite the line that set it off. When lenses that overlap both trigger (the registry's "Compare with"), propose both so their findings can be compared. When `dependency-review` triggers, check `command -v depsound`; without it, report the lens as not runnable.
4. Write the proposal:

   ```
   Lenses for main...my-branch (14 files):
   - unit-test-quality on Codex: 3 test files (src/a.test.ts, ...). Cost: medium.
   - anorth/tests on Codex: same files; alongside unit-test-quality, to compare. Cost: low.
   - anorth/concurrency on Codex: src/pool.ts:40 adds a cache shared by two workers. Cost: low.
   - Docs changed: docs-reviewer is planned, not available; anorth/comments is proposed instead.
   - Not runnable: dependency-review (package.json changed) needs depsound: `go install github.com/rvagg/depsound/cmd/depsound@latest`.
   Not proposed: anorth/naming, anorth/style, anorth/api-shape, ...
   Add or drop lenses, or name the agents for any lens.
   ```

Done when every lens is proposed with its reason, reported as not runnable with why, or named under "Not proposed". The caller decides what runs without an answer.

A trigger you notice later (while fixing findings, or discussing the user's annotations) gets a lens proposed then, with its reason.

## Agent assignment

- The general reviewers stay where the caller puts them.
- Each lens runs once by default:
  - **ship-pr:** on the agent that did not write the code: Codex when you (Claude) implemented it, Claude when a Codex worker did.
  - **review-pr:** as a Claude background subagent.
- The user can name agents for any lens, several at once ("unit-test-quality on Codex and Claude"). Each named agent runs it; deduplicate their findings like the general reviewers'.

## Lens reviewer brief

A lens reviewer gets the caller's reviewer brief unchanged, plus this line:

> Follow `<lens file>` as your review standard. Report only what it covers, and tag each finding `[<lens name>]`. If you cannot read the lens file, report that and stop.

For `dependency-review`, also allow writes to its own review store outside the checkout.

## Merging

Lens findings join the caller's merge and converge steps, keeping their `[<lens name>]` tag. When overlapping lenses both ran, add one line comparing them: which findings both raised, which only one raised.

## Installing

Only lenses in the registry are ever installed, each with its own registry command (`--skill <name>`, never a whole repo), and only after the user says yes. A lens whose file could not be read is offered for install with that command. Planned lenses are never installed, and neither are binaries a lens requires.
