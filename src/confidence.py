"""Lab 3 routing policy (see docs/confidence-policy.md). Pure: no I/O, no model call.

Checks evidence before the model's own confidence. A route other than `accepted`
never commits state; `confirm` is a draft, not an approval.
"""

import re
from typing import Any, Dict, Union

from pydantic import ValidationError

from src.multimodal import DecisionExtraction

FIELDS = ("project", "database", "framework")
THRESHOLD = 0.6
# Alternatives inside one label, e.g. "Database: MongoDB or PostgreSQL".
_ALTERNATIVES = re.compile(r"\s(?:or|vs\.?)\s|/", re.IGNORECASE)

HARD = ("missing", "no_evidence", "evidence_mismatch")


def _norm(text: str) -> str:
    return " ".join(text.split()).casefold()


def _blank() -> Dict[str, Any]:
    return {"value": None, "evidence": None, "confidence": 0.0}


NOT_APPLICABLE = ("unrelated", "unreadable")


def _rejected(document_type: str) -> Dict[str, Any]:
    return {
        "route": "rejected",
        "reasons": [
            f"This image was recognised as {document_type}, not a project decision "
            "sheet. Upload a sheet listing project, database and framework."
        ],
        "flags": {},
        "fields": {},
    }


def _reason(field: str, flag: str, value: Any) -> str:
    name = field.capitalize()
    return {
        "missing": f"{name}: not found on the image.",
        "no_evidence": f"{name}: we could not find the text this came from.",
        "evidence_mismatch": f"{name}: the value does not match the text it came from.",
        "ambiguous": f"{name}: the image lists more than one option. Which one is it?",
        "low_confidence": f"{name}: we think this is {value}. Check the image?",
    }[flag]


def decide(
    extraction: Union[DecisionExtraction, Dict[str, Any]], today: str = None
) -> Dict[str, Any]:
    """Route one extraction to accepted / confirm / review / rejected."""
    if isinstance(extraction, dict) and extraction.get("document_type") in NOT_APPLICABLE:
        # Rejected creates nothing, so the remaining fields need not be valid.
        return _rejected(extraction["document_type"])
    try:
        if isinstance(extraction, DecisionExtraction):
            data = extraction
        else:
            data = DecisionExtraction.model_validate(extraction)
    except ValidationError as exc:
        return {
            "route": "review",
            "reasons": [
                f"The extraction did not match the schema ({exc.error_count()} problem(s)); "
                "every field needs manual entry."
            ],
            "flags": {f: ["invalid"] for f in FIELDS},
            "fields": {f: _blank() for f in FIELDS},
        }

    if data.document_type in NOT_APPLICABLE:
        return _rejected(data.document_type)

    flags: Dict[str, list] = {}
    fields: Dict[str, Dict[str, Any]] = {}
    for name in FIELDS:
        f = getattr(data, name)
        value = (f.value or "").strip()
        evidence = (f.evidence or "").strip()
        found = []
        if not value:
            found.append("missing")
        if not evidence:
            found.append("no_evidence")
        if value and evidence and _norm(value) not in _norm(evidence):
            found.append("evidence_mismatch")
        if not found:
            if _ALTERNATIVES.search(evidence):
                found.append("ambiguous")
            if f.confidence < THRESHOLD:
                found.append("low_confidence")
        if found:
            flags[name] = found
        if any(flag in HARD for flag in found):
            fields[name] = _blank()  # hard fields are shown empty, never prefilled
        else:
            fields[name] = {"value": value, "evidence": f.evidence, "confidence": f.confidence}

    reasons = [
        _reason(name, flag, fields[name]["value"])
        for name, found in flags.items()
        for flag in found
    ]
    if any(flag in HARD for found in flags.values() for flag in found):
        route = "review"
    elif flags:
        route = "confirm"
    else:
        route = "accepted"
        reasons = ["All fields are present, match their evidence, and are confident enough."]
    return {"route": route, "reasons": reasons, "flags": flags, "fields": fields}
