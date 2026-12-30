# Isnad — dataset provenance & consent audit

![Isnad dashboard illustration](docs/demo.svg)

**Before you train on a dataset, can you prove where it came from, under what
licence, with whose consent — and that no subject leaks across your splits?**

Isnad audits a small JSON **manifest** describing a dataset and answers those
questions mechanically. It is a Python standard-library-only CLI built for CI:
no dependencies, transparent scoring, and exit codes your pipeline can gate on.

[العربية](README.ar.md) · [Architecture](docs/architecture.md) ·
[Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## Why "Isnad"?

In classical scholarship, an *isnad* is the chain of transmission attached to a
report: who passed it to whom, link by link, so its reliability can be judged.
A dataset deserves the same discipline. Isnad checks every link in the chain —
source, licence, consent, anonymisation, labels, subject IDs, and splits —
and tells you exactly which link is weak.

## Quickstart

Requires Python 3.11+. No installation and no dependencies:

```bash
git clone https://github.com/qaisamro/isnad-datasets.git
cd isnad-datasets

# Audit the strong fictional example (passes, exit 0)
PYTHONPATH=src python -m isnad audit examples/skin-imaging-manifest.json

# Audit the deliberately weak fictional example (fails, exit 1)
PYTHONPATH=src python -m isnad audit examples/weak-manifest.json

# Machine-readable output for CI
PYTHONPATH=src python -m isnad audit examples/skin-imaging-manifest.json --json

# Generate a Markdown dataset card
PYTHONPATH=src python -m isnad audit examples/skin-imaging-manifest.json --card DATASET_CARD.md

# Gate a pipeline on a minimum score
PYTHONPATH=src python -m isnad audit manifest.json --min-score 80
```

Or install it as a package:

```bash
pip install .
isnad audit manifest.json
```

## Example output

Strong example:

```text
Isnad audit: Example Skin Imaging Dataset
Score: 100/100  Grade: A  Readiness: ready
Findings: 0 error(s), 0 warning(s), 0 info

No findings. The manifest passed every audit rule.
```

Weak example (excerpt — 12 errors, 11 warnings, score 0/100, grade F):

```text
[ERROR] licence.vague (licence.name)
        Licence label 'free' is too vague to rely on.
        -> Replace vague labels like 'free' or 'academic' with the exact licence name.
[ERROR] consent.documented (consent.documented)
        Subject consent is not documented.
        -> Document how consent was obtained before training on human data.
[ERROR] labels.imbalance_severe (labels.classes)
        Severe class imbalance: largest/smallest ratio is 41.7:1 (normal=5000, oily=120).
        -> Collect more minority-class data or use class weighting and report per-class metrics.
[ERROR] splits.subject_overlap (splits)
        Subject leakage: 1 subject(s) appear in both 'test' and 'train' splits (e.g. S004).
        -> Re-split by subject so no subject appears in more than one split.
```

Both bundled examples are **fictional and clearly labelled as such**; they
describe invented data only.

## What Isnad checks

- **Source** — named organization, official HTTPS URL, retrieval date.
- **Licence** — exact licence name (vague labels like `free` or `academic`
  are errors), licence URL, explicit commercial-use permission, exact text
  availability.
- **Consent** — documented consent, consent basis, ethics approval,
  withdrawal process.
- **Privacy** — anonymisation confirmed and described; direct identifiers are
  an error.
- **Collection** — start/end dates present, valid, and in order; method noted.
- **Integrity** — checksum present and a valid hex digest for its algorithm.
- **Labels** — label field named, at least two classes with counts, labelling
  protocol described, class-balance warnings (≥3:1) and errors (≥5:1),
  minority-class share below 5% flagged.
- **Subjects** — subject ID field named, subject/record counts sane.
- **Splits** — train/validation/test subject IDs checked pairwise for
  **subject-overlap leakage**, the silent flaw that inflates evaluation scores.

## Scoring

Scoring is deliberately transparent — no hidden weights:

| Severity | Deduction |
| --- | ---: |
| Error | −12 |
| Warning | −5 |
| Info | −1 |

Score = 100 − deductions, floored at 0. Grades: **A** ≥ 90, **B** ≥ 75,
**C** ≥ 60, **D** ≥ 40, otherwise **F**. Readiness is `ready` only with no
errors and a score of at least 75; any error makes the dataset `not_ready`,
however high the score.

Exit codes: `0` audit passed · `1` audit failed (errors, or score below
`--min-score`) · `2` usage / I/O / JSON parse error.

## Manifest schema

A manifest is one JSON object. Only `name` is strictly required to run the
audit — everything else you omit becomes a finding, which is the point.

| Field | Type | Meaning |
| --- | --- | --- |
| `name` | string | Stable dataset name |
| `version` | string | Dataset version, e.g. `1.0.0` |
| `description` | string | What the dataset contains |
| `intended_use` | string | Intended use |
| `limitations` | string | Known biases and limitations |
| `fictional_example` | boolean | Marks invented example manifests |
| `source.organization` | string | Organization that collected/publishes the data |
| `source.official_url` | string | Official publisher URL (HTTPS preferred) |
| `source.retrieved_at` | string | Retrieval date, `YYYY-MM-DD` |
| `licence.name` | string | Exact licence, e.g. `CC BY 4.0` |
| `licence.url` | string | Link to the exact licence text |
| `licence.commercial_use` | boolean | Commercial use explicitly permitted |
| `licence.exact_text_available` | boolean | Exact licence text kept with the data |
| `consent.documented` | boolean | Subject consent is documented |
| `consent.basis` | string | How consent was obtained |
| `consent.ethics_approval` | string | Ethics approval reference |
| `consent.withdrawal_process` | string | How a subject can withdraw |
| `privacy.anonymised` | boolean | Data is anonymised |
| `privacy.method` | string | Anonymisation method |
| `privacy.contains_direct_identifiers` | boolean | Must be `false` to pass |
| `collection.started_at` / `collection.ended_at` | string | Collection period, `YYYY-MM-DD` |
| `collection.method` | string | How records were collected |
| `integrity.checksum_algorithm` | string | e.g. `sha256` |
| `integrity.checksum` | string | Hex digest of the dataset archive |
| `labels.field` | string | Field holding each record's label |
| `labels.labelling_protocol` | string | Who labelled, and how disputes were resolved |
| `labels.classes` | array | `[{"name": "dry", "count": 620}, ...]` |
| `subjects.id_field` | string | Field holding the subject ID |
| `subjects.count` | number | Distinct subjects |
| `subjects.records` | number | Total records |
| `splits.train_subject_ids` | array | Subject IDs in the training split |
| `splits.validation_subject_ids` | array | Subject IDs in the validation split |
| `splits.test_subject_ids` | array | Subject IDs in the test split |

See [`examples/skin-imaging-manifest.json`](examples/skin-imaging-manifest.json)
for a complete manifest and
[`examples/weak-manifest.json`](examples/weak-manifest.json) for what failure
looks like.

## Use in CI

```yaml
- name: Audit dataset manifest
  run: PYTHONPATH=src python -m isnad audit manifest.json --min-score 80
```

The step fails the build on any error finding or a score below the gate.
`--json` output includes every finding with its rule code, severity, field,
message, recommendation, and point deduction.

## Library use

```python
from isnad import audit_manifest, load_manifest, render_card

data = load_manifest("manifest.json")
report = audit_manifest(data)
print(report.score, report.grade, report.readiness)
card_markdown = render_card(data, report)
```

## Honest limitations

Isnad audits **documentation**, not ground truth: a manifest can lie, and no
tool can detect that from JSON alone. Licence checks are structural, not legal
advice. Class-balance thresholds are heuristics. What Isnad guarantees is that
missing, vague, or internally inconsistent provenance can no longer slip
through unnoticed.

## Roadmap

- [ ] `isnad init` — scaffold a manifest interactively
- [ ] JSON Schema export for editor autocompletion
- [ ] Optional verification that a real archive matches the recorded checksum
- [ ] Hugging Face / Kaggle dataset-card importers
- [ ] SARIF output for GitHub code scanning
- [ ] Configurable rule severities per project (`.isnad.toml`)

## Author

**Qais Ahmad Amro** — full-stack web & mobile developer, Hebron, Palestine.
[GitHub](https://github.com/qaisamro) · [qaisamro.com](https://qaisamro.com)

## Licence

[MIT](LICENSE) © 2026 Qais Ahmad Amro
