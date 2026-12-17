# google-services

Agent rules for Gmail, Drive, Docs, Sheets, and Calendar through the [`gog` CLI](https://gogcli.sh) and the claude.ai Google connectors. The agent-facing content is [SKILL.md](SKILL.md) and [references/](references); this README covers setup.

## Per-user setup

The skill holds no account addresses or file IDs. Put your account map in your global agent instructions (for example `~/.claude/CLAUDE.md`): which gog account is the default, which one the claude.ai connectors are signed into, and which account to use for which kind of work. Project-specific folders and documents go in that project's `AGENTS.md`.

## Optional guard hook (Claude Code)

[scripts/gmail_guard.py](scripts/gmail_guard.py) is a `PreToolUse` hook. It does two things:

- **Sends need the user's confirmation.** Every Gmail send (gog `gmail send`, `reply`, `reply-all`, `forward`, `autoreply`, `drafts send`, and the connector's `send_message`, `reply`, `forward`) gets a permission prompt. In bypass-permissions mode no prompt would appear, so the hook denies the send instead.
- **Plain-text-only drafts are denied.** That covers a gog draft without `--body-html`, `--body-html-file`, `--html-from-text`, or `--raw-file`, and a connector draft with `body` but no `htmlBody`.

The bundled `scripts/gmail-draft.py` runs gog as a subprocess, not through the Bash tool, so the hook never sees it.

Install it by adding this to `~/.claude/settings.json` under `hooks.PreToolUse`, pointing at wherever the skill is installed:

```json
{
  "matcher": "^(Bash|mcp__claude_ai_Gmail__.*)$",
  "hooks": [{ "type": "command", "command": "python3 ~/.claude/skills/google-services/scripts/gmail_guard.py", "timeout": 10 }]
}
```

The hook runs in Claude Code only. Codex and other agents rely on the skill's rules and on gog's own guard below.

The hook is best-effort: it parses the shell command and can be fooled by aliases, `eval`, or a gog call hidden inside a script. For a hard stop, also set gog's own guard with `gog config no-send set <account>`; that guard makes gog itself refuse to send.

ASSUMPTION: Claude Code's docs do not say whether a hook's `ask` decision prompts in bypass-permissions mode; the hook assumes it would not.

## Tests

```sh
python3 -m unittest discover -s scripts -p 'test_*.py'
```
