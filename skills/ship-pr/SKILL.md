---
name: ship-pr
description: Take finished work to a GitHub PR that is ready for human review. Agent reviewers (Codex, and Claude for heavy changes) review the local branch until they converge, then a draft [WIP] PR goes up, CI goes green, and the user signs off in Plannotator. Use when the user asks to open, create, put up, or ship a PR.
compatibility: Needs the gh CLI, the Orca `orchestration` skill for reviewer workers, and the `plannotator` CLI. Uses `review-lenses` for specialist reviewers, anorth's `reflect` (anorth/agent-skills) before review, and `incorporate-pr-comments` for PR comments.
---

# Ship PR

Human reviewers' attention is scarce, and a public PR that churns through agent review rounds is noise. So agent review happens on the local branch before any PR exists, and the PR is marked ready only after the user signs off on it.

Run this only after the user has explicitly asked for a PR. That request covers the commits, the push, the draft PR, and fixes pushed to it for this work. It does not cover requesting human reviewers or posting comments in the user's name.

## Review level

Pick a level before step 1:

- **Heavy (default):** a Codex reviewer and a Claude reviewer.
- **Medium:** a Codex reviewer only.
- **Light:** no reviewers besides you. Skip steps 2 and 3; the user's sign-off in step 6 is the only review. If the user adds lenses, steps 2 and 3 run for those lens reviewers only, without `reflect`.

Suggest a lighter level when the change is small or low risk (a typo, a one-line config change), and ask before using it. Without an answer, use heavy.

Propose specialist lenses in the same question: run the `review-lenses` skill on the work against the default branch, uncommitted changes included, and include its proposal. The user can add or drop lenses and name agents for them. Without an answer, run the lenses the diff triggers; at light, run none unless the user adds one, since light means moving fast.

## Steps

1. **Branch and commit.** Put the work on a branch off the default branch. Commit freely and incrementally, locally; nothing is pushed until step 4. Done when the branch holds all the work and the tree is clean.

2. **Reflect, then dispatch reviewers.** If [`reflect`](https://github.com/anorth/agent-skills/tree/main/skills/reflect) has not run on this work in this session, run it first, commit its fixes, and bring its design questions to the user without waiting on them; the user can pass any of them to the reviewers later. If its commits trigger lenses the proposal lacked, propose those too. Then, with the `orchestration` skill, start an Orca worker per reviewer for the level (Codex, and for heavy also Claude), plus one per lens on the agent `review-lenses` assigns. Give each the brief in [Reviewer brief](#reviewer-brief). Evaluate each finding critically: fix what is valid and commit it, and note why for what you reject. Done when every reviewer has reported and every finding is fixed or has a reason.

3. **Converge.** Send each reviewer, lens reviewers included, your latest commits, the other reviewers' findings with their lens tags, and how you resolved every finding, then ask for a fresh pass. Repeat until every reviewer has reviewed the current head commit and explicitly signs off. A disagreement you cannot settle goes to the user with both positions; wait for their call. Done when every reviewer's sign-off names the current head commit. Leave the worker sessions running for follow-up review.

   If the user starts their own Plannotator session meanwhile, incorporate their feedback and pass it to the reviewers as one more set of findings.

4. **Draft PR.** Push the branch and open the PR with `gh pr create --draft`, the title prefixed `[WIP]`, and a complete description: what changed, why, how it was validated, and what is left.

5. **CI and PR comments.** Check `gh pr checks`, `gh pr view --comments`, and review threads (bot reviews included). Fix failures and address comments with the `incorporate-pr-comments` skill, then re-check after each push. Done when every check is green and every comment is addressed.

6. **User sign-off.** Open the PR in Plannotator by running exactly `plannotator review <PR URL> --gate` as one command on its own in the main session's shell (`--gate` makes a bare Approve reach you). The user may take hours. In Claude Code, Plannotator's plugin returns that exact command at once and delivers the decision later as a message, so end your turn and wait; any other form (the `plannotator-review` skill, a subagent, a compound command) blocks a Bash call that Claude Code kills after 30 minutes, losing the decision. In other agents the command blocks until the user decides, so give it the longest command timeout the host allows. Incorporate the user's feedback and reopen until they approve. Wording and description edits go straight in; code changes go to the general reviewers from step 2, plus any lens the change triggers, for a quick look before you push them.

7. **Mark ready.** The user's approval in step 6 is the go-ahead to run `gh pr ready` and drop the `[WIP]` prefix, once CI is green on the head commit. If CI is pending, wait; if it fails, fix it, re-check, and tell the user what changed. Mark ready on pending or failing CI only when the user says to. Request human reviewers only when the user says to.

8. **Follow up.** Schedule a check-back (with the `loop` or `schedule` skill) to confirm CI stays green and to handle reviews that arrive after the PR is ready, especially from bots. Fix what is valid and draft replies to the rest for the user to approve.

## Reviewer brief

Each reviewer gets the same brief, so their findings are comparable. Give the goal, not your conclusions about the code: a reviewer handed your reasoning tends to confirm it.

- Repository path, branch, and base ref, so the reviewer diffs `base...branch` itself.
- The goal of the change, and the issue or spec it implements if there is one.
- The repo's coding standards (point to `AGENTS.md` or equivalent).
- The role: review only, read-only. You own all edits to the branch, so the reviewers always see one history.
- The report format: each finding with `file:line`, what is wrong, a concrete failure scenario, and a severity (blocking or nit). End every report with the head commit reviewed and either "sign off" or the findings still open.
- Lens reviewers only: the lens lines from `review-lenses`.
