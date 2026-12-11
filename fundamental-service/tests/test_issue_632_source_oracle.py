"""Keep the independently reviewed #632 source oracle complete and scoped."""

import json
from pathlib import Path


def _record() -> dict[str, object]:
    path = (
        Path(__file__).resolve().parents[2]
        / "docs/acceptance/issue-632-source-oracle.json"
    )
    return json.loads(path.read_text())


def _case(record: dict[str, object], key: str) -> dict[str, object]:
    value = record[key]
    assert isinstance(value, dict)
    return value


def _anchors(case: dict[str, object]) -> list[dict[str, object]]:
    value = case["all_current_annual_operating_and_net_income_occurrences"]
    assert isinstance(value, list)
    return value


def test_netflix_seen_case_retains_both_eligible_tables_and_every_anchor():
    record = _record()
    netflix = _case(record, "netflix_seen_development_case")
    anchors = _anchors(netflix)
    assert netflix["accession"] == "0001065280-25-000044"
    assert netflix["status"] == "seen_development_case_from_issue_625"
    assert netflix["full_source_counts"]["candidate_anchor_occurrences"] == 13
    assert len(anchors) == 13
    assert len({fact["table_index_zero_based"] for fact in anchors}) == 7

    operations = [fact for fact in anchors if fact["table_index_zero_based"] == 32]
    segment_note = [fact for fact in anchors if fact["table_index_zero_based"] == 75]
    assert {fact["concept"] for fact in operations} == {
        "us-gaap:OperatingIncomeLoss",
        "us-gaap:NetIncomeLoss",
    }
    assert {fact["concept"] for fact in segment_note} == {
        "us-gaap:OperatingIncomeLoss",
        "us-gaap:NetIncomeLoss",
    }
    assert all(not fact["hidden"] for fact in (*operations, *segment_note))
    assert all(
        fact["context"]["dimensions"] == [] for fact in (*operations, *segment_note)
    )
    assert all(fact["context_ref"] == "c-1" for fact in (*operations, *segment_note))
    assert all(
        fact["unit_expanded"] == ["{http://www.xbrl.org/2003/iso4217}USD"]
        for fact in (*operations, *segment_note)
    )
    assert all(
        fact["decimals"] == "-3" and fact["sign"] is None
        for fact in (*operations, *segment_note)
    )
    assert all(fact["logical_textblock_owners"] == [] for fact in operations)
    assert all(
        {owner["concept"] for owner in fact["logical_textblock_owners"]}
        == {
            "us-gaap:SegmentReportingDisclosureTextBlock",
            "us-gaap:ScheduleOfSegmentReportingInformationBySegmentTextBlock",
        }
        for fact in segment_note
    )


def test_preregistered_amazon_control_keeps_all_candidate_occurrences():
    record = _record()
    amazon = _case(record, "amazon_preregistered_independent_source_control")
    anchors = _anchors(amazon)
    assert amazon["accession"] == "0001018724-25-000004"
    assert amazon["full_source_counts"]["current_annual_anchor_occurrences"] == 12
    assert len(anchors) == 12
    assert sum(fact["table_index_zero_based"] is None for fact in anchors) == 1
    assert (
        len(
            {
                fact["table_index_zero_based"]
                for fact in anchors
                if fact["table_index_zero_based"] is not None
            }
        )
        == 5
    )

    primary = [fact for fact in anchors if fact["table_index_zero_based"] == 37]
    note = [fact for fact in anchors if fact["table_index_zero_based"] == 68]
    assert {fact["concept"] for fact in primary} == {
        "us-gaap:OperatingIncomeLoss",
        "us-gaap:NetIncomeLoss",
    }
    assert {fact["concept"] for fact in note} == {
        "us-gaap:OperatingIncomeLoss",
        "us-gaap:NetIncomeLoss",
    }
    assert all(fact["logical_textblock_owners"] == [] for fact in primary)
    assert all(fact["logical_textblock_owners"] for fact in note)
    assert "Netflix revenue proof remains outside this issue" in record["limits"][-1]


def test_supported_fasb_taxonomy_editions_declare_standard_text_block_type():
    path = (
        Path(__file__).resolve().parents[2]
        / "docs/acceptance/issue-632-taxonomy-editions.json"
    )
    editions = json.loads(path.read_text())
    schemas = editions["schema_editions"]
    assert [item["year"] for item in schemas] == list(range(2020, 2027))
    expected_concepts = {
        "SegmentReportingDisclosureTextBlock",
        "ScheduleOfSegmentReportingInformationBySegmentTextBlock",
    }
    imported_namespaces = set(editions["standard_type_namespaces"])
    for edition in schemas:
        assert edition["http_status"] == 200
        concepts = edition["segment_textblock_concepts"]
        assert {item["name"] for item in concepts} == expected_concepts
        assert all(
            item["type_qname"].endswith(":textBlockItemType") for item in concepts
        )
        assert all(
            item["namespace"] in imported_namespaces
            for item in edition["official_non_numeric_type_imports"]
        )
    for schema in editions["distinct_imported_dtr_type_schemas"].values():
        assert schema["http_status"] == 200
        assert schema["text_block_type_declarations"]
        assert all(
            item["name"] == "textBlockItemType"
            for item in schema["text_block_type_declarations"]
        )
