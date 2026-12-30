# Isnad architecture

Isnad is a small, dependency-free Python package. It audits a **manifest**
(a JSON description of a dataset), never the dataset itself. That keeps it
fast, safe to run in CI, and usable before a dataset is even downloaded.

## Layout

```text
src/isnad/
  __init__.py   Public API: audit_manifest, load_manifest, render_card
  __main__.py   Enables `python -m isnad`
  audit.py      Audit rules, findings, scoring
  card.py       Markdown dataset-card renderer
  cli.py        argparse CLI, exit codes, text/JSON output
tests/
  test_audit.py Rule-level unit tests
  test_cli.py   CLI behaviour and exit-code tests
examples/
  skin-imaging-manifest.json  Strong fictional example (scores 100/A)
  weak-manifest.json          Deliberately weak fictional example (scores 0/F)
```

## Data flow

```text
manifest.json
    │  load_manifest()  — read + JSON parse, clear ValueError on failure
    ▼
audit_manifest()        — pure function: dict in, AuditReport out
    │                     • one Finding per rule violation
    │                     • score = 100 − deductions (error 12, warning 5, info 1)
    │                     • grade A–F, readiness ready/conditional/not_ready
    ├─► cli.py          — human text or --json; exit 0/1/2 for CI
    └─► card.py         — Markdown dataset card (render_card is pure, no I/O)
```

## Design decisions

- **Standard library only.** No pip dependencies means the tool runs anywhere
  Python 3.11+ runs, including locked-down CI and research machines.
- **Transparent scoring.** Every point deducted is attached to a named rule
  with a stable code (`licence.vague`, `splits.subject_overlap`, …). There
  are no hidden weights, so a team can argue with a rule, not with a black box.
- **Errors block readiness.** Any error makes the dataset `not_ready`,
  regardless of score. A high score cannot launder a missing consent record.
- **Manifest, not data.** Isnad verifies that provenance, licence, consent,
  anonymisation, labels, subject IDs, and splits are *documented and
  internally consistent*. It cannot verify that documentation is truthful;
  that remains a human responsibility.
- **Subject-level leakage check.** Splits carry subject IDs precisely so
  overlap between train/validation/test can be detected mechanically — the
  single most common silent flaw in medical and biometric ML evaluation.
- **Pure core, thin CLI.** `audit_manifest` and `render_card` are pure
  functions, which makes the rules trivially unit-testable and reusable as a
  library.

## Exit codes

| Code | Meaning |
| ---: | --- |
| 0 | Audit passed: no errors and score ≥ `--min-score` |
| 1 | Audit failed: errors present, or score below `--min-score` |
| 2 | Usage, I/O, or JSON parse error |

## Limitations

- Isnad audits documentation, not ground truth. A manifest can lie.
- Licence checks are structural (exact name, URL, commercial-use flag), not
  legal advice.
- Class-balance thresholds (3:1 warning, 5:1 error) are heuristics; some
  domains legitimately have rarer classes.
