import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("gmail_guard", HERE / "gmail_guard.py")
gg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gg)


def bash(cmd):
    r = gg.evaluate({"tool_name": "Bash", "tool_input": {"command": cmd}})
    return r and r["hookSpecificOutput"]["permissionDecision"]


def mcp(name, **inp):
    r = gg.evaluate({"tool_name": f"mcp__claude_ai_Gmail__{name}", "tool_input": inp})
    return r and r["hookSpecificOutput"]["permissionDecision"]


class Bash(unittest.TestCase):
    def test_sends_ask(self):
        for cmd in (
            "gog -a me@example.com gmail send --to x@example.com --subject s --body b",
            "gog gmail reply 18f --body hi",
            "gog mail reply-all 18f --body hi",
            "gog gmail fwd 18f --to x@example.com",
            "gog --account me@example.com gmail drafts send r-123",
            "cd /tmp && gog gmail draft post r-1",
        ):
            self.assertEqual(bash(cmd), "ask", cmd)

    def test_dry_run_send_passes(self):
        self.assertIsNone(bash("gog gmail send -n --to x@example.com --subject s --body b"))

    def test_plain_draft_denied(self):
        self.assertEqual(bash("gog -a me@example.com gmail drafts create --to x@example.com --subject s --body hi"), "deny")
        self.assertEqual(bash("gog gmail drafts update r-1 --body-file b.txt --subject s"), "deny")

    def test_html_draft_allowed(self):
        self.assertIsNone(bash("gog gmail drafts create --subject s --body-file b.txt --body-html-file b.html --to x@example.com"))
        self.assertIsNone(bash("gog gmail drafts create --subject s --body b --html-from-text --to x@example.com"))
        self.assertIsNone(bash("gog gmail drafts create --raw-file=msg.eml"))

    def test_quoted_operators_do_not_split(self):
        self.assertIsNone(bash('gog gmail drafts create --subject "a; b && c" --body "Hi; thanks | bye" --body-html "<div>x</div>" --to x@example.com'))

    def test_reads_and_other_tools_pass(self):
        for cmd in ("gog gmail search 'from:x' --max 5", "gog gmail drafts list -j", "gog drive upload f.md --replace abc", "echo gmail send", "grep 'gog gmail send' notes.md"):
            self.assertIsNone(bash(cmd), cmd)

    def test_bypass_mode_denies_sends(self):
        for tool, inp in (("Bash", {"command": "gog gmail send --to x --subject s --body b"}), ("mcp__claude_ai_Gmail__send_message", {"body": "hi"})):
            r = gg.evaluate({"tool_name": tool, "tool_input": inp, "permission_mode": "bypassPermissions"})
            self.assertEqual(r["hookSpecificOutput"]["permissionDecision"], "deny", tool)

    def test_second_command_in_chain_is_checked(self):
        self.assertEqual(bash("gog gmail search x; gog gmail send --to y --subject s --body b"), "ask")


class Connector(unittest.TestCase):
    def test_sends_ask(self):
        for name in ("send_message", "reply", "forward"):
            self.assertEqual(mcp(name, body="hi"), "ask", name)

    def test_plain_draft_denied(self):
        self.assertEqual(mcp("create_draft", body="hi", subject="s"), "deny")
        self.assertEqual(mcp("update_draft", draftId="r-1", body="hi"), "deny")

    def test_html_draft_and_metadata_update_allowed(self):
        self.assertIsNone(mcp("create_draft", body="hi", htmlBody="<div>hi</div>"))
        self.assertIsNone(mcp("update_draft", draftId="r-1", subject="new"))

    def test_other_tools_pass(self):
        self.assertIsNone(mcp("search_threads", query="x"))
        self.assertIsNone(gg.evaluate({"tool_name": "Read", "tool_input": {"file_path": "/x"}}))


class Script(unittest.TestCase):
    def test_stdin_to_stdout(self):
        payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": "gog gmail send --to x --subject s --body b"}})
        out = subprocess.run([sys.executable, str(HERE / "gmail_guard.py")], input=payload, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "ask")
        out = subprocess.run([sys.executable, str(HERE / "gmail_guard.py")], input="not json", capture_output=True, text=True, check=True).stdout
        self.assertEqual(out, "")


if __name__ == "__main__":
    unittest.main()
