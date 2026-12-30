# Contributing to Isnad

Thanks for your interest. Isnad is intentionally small: Python standard
library only, no runtime dependencies, and every audit rule is transparent.

## Development setup

```bash
git clone https://github.com/qaisamro/isnad-datasets.git
cd isnad-datasets
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m isnad audit examples/skin-imaging-manifest.json
```

No installation or virtual environment is required for development, though
`pip install -e .` also works.

## Adding an audit rule

1. Add the rule in `src/isnad/audit.py` with a stable, dotted code
   (e.g. `licence.vague`), a severity (`error`, `warning`, or `info`), the
   manifest field it concerns, a clear message, and a concrete recommendation.
2. Add at least one unit test in `tests/` proving the rule fires, and one
   proving it does not fire on the strong example.
3. Document the field in the manifest schema table in `README.md` if you
   introduce a new one.
4. Keep scoring transparent: do not add hidden weights. If you believe the
   deduction model should change, open an issue first.

## Guidelines

- Standard library only. Pull requests adding runtime dependencies will be
  asked to remove them.
- Example manifests must be fictional and clearly labelled as such. Never
  commit real personal data, real subject IDs, or scraped datasets.
- Keep messages factual. Isnad audits documentation quality; it does not
  give legal advice, and wording should not pretend otherwise.

## Reporting issues

Please include the manifest (with any sensitive values removed), the command
you ran, and the output you got versus what you expected.
