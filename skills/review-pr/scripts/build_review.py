"""Turn a review draft into the files needed to stage a pending GitHub review.

Usage: python3 build_review.py <draft.md> <head-commit-sha> <out-dir>

Reads the "## Review body" and "## Inline comments" sections of the draft
(format in the skill's SKILL.md) and writes to <out-dir>:

  body.md             the review body, for the browser or the clipboard
  payload.json        REST create-review payload with every line comment, no event, no body
  file-comments.json  file-level comments, added afterwards with GraphQL

Headings inside fenced code blocks (including suggestion blocks) are content,
not structure. Any heading or text the parser cannot place is an error, so
nothing in the approved draft is silently dropped or moved.

Prints one line per comment so placement can be checked before posting.
"""
import json
import os
import re
import sys

COMMENT_HEADING = re.compile(
    r"`([^`]+)`\s+(?:(LEFT|RIGHT)\s+)?(?:L([1-9][0-9]*)(?:-([1-9][0-9]*))?|(file))(?:\s+\([^\n]*\))?\s*"
)
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")


def split_outside_fences(lines, prefix):
    """Split lines into (heading, body_lines) chunks at headings outside fenced code."""
    chunks, current, fence = [], None, None
    preamble = []
    for line in lines:
        match = FENCE.match(line)
        if fence is None and match:
            fence = match.group(1)
        elif fence is not None and match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence):
            fence = None
        elif fence is None and line.startswith(prefix):
            current = [line[len(prefix):].strip(), []]
            chunks.append(current)
            continue
        (current[1] if current else preamble).append(line)
    if fence is not None:
        sys.exit("unclosed code fence in draft")
    return preamble, chunks


def fail(message):
    sys.exit(f"draft error: {message}")


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    draft, commit, out_dir = sys.argv[1:]
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        fail("pass the full 40-character head commit SHA (gh pr view --json headRefOid)")
    lines = open(draft, encoding="utf-8").read().splitlines()

    _, sections = split_outside_fences(lines, "## ")
    names = [name for name, _ in sections]
    for required in ("Review body", "Inline comments"):
        if names.count(required) != 1:
            fail(f"need exactly one '## {required}' section, found {names.count(required)}")
    by_name = {name: body for name, body in sections}

    body = "\n".join(by_name["Review body"]).strip()
    if not body:
        fail("the review body is empty")

    stray, blocks = split_outside_fences(by_name["Inline comments"], "### ")
    if "\n".join(stray).strip():
        fail("text under '## Inline comments' before the first '### ' comment heading")

    line_comments, file_comments = [], []
    for heading, comment_lines in blocks:
        comment = "\n".join(comment_lines).strip()
        match = COMMENT_HEADING.fullmatch(heading)
        if not match:
            fail(f"cannot parse comment heading: ### {heading}")
        if not comment:
            fail(f"empty comment under: ### {heading}")
        path, side, start, end, is_file = match.groups()
        side = side or "RIGHT"
        if is_file:
            file_comments.append({"path": path, "body": comment})
            continue
        start = int(start)
        end = int(end) if end else start
        if end < start:
            fail(f"range ends before it starts: ### {heading}")
        entry = {"path": path, "line": end, "side": side, "body": comment}
        if end > start:
            entry = {"path": path, "start_line": start, "start_side": side, "line": end, "side": side, "body": comment}
        line_comments.append(entry)

    if not line_comments and not file_comments:
        fail("no comments under '## Inline comments'")

    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "body.md"), "w", encoding="utf-8") as f:
        f.write(body + "\n")
    with open(os.path.join(out_dir, "payload.json"), "w", encoding="utf-8") as f:
        json.dump({"commit_id": commit, "comments": line_comments}, f, indent=1)
    with open(os.path.join(out_dir, "file-comments.json"), "w", encoding="utf-8") as f:
        json.dump(file_comments, f, indent=1)

    for c in line_comments:
        lines_label = f"L{c['start_line']}-{c['line']}" if "start_line" in c else f"L{c['line']}"
        print(f"line  {c['path']} {c['side']} {lines_label}")
    for c in file_comments:
        print(f"file  {c['path']}")
    print(f"{len(line_comments)} line comments, {len(file_comments)} file comments, body {len(body)} chars")


if __name__ == "__main__":
    main()
