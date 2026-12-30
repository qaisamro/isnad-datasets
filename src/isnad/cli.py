"""Command-line interface for Isnad.

Exit codes (CI-friendly):
    0  audit passed (no errors and score >= --min-score)
    1  audit failed (errors present, or score below --min-score)
    2  usage / I/O / JSON parse error
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .audit import AuditReport, audit_manifest, load_manifest
from .card import render_card

_SEVERITY_MARK = {"error": "ERROR", "warning": "WARN ", "info": "INFO "}


def _print_human(report: AuditReport) -> None:
    print(f"Isnad audit: {report.dataset}")
    print(f"Score: {report.score}/100  Grade: {report.grade}  Readiness: {report.readiness}")
    print(f"Findings: {len(report.errors)} error(s), "
          f"{len(report.warnings)} warning(s), {len(report.infos)} info")
    print()
    if not report.findings:
        print("No findings. The manifest passed every audit rule.")
        return
    for finding in report.findings:
        print(f"[{_SEVERITY_MARK[finding.severity]}] {finding.code} ({finding.field})")
        print(f"        {finding.message}")
        print(f"        -> {finding.recommendation}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="isnad",
        description="Audit a dataset manifest for provenance, licence, consent, "
                    "privacy, labels, and split leakage.",
    )
    parser.add_argument("--version", action="version", version=f"isnad {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    audit = sub.add_parser("audit", help="Audit a dataset manifest JSON file.")
    audit.add_argument("manifest", help="Path to the manifest JSON file.")
    audit.add_argument("--json", action="store_true",
                       help="Print the audit report as JSON instead of text.")
    audit.add_argument("--card", nargs="?", const="-", metavar="PATH",
                       help="Generate a Markdown dataset card. Without PATH it is "
                            "printed to stdout; with PATH it is written to that file.")
    audit.add_argument("--min-score", type=int, default=0, metavar="N",
                       help="Fail (exit 1) if the readiness score is below N.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "audit":
        if args.json and args.card == "-":
            print("error: --json and --card (to stdout) cannot be combined; "
                  "give --card a file path instead.", file=sys.stderr)
            return 2
        try:
            data = load_manifest(args.manifest)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

        report = audit_manifest(data)

        if args.card is not None:
            card = render_card(data, report)
            if args.card == "-":
                print(card)
            else:
                try:
                    Path(args.card).write_text(card, encoding="utf-8")
                except OSError as exc:
                    print(f"error: cannot write card to {args.card}: {exc}", file=sys.stderr)
                    return 2
                if not args.json:
                    print(f"Dataset card written to {args.card}")
                    print()

        if args.card != "-":
            if args.json:
                print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
            else:
                _print_human(report)

        if report.errors or report.score < args.min_score:
            return 1
        return 0

    return 2  # pragma: no cover - argparse enforces subcommands


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
