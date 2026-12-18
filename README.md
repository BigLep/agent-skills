# agent-skills

Personal [Agent Skills](https://agentskills.io) (the `SKILL.md` format read by Claude Code, Codex, and other agents), installable with the [`skills` CLI](https://github.com/vercel-labs/skills).

## Skills

| Skill | What it does |
|---|---|
| [copy-to-clipboard](skills/copy-to-clipboard) | Copy text to the macOS clipboard as plain text, Slack-ready, or rich HTML. macOS only. |
| [google-services](skills/google-services) | Rules for Gmail, Drive, Docs, Sheets, and Calendar work through the `gog` CLI and the claude.ai Google connectors: account routing, never sending, flowing (HTML) Gmail drafts, and per-service gotchas. Optional PreToolUse guard; see its README. |
| [google-services-refresh](skills/google-services-refresh) | Recheck the google-services skill's dated learnings log against the current gog CLI, connectors, and Google APIs, then update the rules and log. |
| [humble-relay](skills/humble-relay) | Rewrite an agent-drafted message so it reads as the user relaying partly verified agent work. |
| [incorporate-pr-comments](skills/incorporate-pr-comments) | Handle PR review feedback: evaluate comments, fix locally and draft replies, then commit, push, reply, and resolve once approved. |
| [plannotator-auto-last](skills/plannotator-auto-last) | Claude Code Stop hook that opens Plannotator when a reply asks you questions, plus a skill for diagnosing and tuning when it opens. Needs a manual hook entry; see its README. |
| [review-lenses](skills/review-lenses) | Specialist review lenses (unit tests, dependencies, anorth's review themes): which exist, where each lives, and which a diff should get. Used by ship-pr and review-pr, or on its own. |
| [review-pr](skills/review-pr) | Review someone else's PR with the user: Codex, Claude and the triggered lenses review in parallel while the user annotates in Plannotator, then a signed-off comment set is staged as a pending GitHub review. |
| [ship-pr](skills/ship-pr) | Take finished work to a ready-for-review PR: Codex, Claude and the triggered lenses review the local branch until they converge, then a draft PR, green CI, and the user's Plannotator sign-off. |
| [why-does-this-matter](skills/why-does-this-matter) | Turn a new release or technology into a personalized explainer-and-pitches slide deck. |

## Hooks

Standalone Claude Code hooks that aren't skills (no `SKILL.md`, so the `skills` CLI doesn't install them). Each has its own README with the manual install step.

| Hook | What it does |
|---|---|
| [permission-prompt-log](hooks/permission-prompt-log) | `PermissionRequest` hook that logs every tool call that wasn't auto-approved, with an inferred reason, to help tune permission rules. |

## Install

```sh
npx skills add BigLep/agent-skills -g            # all skills
npx skills add BigLep/agent-skills -g --skill humble-relay   # one skill
```

## Local development

On the authoring machine, skills are symlinked rather than installed, so edits take effect immediately. Installing with the `skills` CLI copies a skill, so every local change would need a reinstall before any agent sees it (and, for a GitHub install, a commit and push first); with links, the next agent run picks up the edit. `scripts/link-local.sh` links every skill in `skills/` into `~/.agents/skills` (Codex and other agents) and `~/.claude/skills` (Claude Code). It is safe to rerun and reports any name already taken instead of overwriting it; the dotfiles weekly updates run it too, so a new skill gets linked even if you forget.

```sh
scripts/link-local.sh
```

## Authoring rules

- Frontmatter uses only spec fields: `name`, `description`, and optionally `license`, `compatibility`, `metadata`, `allowed-tools`.
- No agent-specific argument placeholders (`$ARGUMENTS`, `arguments:`); describe the input in prose.
- Reference bundled files relative to the skill directory, never by an agent-specific install path.

## License

[MIT](LICENSE)
