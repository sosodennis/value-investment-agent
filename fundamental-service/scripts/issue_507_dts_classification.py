"""Classify issue #507 parser coverage and its first unproven judgment."""

from __future__ import annotations

from typing import Any


def parser_coverage_status(comparison: dict[str, Any], values: dict[str, Any]) -> str:
    partial = (
        comparison["missing_all_qname_context_occurrences"]
        or comparison["extra_all_qname_context_occurrences"]
        or comparison["missing_standard_occurrences"]
        or comparison["extra_standard_occurrences"]
        or comparison["fact_id_identity_mismatches"]
        or comparison["standard_context_semantic_mismatches"]
        or values.get("value_mismatches")
        or values.get("value_comparison_unsupported", 0)
        or values.get("parser_fact_not_unique", 0)
        or any(
            not item["unit_match"]
            for item in comparison["standard_qname_context_comparison"]
        )
    )
    return "partial" if partial else "all_retained_inline_fact_qname_contexts_read"


def first_unproven_judgment(
    *,
    comparison: dict[str, Any],
    values: dict[str, Any],
    validation: dict[str, Any] | None = None,
    refusal_code: str | None = None,
) -> dict[str, Any]:
    if refusal_code is not None:
        return {"stage": "parser", "reason_codes": [refusal_code]}

    if parser_coverage_status(comparison, values) == "partial":
        reasons = []
        if comparison["standard_context_semantic_mismatches"]:
            reasons.append("STANDARD_CONTEXT_SEMANTIC_MISMATCH")
        if values.get("value_comparison_unsupported", 0):
            reasons.append("STANDARD_VALUE_TRANSFORM_UNSUPPORTED")
        if values.get("parser_fact_not_unique", 0):
            reasons.append("PARSER_FACT_NOT_UNIQUE")
        if comparison["missing_standard_occurrences"]:
            reasons.append("STANDARD_FACT_OCCURRENCE_MISSING")
        if comparison["extra_standard_occurrences"]:
            reasons.append("STANDARD_FACT_OCCURRENCE_EXTRA")
        if values.get("value_mismatches"):
            reasons.append("STANDARD_VALUE_MISMATCH")
        if comparison["missing_all_qname_context_occurrences"]:
            reasons.append("QNAME_CONTEXT_OCCURRENCE_MISSING")
        if comparison["extra_all_qname_context_occurrences"]:
            reasons.append("QNAME_CONTEXT_OCCURRENCE_EXTRA")
        if comparison["fact_id_identity_mismatches"]:
            reasons.append("FACT_IDENTITY_MISMATCH")
        if any(
            not item["unit_match"]
            for item in comparison["standard_qname_context_comparison"]
        ):
            reasons.append("STANDARD_UNIT_MISMATCH")
        return {"stage": "parser_coverage", "reason_codes": reasons}

    if validation is None:
        raise ValueError("validation evidence is required after parser coverage")
    reasons = sorted(validation["blocking_finding_codes_after_applicability"])
    gate = validation["qualification_gate"]
    if gate["status"] != "pass":
        reasons.append(gate["refusal_code"])
    return {"stage": "efm_dqc", "reason_codes": reasons}


__all__ = ["parser_coverage_status", "first_unproven_judgment"]
