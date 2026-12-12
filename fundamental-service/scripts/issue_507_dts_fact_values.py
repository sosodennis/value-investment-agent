"""Source-to-parser value and fact-identity comparisons for issue #507."""

from __future__ import annotations

import re
import hashlib
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

import isodate
from lxml import etree

from fundamental_service.arelle_parser import ArelleParseReportV1
from fundamental_service.serialization import sha256_digest
from issue_507_dts_source_inventory import (
    XBRLI_NAMESPACE,
    context_info as _context_info,
)

STANDARD_NAMESPACE_PREFIXES = ("http://fasb.org/", "http://xbrl.sec.gov/")

_NUMBER_WORDS = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}


def _duration_value(raw_value: str, format_name: str) -> tuple[str | None, str]:
    def duration(value: str) -> tuple[str, str]:
        parsed = isodate.parse_duration(value)
        return isodate.duration_isoformat(parsed), "duration"

    if format_name == "ixt-sec:durday":
        try:
            value = Decimal(raw_value.replace(",", "").strip())
        except InvalidOperation:
            return None, "unsupported_duration_day"
        if value < 0 or value != value.to_integral_value():
            return None, "unsupported_duration_day"
        return duration(f"P{int(value)}D")
    if format_name == "ixt-sec:durmonth":
        try:
            value = Decimal(raw_value.replace(",", "").strip())
        except InvalidOperation:
            return None, "unsupported_duration_month"
        if value < 0 or value != value.to_integral_value():
            return None, "unsupported_duration_month"
        return duration(f"P{int(value)}M")
    if format_name == "ixt-sec:duryear":
        try:
            value = Decimal(raw_value.replace(",", "").strip())
        except InvalidOperation:
            return None, "unsupported_duration_year"
        if value < 0:
            return None, "unsupported_duration_year"
        years = int(value)
        remaining_days = int((value - years) * Decimal(360))
        months, days = divmod(remaining_days, 30)
        parts = []
        if years:
            parts.append(f"{years}Y")
        if months:
            parts.append(f"{months}M")
        if days:
            parts.append(f"{days}D")
        return duration("P" + "".join(parts or ["0D"]))
    if format_name == "ixt-sec:durwordsen":
        text = raw_value.strip().lower().replace("-", " ")
        matches = re.findall(r"([a-z]+|\d+)\s+(years?|months?|days?)", text)
        if (
            not matches
            or " ".join(f"{number} {unit}" for number, unit in matches) != text
        ):
            return None, "unsupported_duration_words"
        totals = {"year": 0, "month": 0, "day": 0}
        for number, unit_text in matches:
            amount: int | None
            if number.isdecimal():
                amount = int(number)
            else:
                amount = _NUMBER_WORDS.get(number)
            if amount is None:
                return None, "unsupported_duration_words"
            unit = unit_text.rstrip("s")
            totals[unit] += amount
        parts = [
            f"{totals['year']}Y" if totals["year"] else "",
            f"{totals['month']}M" if totals["month"] else "",
            f"{totals['day']}D" if totals["day"] else "",
        ]
        return duration("P" + ("".join(parts) or "0D"))
    return None, "unsupported_duration_format"


def _parser_fact_by_element_id(
    report: ArelleParseReportV1,
) -> dict[str, list[dict[str, Any]]]:
    facts_by_digest = {
        sha256_digest(fact.model_dump(mode="json")): fact.model_dump(mode="json")
        for fact in report.facts
    }
    result: dict[str, list[dict[str, Any]]] = defaultdict(list)
    structure = report.statement_structure
    if structure is None:
        return result
    for occurrence in structure.occurrences:
        if occurrence.element_id:
            fact = facts_by_digest.get(occurrence.fact_digest)
            if fact is not None:
                result[occurrence.element_id].append(fact)
    return result


def _standard_namespace(namespace_uri: str | None) -> bool:
    return bool(namespace_uri and namespace_uri.startswith(STANDARD_NAMESPACE_PREFIXES))


def _source_numeric_value(fact_element: dict[str, Any]) -> str:
    lexical = (
        fact_element["raw_value"]
        .replace("\u00a0", "")
        .replace(",", "")
        .replace(" ", "")
    )
    negative = lexical.startswith("(") and lexical.endswith(")")
    if negative:
        lexical = lexical[1:-1]
    value = Decimal(lexical)
    if negative or fact_element["sign"] == "-":
        value = -value
    scale = int(fact_element["scale"] or 0)
    return format(value * (Decimal(10) ** scale), "f")


def _canonical_decimal(value: str) -> str:
    return format(Decimal(value).normalize(), "f")


def _normalized_source_value(fact: dict[str, Any]) -> tuple[str | None, str]:
    """Normalize only transformations independently covered by this evidence."""
    raw_value = fact["raw_value"]
    format_name = fact["format"]
    if fact["element_type"] == "nonNumeric":
        if (
            fact.get("has_child_elements")
            or fact.get("continued_at")
            or fact.get("local_name", "").endswith("TextBlock")
        ):
            return None, "markup_text_block"
        if format_name in {"ixt:fixed-true", "ixt:booleantrue"}:
            return "true", "boolean_true"
        if format_name in {"ixt:fixed-false", "ixt:booleanfalse"}:
            return "false", "boolean_false"
        if format_name in {"ixt:date-monthname-day-year-en", "ixt:datemonthdayyearen"}:
            for pattern in ("%B %d, %Y", "%B %d %Y"):
                try:
                    return datetime.strptime(
                        raw_value, pattern
                    ).date().isoformat(), "date"
                except ValueError:
                    continue
            return None, "unsupported_date"
        if format_name in {"ixt:date-monthname-day-en", "ixt:datemonthnameen"}:
            try:
                return datetime.strptime(f"2000 {raw_value}", "%Y %B %d").strftime(
                    "--%m-%d"
                ), "month_day"
            except ValueError:
                return None, "unsupported_month_day"
        if format_name == "ixt-sec:stateprovnameen":
            states = {"Delaware": "DE", "Texas": "TX"}
            return states.get(raw_value), "state_code"
        if format_name == "ixt-sec:exchnameen":
            return {"The Nasdaq Global Select Market": "NASDAQ"}.get(
                raw_value
            ), "exchange_code"
        if format_name == "ixt-sec:entityfilercategoryen":
            return " ".join(
                word.capitalize() for word in raw_value.split()
            ), "filer_category"
        if format_name and format_name.startswith("ixt-sec:dur"):
            return _duration_value(raw_value, format_name)
        if format_name is not None:
            return None, f"unsupported_transform:{format_name}"
        return " ".join(raw_value.replace("\u00a0", " ").split()), "text"
    if fact["element_type"] != "nonFraction":
        return None, "unsupported_fact_type"
    if fact["raw_value"] == "":
        return "", "empty_inline_value"
    if format_name == "ixt:fixed-zero":
        return "0", "ixt_fixed_zero"
    if format_name == "ixt-sec:numwordsen":
        value = _NUMBER_WORDS.get(fact["raw_value"].strip().lower())
        return (
            (str(value), "ixt_numwordsen")
            if value is not None
            else (None, "unsupported_numwordsen")
        )
    if format_name and format_name.startswith("ixt-sec:dur"):
        return _duration_value(fact["raw_value"], format_name)
    if format_name in {None, "ixt:num-dot-decimal", "ixt:numdotdecimal"}:
        try:
            return _canonical_decimal(_source_numeric_value(fact)), "decimal"
        except (InvalidOperation, ValueError):
            return None, "unsupported_decimal_lexical_value"
    return None, f"unsupported_transform:{format_name}"


def _standard_value_comparison(
    *, source_facts: list[dict[str, Any]], report: ArelleParseReportV1
) -> dict[str, Any]:
    return _compare_standard_fact_values(
        source_facts=source_facts,
        parser_facts_by_element_id=_parser_fact_by_element_id(report),
    )


def _compare_standard_fact_values(
    *,
    source_facts: list[dict[str, Any]],
    parser_facts_by_element_id: dict[str, list[dict[str, Any]]],
) -> dict[str, Any]:
    counts: Counter[str] = Counter()
    unmatched_formats: Counter[str] = Counter()
    mismatches = []
    unsupported_facts = []
    for source in source_facts:
        if not _standard_namespace(source["namespace_uri"]):
            continue
        counts["source_standard_fact_occurrences"] += 1
        if source["unit_ref"] is not None:
            counts["source_standard_unit_fact_occurrences"] += 1
        else:
            counts["source_standard_unitless_fact_occurrences"] += 1
        parsed = parser_facts_by_element_id.get(source["element_id"], [])
        if len(parsed) != 1:
            counts["parser_fact_not_unique"] += 1
            unmatched_formats["parser_fact_not_unique"] += 1
            unsupported_facts.append(
                {
                    "element_id": source["element_id"],
                    "qname": source["qname"],
                    "context_id": source["context_id"],
                    "reason": "parser_fact_not_unique",
                    "source_raw_value_sha256": hashlib.sha256(
                        source["raw_value"].encode("utf-8")
                    ).hexdigest(),
                }
            )
            continue
        expected, category = _normalized_source_value(source)
        if expected is None:
            counts["value_comparison_unsupported"] += 1
            unmatched_formats[category] += 1
            unsupported_facts.append(
                {
                    "element_id": source["element_id"],
                    "qname": source["qname"],
                    "context_id": source["context_id"],
                    "unit_ref": source["unit_ref"],
                    "source_format": source["format"],
                    "reason": category,
                    "source_raw_value_sha256": hashlib.sha256(
                        source["raw_value"].encode("utf-8")
                    ).hexdigest(),
                }
            )
            continue
        counts["value_comparison_checked"] += 1
        observed = parsed[0]["value"]
        try:
            if category in {"decimal", "ixt_numwordsen"}:
                observed = _canonical_decimal(observed)
            elif category == "duration":
                observed = isodate.duration_isoformat(isodate.parse_duration(observed))
            elif category in {"text", "filer_category"}:
                observed = " ".join(observed.replace("\u00a0", " ").split())
        except (InvalidOperation, TypeError, ValueError, isodate.ISO8601Error):
            observed = f"invalid_parser_{category}:{observed}"
        if observed == expected:
            counts["value_matches"] += 1
        else:
            counts["value_mismatches"] += 1
            mismatches.append(
                {
                    "element_id": source["element_id"],
                    "qname": source["qname"],
                    "context_id": source["context_id"],
                    "source_normalized_value": expected,
                    "parser_value": parsed[0]["value"],
                    "source_format": source["format"],
                }
            )
    classified = (
        counts["parser_fact_not_unique"]
        + counts["value_comparison_unsupported"]
        + counts["value_matches"]
        + counts["value_mismatches"]
    )
    if classified != counts["source_standard_fact_occurrences"]:
        raise ValueError("standard value comparison did not classify every source fact")
    return {
        **counts,
        "unsupported_value_transform_counts": dict(sorted(unmatched_formats.items())),
        "unsupported_value_facts": unsupported_facts,
        "value_mismatches": mismatches,
    }


def _unit_measure(document: etree._Element, unit_ref: str | None) -> str | None:
    if unit_ref is None:
        return None
    unit = next(
        (
            item
            for item in document.iter()
            if item.tag == f"{{{XBRLI_NAMESPACE}}}unit" and item.get("id") == unit_ref
        ),
        None,
    )
    if unit is None:
        return None
    numerator = unit.find(f".//{{{XBRLI_NAMESPACE}}}unitNumerator")
    denominator = unit.find(f".//{{{XBRLI_NAMESPACE}}}unitDenominator")
    sides: tuple[etree._Element, ...]
    if numerator is not None and denominator is not None:
        sides = (numerator, denominator)
    else:
        sides = (unit,)
    measure_sides = [
        "*".join(
            (measure.text or "").strip()
            for measure in side.findall(f"{{{XBRLI_NAMESPACE}}}measure")
        )
        for side in sides
    ]
    return "/".join(value for value in measure_sides if value) or None


__all__ = [
    "_parser_fact_by_element_id",
    "_standard_namespace",
    "_source_numeric_value",
    "_canonical_decimal",
    "_normalized_source_value",
    "_standard_value_comparison",
    "_compare_standard_fact_values",
    "_context_info",
    "_unit_measure",
    "_duration_value",
]
