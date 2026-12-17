import importlib.util
import unittest
from pathlib import Path

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("chc", HERE / "check_help_claims.py")
chc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(chc)

SAMPLE = """
| ID | Claim | Rule in | First seen | Evidence | Last checked | Recheck |
|---|---|---|---|---|---|---|
| K1 | max default | calendar.md | 2026-11-20 | help | 2026-12-09 | help: `gog calendar events --help` has `--max=10` |
| K4 | all-day patch | calendar.md | 2026-11-22 | observed | 2026-11-22 | observe |
| A4 | readonly | SKILL | 2026-11 | help | 2026-12-09 | help: `gog --help` has `Block mutating API requests at runtime` |
"""


class Parse(unittest.TestCase):
    def test_only_help_rows(self):
        self.assertEqual(chc.parse_claims(SAMPLE), [
            ("K1", "gog calendar events --help", "--max=10"),
            ("A4", "gog --help", "Block mutating API requests at runtime"),
        ])

    def test_real_log_parses(self):
        claims = chc.parse_claims(chc.DEFAULT.read_text(encoding="utf-8"))
        self.assertGreater(len(claims), 15)
        self.assertTrue(all(cmd.startswith("gog ") and cmd.endswith("--help") for _, cmd, _ in claims))


class Check(unittest.TestCase):
    def test_statuses(self):
        outputs = {
            "gog calendar events --help": (0, "  --max=10   Max results"),
            "gog --help": (0, "  --readonly  Block mutating API requests at\n      runtime; auth add"),
        }
        res = dict((cid, status) for cid, status, _ in chc.check(chc.parse_claims(SAMPLE), lambda c: outputs[c]))
        self.assertEqual(res, {"K1": "PASS", "A4": "PASS"})

    def test_fail_and_error(self):
        claims = [("X1", "gog a --help", "--gone"), ("X2", "gog b --help", "--x")]
        runner = lambda c: (0, "nothing here") if c == "gog a --help" else (1, "unknown command")
        res = {cid: status for cid, status, _ in chc.check(claims, runner)}
        self.assertEqual(res, {"X1": "FAIL", "X2": "ERROR"})

    def test_missing_binary_is_error(self):
        def boom(_):
            raise FileNotFoundError("gog")
        self.assertEqual(chc.check([("X", "gog --help", "x")], boom)[0][1], "ERROR")


if __name__ == "__main__":
    unittest.main()
