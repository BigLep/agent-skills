---
name: review-pr
description: Review another author's GitHub PR with the user, from independent agent reviews and the user's Plannotator annotations to a signed-off pending GitHub review. Use when the user asks to review a PR they are a reviewer on, discuss their review annotations, or stage review feedback for a PR author; for feedback on the user's own PR, use incorporate-pr-comments.
compatibility: Needs the gh CLI, the `plannotator` CLI, and the Orca `orchestration` skill for reviewers. Uses `review-lenses` for specialist reviewers. Uses Claude in Chrome for the review body when available, and the `copy-to-clipboard` skill otherwise.
---

# Review PR

The user is the reviewer and owns every word the author sees. The author's time is the budget: anything the user and the agents can settle between themselves (a question about how the code works, a claim the agents can check, a doubt the user can drop) is settled here, and the author gets only what needs them, each comment carrying its why.

Nothing reaches GitHub until step 8, and then only as a pending review the user submits. Pushing commits to the author's branch and posting anywhere else (issue comments, replies) each need the user's go-ahead for that action.

## Steps

1. **Start everything in parallel.** In one turn:
   - Get the PR's head branch, base, and full head SHA (`gh pr view <URL> --json headRefName,baseRefName,headRefOid,url`), and work in a local checkout of the head branch (the current worktree if it is already there). If the branch is behind its base and the user wants it rebased, rebase locally and confirm before the force push, after checking with `git range-diff` that none of the author's pushed commits are lost.
   - Dispatch a Codex reviewer and a Claude reviewer with the [reviewer brief](#reviewer-brief). Each reviewer runs as an Orca worker (`orchestration` skill), except the reviewer of your own kind, which may be a background subagent (a Claude subagent when you are Claude).
   - Read the PR yourself (diff, description, linked issue, `AGENTS.md`), so you can answer the user's questions with evidence.
   - Run the `review-lenses` skill on the PR's diff (`gh pr diff`, or `origin/<base>...<head SHA>` after a fetch, never a possibly stale local base), show its proposal in this turn, and dispatch the lenses it triggers on the agents it assigns. A lens the user adds later is dispatched then; one they drop is stopped.
   - Run exactly `plannotator review <PR URL>` as one command on its own in the main session's shell, then end your turn. In Claude Code the plugin returns at once and delivers the user's annotations later as a message; any other form (the `plannotator-review` skill, a subagent, a compound command) becomes a blocking Bash call that is killed after 30 minutes. In other agents the command blocks, so run it in the background with the longest timeout the host allows, so you can keep working while the user reads.

   If the user asks to discuss before the reviewers start, hold the dispatch until the first discussion round is settled, and brief the reviewers with its decisions.

2. **Merge the reviewers' findings.** Deduplicate by location and defect, and tag each finding with the reviewers that raised it. Verify every finding yourself against the code or a primary source before it goes to the user. When you doubt a finding, ask its reviewer to defend or retract it before you dismiss it. Present them grouped: both found, Codex only, Claude only, one group per lens, then a dismissed list with a one-line reason each, and say if a reviewer failed or did not finish. When overlapping lenses both ran, add the one-line comparison `review-lenses` describes. Rank by severity and keep nits short.

   Reviewers usually report while the user is still in the Plannotator session; each report wakes you. Also put the verified findings in front of the user where they are reading: post them into the live Plannotator session as context notes, which show on their lines without becoming the user's comments. Find the session URL with `plannotator sessions --json` (the entry whose target is the PR), then POST to `<url>/api/external-annotations` a body of `{"annotations": [{"source": "codex", "role": "context", "filePath": "...", "lineStart": N, "lineEnd": M, "text": "..."}]}` (one entry per finding, `source` naming the reviewer or lens, such as `"unit-test-quality"`). The user adopts a finding by annotating it; a context note alone is not sent back. If the session has already closed, the findings go to the user in your reply only.

3. **Discuss the user's annotations.** For each annotation, decide who it is for:
   - **For the agent:** a question, a doubt, a "is that true?". Answer it with evidence (code, docs, a command you ran), and challenge the user when the evidence disagrees with them. The outcome is that the user understands, and the point is dropped, settled, or turned into an author comment.
   - **For the author:** check it first. Is it correct? Could the agents settle it instead? Is there a stronger form (a suggestion block, a broader fix, the same issue elsewhere in the PR)?

   When the user marks an annotation ("Agent:", "for the author"), follow the mark; otherwise infer it and label your call. Reply with one row per annotation: the annotation, who it is for, your verdict (confirmed, partly, not an issue, intended), the evidence, and the proposed outcome. When the user says they don't understand something and don't want to spend time on it, it becomes a question for the author with the why. Merge the reviewers' findings and the user's annotations into one list; the user decides which reviewer-only findings the author sees.

   The user may annotate your reply in Plannotator; treat that feedback the same way. Repeat until the user says the list is settled. Change no code in this step.

4. **Keep the review draft.** Once points start settling, write them to the [review draft](#review-draft) and keep it current through every later round. It is the single source of truth for what will be published.

5. **Make feedback easy to take.** For each author comment, pick the form that costs the author least:
   - A **suggestion block** (```` ```suggestion ````) for any concrete change to lines in the diff, so the author applies it in one click. This is the default for small changes.
   - **Proposed text** in the comment for changes to files outside the diff.
   - **A commit on the author's branch** for a change that is cheaper to make than to describe (a doc fix, a link) and that the user agrees to. Make it its own commit, push it once the user says to push, and link it from the review with a sentence on what it does and why, so the author sees it and can revert it.

6. **Reviewer pass on the draft (optional).** Once the draft is settled, offer to send it back to both general reviewers (not the lenses) with the decisions you and the user made, asking them to flag anything wrong, missing, or unclear to the author. Run it when the user says yes; bring back only what they raise, verified as in step 2.

7. **User sign-off.** Run exactly `plannotator annotate <draft path> --gate` as one command on its own, and end your turn. Apply the user's annotations to the draft and reopen it until the user approves. Text that changes after approval goes back for another pass, however small.

8. **Stage the pending review.** Follow [Staging](#staging). Then report: the PR's Files changed link, how many line and file comments are staged, where the review body is (filled in the browser, or on the clipboard), and that nothing is submitted. Post the draft's "Elsewhere" items only now, and only those the user has explicitly said to post.

## Reviewer brief

Each reviewer gets the same brief, written to a file and passed whole, so findings are comparable. Give the goal and the code, not your conclusions about it: a reviewer handed your reasoning tends to confirm it.

- The PR URL, linked issue, local checkout path, and the diff to review (`git diff <base>...HEAD`). Point to `AGENTS.md`.
- What the PR is meant to do, in a few neutral sentences.
- Read-only: no edits, commits, pushes, or GitHub writes, and no commands that change external systems.
- Verify claims about other systems (APIs, libraries, CI, cloud providers) against primary sources; mark what stays unverified `ASSUMPTION:`.
- Flag what the author would want to fix or answer, including deeper design and resilience questions; leave out issues that predate the PR and style nits a linter would catch.
- The user's review preferences: flag docs, comments, and descriptions in the PR that mention a file, issue, PR, commit, or external doc without hyperlinking it, and docs that restate facts which will go stale instead of linking their source of truth.
- Lens reviewers only: the lens lines from `review-lenses`.
- If points are already settled with the user: an "Already decided" list, with "do not re-raise; do critique any you think is wrong".
- The report: findings most severe first, each with `file:line`, severity (blocker, should-fix, nit, question), what is wrong, a concrete failure scenario, evidence, the why in one or two sentences written for the author, and a proposed fix (exact replacement text for a small change). Say explicitly when there is nothing to add.

## Review draft

A markdown file at `~/.agents/tmp/pr-review/<owner>-<repo>-<number>/review.md`, beside the reviewer brief and the staging output. Reviews can span days, so this lives outside the session scratchpad, and outside the repo so it needs no ignore rules. If `~/.agents/tmp/README.md` is missing, create it saying that everything under `tmp/` is agent working files, safe to delete, kept there only to survive a reboot or two.

Open the draft with a line saying nothing is posted, and the head SHA the line numbers refer to. Sections, in this order (the headings and comment headings are parsed by `scripts/build_review.py`):

```markdown
## Review body

<overview for the author>

## Inline comments

### `path/to/file` L12 (suggestion, should-fix)

<comment>

### `path/to/file` L30-41 (question)

<comment>

### `path/to/file` LEFT L8 (question)

<comment on a removed line>

### `path/to/file` file (comment)

<file-level comment>

## Elsewhere

<issue comments, replies, or proposals for other places, each with its destination>
```

Line numbers are lines in the head version of the file (or in the base version for `LEFT`, a line the PR removes), on lines the diff covers. The parenthesised tags are for the user; the script ignores them. Headings inside fenced code and suggestion blocks are comment content. The script fails on anything it cannot place, so a build error means the draft needs fixing, never that a comment can be skipped.

Write every comment for the author:

- **The why.** Each suggestion says why, so the author knows where it comes from. Link the source of truth (a doc, code at a commit, a release note) instead of restating facts that will go stale.
- **The user's voice.** Phrase it as the user's own view and questions: "I assume we keep this", "Is X worth it here?", "Reasons to go for X". The author owns the code, so a judgement call is a question, not a demand.
- **Links everywhere.** Hyperlink every file, line, commit, issue, PR, doc, release, and person (@mention) a comment refers to; for code, link to the file at a commit SHA.
- **Provenance.** The review body says once, in one clause, that the user reviewed with agent help (Claude and Codex) and which parts the user checked themselves. Hedge only claims the user relays rather than checked (the `humble-relay` skill has the rules).
- **The body** opens with thanks, then the main points in priority order with pointers to the inline comments, then anything that cannot be inline (changes to files outside the diff, as proposed text). The user's personal writing rules (such as no em dashes) apply to the comments, not as findings on the author's code; the author's code is held to the repo's conventions and the review preferences in the [reviewer brief](#reviewer-brief).

## Staging

GitHub allows one pending review per user per PR, and the API-created review is the same object the user's UI shows. A pending review's body set through the API does not appear in the UI's submit dialog, and submitting from the UI replaces it, so the body goes into the dialog itself, not into the API call.

1. **Check for an existing pending review:** `gh api --paginate repos/<owner>/<repo>/pulls/<n>/reviews --jq '.[] | select(.state=="PENDING")'`. If one exists, stop and ask the user: it may hold their own comments.
2. **Build the payload:** `python3 <skill-dir>/scripts/build_review.py <draft> <full head SHA> <PR folder>/staging`. It writes `payload.json` (line comments, no `event`, no `body`), `file-comments.json`, and `body.md`, and prints every comment's placement. If the head SHA changed since the draft's line numbers were written, recheck them first.
3. **Create the review:** `gh api -X POST repos/<owner>/<repo>/pulls/<n>/reviews --input <PR folder>/staging/payload.json`. Confirm the response has `state: "PENDING"`, and keep its `id` and `node_id`. A 422 usually means a line outside the diff; fix the draft and rebuild.
4. **Add file-level comments**, one per entry in `file-comments.json` (the REST batch rejects `subject_type`):

   ```bash
   gh api graphql -f query='mutation($review: ID!, $path: String!, $body: String!) {
     addPullRequestReviewThread(input: {pullRequestReviewId: $review, path: $path, body: $body, subjectType: FILE}) {
       thread { id }
     }
   }' -f review=<review node_id> -f path=<path> -f body=<body>
   ```

   Plannotator adds file comments to a pending review the same way before it submits. Step 5 checks the thread stayed pending; if a thread was published instead, tell the user at once. If a mutation fails, keep the pending review and the comments already on it, and ask the user where the failed comment should go (a line in the diff, or the review body); add only that comment to the same review once they approve.
5. **Verify:** `gh api repos/<owner>/<repo>/pulls/<n>/reviews/<id>` should still be `PENDING`, and `gh api --paginate repos/<owner>/<repo>/pulls/<n>/reviews/<id>/comments` should match the draft comment for comment (count, paths, bodies). Pending comments have read back with `line: null`, so check each one's placement through `position`: the offset in the file's diff, counted from the first `@@` header and continuing through later hunks.
6. **Put the body in the submit dialog.** With Claude in Chrome (the user's own signed-in browser): open the PR's Files changed page in a new tab, open the review dialog (Review changes, or Finish your review), type the contents of `body.md` into its comment box, and stop. Never click Submit, and leave the event type (comment, approve, request changes) for the user. Take a screenshot to confirm the text is there. Copy `body.md` to the clipboard as well (`copy-to-clipboard` skill, plain mode), as a fallback in case the dialog loses it. Without a browser tool, the clipboard is the only path; tell the user to paste it into the dialog.
