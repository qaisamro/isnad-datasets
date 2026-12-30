"""Core audit rules for Isnad dataset manifests.

The auditor is deliberately transparent: every finding carries a stable rule
code, a severity, the manifest field it concerns, and a concrete
recommendation.  The readiness score is a simple, documented deduction
model rather than a black box:

* error   -> -12 points
* warning ->  -5 points
* info    ->  -1 point

The score is floored at 0.  Grades: A >= 90, B >= 75, C >= 60, D >= 40,
otherwise F.  A dataset is "ready" only when it has no errors and scores
at least 75; "conditional" when it has no errors but scores below 75;
otherwise "not_ready".
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SEVERITY_DEDUCTIONS = {"error": 12, "warning": 5, "info": 1}

# Licence labels that sound permissive but say nothing legally precise.
VAGUE_LICENCES = {
    "",
    "free",
    "open",
    "open source",
    "open-source",
    "public",
    "unknown",
    "none",
    "n/a",
    "research only",
    "academic",
    "academic only",
}

CHECKSUM_LENGTHS = {"md5": 32, "sha1": 40, "sha256": 64, "sha512": 128}


@dataclass(frozen=True)
class Finding:
    code: str
    severity: str  # "error" | "warning" | "info"
    field: str
    message: str
    recommendation: str

    @property
    def deduction(self) -> int:
        return SEVERITY_DEDUCTIONS[self.severity]


@dataclass
class AuditReport:
    dataset: str
    score: int
    grade: str
    readiness: str  # "ready" | "conditional" | "not_ready"
    findings: list[Finding] = field(default_factory=list)

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == "error"]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == "warning"]

    @property
    def infos(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == "info"]

    def to_dict(self) -> dict[str, Any]:
        return {
            "dataset": self.dataset,
            "score": self.score,
            "grade": self.grade,
            "readiness": self.readiness,
            "summary": {
                "errors": len(self.errors),
                "warnings": len(self.warnings),
                "info": len(self.infos),
                "total_findings": len(self.findings),
            },
            "scoring": {
                "model": "100 minus deductions, floored at 0",
                "deductions": dict(SEVERITY_DEDUCTIONS),
            },
            "findings": [asdict(f) | {"deduction": f.deduction} for f in self.findings],
        }


def load_manifest(path: str | Path) -> dict[str, Any]:
    """Load a manifest JSON file. Raises ValueError with a clear message."""
    p = Path(path)
    try:
        text = p.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"cannot read manifest {p}: {exc.strerror or exc}") from exc
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"manifest {p} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"manifest {p} must contain a JSON object at the top level")
    return data


def _get(data: dict[str, Any], *keys: str) -> Any:
    cur: Any = data
    for key in keys:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(key)
    return cur


def _is_blank(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _parse_date(value: Any) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        return None


def _grade(score: int) -> str:
    if score >= 90:
        return "A"
    if score >= 75:
        return "B"
    if score >= 60:
        return "C"
    if score >= 40:
        return "D"
    return "F"


def audit_manifest(data: dict[str, Any]) -> AuditReport:
    """Audit a parsed manifest dict and return an AuditReport."""
    findings: list[Finding] = []

    def add(code: str, severity: str, fld: str, message: str, recommendation: str) -> None:
        findings.append(Finding(code, severity, fld, message, recommendation))

    # --- Identity -------------------------------------------------------
    name = data.get("name")
    if _is_blank(name):
        add("identity.name", "error", "name",
            "Dataset name is missing.",
            "Give the dataset a stable, unique name.")
    if _is_blank(data.get("version")):
        add("identity.version", "warning", "version",
            "Dataset version is missing.",
            "Version the dataset (e.g. 1.0.0) so results can be reproduced.")
    if _is_blank(data.get("description")):
        add("identity.description", "warning", "description",
            "Dataset description is missing.",
            "Describe what the dataset contains and who it represents.")
    if _is_blank(data.get("intended_use")):
        add("identity.intended_use", "warning", "intended_use",
            "Intended use is not stated.",
            "State the intended use so misuse is easier to spot.")
    if _is_blank(data.get("limitations")):
        add("identity.limitations", "info", "limitations",
            "Known limitations are not documented.",
            "Document known biases and limitations honestly.")

    # --- Source / provenance -------------------------------------------
    if _is_blank(_get(data, "source", "organization")):
        add("source.organization", "error", "source.organization",
            "Source organization is not named.",
            "Name the organization that collected or publishes the data.")
    url = _get(data, "source", "official_url")
    if _is_blank(url):
        add("source.official_url", "error", "source.official_url",
            "No official source URL is recorded.",
            "Record the official publisher URL, not a mirror or scrape.")
    else:
        parsed = urlparse(str(url))
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            add("source.official_url_invalid", "error", "source.official_url",
                f"Official source URL {url!r} is not a valid http(s) URL.",
                "Use the full official URL of the dataset publisher.")
        elif parsed.scheme != "https":
            add("source.official_url_https", "warning", "source.official_url",
                "Official source URL does not use HTTPS.",
                "Prefer the HTTPS version of the official URL.")
    retrieved = _get(data, "source", "retrieved_at")
    if _is_blank(retrieved):
        add("source.retrieved_at", "warning", "source.retrieved_at",
            "Retrieval date is not recorded.",
            "Record when the dataset was retrieved (YYYY-MM-DD).")
    elif _parse_date(retrieved) is None:
        add("source.retrieved_at_invalid", "warning", "source.retrieved_at",
            f"Retrieval date {retrieved!r} is not a valid YYYY-MM-DD date.",
            "Use an ISO date such as 2026-01-15.")

    # --- Licence ---------------------------------------------------------
    licence_name = _get(data, "licence", "name")
    if _is_blank(licence_name):
        add("licence.name", "error", "licence.name",
            "Licence is not named.",
            "Name the exact licence (e.g. CC BY 4.0, MIT, Apache-2.0).")
    elif str(licence_name).strip().lower() in VAGUE_LICENCES:
        add("licence.vague", "error", "licence.name",
            f"Licence label {licence_name!r} is too vague to rely on.",
            "Replace vague labels like 'free' or 'academic' with the exact licence name.")
    if _is_blank(_get(data, "licence", "url")):
        add("licence.url", "warning", "licence.url",
            "Licence URL is missing.",
            "Link to the exact licence text.")
    commercial = _get(data, "licence", "commercial_use")
    if commercial is False:
        add("licence.commercial_use", "error", "licence.commercial_use",
            "Licence does not permit commercial use.",
            "Do not use this dataset in a commercial product without separate permission.")
    elif commercial is not True:
        add("licence.commercial_use_unknown", "warning", "licence.commercial_use",
            "Commercial-use permission is not confirmed.",
            "Confirm explicitly whether commercial use is permitted.")
    if _get(data, "licence", "exact_text_available") is not True:
        add("licence.exact_text", "warning", "licence.exact_text_available",
            "Exact licence text availability is not confirmed.",
            "Keep a copy of the exact licence text with the dataset.")

    # --- Consent & ethics ------------------------------------------------
    if _get(data, "consent", "documented") is not True:
        add("consent.documented", "error", "consent.documented",
            "Subject consent is not documented.",
            "Document how consent was obtained before training on human data.")
    if _is_blank(_get(data, "consent", "basis")):
        add("consent.basis", "warning", "consent.basis",
            "Consent basis is not described.",
            "Describe the consent basis (e.g. written informed consent).")
    if _is_blank(_get(data, "consent", "ethics_approval")):
        add("consent.ethics_approval", "warning", "consent.ethics_approval",
            "Ethics approval is not recorded.",
            "Record the ethics approval reference, or state why none was required.")
    if _is_blank(_get(data, "consent", "withdrawal_process")):
        add("consent.withdrawal", "info", "consent.withdrawal_process",
            "Consent withdrawal process is not described.",
            "Describe how a subject can withdraw their data.")

    # --- Privacy / anonymisation ----------------------------------------
    if _get(data, "privacy", "anonymised") is not True:
        add("privacy.anonymised", "error", "privacy.anonymised",
            "Data is not confirmed anonymised.",
            "Anonymise the data and confirm it in the manifest.")
    if _is_blank(_get(data, "privacy", "method")):
        add("privacy.method", "warning", "privacy.method",
            "Anonymisation method is not described.",
            "Describe the anonymisation method (e.g. face cropping, ID hashing).")
    if _get(data, "privacy", "contains_direct_identifiers") is True:
        add("privacy.direct_identifiers", "error", "privacy.contains_direct_identifiers",
            "Dataset contains direct identifiers.",
            "Remove names, emails, phone numbers and similar direct identifiers.")

    # --- Collection dates -------------------------------------------------
    started_raw = _get(data, "collection", "started_at")
    ended_raw = _get(data, "collection", "ended_at")
    started, ended = _parse_date(started_raw), _parse_date(ended_raw)
    if _is_blank(started_raw) or _is_blank(ended_raw):
        add("collection.dates", "warning", "collection",
            "Collection start/end dates are incomplete.",
            "Record when the data was collected (started_at and ended_at).")
    elif started is None or ended is None:
        add("collection.dates_invalid", "warning", "collection",
            "Collection dates are not valid YYYY-MM-DD dates.",
            "Use ISO dates such as 2024-01-01.")
    elif ended < started:
        add("collection.dates_order", "error", "collection",
            "Collection end date is before the start date.",
            "Correct the collection dates.")
    if _is_blank(_get(data, "collection", "method")):
        add("collection.method", "info", "collection.method",
            "Collection method is not described.",
            "Describe how records were collected.")

    # --- Integrity / checksum --------------------------------------------
    algorithm = _get(data, "integrity", "checksum_algorithm")
    checksum = _get(data, "integrity", "checksum")
    if _is_blank(checksum):
        add("integrity.checksum", "warning", "integrity.checksum",
            "No dataset checksum is recorded.",
            "Record a SHA-256 checksum so copies can be verified.")
    else:
        algo = str(algorithm or "").strip().lower()
        expected = CHECKSUM_LENGTHS.get(algo)
        value = str(checksum).strip().lower()
        if expected is None:
            add("integrity.checksum_algorithm", "warning", "integrity.checksum_algorithm",
                f"Checksum algorithm {algorithm!r} is missing or unsupported.",
                "Use sha256 (preferred), sha512, sha1 or md5.")
        elif len(value) != expected or not re.fullmatch(r"[0-9a-f]+", value):
            add("integrity.checksum_format", "error", "integrity.checksum",
                f"Checksum is not a valid {algo} hex digest ({expected} hex characters).",
                "Recompute the checksum from the actual dataset archive.")

    # --- Labels & class balance ------------------------------------------
    if _is_blank(_get(data, "labels", "field")):
        add("labels.field", "error", "labels.field",
            "Label field is not named.",
            "Name the field that holds the label for each record.")
    classes = _get(data, "labels", "classes")
    if not isinstance(classes, list) or len(classes) < 2:
        add("labels.classes", "error", "labels.classes",
            "Fewer than two label classes are documented.",
            "List every label class with its record count.")
    else:
        counts: list[tuple[str, float]] = []
        for entry in classes:
            if isinstance(entry, dict) and isinstance(entry.get("count"), (int, float)):
                counts.append((str(entry.get("name", "?")), float(entry["count"])))
        if len(counts) != len(classes):
            add("labels.counts", "warning", "labels.classes",
                "Some label classes have no record count.",
                "Give a count for every class.")
        elif counts:
            total = sum(c for _, c in counts)
            smallest = min(counts, key=lambda kv: kv[1])
            largest = max(counts, key=lambda kv: kv[1])
            if smallest[1] <= 0:
                add("labels.empty_class", "error", "labels.classes",
                    f"Class {smallest[0]!r} has zero records.",
                    "Remove empty classes or collect records for them.")
            elif total > 0:
                ratio = largest[1] / smallest[1]
                if ratio >= 5:
                    add("labels.imbalance_severe", "error", "labels.classes",
                        f"Severe class imbalance: largest/smallest ratio is {ratio:.1f}:1 "
                        f"({largest[0]}={int(largest[1])}, {smallest[0]}={int(smallest[1])}).",
                        "Collect more minority-class data or use class weighting and report per-class metrics.")
                elif ratio >= 3:
                    add("labels.imbalance", "warning", "labels.classes",
                        f"Class imbalance: largest/smallest ratio is {ratio:.1f}:1 "
                        f"({largest[0]}={int(largest[1])}, {smallest[0]}={int(smallest[1])}).",
                        "Consider class weighting and per-class evaluation.")
                share = smallest[1] / total
                if share < 0.05:
                    add("labels.minority_share", "warning", "labels.classes",
                        f"Smallest class {smallest[0]!r} is only {share:.1%} of records.",
                        "Check the minority class is large enough to evaluate reliably.")
    if _is_blank(_get(data, "labels", "labelling_protocol")):
        add("labels.protocol", "warning", "labels.labelling_protocol",
            "Labelling protocol is not described.",
            "Describe who labelled the data and how disagreements were resolved.")

    # --- Subjects ---------------------------------------------------------
    if _is_blank(_get(data, "subjects", "id_field")):
        add("subjects.id_field", "error", "subjects.id_field",
            "Subject ID field is not named.",
            "Name the subject ID field so leakage across splits can be checked.")
    subject_count = _get(data, "subjects", "count")
    record_count = _get(data, "subjects", "records")
    if not isinstance(subject_count, (int, float)) or subject_count <= 0:
        add("subjects.count", "warning", "subjects.count",
            "Subject count is missing or invalid.",
            "Record how many distinct subjects the dataset contains.")
    elif isinstance(record_count, (int, float)) and record_count < subject_count:
        add("subjects.records", "warning", "subjects.records",
            "Record count is smaller than subject count.",
            "Check the record and subject counts; records should be >= subjects.")

    # --- Splits & subject leakage ----------------------------------------
    splits = data.get("splits")
    if not isinstance(splits, dict) or not splits:
        add("splits.missing", "warning", "splits",
            "No train/validation/test splits are documented.",
            "Document splits with subject IDs so leakage can be audited.")
    else:
        normalised: dict[str, set[str]] = {}
        for split_name, ids in splits.items():
            key = str(split_name).replace("_subject_ids", "")
            if isinstance(ids, list):
                normalised[key] = {str(i) for i in ids}
                if not ids:
                    add("splits.empty", "warning", f"splits.{split_name}",
                        f"Split {key!r} is empty.",
                        "Populate or remove the empty split.")
            else:
                add("splits.format", "warning", f"splits.{split_name}",
                    f"Split {key!r} is not a list of subject IDs.",
                    "Provide subject IDs as a JSON list.")
        names = sorted(normalised)
        for i, left in enumerate(names):
            for right in names[i + 1:]:
                overlap = normalised[left] & normalised[right]
                if overlap:
                    sample = ", ".join(sorted(overlap)[:5])
                    add("splits.subject_overlap", "error", "splits",
                        f"Subject leakage: {len(overlap)} subject(s) appear in both "
                        f"{left!r} and {right!r} splits (e.g. {sample}).",
                        "Re-split by subject so no subject appears in more than one split.")

    score = max(0, 100 - sum(f.deduction for f in findings))
    has_errors = any(f.severity == "error" for f in findings)
    readiness = "not_ready" if has_errors else ("ready" if score >= 75 else "conditional")
    return AuditReport(
        dataset=str(name) if not _is_blank(name) else "<unnamed>",
        score=score,
        grade=_grade(score),
        readiness=readiness,
        findings=findings,
    )
