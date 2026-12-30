import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from isnad.audit import audit_manifest, load_manifest  # noqa: E402
from isnad.card import render_card  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def strong() -> dict:
    return load_manifest(ROOT / "examples" / "skin-imaging-manifest.json")


def codes(report) -> set:
    return {f.code for f in report.findings}


class AuditTests(unittest.TestCase):
    def test_strong_example_is_ready_with_perfect_score(self):
        report = audit_manifest(strong())
        self.assertEqual(report.score, 100)
        self.assertEqual(report.grade, "A")
        self.assertEqual(report.readiness, "ready")
        self.assertEqual(report.findings, [])

    def test_weak_example_fails_badly(self):
        data = load_manifest(ROOT / "examples" / "weak-manifest.json")
        report = audit_manifest(data)
        self.assertEqual(report.score, 0)
        self.assertEqual(report.grade, "F")
        self.assertEqual(report.readiness, "not_ready")
        self.assertGreaterEqual(len(report.errors), 10)

    def test_subject_overlap_is_leakage_error(self):
        data = strong()
        data["splits"]["test_subject_ids"].append("S001")  # also in train
        report = audit_manifest(data)
        self.assertIn("splits.subject_overlap", codes(report))
        self.assertEqual(report.readiness, "not_ready")

    def test_disjoint_splits_have_no_leakage(self):
        report = audit_manifest(strong())
        self.assertNotIn("splits.subject_overlap", codes(report))

    def test_vague_licence_is_error(self):
        data = strong()
        data["licence"]["name"] = "free"
        self.assertIn("licence.vague", codes(audit_manifest(data)))

    def test_non_commercial_licence_is_error(self):
        data = strong()
        data["licence"]["commercial_use"] = False
        self.assertIn("licence.commercial_use", codes(audit_manifest(data)))

    def test_unknown_commercial_use_is_warning_not_error(self):
        data = strong()
        del data["licence"]["commercial_use"]
        report = audit_manifest(data)
        self.assertIn("licence.commercial_use_unknown", codes(report))
        self.assertEqual(report.errors, [])

    def test_undocumented_consent_is_error(self):
        data = strong()
        data["consent"]["documented"] = False
        self.assertIn("consent.documented", codes(audit_manifest(data)))

    def test_not_anonymised_and_direct_identifiers_are_errors(self):
        data = strong()
        data["privacy"]["anonymised"] = False
        data["privacy"]["contains_direct_identifiers"] = True
        found = codes(audit_manifest(data))
        self.assertIn("privacy.anonymised", found)
        self.assertIn("privacy.direct_identifiers", found)

    def test_missing_official_url_is_error(self):
        data = strong()
        del data["source"]["official_url"]
        self.assertIn("source.official_url", codes(audit_manifest(data)))

    def test_invalid_checksum_format_is_error(self):
        data = strong()
        data["integrity"]["checksum"] = "abc123"
        self.assertIn("integrity.checksum_format", codes(audit_manifest(data)))

    def test_severe_class_imbalance_is_error(self):
        data = strong()
        data["labels"]["classes"] = [
            {"name": "normal", "count": 5000},
            {"name": "dry", "count": 100},
        ]
        self.assertIn("labels.imbalance_severe", codes(audit_manifest(data)))

    def test_moderate_class_imbalance_is_warning(self):
        data = strong()
        data["labels"]["classes"] = [
            {"name": "normal", "count": 900},
            {"name": "dry", "count": 250},
        ]
        report = audit_manifest(data)
        self.assertIn("labels.imbalance", codes(report))
        self.assertNotIn("labels.imbalance_severe", codes(report))

    def test_collection_end_before_start_is_error(self):
        data = strong()
        data["collection"]["started_at"] = "2024-06-30"
        data["collection"]["ended_at"] = "2024-01-01"
        self.assertIn("collection.dates_order", codes(audit_manifest(data)))

    def test_missing_subject_id_field_is_error(self):
        data = strong()
        del data["subjects"]["id_field"]
        self.assertIn("subjects.id_field", codes(audit_manifest(data)))

    def test_score_deductions_are_transparent(self):
        data = strong()
        del data["version"]  # one warning = -5
        report = audit_manifest(data)
        self.assertEqual(report.score, 95)
        payload = report.to_dict()
        self.assertEqual(payload["scoring"]["deductions"]["warning"], 5)
        self.assertEqual(payload["findings"][0]["deduction"], 5)

    def test_empty_manifest_scores_zero(self):
        report = audit_manifest({})
        self.assertEqual(report.score, 0)
        self.assertEqual(report.dataset, "<unnamed>")

    def test_card_contains_provenance_and_score(self):
        data = strong()
        card = render_card(data, audit_manifest(data))
        self.assertIn("# Dataset Card: Example Skin Imaging Dataset", card)
        self.assertIn("Fictional example", card)
        self.assertIn("100/100", card)
        self.assertIn("CC BY 4.0", card)
        self.assertIn("| dry | 620 |", card)

    def test_card_lists_findings_for_weak_manifest(self):
        data = load_manifest(ROOT / "examples" / "weak-manifest.json")
        card = render_card(data, audit_manifest(data))
        self.assertIn("splits.subject_overlap", card)
        self.assertIn("not_ready", card)

    def test_load_manifest_rejects_invalid_json(self):
        bad = ROOT / "tests" / "_bad_manifest.json"
        bad.write_text("{not json", encoding="utf-8")
        try:
            with self.assertRaises(ValueError):
                load_manifest(bad)
        finally:
            bad.unlink()

    def test_load_manifest_missing_file_raises_value_error(self):
        with self.assertRaises(ValueError):
            load_manifest(ROOT / "examples" / "does-not-exist.json")

    def test_audit_does_not_mutate_input(self):
        data = strong()
        snapshot = copy.deepcopy(data)
        audit_manifest(data)
        self.assertEqual(json.dumps(data, sort_keys=True),
                         json.dumps(snapshot, sort_keys=True))


if __name__ == "__main__":
    unittest.main()
