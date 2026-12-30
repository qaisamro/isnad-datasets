"""Markdown dataset-card generation from a manifest + audit report."""

from __future__ import annotations

from typing import Any

from .audit import AuditReport


def _v(data: dict[str, Any], *keys: str, default: str = "Not documented") -> str:
    cur: Any = data
    for key in keys:
        if not isinstance(cur, dict):
            return default
        cur = cur.get(key)
    if cur is None or (isinstance(cur, str) and not cur.strip()):
        return default
    if isinstance(cur, bool):
        return "Yes" if cur else "No"
    return str(cur)


def render_card(data: dict[str, Any], report: AuditReport) -> str:
    """Render a Markdown dataset card. Pure function, no I/O."""
    lines: list[str] = []
    name = _v(data, "name", default="Unnamed dataset")
    lines.append(f"# Dataset Card: {name}")
    lines.append("")
    if data.get("fictional_example"):
        lines.append("> **Fictional example.** This manifest describes invented data "
                     "for demonstration only; it is not a real dataset.")
        lines.append("")
    lines.append(_v(data, "description", default="No description provided."))
    lines.append("")
    lines.append(f"- **Version:** {_v(data, 'version')}")
    lines.append(f"- **Intended use:** {_v(data, 'intended_use')}")
    lines.append(f"- **Limitations:** {_v(data, 'limitations')}")
    lines.append("")

    lines.append("## Provenance (the isnad)")
    lines.append("")
    lines.append("| Item | Detail |")
    lines.append("| --- | --- |")
    lines.append(f"| Source organization | {_v(data, 'source', 'organization')} |")
    lines.append(f"| Official URL | {_v(data, 'source', 'official_url')} |")
    lines.append(f"| Retrieved | {_v(data, 'source', 'retrieved_at')} |")
    lines.append(f"| Collection period | {_v(data, 'collection', 'started_at')} to "
                 f"{_v(data, 'collection', 'ended_at')} |")
    lines.append(f"| Collection method | {_v(data, 'collection', 'method')} |")
    checksum = _v(data, "integrity", "checksum")
    algorithm = _v(data, "integrity", "checksum_algorithm", default="")
    lines.append(f"| Checksum | {algorithm} `{checksum}` |")
    lines.append("")

    lines.append("## Licence")
    lines.append("")
    lines.append(f"- **Licence:** {_v(data, 'licence', 'name')}")
    lines.append(f"- **Licence URL:** {_v(data, 'licence', 'url')}")
    lines.append(f"- **Commercial use permitted:** {_v(data, 'licence', 'commercial_use')}")
    lines.append(f"- **Exact licence text available:** "
                 f"{_v(data, 'licence', 'exact_text_available')}")
    lines.append("")

    lines.append("## Consent & privacy")
    lines.append("")
    lines.append(f"- **Consent documented:** {_v(data, 'consent', 'documented')}")
    lines.append(f"- **Consent basis:** {_v(data, 'consent', 'basis')}")
    lines.append(f"- **Ethics approval:** {_v(data, 'consent', 'ethics_approval')}")
    lines.append(f"- **Withdrawal process:** {_v(data, 'consent', 'withdrawal_process')}")
    lines.append(f"- **Anonymised:** {_v(data, 'privacy', 'anonymised')}")
    lines.append(f"- **Anonymisation method:** {_v(data, 'privacy', 'method')}")
    lines.append(f"- **Contains direct identifiers:** "
                 f"{_v(data, 'privacy', 'contains_direct_identifiers')}")
    lines.append("")

    lines.append("## Labels & subjects")
    lines.append("")
    lines.append(f"- **Label field:** `{_v(data, 'labels', 'field')}`")
    lines.append(f"- **Labelling protocol:** {_v(data, 'labels', 'labelling_protocol')}")
    lines.append(f"- **Subject ID field:** `{_v(data, 'subjects', 'id_field')}`")
    lines.append(f"- **Subjects:** {_v(data, 'subjects', 'count')}")
    lines.append(f"- **Records:** {_v(data, 'subjects', 'records')}")
    lines.append("")
    classes = data.get("labels", {}).get("classes") if isinstance(data.get("labels"), dict) else None
    if isinstance(classes, list) and classes:
        lines.append("| Class | Records |")
        lines.append("| --- | ---: |")
        for entry in classes:
            if isinstance(entry, dict):
                lines.append(f"| {entry.get('name', '?')} | {entry.get('count', '?')} |")
        lines.append("")

    splits = data.get("splits")
    if isinstance(splits, dict) and splits:
        lines.append("## Splits (by subject)")
        lines.append("")
        lines.append("| Split | Subjects |")
        lines.append("| --- | ---: |")
        for split_name in sorted(splits):
            ids = splits[split_name]
            count = len(ids) if isinstance(ids, list) else "?"
            lines.append(f"| {split_name.replace('_subject_ids', '')} | {count} |")
        lines.append("")

    lines.append("## Isnad audit")
    lines.append("")
    lines.append(f"- **Readiness score:** {report.score}/100 (grade {report.grade})")
    lines.append(f"- **Readiness:** {report.readiness}")
    lines.append(f"- **Findings:** {len(report.errors)} error(s), "
                 f"{len(report.warnings)} warning(s), {len(report.infos)} info")
    lines.append("")
    if report.findings:
        lines.append("| Severity | Rule | Field | Finding |")
        lines.append("| --- | --- | --- | --- |")
        for finding in report.findings:
            message = finding.message.replace("|", "\\|")
            lines.append(f"| {finding.severity} | `{finding.code}` | "
                         f"`{finding.field}` | {message} |")
        lines.append("")
    else:
        lines.append("No findings. The manifest passed every audit rule.")
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("Generated by [isnad-datasets](https://github.com/qaisamro/isnad-datasets).")
    lines.append("")
    return "\n".join(lines)
