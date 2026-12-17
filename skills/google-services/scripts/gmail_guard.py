#!/usr/bin/env python3
"""Claude Code PreToolUse hook: keep agent-made Gmail drafts flowing and make every send a human decision.

- Any Gmail send (gog gmail send, reply, reply-all, forward, autoreply, drafts send; the Gmail connector's send_message, reply, forward) gets an "ask" decision, so the user confirms it in the permission prompt. In bypassPermissions mode, where no prompt would appear, it is denied instead. A gog --dry-run passes.
- A draft created or updated without an HTML part (gog gmail drafts create/update without --body-html, --body-html-file, --html-from-text, or --raw-file; connector create_draft/update_draft with body but no htmlBody) is denied, because Gmail web hard-wraps text/plain-only drafts at about 70 characters on send. The reason points the agent at scripts/gmail-draft.py.

Reads the hook payload on stdin; prints a decision as JSON, or nothing to let the call proceed.
"""

import json
import re
import shlex
import sys

GMAIL = {"gmail", "mail", "email"}
SEND_VERBS = {"send", "reply", "reply-all", "replyall", "forward", "fwd", "autoreply"}
DRAFTS = {"drafts", "draft"}
DRAFT_SEND = {"send", "post"}
DRAFT_WRITE = {"create", "add", "new", "update", "edit", "set"}
HTML_FLAGS = ("--body-html", "--body-html-file", "--html-from-text", "--raw-file")
DRY_RUN = ("-n", "--dry-run")
# Global gog flags that take a separate value; their value is not a subcommand.
VALUE_FLAGS = {"-a", "--account", "--client", "--home", "--access-token", "--quota-project", "--enable-commands", "--enable-commands-exact", "--disable-commands", "--select", "--color"}

CONNECTOR = "mcp__claude_ai_Gmail__"
CONNECTOR_SENDS = {"send_message", "reply", "forward"}
CONNECTOR_DRAFTS = {"create_draft", "update_draft"}

DRAFT_HELP = "Create Gmail drafts with the google-services skill's scripts/gmail-draft.py (multipart with HTML). A text/plain-only draft gets hard-wrapped at about 70 characters when sent from Gmail web."


def decision(kind, reason):
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": kind, "permissionDecisionReason": reason}}


OPERATORS = re.compile(r"^[;&|()]+$")


def segments(command):
    """Split a shell command line into token lists, one per simple command, respecting quotes (best effort)."""
    lex = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    try:
        toks = list(lex)
    except ValueError:
        toks = command.split()
    out, cur = [], []
    for t in toks:
        if OPERATORS.match(t):
            out.append(cur)
            cur = []
        else:
            cur.append(t)
    out.append(cur)
    return [s for s in out if s]


def gog_calls(command):
    """Yield (positionals, flags) for each gog invocation in the command."""
    for toks in segments(command):
        for i, t in enumerate(toks):
            if t == "gog" or t.endswith("/gog"):
                rest = toks[i + 1:]
                break
        else:
            continue
        positionals, flags, skip = [], [], False
        for t in rest:
            if skip:
                skip = False
                continue
            if t.startswith("-"):
                flags.append(t)
                if t in VALUE_FLAGS:
                    skip = True
            else:
                positionals.append(t)
        yield positionals, flags


def has_flag(flags, names):
    return any(f == n or f.startswith(n + "=") for f in flags for n in names)


def send_decision(what, mode):
    """Ask the user to confirm a send; in bypass mode no prompt would appear, so deny instead."""
    if mode == "bypassPermissions":
        return decision("deny", f"{what} sends email, and this session skips permission prompts. Leave the message as a draft and tell the user it is ready for them to send.")
    return decision("ask", f"{what} sends email. Sending is the user's act: confirm only if you approved this exact message.")


def check_bash(command, mode):
    for pos, flags in gog_calls(command):
        if len(pos) < 2 or pos[0] not in GMAIL:
            continue
        verb, sub = pos[1], (pos[2] if len(pos) > 2 else "")
        sends = verb in SEND_VERBS or (verb in DRAFTS and sub in DRAFT_SEND)
        if sends and not has_flag(flags, DRY_RUN):
            return send_decision(f"gog gmail {verb} {sub}".strip(), mode)
        if verb in DRAFTS and sub in DRAFT_WRITE and not has_flag(flags, HTML_FLAGS):
            return decision("deny", f"gog gmail drafts {sub} without an HTML body. {DRAFT_HELP}")
    return None


def check_connector(tool, inp, mode):
    name = tool[len(CONNECTOR):]
    if name in CONNECTOR_SENDS:
        return send_decision(f"The Gmail connector's {name} (for a draft, use create_draft)", mode)
    if name in CONNECTOR_DRAFTS and inp.get("body") and not inp.get("htmlBody"):
        return decision("deny", f"{name} with body but no htmlBody makes a text/plain-only draft. Pass htmlBody (one <div> per paragraph) as well as body. {DRAFT_HELP}")
    return None


def evaluate(payload):
    tool = payload.get("tool_name", "")
    inp = payload.get("tool_input") or {}
    mode = payload.get("permission_mode", "default")
    if tool == "Bash":
        return check_bash(inp.get("command", ""), mode)
    if tool.startswith(CONNECTOR):
        return check_connector(tool, inp, mode)
    return None


def main():
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return
    result = evaluate(payload)
    if result:
        print(json.dumps(result))


if __name__ == "__main__":
    main()
