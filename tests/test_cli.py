import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from isnad.cli import main  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
STRONG = str(ROOT / "examples" / "skin-imaging-manifest.json")
WEAK = str(ROOT / "examples" / "weak-manifest.json")


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class CliTests(unittest.TestCase):
    def test_strong_manifest_exits_zero(self):
        code, out, _ = run(["audit", STRONG])
        self.assertEqual(code, 0)
        self.assertIn("Score: 100/100", out)
        self.assertIn("Readiness: ready", out)

    def test_weak_manifest_exits_one(self):
        code, out, _ = run(["audit", WEAK])
        self.assertEqual(code, 1)
        self.assertIn("splits.subject_overlap", out)

    def test_json_output_is_machine_readable(self):
        code, out, _ = run(["audit", WEAK, "--json"])
        self.assertEqual(code, 1)
        payload = json.loads(out)
        self.assertEqual(payload["grade"], "F")
        self.assertGreater(payload["summary"]["errors"], 0)
        self.assertTrue(all("deduction" in f for f in payload["findings"]))

    def test_card_to_stdout(self):
        code, out, _ = run(["audit", STRONG, "--card"])
        self.assertEqual(code, 0)
        self.assertIn("# Dataset Card:", out)

    def test_card_to_file_with_json_stdout(self):
        with tempfile.TemporaryDirectory() as tmp:
            card_path = Path(tmp) / "CARD.md"
            code, out, _ = run(["audit", STRONG, "--json", "--card", str(card_path)])
            self.assertEqual(code, 0)
            self.assertTrue(card_path.exists())
            self.assertIn("Dataset Card", card_path.read_text(encoding="utf-8"))
            self.assertEqual(json.loads(out)["score"], 100)

    def test_json_and_card_stdout_conflict_exits_two(self):
        code, _, err = run(["audit", STRONG, "--json", "--card"])
        self.assertEqual(code, 2)
        self.assertIn("cannot be combined", err)

    def test_missing_file_exits_two(self):
        code, _, err = run(["audit", str(ROOT / "examples" / "nope.json")])
        self.assertEqual(code, 2)
        self.assertIn("error:", err)

    def test_min_score_gate(self):
        code, _, _ = run(["audit", STRONG, "--min-score", "101"])
        self.assertEqual(code, 1)
        code, _, _ = run(["audit", STRONG, "--min-score", "90"])
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
