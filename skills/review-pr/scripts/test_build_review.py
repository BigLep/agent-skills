"""Tests for build_review.py. Run: python3 -m unittest discover -s <skill-dir>/scripts"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_review.py")
SHA = "0123456789abcdef0123456789abcdef01234567"


def run(draft):
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "draft.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(draft)
        out = os.path.join(tmp, "out")
        proc = subprocess.run([sys.executable, "-I", SCRIPT, path, SHA, out], capture_output=True, text=True)
        if proc.returncode != 0:
            return proc, None
        result = {}
        for name in ("payload.json", "file-comments.json"):
            with open(os.path.join(out, name), encoding="utf-8") as f:
                result[name] = json.load(f)
        with open(os.path.join(out, "body.md"), encoding="utf-8") as f:
            result["body.md"] = f.read()
        return proc, result


def draft(comments, body="Thanks!"):
    return f"# Draft\n\n## Review body\n\n{body}\n\n## Inline comments\n\n{comments}\n\n## Elsewhere\n\nNot parsed.\n"


class BuildReviewTest(unittest.TestCase):
    def comments(self, text):
        proc, result = run(draft(text))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return result

    def fails(self, text, message):
        proc, _ = run(text)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn(message, proc.stderr)

    def test_single_line_range_and_file(self):
        result = self.comments(
            "### `a.tf` L5 (question)\n\nWhy?\n\n"
            "### `a.tf` L1-20 (suggestion, should-fix)\n\nFix.\n\n"
            "### `docs/x.md` file (comment)\n\nGeneral."
        )
        single, multi = result["payload.json"]["comments"]
        self.assertEqual(single, {"path": "a.tf", "line": 5, "side": "RIGHT", "body": "Why?"})
        self.assertEqual((multi["start_line"], multi["line"], multi["start_side"]), (1, 20, "RIGHT"))
        self.assertEqual(result["file-comments.json"], [{"path": "docs/x.md", "body": "General."}])
        self.assertEqual(result["payload.json"]["commit_id"], SHA)
        self.assertEqual(result["body.md"], "Thanks!\n")

    def test_left_side(self):
        result = self.comments("### `a.go` LEFT L12-14 (should-fix)\n\nThis check was removed.")
        comment = result["payload.json"]["comments"][0]
        self.assertEqual((comment["side"], comment["start_side"]), ("LEFT", "LEFT"))

    def test_equal_range_is_single_line(self):
        comment = self.comments("### `a.tf` L12-12\n\nX.")["payload.json"]["comments"][0]
        self.assertNotIn("start_line", comment)
        self.assertEqual(comment["line"], 12)

    def test_headings_inside_suggestion_are_content(self):
        body = "Why.\n\n```suggestion\n## New heading\n### Sub\n```"
        comment = self.comments(f"### `README.md` L3-4\n\n{body}")["payload.json"]["comments"][0]
        self.assertEqual(comment["body"], body)

    def test_rejects_bad_headings_and_ranges(self):
        for heading in ("`a.tf` L12-L14", "`a.tf` L0", "`a.tf` L14-12", "a.tf L3", "`a.tf` L3 trailing"):
            with self.subTest(heading=heading):
                self.fails(draft(f"### {heading}\n\nX."), "draft error")

    def test_rejects_unplaced_text_and_empty_comments(self):
        self.fails(draft("A comment with no heading."), "before the first")
        self.fails(draft("### `a.tf` L3\n\n"), "empty comment")

    def test_rejects_duplicate_or_missing_sections(self):
        self.fails(draft("### `a.tf` L3\n\nX.") + "\n## Review body\n\nOld body.\n", "exactly one '## Review body'")
        self.fails("## Review body\n\nHi.\n", "exactly one '## Inline comments'")

    def test_rejects_unclosed_fence(self):
        self.fails(draft("### `a.tf` L3\n\n```suggestion\nx"), "unclosed code fence")


if __name__ == "__main__":
    unittest.main()
