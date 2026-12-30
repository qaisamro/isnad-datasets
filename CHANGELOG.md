# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-12-30

### Added

- Initial release.
- `isnad audit` CLI with human-readable and `--json` output.
- Audit rules covering source provenance, exact licence and commercial use,
  documented consent, anonymisation, labels and class balance, subject IDs,
  collection dates, checksums, and subject-overlap leakage across splits.
- Transparent readiness score (100 minus documented deductions) with grade
  A–F and readiness state (`ready`, `conditional`, `not_ready`).
- `--card` generation of a Markdown dataset card.
- `--min-score` gate and CI-friendly exit codes (0 pass, 1 audit failed,
  2 usage/IO/parse error).
- Two fictional example manifests: one strong, one deliberately weak.
- English README, Arabic README summary, architecture documentation.
