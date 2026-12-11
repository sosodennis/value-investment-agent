from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, TypedDict, cast
import xml.etree.ElementTree as ET

HTML_NS = "http://www.w3.org/1999/xhtml"
IX_NS = "http://www.xbrl.org/2013/inlineXBRL"
XBRLI_NS = "http://www.xbrl.org/2003/instance"
XBRLDI_NS = "http://xbrl.org/2006/xbrldi"
LINK_NS = "http://www.xbrl.org/2003/linkbase"
XLINK_NS = "http://www.w3.org/1999/xlink"
XSD_NS = "http://www.w3.org/2001/XMLSchema"
PRES = "http://www.xbrl.org/2003/arcrole/parent-child"


class InlineSemantics(TypedDict):
    tables: int
    numeric_facts: list[tuple[Any, ...]]
    nonnumeric_facts: list[tuple[Any, ...]]
    contexts: dict[str, bytes]


def q(ns: str, name: str) -> str:
    return f"{{{ns}}}{name}"


def file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalized(e: ET.Element) -> str:
    return " ".join(" ".join(e.itertext()).split())


def inline_semantics(path: Path) -> InlineSemantics:
    source: Any = ET.parse(path).getroot()
    parents: dict[Any, Any] = {child: item for item in source.iter() for child in item}
    tables: list[Any] = list(source.iter(q(HTML_NS, "table")))
    table_ids: dict[Any, int] = {table: index for index, table in enumerate(tables)}

    def ancestors(item: ET.Element):
        while item in parents:
            item = parents[item]
            yield item

    facts: list[tuple[Any, ...]] = []
    for item in source.iter(q(IX_NS, "nonFraction")):
        table = next(
            (node for node in ancestors(item) if node.tag == q(HTML_NS, "table")), None
        )
        row = next(
            (node for node in ancestors(item) if node.tag == q(HTML_NS, "tr")), None
        )
        facts.append(
            (
                item.get("id"),
                item.get("name"),
                item.get("contextRef"),
                item.get("unitRef"),
                item.get("scale"),
                item.get("sign"),
                item.get("decimals"),
                item.get("precision"),
                table_ids.get(table),
                normalized(row) if row is not None else None,
            )
        )
    nonnumeric = [
        (
            item.get("id"),
            item.get("name"),
            item.get("contextRef"),
            item.get("continuedAt"),
            normalized(item),
        )
        for item in source.iter(q(IX_NS, "nonNumeric"))
    ]
    contexts: dict[str, bytes] = {}
    for item in source.iter(q(XBRLI_NS, "context")):
        identifier = item.get("id")
        if identifier is not None:
            contexts[identifier] = ET.tostring(item)
    return {
        "tables": len(tables),
        "numeric_facts": facts,
        "nonnumeric_facts": nonnumeric,
        "contexts": contexts,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build a source-only inventory of annual statement anchor occurrences."
    )
    parser.add_argument("--html", type=Path, required=True)
    parser.add_argument("--package-directory", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--us-gaap-schema", type=Path, required=True)
    parser.add_argument("--us-gaap-documentation", type=Path, required=True)
    parser.add_argument("--primary-document", required=True)
    parser.add_argument("--issuer", required=True)
    parser.add_argument("--cik", required=True)
    parser.add_argument("--accession", required=True)
    parser.add_argument("--form", required=True)
    parser.add_argument("--period-start", required=True)
    parser.add_argument("--period-end", required=True)
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--expected-html-sha256")
    parser.add_argument("--expected-archive-sha256")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    original = args.html
    package = args.package_directory
    schema_path = args.us_gaap_schema
    documentation_path = args.us_gaap_documentation
    if args.expected_html_sha256 and file_sha(original) != args.expected_html_sha256:
        parser.error("HTML SHA-256 differs from --expected-html-sha256")
    if (
        args.expected_archive_sha256
        and file_sha(args.archive) != args.expected_archive_sha256
    ):
        parser.error("archive SHA-256 differs from --expected-archive-sha256")
    if not (package / args.primary_document).is_file():
        parser.error("package directory lacks --primary-document")

    ns: dict[str, str] = {}
    for _, pair_value in ET.iterparse(original, events=["start-ns"]):
        prefix, uri = cast(tuple[str | None, str | None], pair_value)
        if prefix is not None and uri is not None:
            ns[prefix] = uri

    def expand(name: str | None) -> str | None:
        if name is None:
            return None
        prefix, local_name = name.split(":", 1)
        return "{" + ns[prefix] + "}" + local_name

    root: Any = ET.parse(original).getroot()
    parent: dict[Any, Any] = {child: item for item in root.iter() for child in item}

    def ancestors(item: ET.Element):
        while item in parent:
            item = parent[item]
            yield item

    tables: list[Any] = list(root.iter(q(HTML_NS, "table")))
    table_index: dict[Any, int] = {table: i for i, table in enumerate(tables)}
    elements_by_id: dict[str, list[Any]] = defaultdict(list)
    for item in root.iter():
        element_id = item.get("id")
        if element_id is not None:
            elements_by_id[element_id].append(item)

    contexts: dict[str, dict[str, Any]] = {}
    for context in root.iter(q(XBRLI_NS, "context")):
        identifier = context.find(".//" + q(XBRLI_NS, "identifier"))
        period = context.find(q(XBRLI_NS, "period"))
        context_id = context.get("id")
        if identifier is None or period is None or context_id is None:
            raise ValueError("source context lacks its entity, period, or ID")
        dimensions: list[dict[str, Any]] = []
        for item in context.iter():
            if item.tag in {
                q(XBRLDI_NS, "explicitMember"),
                q(XBRLDI_NS, "typedMember"),
            }:
                dimensions.append(
                    {
                        "axis": item.get("dimension"),
                        "expanded_axis": expand(item.get("dimension")),
                        "member": item.text,
                        "expanded_member": expand(item.text)
                        if item.tag == q(XBRLDI_NS, "explicitMember")
                        else None,
                        "xml_sha256": hashlib.sha256(ET.tostring(item)).hexdigest(),
                    }
                )
        contexts[context_id] = {
            "id": context_id,
            "entity": identifier.text,
            "scheme": identifier.get("scheme"),
            "period": {x.tag.split("}")[-1]: x.text for x in period},
            "dimensions": dimensions,
            "xml_sha256": hashlib.sha256(ET.tostring(context)).hexdigest(),
        }

    units: dict[str, list[str | None]] = {}
    for item in root.iter(q(XBRLI_NS, "unit")):
        unit_id = item.get("id")
        if unit_id is None:
            raise ValueError("source unit lacks its ID")
        units[unit_id] = [
            expand(measure.text) for measure in item.iter(q(XBRLI_NS, "measure"))
        ]

    chains: list[dict[str, Any]] = []
    owners_for_element: dict[Any, list[dict[str, Any]]] = defaultdict(list)
    chain_errors: list[dict[str, Any]] = []
    for fact in root.iter(q(IX_NS, "nonNumeric")):
        fragments: list[Any] = [fact]
        seen: set[str] = set()
        item = fact
        while item.get("continuedAt"):
            target_id = item.get("continuedAt")
            matches = elements_by_id.get(target_id, [])
            if (
                target_id in seen
                or len(matches) != 1
                or matches[0].tag != q(IX_NS, "continuation")
            ):
                chain_errors.append(
                    {
                        "fact_id": fact.get("id"),
                        "target": target_id,
                        "matches": len(matches),
                    }
                )
                break
            seen.add(target_id)
            item = matches[0]
            fragments.append(item)
        owner = {
            "fact_id": fact.get("id"),
            "concept": fact.get("name"),
            "expanded_concept": expand(fact.get("name")),
            "context_ref": fact.get("contextRef"),
            "fragments": [fragment.get("id") for fragment in fragments],
            "continued_at": fact.get("continuedAt"),
        }
        chains.append(owner)
        for fragment in fragments:
            for item in fragment.iter():
                owners_for_element[item].append(owner)

    numeric: list[dict[str, Any]] = []
    for index, fact in enumerate(root.iter(q(IX_NS, "nonFraction"))):
        table = next((x for x in ancestors(fact) if x.tag == q(HTML_NS, "table")), None)
        row = next((x for x in ancestors(fact) if x.tag == q(HTML_NS, "tr")), None)
        context_ref = fact.get("contextRef")
        if context_ref is None or context_ref not in contexts:
            raise ValueError("numeric fact references a missing context")
        context = contexts[context_ref]
        raw_text = normalized(fact)
        try:
            value = Decimal(raw_text.replace(",", "").replace("−", "-"))
            value *= Decimal(10) ** int(fact.get("scale", "0"))
            if fact.get("sign") == "-":
                value *= -1
            canonical_decimal = str(value)
        except (InvalidOperation, ValueError):
            canonical_decimal = None
        numeric.append(
            {
                "occurrence_index": index,
                "fact_id": fact.get("id"),
                "concept": fact.get("name"),
                "expanded_concept": expand(fact.get("name")),
                "context_ref": fact.get("contextRef"),
                "context": context,
                "unit_ref": fact.get("unitRef"),
                "unit_expanded": units.get(fact.get("unitRef")),
                "raw_text": raw_text,
                "canonical_decimal": canonical_decimal,
                "scale": fact.get("scale"),
                "sign": fact.get("sign"),
                "decimals": fact.get("decimals"),
                "precision": fact.get("precision"),
                "format": fact.get("format"),
                "hidden": any(
                    item.tag == q(IX_NS, "hidden")
                    or item.get("hidden") is not None
                    or "display:none" in "".join(item.get("style", "").lower().split())
                    or "visibility:hidden"
                    in "".join(item.get("style", "").lower().split())
                    for item in (fact, *ancestors(fact))
                ),
                "table_index_zero_based": table_index.get(table),
                "row_index_within_table": next(
                    (
                        ri
                        for ri, tr in enumerate(
                            item
                            for item in table.iter(q(HTML_NS, "tr"))
                            if next(
                                (
                                    p
                                    for p in ancestors(item)
                                    if p.tag == q(HTML_NS, "table")
                                ),
                                None,
                            )
                            is table
                        )
                        if tr is row
                    ),
                    None,
                )
                if table is not None
                else None,
                "row_text": normalized(row) if row is not None else None,
                "physical_textblock_ancestors": [
                    {
                        "id": item.get("id"),
                        "name": item.get("name"),
                        "continuedAt": item.get("continuedAt"),
                    }
                    for item in ancestors(fact)
                    if item.tag in {q(IX_NS, "nonNumeric"), q(IX_NS, "continuation")}
                ],
                "logical_textblock_owners": owners_for_element.get(fact, []),
                "fact_xml_sha256": hashlib.sha256(ET.tostring(fact)).hexdigest(),
            }
        )

    roles: list[dict[str, Any]] = []
    concepts: list[dict[str, Any]] = []
    relationships: list[dict[str, Any]] = []
    linkbase_files = sorted(package.glob("*.xml")) + sorted(package.glob("*.xsd"))
    for path in linkbase_files:
        doc = ET.parse(path).getroot()
        for role in doc.iter(q(LINK_NS, "roleType")):
            roles.append(
                {
                    "role_uri": role.get("roleURI"),
                    "definitions": [
                        normalized(item)
                        for item in role.findall(q(LINK_NS, "definition"))
                    ],
                    "source": path.name,
                }
            )
        for item in doc.iter(q(XSD_NS, "element")):
            concepts.append({"attributes": dict(item.attrib), "source": path.name})
        for link in doc:
            if link.get(q(XLINK_NS, "type")) != "extended":
                continue
            locators = {
                item.get(q(XLINK_NS, "label")): item.get(q(XLINK_NS, "href"), "").split(
                    "#"
                )[-1]
                for item in link
                if item.tag == q(LINK_NS, "loc")
            }
            for arc in link:
                if arc.get(q(XLINK_NS, "type")) != "arc":
                    continue
                relationships.append(
                    {
                        "role_uri": link.get(q(XLINK_NS, "role")),
                        "arcrole": arc.get(q(XLINK_NS, "arcrole")),
                        "from": locators.get(arc.get(q(XLINK_NS, "from"))),
                        "to": locators.get(arc.get(q(XLINK_NS, "to"))),
                        "attributes": dict(arc.attrib),
                        "source": path.name,
                    }
                )

    target_period = {"startDate": args.period_start, "endDate": args.period_end}
    anchor_names = {"us-gaap:OperatingIncomeLoss", "us-gaap:NetIncomeLoss"}
    anchor_occurrences = [
        fact
        for fact in numeric
        if fact["concept"] in anchor_names
        and fact["context"]["period"] == target_period
    ]
    table_candidates: list[dict[str, Any]] = []
    for index in sorted(
        {
            fact["table_index_zero_based"]
            for fact in anchor_occurrences
            if fact["table_index_zero_based"] is not None
        }
    ):
        candidates = [
            fact
            for fact in anchor_occurrences
            if fact["table_index_zero_based"] == index
        ]
        table = tables[index]
        names = {fact["concept"] for fact in candidates}
        table_candidates.append(
            {
                "table_index_zero_based": index,
                "has_both_anchors": anchor_names <= names,
                "all_current_annual_anchor_occurrences": candidates,
                "text_prefix": normalized(table)[:1200],
            }
        )

    selected_roles = {
        "IncomeStatementAbstract",
        "StatementLineItems",
        "StatementTable",
        "SegmentReportingAbstract",
        "ScheduleOfSegmentReportingInformationBySegmentTextBlock",
        "SegmentReportingDisclosureTextBlock",
    }
    relevant_edges = [
        edge
        for edge in relationships
        if any(
            token in (edge.get("from") or "") + " " + (edge.get("to") or "")
            for token in selected_roles
        )
    ]
    relevant_concepts = [
        item
        for item in concepts
        if any(token in item["attributes"].get("name", "") for token in selected_roles)
    ]
    package_html = package / args.primary_document
    package_html_semantics = inline_semantics(package_html)
    retained_html_semantics = inline_semantics(original)
    standard_xsd = ET.parse(schema_path).getroot()
    standard_names = {
        "IncomeStatementAbstract",
        "SegmentReportingAbstract",
        "OperatingIncomeLoss",
        "NetIncomeLoss",
        "SegmentReportingDisclosureTextBlock",
        "ScheduleOfSegmentReportingInformationBySegmentTextBlock",
    }
    official_standard_concepts = [
        {
            "name": item.get("name"),
            "type": item.get("type"),
            "abstract": item.get("abstract"),
            "period_type": item.get(q(XBRLI_NS, "periodType")),
            "balance": item.get(q(XBRLI_NS, "balance")),
            "source_schema_sha256": file_sha(schema_path),
        }
        for item in standard_xsd.iter(q(XSD_NS, "element"))
        if item.get("name") in standard_names
    ]
    report: dict[str, Any] = {
        "schema": "issue632.netflix-fy2024-independent-original-source-inventory.v1",
        "source_html": {
            "issuer": args.issuer,
            "cik": args.cik,
            "accession": args.accession,
            "form": args.form,
            "period": target_period,
            "path": str(original),
            "url": args.source_url,
            "bytes": original.stat().st_size,
            "sha256": file_sha(original),
        },
        "source_package": {
            "archive_path": str(args.archive),
            "archive_bytes": args.archive.stat().st_size,
            "archive_sha256": file_sha(args.archive),
            "html_member_sha256": file_sha(package_html),
            "html_member_equals_retained_primary_html": package_html.read_bytes()
            == original.read_bytes(),
            "html_member_inline_semantics_equal_by_source_identity": {
                "physical_tables": package_html_semantics["tables"]
                == retained_html_semantics["tables"],
                "numeric_occurrences": package_html_semantics["numeric_facts"]
                == retained_html_semantics["numeric_facts"],
                "nonnumeric_textblock_facts_and_continuations": package_html_semantics[
                    "nonnumeric_facts"
                ]
                == retained_html_semantics["nonnumeric_facts"],
                "context_xml": package_html_semantics["contexts"]
                == retained_html_semantics["contexts"],
                "counts": {
                    "archive_member": {
                        "tables": package_html_semantics["tables"],
                        "numeric_facts": len(package_html_semantics["numeric_facts"]),
                        "nonnumeric_facts": len(
                            package_html_semantics["nonnumeric_facts"]
                        ),
                        "contexts": len(package_html_semantics["contexts"]),
                    },
                    "retained_original": {
                        "tables": retained_html_semantics["tables"],
                        "numeric_facts": len(retained_html_semantics["numeric_facts"]),
                        "nonnumeric_facts": len(
                            retained_html_semantics["nonnumeric_facts"]
                        ),
                        "contexts": len(retained_html_semantics["contexts"]),
                    },
                },
            },
            "members": [
                {
                    "name": path.name,
                    "bytes": path.stat().st_size,
                    "sha256": file_sha(path),
                }
                for path in sorted(package.iterdir())
                if path.is_file()
            ],
        },
        "namespaces": ns,
        "counts": {
            "physical_tables": len(tables),
            "inline_numeric_occurrences": len(numeric),
            "contexts": len(contexts),
            "logical_textblock_facts": len(chains),
            "continuation_elements": len(list(root.iter(q(IX_NS, "continuation")))),
            "all_linkbase_relationships": len(relationships),
            "role_types": len(roles),
            "candidate_anchor_occurrences": len(anchor_occurrences),
            "tables_with_current_period_anchors": len(table_candidates),
            "tables_with_both_anchor_concepts": sum(
                item["has_both_anchors"] for item in table_candidates
            ),
            "continuation_chain_errors": len(chain_errors),
        },
        "anchor_occurrences": anchor_occurrences,
        "table_candidates": table_candidates,
        "source_owner_roles_and_arcs": relevant_edges,
        "source_owner_concepts": relevant_concepts,
        "official_standard_concepts": official_standard_concepts,
        "official_taxonomy_resources": {
            "schema": {
                "path": str(schema_path),
                "bytes": schema_path.stat().st_size,
                "sha256": file_sha(schema_path),
            },
            "documentation": {
                "path": str(documentation_path),
                "bytes": documentation_path.stat().st_size,
                "sha256": file_sha(documentation_path),
            },
        },
        "logical_textblock_chains": chains,
        "chain_errors": chain_errors,
        "roles": roles,
        "relationships": relationships,
        "concepts": concepts,
    }
    dest = args.output
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    summary: dict[str, Any] = {
        "counts": report["counts"],
        "anchor_occurrences": [
            {
                "id": item["fact_id"],
                "concept": item["concept"],
                "context": item["context_ref"],
                "unit": item["unit_expanded"],
                "value": item["canonical_decimal"],
                "decimals": item["decimals"],
                "hidden": item["hidden"],
                "table": item["table_index_zero_based"],
                "owners": item["logical_textblock_owners"],
            }
            for item in anchor_occurrences
        ],
        "candidate_tables": [
            {
                "index": item["table_index_zero_based"],
                "both": item["has_both_anchors"],
                "text": item["text_prefix"][:180],
            }
            for item in table_candidates
        ],
        "output": str(dest),
        "output_sha256": file_sha(dest),
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
