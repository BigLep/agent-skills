#!/usr/bin/env python3
"""Recheck the `help:` claims in google-services/references/learnings.md against the installed gog.

Each table row whose Recheck cell reads  help: `gog <command> --help` has `<text>`  is checked by running the command and searching its output for the text. Prints one line per claim (PASS, FAIL, or ERROR) and the gog version, and exits 1 if any claim fails or errors.

Usage: check_help_claims.py [LEARNINGS_MD]   (default: ../../google-services/references/learnings.md)
"""

import re
import shlex
import subprocess
import sys
from pathlib import Path

DEFAULT = Path(__file__).resolve().parents[2] / "google-services" / "references" / "learnings.md"
HELP_RE = re.compile(r"help:\s*`(gog [^`]+)`\s*has\s*`([^`]+)`")


def parse_claims(text):
    """Return [(id, command, expected)] for every help: recheck in a table row."""
    claims = []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        m = HELP_RE.search(cells[-1]) if cells else None
        if m:
            claims.append((cells[0], m.group(1), m.group(2)))
    return claims


def run(command):
    r = subprocess.run(shlex.split(command), capture_output=True, text=True, timeout=30)
    return r.returncode, r.stdout + r.stderr


def normalize(s):
    return " ".join(s.split())


def check(claims, runner=run):
    """Return [(id, status, detail)]; help text is compared with whitespace collapsed, since gog wraps it."""
    results = []
    for cid, command, expected in claims:
        try:
            code, out = runner(command)
        except (OSError, subprocess.TimeoutExpired) as e:
            results.append((cid, "ERROR", f"{command}: {e}"))
            continue
        if normalize(expected) in normalize(out):
            results.append((cid, "PASS", command))
        elif code != 0:
            results.append((cid, "ERROR", f"{command} exited {code}"))
        else:
            results.append((cid, "FAIL", f"{command} no longer mentions `{expected}`"))
    return results


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    path = Path(argv[0]) if argv else DEFAULT
    claims = parse_claims(path.read_text(encoding="utf-8"))
    try:
        version = run("gog --version")[1].strip()
    except OSError:
        sys.exit("gog not found on PATH")
    print(f"gog: {version}")
    results = check(claims)
    for cid, status, detail in results:
        print(f"{status:5} {cid:4} {detail}")
    bad = [r for r in results if r[1] != "PASS"]
    print(f"{len(results) - len(bad)}/{len(results)} help claims hold")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
