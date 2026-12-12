from __future__ import annotations

import json
from argparse import Namespace
import sys
from pathlib import Path
from zipfile import ZipFile

import pytest
from lxml import etree

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

from issue_507_dts_fact_values import (
    _compare_standard_fact_values,
    _normalized_source_value,
)
from issue_507_dts_evidence import _stage_filing_package
from issue_507_dts_evidence_core import CASES, _capture_entries, _source_case
from issue_507_dts_source_inventory import context_record
from issue_507_dts_replay import (
    _replay_mode,
    _verify_bundle_manifest,
    _write_bundle_manifest,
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


def test_source_context_preserves_typed_xml_and_descendant_qname_bindings():
    members = []
    for namespace in ("urn:customer:a", "urn:customer:b"):
        context = etree.fromstring(
            (
                '<xbrli:context xmlns:xbrli="http://www.xbrl.org/2003/instance" '
                'xmlns:xbrldi="http://xbrl.org/2006/xbrldi" xmlns:ex="urn:example">'
                '<xbrli:entity><xbrli:identifier scheme="urn:issuer">1</xbrli:identifier>'
                '<xbrli:segment><xbrldi:typedMember dimension="ex:Axis"><ex:Domain>'
                f'<ex:Value xmlns:c="{namespace}">c:Account</ex:Value>'
                "</ex:Domain></xbrldi:typedMember></xbrli:segment></xbrli:entity>"
                "<xbrli:period><xbrli:instant>2023-12-31</xbrli:instant></xbrli:period>"
                "</xbrli:context>"
            ).encode()
        )
        record = context_record(context)
        assert record is not None
        member = record["dimensions"][0]["member"]
        identity = json.loads(member.removeprefix("typed:"))
        assert f'xmlns:c="{namespace}"' in identity["xml"]
        assert ">c:Account</ex:Value>" in identity["xml"]
        members.append(member)
    assert members[0] != members[1]


def test_bundle_manifest_requires_the_independent_caller_pin(tmp_path):
    (tmp_path / "reports").mkdir()
    (tmp_path / "results.json.xz").write_bytes(b"original result")
    (tmp_path / "resource-pins.json.gz").write_bytes(b"original resources")
    report = tmp_path / "reports/0001628280-24-002390.parser-report.json.xz"
    report.write_bytes(b"original strict findings")
    pin = _write_bundle_manifest(tmp_path)
    assert _verify_bundle_manifest(tmp_path, pin) == pin
    for missing_or_wrong_pin in (None, "", "0" * 64):
        with pytest.raises(ValueError, match="caller"):
            _verify_bundle_manifest(tmp_path, missing_or_wrong_pin)

    report.write_bytes(b"altered strict findings")
    with pytest.raises(ValueError, match="evidence bytes"):
        _verify_bundle_manifest(tmp_path, pin)
    (tmp_path / "results.json.xz").write_bytes(b"altered report hash and summary")
    changed_pin = _write_bundle_manifest(tmp_path)
    assert changed_pin != pin
    with pytest.raises(ValueError, match="caller pin"):
        _replay_mode(Namespace(evidence_dir=tmp_path, bundle_manifest_sha256=pin))


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["case_id"])
def test_staged_original_preserves_sec_filename_and_complete_package(case, tmp_path):
    entries, _ = _capture_entries()
    html_entry, _, html_path, archive_path = _source_case(case, entries)
    raw_html = html_path.read_bytes()
    entrypoint = _stage_filing_package(
        archive_path, tmp_path, source_uri=html_entry["uri"], raw_html=raw_html
    )

    assert (
        entrypoint.name
        == {
            "0001628280-24-002390": "tsla-20231231.htm",
            "0001104659-25-042659": "tm252787d2_10ka.htm",
        }[case["accession"]]
    )
    assert entrypoint.read_bytes() == raw_html
    with ZipFile(archive_path) as archive:
        for member in archive.infolist():
            if not member.is_dir() and member.filename != entrypoint.name:
                assert (tmp_path / member.filename).read_bytes() == archive.read(member)
