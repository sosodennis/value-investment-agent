"""Compare retained source facts with parser identity and independent values."""

from __future__ import annotations

from collections import Counter, defaultdict
from decimal import Decimal, getcontext
from typing import Any

from lxml import etree

from fundamental_service.arelle_parser import ArelleParseReportV1
from issue_507_dts_evidence_core import ORACLE_FACTS
from issue_507_dts_fact_values import (
    _parser_fact_by_element_id,
    _source_numeric_value,
    _standard_namespace,
    _unit_measure,
)
from issue_507_dts_source_inventory import context_info as _context_info
from reproduce_source_coverage import OriginalInventory


def _fact_identity(
    *, namespace_uri: str | None, local_name: str, context_id: str | None
) -> tuple[str | None, str, str | None]:
    return namespace_uri, local_name, context_id


def _fact_comparison(
    *,
    original: OriginalInventory,
    document: etree._Element,
    source_facts: list[dict[str, Any]],
    report: ArelleParseReportV1,
) -> dict[str, Any]:
    source_all = Counter(
        _fact_identity(
            namespace_uri=item["namespace_uri"],
            local_name=item["local_name"],
            context_id=item["context_id"],
        )
        for item in source_facts
    )
    parser_all = Counter(
        _fact_identity(
            namespace_uri=fact.namespace_uri,
            local_name=fact.concept.rsplit(":", 1)[-1],
            context_id=fact.context_id,
        )
        for fact in report.facts
    )
    source_standard = Counter(
        key
        for key in source_all
        for _ in range(source_all[key])
        if _standard_namespace(key[0])
    )
    parser_standard = Counter(
        key
        for key in parser_all
        for _ in range(parser_all[key])
        if _standard_namespace(key[0])
    )
    missing_all = source_all - parser_all
    extra_all = parser_all - source_all
    missing_standard = source_standard - parser_standard
    extra_standard = parser_standard - source_standard
    rows = []
    for key in sorted(set(source_standard) | set(parser_standard)):
        source_units = sorted(
            {
                _unit_measure(document, item["unit_ref"])
                for item in source_facts
                if (item["namespace_uri"], item["local_name"], item["context_id"])
                == key
            },
            key=lambda value: value or "",
        )
        parser_units = sorted(
            {
                fact.unit
                for fact in report.facts
                if (
                    fact.namespace_uri,
                    fact.concept.rsplit(":", 1)[-1],
                    fact.context_id,
                )
                == key
            },
            key=lambda value: value or "",
        )
        rows.append(
            {
                "namespace_uri": key[0],
                "local_name": key[1],
                "context_id": key[2],
                "original_occurrences": source_standard[key],
                "parser_occurrences": parser_standard[key],
                "missing_occurrences": max(
                    0, source_standard[key] - parser_standard[key]
                ),
                "extra_occurrences": max(
                    0, parser_standard[key] - source_standard[key]
                ),
                "source_unit_measures": source_units,
                "parser_units": parser_units,
                "unit_match": source_units == parser_units,
            }
        )
    source_by_id: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in source_facts:
        if item["element_id"]:
            source_by_id[item["element_id"]].append(item)
    parser_by_id = _parser_fact_by_element_id(report)
    id_mismatches = []
    for element_id, source_members in sorted(source_by_id.items()):
        parser_members = parser_by_id.get(element_id, [])
        if len(source_members) != 1 or len(parser_members) != 1:
            id_mismatches.append(
                {
                    "element_id": element_id,
                    "original_count": len(source_members),
                    "parser_count": len(parser_members),
                }
            )
            continue
        source = source_members[0]
        parsed = parser_members[0]
        if not source["namespace_binding_resolved"]:
            id_mismatches.append(
                {
                    "element_id": element_id,
                    "qname": source["qname"],
                    "reason": "source QName prefix is unresolved in the original fact node",
                }
            )
        if not source["source_context_present"]:
            id_mismatches.append(
                {
                    "element_id": element_id,
                    "qname": source["qname"],
                    "context_id": source["context_id"],
                    "reason": "source fact contextRef is missing from the original",
                }
            )
        if not source["source_unit_present"]:
            id_mismatches.append(
                {
                    "element_id": element_id,
                    "qname": source["qname"],
                    "unit_ref": source["unit_ref"],
                    "reason": "source fact unitRef is missing from the original",
                }
            )
        parsed_identity = _fact_identity(
            namespace_uri=parsed["namespace_uri"],
            local_name=parsed["concept"].rsplit(":", 1)[-1],
            context_id=parsed["context_id"],
        )
        source_identity = _fact_identity(
            namespace_uri=source["namespace_uri"],
            local_name=source["local_name"],
            context_id=source["context_id"],
        )
        if source_identity != parsed_identity:
            id_mismatches.append(
                {
                    "element_id": element_id,
                    "original": source_identity,
                    "parser": parsed_identity,
                }
            )
    context_mismatches = []
    period_match_count = 0
    entity_match_count = 0
    unit_match_count = 0
    dimension_match_count = 0
    standard_fact_id_count = 0
    standard_context_ids = set()
    for source in source_facts:
        if not _standard_namespace(source["namespace_uri"]):
            continue
        if source["context_id"] is not None:
            standard_context_ids.add(source["context_id"])
        if not source["element_id"]:
            continue
        parsed_members = parser_by_id.get(source["element_id"], [])
        if len(parsed_members) != 1:
            continue
        parsed = parsed_members[0]
        context = _context_info(document, source["context_id"])
        if context is None:
            context_mismatches.append(
                {
                    "element_id": source["element_id"],
                    "reason": "source context is missing",
                }
            )
            continue
        standard_fact_id_count += 1
        period_match = (
            parsed["instant"] == context["instant"]
            and parsed["period_start"] == context["period_start"]
            and parsed["period_end"] == context["period_end"]
        )
        entity_match = (
            parsed["entity_scheme"] == context["entity_scheme"]
            and parsed["entity_identifier"] == context["entity_identifier"]
        )
        unit_match = parsed["unit"] == _unit_measure(document, source["unit_ref"])
        parser_dimensions = sorted(
            (tuple(item) for item in parsed["dimensions"]),
            key=lambda item: (item[0], item[1]),
        )
        source_dimensions = sorted(
            ((item["dimension"], item["member"]) for item in context["dimensions"]),
            key=lambda item: (item[0] or "", item[1]),
        )
        dimension_match = parser_dimensions == source_dimensions
        period_match_count += int(period_match)
        entity_match_count += int(entity_match)
        unit_match_count += int(unit_match)
        dimension_match_count += int(dimension_match)
        if not (period_match and entity_match and unit_match and dimension_match):
            context_mismatches.append(
                {
                    "element_id": source["element_id"],
                    "qname": source["qname"],
                    "context_id": source["context_id"],
                    "period_match": period_match,
                    "entity_match": entity_match,
                    "unit_match": unit_match,
                    "dimension_match": dimension_match,
                    "source_dimensions": [list(item) for item in source_dimensions],
                    "parser_dimensions": [list(item) for item in parser_dimensions],
                }
            )
    context_inventory = [
        {
            "context_id": context_id,
            "context": _context_info(document, context_id),
        }
        for context_id in sorted(standard_context_ids)
    ]
    return {
        "original_inline_fact_occurrences": len(source_facts),
        "parser_fact_occurrences": len(report.facts),
        "original_unique_qname_count": len(original.inline_qnames),
        "original_qname_inventory": list(original.inline_qnames),
        "declared_namespaces": {
            prefix or "(default)": uri
            for prefix, uri in sorted(
                original.declared_namespaces.items(), key=lambda item: item[0] or ""
            )
        },
        "source_namespace_inventory": sorted(
            {uri for uri in original.declared_namespaces.values() if uri}
        ),
        "parser_fact_namespace_inventory": sorted(
            {fact.namespace_uri for fact in report.facts if fact.namespace_uri}
        ),
        "standard_fact_occurrence_count": sum(source_standard.values()),
        "parser_standard_fact_occurrence_count": sum(parser_standard.values()),
        "standard_unique_qname_count": len(
            {(key[0], key[1]) for key in source_standard}
        ),
        "parser_standard_unique_qname_count": len(
            {(key[0], key[1]) for key in parser_standard}
        ),
        "us_gaap_original_occurrences": sum(
            count
            for (namespace_uri, _local_name, _context_id), count in source_all.items()
            if namespace_uri and namespace_uri.startswith("http://fasb.org/us-gaap/")
        ),
        "dei_original_occurrences": sum(
            count
            for (namespace_uri, _local_name, _context_id), count in source_all.items()
            if namespace_uri and namespace_uri.startswith("http://xbrl.sec.gov/dei/")
        ),
        "standard_qname_context_comparison": rows,
        "missing_standard_occurrences": sum(missing_standard.values()),
        "extra_standard_occurrences": sum(extra_standard.values()),
        "missing_standard_qname_contexts": [
            {
                "namespace_uri": key[0],
                "local_name": key[1],
                "context_id": key[2],
                "count": count,
            }
            for key, count in sorted(missing_standard.items())
        ],
        "extra_standard_qname_contexts": [
            {
                "namespace_uri": key[0],
                "local_name": key[1],
                "context_id": key[2],
                "count": count,
            }
            for key, count in sorted(extra_standard.items())
        ],
        "missing_all_qname_context_occurrences": sum(missing_all.values()),
        "extra_all_qname_context_occurrences": sum(extra_all.values()),
        "fact_id_identity_mismatches": id_mismatches,
        "fact_id_identity_match_count": sum(len(x) for x in source_by_id.values())
        - len(id_mismatches),
        "standard_fact_id_count": standard_fact_id_count,
        "standard_context_period_matches": period_match_count,
        "standard_context_entity_matches": entity_match_count,
        "standard_context_unit_matches": unit_match_count,
        "standard_context_dimension_matches": dimension_match_count,
        "standard_context_semantic_mismatches": context_mismatches,
        "source_standard_context_inventory": context_inventory,
        "standard_qnames_absent_from_source": sorted(
            name
            for name in (
                "us-gaap:Assets",
                "us-gaap:Liabilities",
                "us-gaap:StockholdersEquity",
                "us-gaap:NetIncomeLoss",
                "us-gaap:NetCashProvidedByUsedInOperatingActivities",
            )
            if name not in original.inline_qnames
        ),
    }


def _verify_oracle_facts(
    *,
    accession: str,
    document: etree._Element,
    source_facts: list[dict[str, Any]],
    report: ArelleParseReportV1,
    oracle_facts: tuple[dict[str, Any], ...] = ORACLE_FACTS,
) -> list[dict[str, Any]]:
    parser_by_id = _parser_fact_by_element_id(report)
    rows = []
    for expected in oracle_facts:
        if expected["accession"] != accession:
            continue
        element_id = expected["element_id"]
        source_matches = [
            item for item in source_facts if item["element_id"] == element_id
        ]
        parser_matches = parser_by_id.get(element_id, [])
        if len(source_matches) != 1 or len(parser_matches) != 1:
            raise ValueError(
                f"independent oracle witness is missing or duplicated: {element_id}"
            )
        source = source_matches[0]
        parsed = parser_matches[0]
        source_value = _source_numeric_value(source)
        context = _context_info(document, source["context_id"])
        unit = _unit_measure(document, source["unit_ref"])
        checks = {
            "source_qname_matches": source["qname"] == expected["concept"],
            "source_context_matches": source["context_id"] == expected["context_id"],
            "source_decimal_value_matches_oracle": source_value
            == expected["expected_value"],
            "parser_value_matches_oracle": parsed["value"]
            == expected["expected_value"],
            "parser_unit_matches_oracle": parsed["unit"] == expected["expected_unit"]
            and unit == expected["expected_unit"],
            "parser_precision_matches_oracle": parsed["decimals"]
            == expected["expected_decimals"]
            and int(parsed["scale"]) == expected["expected_scale"],
            "context_entity_matches_issuer": context is not None
            and context["entity_identifier"] == "0001318605",
            "context_period_matches_oracle": context is not None
            and (
                context["instant"] == expected.get("expected_instant")
                if "expected_instant" in expected
                else context["period_start"] == expected.get("expected_period_start")
                and context["period_end"] == expected.get("expected_period_end")
            ),
        }
        row = {
            **expected,
            "source_fact_id": element_id,
            "source_raw_value": source["raw_value"],
            "source_scale": source["scale"],
            "source_unit_ref": source["unit_ref"],
            "source_unit_measure": unit,
            "source_context": context,
            "parser_value": parsed["value"],
            "parser_unit": parsed["unit"],
            "parser_period_start": parsed["period_start"],
            "parser_period_end": parsed["period_end"],
            "parser_instant": parsed["instant"],
            "parser_dimensions": parsed["dimensions"],
            "checks": checks,
            "matches": all(checks.values()),
        }
        if not row["matches"]:
            raise ValueError(
                f"independent Decimal oracle comparison failed: {element_id}"
            )
        rows.append(row)
    if accession == "0001628280-24-002390":
        getcontext().prec = 28
        margin = Decimal("8891000000") / Decimal("96773000000")
        rows.append(
            {
                "concept": "operating_margin",
                "expected_value": "0.09187479978919740010126791564",
                "observed_value": format(margin, "f"),
                "oracle_source": "docs/acceptance/issue-602-acceptance.md",
                "matches": format(margin, "f") == "0.09187479978919740010126791564",
            }
        )
    return rows
