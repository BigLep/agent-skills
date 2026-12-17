import importlib.util
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

spec = importlib.util.spec_from_file_location("gmail_draft", Path(__file__).with_name("gmail-draft.py"))
gd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gd)


class Render(unittest.TestCase):
    def test_one_div_per_paragraph_and_unwrapped_text(self):
        long = "This paragraph is long enough that Gmail would have wrapped it if it were sent as plain text only."
        html, text = gd.render(gd.blocks(f"Hi Sam,\n\n{long}\n\nThanks,\nAlex\n"))
        self.assertEqual(html.count("<div><br></div>"), 2)  # spacer between each of the 3 paragraphs
        self.assertIn(f"<div>{long}</div>", html)
        self.assertIn("Thanks,<br>Alex", html)
        self.assertIn(long + "\n", text)

    def test_markdown_links_bold_and_lists(self):
        html, text = gd.render(gd.blocks("See **this** [doc](https://example.com/a).\n\n- one\n- two\n\n1. first\n2. second"))
        self.assertIn('<b>this</b> <a href="https://example.com/a">doc</a>', html)
        self.assertIn("<ul><li>one</li><li>two</li></ul>", html)
        self.assertIn("<ol><li>first</li>", html)
        self.assertIn("See this doc (https://example.com/a).", text)

    def test_bare_url_is_linked_without_trailing_punctuation(self):
        html, _ = gd.render(gd.blocks("Go to https://example.com/x."))
        self.assertIn('<a href="https://example.com/x">https://example.com/x</a>.', html)

    def test_html_is_escaped(self):
        html, _ = gd.render(gd.blocks("a < b & c"))
        self.assertIn("a &lt; b &amp; c", html)


class WrapCheck(unittest.TestCase):
    def test_flags_hard_wrapped_paragraph(self):
        wrapped = "This line was hard wrapped by an editor at about seventy-two\ncharacters and keeps going here."
        self.assertEqual(len(gd.check_unwrapped(gd.blocks(wrapped))), 1)

    def test_allows_sign_off_and_lists(self):
        ok = "Thanks,\nAlex\n\n- a list item that is long enough to pass the sixty character mark\n- next"
        self.assertEqual(gd.check_unwrapped(gd.blocks(ok)), [])


RAW_WITH_FILES = """Message-ID: abc
Thread-ID: def

MIME-Version: 1.0
Content-Type: multipart/mixed; boundary="M"

--M
Content-Type: multipart/alternative; boundary="A"

--A
Content-Type: text/plain; charset="UTF-8"

Hi
--A
Content-Type: text/html; charset="UTF-8"

<div>Hi</div>
--A--
--M
Content-Type: application/pdf; name="cv.pdf"
Content-Disposition: attachment; filename="cv.pdf"
Content-Transfer-Encoding: base64

aGVsbG8gd29ybGQ=
--M
Content-Type: text/plain; name="notes.txt"
Content-Disposition: attachment; filename="notes.txt"

abc
--M--
"""


class Attachments(unittest.TestCase):
    def test_attachments_in_skips_gog_preamble_and_decodes(self):
        self.assertEqual(gd.attachments_in(RAW_WITH_FILES), {"cv.pdf": 11, "notes.txt": 3})
        self.assertTrue(gd.is_flowing_mime(RAW_WITH_FILES))

    def test_check_attachments_reports_missing_and_size_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            ok, wrong, gone = (Path(d) / n for n in ("cv.pdf", "notes.txt", "gone.txt"))
            ok.write_bytes(b"hello world")
            wrong.write_bytes(b"abcdef")
            gone.write_bytes(b"x")
            bad = gd.check_attachments([ok, wrong, gone], {"cv.pdf": 11, "notes.txt": 3})
        self.assertEqual(bad, [("notes.txt", 6, 3), ("gone.txt", 1, None)])

    def test_resolve_attachments_refuses_missing_and_duplicate_names(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a").mkdir()
            (Path(d) / "b").mkdir()
            for sub in ("a", "b"):
                (Path(d) / sub / "same.txt").write_text("x")
            with self.assertRaises(SystemExit):
                gd.resolve_attachments([str(Path(d) / "a" / "same.txt"), str(Path(d) / "b" / "same.txt")])
            with self.assertRaises(SystemExit):
                gd.resolve_attachments([str(Path(d) / "missing.pdf")])
            self.assertEqual(len(gd.resolve_attachments([str(Path(d) / "a" / "same.txt")])), 1)

    def test_draft_args_pass_each_attachment(self):
        a = gd.parse_args(["b.txt", "--account", "me@example.com", "--to", "y@example.com", "--subject", "Hi", "--attach", "x.pdf", "--attach", "y.txt"])
        args = gd.gog_draft_args(a, "h.html", "t.txt", [Path("/tmp/x.pdf"), Path("/tmp/y.txt")])
        self.assertEqual([args[i + 1] for i, v in enumerate(args) if v == "--attach"], ["/tmp/x.pdf", "/tmp/y.txt"])


class Helpers(unittest.TestCase):
    def test_find_draft_id_nested(self):
        self.assertEqual(gd.find_draft_id({"draft": {"id": "r-123", "message": {"id": "abc"}}}), "r-123")
        self.assertIsNone(gd.find_draft_id({"message": {"id": "18f0a"}}))

    def test_is_flowing_mime(self):
        self.assertTrue(gd.is_flowing_mime("Content-Type: multipart/alternative\nContent-Type: text/html"))
        self.assertFalse(gd.is_flowing_mime("Content-Type: text/plain; charset=utf-8"))

    def test_draft_args_always_send_html(self):
        a = gd.parse_args(["b.txt", "--account", "me@example.com", "--to", "you@example.com", "--subject", "Hi"])
        args = gd.gog_draft_args(a, "h.html", "t.txt")
        self.assertEqual(args[:3], ["gmail", "drafts", "create"])
        self.assertIn("--body-html-file", args)

    def test_new_message_requires_recipient(self):
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
            gd.parse_args(["b.txt", "--account", "me@example.com", "--subject", "Hi"])

    def test_preview_touches_no_gmail(self):
        with tempfile.TemporaryDirectory() as d:
            body = Path(d) / "body.txt"
            body.write_text("Hello.\n", encoding="utf-8")
            buf = StringIO()
            with redirect_stdout(buf):
                gd.main([str(body), "--account", "me@example.com", "--subject", "Hi", "--preview"])
            self.assertIn("HTML:", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
