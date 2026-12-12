from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

from issue_507_dts_fact_values import (
    _compare_standard_fact_values,
    _normalized_source_value,
)


def source_fact(raw_value: str, transform: str | None) -> dict[str, object]:
    return {
        "element_type": "nonFraction"
        if transform and "dur" in transform
        else "nonNumeric",
        "raw_value": raw_value,
        "format": transform,
        "scale": None,
        "sign": None,
    }


def test_unitless_dei_date_transform_matches_parser_value():
    assert _normalized_source_value(
        source_fact("December 31, 2024", "ixt:date-monthname-day-year-en")
    ) == ("2024-12-31", "date")


def test_standard_value_comparison_checks_unitless_dei_fact():
    source = {
        **source_fact("December 31, 2024", "ixt:date-monthname-day-year-en"),
        "namespace_uri": "http://xbrl.sec.gov/dei/2023",
        "element_id": "dei-date",
        "qname": "dei:DocumentPeriodEndDate",
        "context_id": "c-1",
        "unit_ref": None,
    }

    comparison = _compare_standard_fact_values(
        source_facts=[source],
        parser_facts_by_element_id={
            "dei-date": [{"value": "2024-12-31"}],
        },
    )

    assert comparison["source_standard_fact_occurrences"] == 1
    assert comparison["source_standard_unitless_fact_occurrences"] == 1
    assert comparison["value_comparison_checked"] == 1
    assert comparison["value_matches"] == 1
    assert comparison["value_mismatches"] == []
    assert comparison["unsupported_value_facts"] == []


def test_sec_duration_transforms_match_parser_iso_duration_values():
    assert _normalized_source_value(source_fact("298", "ixt-sec:durday")) == (
        "P298D",
        "duration",
    )
    assert _normalized_source_value(source_fact("12", "ixt-sec:durmonth")) == (
        "P12M",
        "duration",
    )
    assert _normalized_source_value(source_fact("4.31", "ixt-sec:duryear")) == (
        "P4Y3M21D",
        "duration",
    )
    assert _normalized_source_value(
        source_fact("four years", "ixt-sec:durwordsen")
    ) == (
        "P4Y",
        "duration",
    )
    assert _normalized_source_value(source_fact("10-year", "ixt-sec:durwordsen")) == (
        "P10Y",
        "duration",
    )


def test_unknown_non_numeric_transform_is_explicitly_unsupported():
    assert _normalized_source_value(
        source_fact("an unhandled value", "ixt-sec:future-transform")
    ) == (None, "unsupported_transform:ixt-sec:future-transform")
