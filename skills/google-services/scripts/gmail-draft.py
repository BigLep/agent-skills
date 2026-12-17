#!/usr/bin/env python3
"""Create (or replace) a Gmail draft whose paragraphs flow to the window width. Never sends.

Why: a draft with only a text/plain body opens in Gmail web's Plain text mode, and Gmail then hard-wraps every line at about 70 characters when the user presses Send. This script always creates a multipart/alternative draft: an HTML part with one <div> per paragraph (what Gmail itself writes) plus a plain-text part with one line per paragraph. It runs gog with --gmail-no-send, then fetches the draft back and fails unless it is multipart/alternative with a text/html part.

Input: a file holding only the email body, in plain text or light Markdown. Paragraphs are separated by blank lines; write each paragraph on one line. Single line breaks inside a block are kept (use them for sign-offs such as "Thanks,\\nAlex"). Supported Markdown: **bold**, [text](url), bare URLs, and blocks where every line starts with "- " or "1. " (lists).

Usage:
  gmail-draft.py BODY_FILE --account ACCOUNT --to ADDR --subject "..." [--cc ADDR] [--bcc ADDR]
                 [--reply-to-message-id ID | --thread-id ID] [--quote]
                 [--attach FILE ...] [--update DRAFT_ID] [--preview] [--allow-wrapped]

--attach adds a file (repeat the flag for more). With --update, passing --attach replaces the draft's attachments; omitting it keeps them. Two attachments may not share a file name.
--preview writes the HTML and text parts to a temp folder and prints the paths without touching Gmail.
--update replaces an existing draft (only with the user's yes for that draft).
The fetch-back check also fails if any --attach file is missing from the draft, compared by file name and decoded size.
"""

import argparse
import email
import html
from email import policy
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

LIST_RE = re.compile(r"^\s*(?:[-*]|\d+[.)])\s+")
LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
URL_RE = re.compile(r"(?<![\"'=>])(https?://[^\s<]+[^\s<.,;:!?)\]'\"])")
BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
WRAP_WIDTH = 60  # a non-final line this long inside a paragraph means the text was hard-wrapped


def blocks(text):
    text = text.replace("\r\n", "\n").strip("\n")
    return [b.split("\n") for b in re.split(r"\n\s*\n", text) if b.strip()]


def is_list(lines):
    return all(LIST_RE.match(l) for l in lines)


def check_unwrapped(bl):
    """Return one sample line per block that looks hard-wrapped."""
    problems = []
    for lines in bl:
        if is_list(lines):
            continue
        for i, line in enumerate(lines[:-1]):
            if len(line) >= WRAP_WIDTH and not LIST_RE.match(lines[i + 1]):
                problems.append(f"  {line[:70]}...")
                break
    return problems


def inline_plain_html(s):
    s = html.escape(s, quote=False)
    s = BOLD_RE.sub(r"<b>\1</b>", s)
    return URL_RE.sub(lambda m: f'<a href="{m.group(1)}">{m.group(1)}</a>', s)


def inline_html(s):
    out, pos = [], 0
    for m in LINK_RE.finditer(s):
        out.append(inline_plain_html(s[pos:m.start()]))
        out.append(f'<a href="{html.escape(m.group(2))}">{html.escape(m.group(1))}</a>')
        pos = m.end()
    out.append(inline_plain_html(s[pos:]))
    return "".join(out)


def inline_text(s):
    s = LINK_RE.sub(lambda m: m.group(2) if m.group(1) == m.group(2) else f"{m.group(1)} ({m.group(2)})", s)
    return BOLD_RE.sub(r"\1", s)


def render(bl):
    """Return (html_body, text_body) for a list of blocks."""
    h, t = [], []
    for lines in bl:
        if is_list(lines):
            tag = "ol" if re.match(r"^\s*\d", lines[0]) else "ul"
            items = "".join(f"<li>{inline_html(LIST_RE.sub('', l))}</li>" for l in lines)
            h.append(f"<{tag}>{items}</{tag}>")
        else:
            h.append("<div>" + "<br>".join(inline_html(l) for l in lines) + "</div>")
        t.append("\n".join(inline_text(l) for l in lines))
    body_html = '<div dir="ltr">' + "<div><br></div>".join(h) + "</div>\n"
    return body_html, "\n\n".join(t) + "\n"


def find_draft_id(obj):
    """Gmail draft ids look like r-3557526384327141907; search gog's JSON output for one."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, str) and k.lower() in ("draftid", "draft_id", "id") and re.fullmatch(r"r-?\d+", v):
                return v
        vals = obj.values()
    elif isinstance(obj, list):
        vals = obj
    else:
        return None
    for v in vals:
        found = find_draft_id(v)
        if found:
            return found
    return None


def is_flowing_mime(raw):
    return "multipart/alternative" in raw and "text/html" in raw


def attachments_in(raw):
    """Map attachment file name to decoded size for a raw RFC822 message (gog prints a few header lines first)."""
    start = raw.find("\n\n")
    if start != -1 and not re.search(r"^(MIME-Version|Received|From):", raw[:start], re.M | re.I):
        raw = raw[start + 2:]
    msg = email.message_from_string(raw, policy=policy.default)
    found = {}
    for part in msg.walk():
        name = part.get_filename()
        if name and not part.is_multipart():
            found[name] = len(part.get_payload(decode=True) or b"")
    return found


def check_attachments(files, found):
    """Return [(name, expected size, found size or None)] for files whose size does not match the draft."""
    bad = []
    for f in files:
        want, got = f.stat().st_size, found.get(f.name)
        if got != want:
            bad.append((f.name, want, got))
    return bad


def resolve_attachments(paths):
    """Return resolved Paths, or exit if one is missing or two share a file name."""
    files = [Path(p).expanduser().resolve() for p in paths]
    for f in files:
        if not f.is_file():
            sys.exit(f"attachment not found: {f}")
    if len({f.name for f in files}) != len(files):
        sys.exit("two attachments share a file name; rename one so the check can tell them apart")
    return files


def gog(account, *args):
    cmd = ["gog", "-a", account, "--gmail-no-send", "--no-input", *args]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"gog failed ({' '.join(args[:3])}):\n{r.stderr or r.stdout}")
    return r.stdout


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("body_file")
    p.add_argument("--account", required=True, help="gog account to create the draft in")
    p.add_argument("--to")
    p.add_argument("--cc")
    p.add_argument("--bcc")
    p.add_argument("--subject", required=True)
    p.add_argument("--reply-to-message-id")
    p.add_argument("--thread-id")
    p.add_argument("--quote", action="store_true", help="include the quoted original (replies only)")
    p.add_argument("--attach", action="append", default=[], metavar="FILE", help="attach a file (repeatable)")
    p.add_argument("--update", metavar="DRAFT_ID", help="replace this existing draft instead of creating one")
    p.add_argument("--preview", action="store_true", help="render only; do not touch Gmail")
    p.add_argument("--allow-wrapped", action="store_true", help="skip the hard-wrap check")
    a = p.parse_args(argv)
    if not a.preview and not a.to and not a.update and not (a.reply_to_message_id or a.thread_id):
        p.error("--to is required for a new message")
    return a


def gog_draft_args(a, html_path, text_path, attach=()):
    args = ["gmail", "drafts"] + (["update", a.update] if a.update else ["create"])
    args += ["--subject", a.subject, "--body-file", str(text_path), "--body-html-file", str(html_path), "-j"]
    for flag, val in (("--to", a.to), ("--cc", a.cc), ("--bcc", a.bcc), ("--reply-to-message-id", a.reply_to_message_id), ("--thread-id", a.thread_id)):
        if val:
            args += [flag, val]
    if a.quote:
        args.append("--quote")
    for f in attach:
        args += ["--attach", str(f)]
    return args


def main(argv=None):
    a = parse_args(argv)
    attach = resolve_attachments(a.attach)
    bl = blocks(Path(a.body_file).read_text(encoding="utf-8"))
    if not bl:
        sys.exit("empty body")
    problems = check_unwrapped(bl)
    if problems and not a.allow_wrapped:
        sys.exit("Body looks hard-wrapped (write each paragraph on one line):\n" + "\n".join(problems))

    body_html, body_text = render(bl)
    tmp = Path(tempfile.mkdtemp(prefix="gmail-draft-"))
    html_path, text_path = tmp / "body.html", tmp / "body.txt"
    html_path.write_text(body_html, encoding="utf-8")
    text_path.write_text(body_text, encoding="utf-8")
    if a.preview:
        print(f"HTML: {html_path}\nText: {text_path}")
        return

    out = gog(a.account, *gog_draft_args(a, html_path, text_path, attach))
    draft_id = a.update or find_draft_id(json.loads(out))
    if not draft_id:
        sys.exit(f"Draft call succeeded but no draft id found in the output; check Gmail drafts:\n{out}")
    got = json.loads(gog(a.account, "gmail", "drafts", "get", draft_id, "-j"))
    msg_id = got.get("draft", {}).get("message", {}).get("id")
    raw = gog(a.account, "gmail", "get", msg_id, "--format", "raw") if msg_id else ""
    ok = is_flowing_mime(raw)
    print(f"draft {draft_id} message {msg_id}: {'OK, multipart/alternative with HTML' if ok else 'CHECK FAILED'}")
    if not ok:
        sys.exit(f"Fetched draft is not multipart/alternative with HTML; inspect it:\n{out}")
    if attach:
        found = attachments_in(raw)
        for f in attach:
            got_size = found.get(f.name)
            print(f"  attachment {f.name}: expected {f.stat().st_size} bytes, found {got_size if got_size is not None else 'MISSING'}")
        bad = check_attachments(attach, found)
        if bad:
            sys.exit(f"Attachment check FAILED for: {', '.join(n for n, _, _ in bad)} (draft {draft_id} kept; inspect it in Gmail)")
        print(f"  OK, all {len(attach)} attachment(s) present with matching sizes")


if __name__ == "__main__":
    main()
