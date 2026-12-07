"""Compare installed cash publications with independent original/Decimal answers.

This tool imports no Service selectors, financial policy or projection helpers.
V2 compares retained parser observations from the existing original integrity audit.
An expected missing disclosure is distinct from a required numeric success.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from verify_automatic_admission import EXPECTED_ROWS

OPERAND_ROWS = {
    "opening": "cash_flow_beginning_balance",
    "closing": "cash_flow_ending_balance",
    "reported_change": "net_change_in_cash",
    "reported_fx": "effect_of_exchange_rates_on_cash",
    "operating": "operating_cash_flow",
    "investing": "investing_cash_flow",
    "financing": "financing_cash_flow",
}
OPERANDS = {
    "reported_cash_change": ("opening", "reported_change", "closing"),
    "activities_only": ("operating", "investing", "financing", "reported_change"),
    "activities_with_fx": (
        "operating",
        "investing",
        "financing",
        "reported_fx",
        "reported_change",
    ),
    "cash_rollforward_with_fx": (
        "opening",
        "operating",
        "investing",
        "financing",
        "reported_fx",
        "closing",
    ),
    "opening_cash_composition": (
        "cash_and_equivalents",
        "restricted_current",
        "restricted_noncurrent",
        "reported_total",
    ),
    "closing_cash_composition": (
        "cash_and_equivalents",
        "restricted_current",
        "restricted_noncurrent",
        "reported_total",
    ),
}
COMPONENTS = {
    "cash_and_equivalents": "us-gaap:CashAndCashEquivalentsAtCarryingValue",
    "restricted_current": "us-gaap:RestrictedCashCurrent",
    "restricted_noncurrent": "us-gaap:RestrictedCashNoncurrent",
}


def digest(value: dict) -> str:
    return hashlib.sha256(
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode()
    ).hexdigest()


def instant(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def number(value: object) -> Decimal:
    if not isinstance(value, str):
        raise ValueError("a required amount must be a Decimal string")
    result = Decimal(value)
    if not result.is_finite():
        raise ValueError("a required amount must be finite")
    return result


def compare_observation(observation: dict, expected: dict) -> None:
    exact = {
        "concept": "concept_qname",
        "namespace": "concept_namespace",
        "context_id": "context_id",
        "period_start": "period_start",
        "period_end": "period_end",
        "instant": "instant",
        "unit": "unit",
        "decimals": "decimals",
    }
    if any(
        observation[key] != expected[field] for key, field in exact.items()
    ) or number(observation["value"]) != number(expected["value_usd"]):
        raise ValueError("cash observation source, period, precision or value differs")
    if observation["scope"] != expected["scope"]:
        raise ValueError("intrinsic cash scope differs")
    if not observation["occurrence_digests"] or not observation["source_cells"]:
        raise ValueError("cash observation has no visible source witness")


def compare_fields(proof: dict, cells: dict, expected: dict) -> dict:
    proof_digest = digest(proof)
    observations = {item["observation_digest"]: item for item in proof["observations"]}
    decisions = {item["row_id"]: item for item in proof["rows"]}
    selected = {}
    for role, witness in expected["fields"].items():
        cell, decision = cells[role], decisions[role]
        if witness["status"] == "missing":
            if (
                cell["status"] != "unavailable"
                or cell["missing"]["status"] != "missing"
                or decision["category"] != "missing"
                or decision["selected_observation_digests"]
            ):
                raise ValueError(
                    "an expected missing disclosure was replaced or concealed"
                )
            continue
        if cell["status"] != "reported" or decision["category"] != "selected":
            raise ValueError("required numeric cash input is unavailable: " + role)
        fact, ref = cell["fact"], cell.get("cash_proof_ref")
        if (
            not ref
            or ref["proof_digest"] != proof_digest
            or ref["row_id"] != role
            or ref["observation_digest"] not in decision["selected_observation_digests"]
        ):
            raise ValueError("selected cash input does not join its source proof")
        observation = observations[ref["observation_digest"]]
        compare_observation(observation, witness)
        if (
            cell.get("cash_scope") != witness["scope"]
            or fact["concept"] != witness["concept_qname"]
            or fact["context"]["context_id"] != witness["context_id"]
            or fact["context"]["dimensions"] != witness["dimensions"]
            or fact["context"]["consolidation_scope"] != "consolidated"
        ):
            raise ValueError("selected cash fact has different source meaning")
        if (
            fact["issuer_id"] != expected["issuer_id"]
            or fact["accession_number"] != expected["accession_number"]
            or fact["source"]["content_hash"] != expected["raw_content_hash"]
            or fact["source"]["accession_number"] != expected["accession_number"]
            or fact["unit"] != witness["unit"]
            or number(fact["value"]) != number(witness["value_usd"])
            or fact["period_start"] != witness["period_start"]
            or fact["instant"] != witness["instant"]
            or fact["period_end"] != (witness["period_end"] or witness["instant"])
            or fact["decimals"]
            != (None if witness["decimals"] == "INF" else int(witness["decimals"]))
        ):
            raise ValueError("selected cash fact identity, period or value differs")
        if not any(
            r["role"] == "sec-parser-input-v1"
            and r["content_hash"] == expected["parser_input_hash"]
            for r in cell["mapping_evidence_refs"]
        ):
            raise ValueError("selected cash input lacks its exact parser input")
        selected[role] = cell
    return selected


def compare_checks(
    statement: dict, proof: dict, selected: dict, period_id: str, expected: dict
) -> None:
    proof_digest = digest(proof)
    observations = {item["observation_digest"]: item for item in proof["observations"]}
    checks = [
        c
        for c in statement["reconciliations"]
        if c["statement"] == "cash_flow" and c["period_id"] == period_id
    ]
    relations = {r["check_id"]: r for r in proof["relations"]}
    if (
        len(checks) != 5
        or {c["check_id"] for c in checks} != set(expected["checks"])
        or len(relations) != 5
        or set(relations) != set(expected["checks"])
    ):
        raise ValueError("required cash checks are missing, duplicated or misassigned")
    for check in checks:
        required = expected["checks"][check["check_id"]]
        relation = relations[check["check_id"]]
        if check["status"] != required["status"]:
            raise ValueError("cash relation applicability differs")
        if required["status"] == "unresolved":
            if (
                relation["status"] != "unresolved"
                or check["difference"] is not None
                or check["tolerance"] is not None
                or not check["issue_codes"]
            ):
                raise ValueError("an unresolved cash scope was silently equated")
            continue
        operands = relation.get("operands", {})
        kind = required["kind"]
        if (
            relation["status"] != "supported"
            or operands.get("kind") != kind
            or set(operands) != {"kind", *OPERANDS[kind]}
            or check.get("cash_evidence_digest") != proof_digest
            or not relation["presentation_edge_digests"]
            or not relation["covered_row_digests"]
        ):
            raise ValueError(
                "supported cash relation lacks exact operand/source evidence"
            )
        amounts, bounds, fact_ids = [], [], []
        for key in OPERANDS[kind]:
            obs = observations[operands[key]]
            if key in COMPONENTS:
                matches = [
                    f
                    for f in required["components"]
                    if f["concept_qname"] == COMPONENTS[key]
                ]
                if len(matches) != 1:
                    raise ValueError("required cash composition input is missing")
                compare_observation(obs, matches[0])
            else:
                role = (
                    OPERAND_ROWS[key]
                    if key != "reported_total"
                    else "cash_flow_beginning_balance"
                    if kind == "opening_cash_composition"
                    else "cash_flow_ending_balance"
                )
                if (
                    operands[key]
                    != selected[role]["cash_proof_ref"]["observation_digest"]
                ):
                    raise ValueError(
                        "cash relation operand differs from selected input"
                    )
                fact_ids.append(selected[role]["fact"]["fact_id"])
            amounts.append(number(obs["value"]))
            bounds.append(
                Decimal(0)
                if obs["decimals"] == "INF"
                else Decimal(5).scaleb(-int(obs["decimals"]) - 1)
            )
        residual = sum(amounts[:-1], Decimal(0)) - amounts[-1]
        tolerance = sum(bounds, Decimal(0))
        if (
            len(set(operands[key] for key in OPERANDS[kind])) != len(OPERANDS[kind])
            or check["input_fact_ids"] != fact_ids
            or number(check["difference"]) != residual
            or residual != 0
            or number(check["tolerance"]) != tolerance
            or check["severity"] != "info"
            or check["issue_codes"]
        ):
            raise ValueError(
                "cash check inputs, independent Decimal or precision differs"
            )


def _table_key(source: dict) -> tuple[str, str, str | None]:
    return source["document_name"], source["document_hash"], source["table_path"]


SourceLocation = tuple[str | None, int | None, int | None]


def _source_location(occurrence: dict) -> SourceLocation:
    return occurrence["element_id"], occurrence["table_index"], occurrence["row_index"]


def _expected_locations(witness: dict) -> Counter[SourceLocation]:
    records = witness.get("source_occurrences", ())
    locations = Counter(
        (item["element_id"], item["table_index"], item["row_index"]) for item in records
    )
    if not locations or any(
        not location[0] or count != 1 for location, count in locations.items()
    ):
        raise ValueError("cash continuation oracle requires exact source occurrences")
    return locations


def _compare_placement_paths(proof: dict, structure: dict) -> None:
    children: dict[tuple[str, str], dict[Decimal, str]] = defaultdict(dict)
    edges = {}
    root = proof["source"]["taxonomy_namespace"], "us-gaap:StatementOfCashFlowsAbstract"
    for edge in structure["relationships"]:
        if edge["role_uri"] != proof["role_uri"] or edge["arcrole"] != (
            "http://www.xbrl.org/2003/arcrole/parent-child"
        ):
            continue
        edge_digest = digest(edge)
        parent = edge["from_namespace"], edge["from_concept"]
        order = number(edge["order"])
        if (
            edge["target_role"] is not None
            or order in children[parent]
            or any(
                edge[f"{side}_concept"].startswith("us-gaap:")
                and edge[f"{side}_namespace"] != root[0]
                for side in ("from", "to")
            )
        ):
            raise ValueError("cash continuation presentation network is ambiguous")
        children[parent][order] = edge_digest
        edges[edge_digest] = edge
    seen_paths = defaultdict(set)
    order_paths: list[tuple[Decimal, ...]] = []
    for placement in proof["placements"]:
        node = root
        path: tuple[str, ...] = ()
        orders: list[Decimal] = []
        nodes = {node}
        for edge_digest in placement["presentation_edge_digests"]:
            edge = edges.get(edge_digest)
            if edge is None or node != (edge["from_namespace"], edge["from_concept"]):
                raise ValueError(
                    "cash continuation graph path is absent or disconnected"
                )
            seen_paths[path].add(edge_digest)
            path = (*path, edge_digest)
            orders.append(number(edge["order"]))
            node = edge["to_namespace"], edge["to_concept"]
            if node in nodes:
                raise ValueError("cash continuation graph path contains a cycle")
            nodes.add(node)
        if (
            not path
            or children.get(node)
            or (
                node != (placement["namespace"], placement["concept"])
                or edges[path[-1]]["preferred_label"] != placement["preferred_label"]
            )
        ):
            raise ValueError("cash continuation terminal graph placement differs")
        order_paths.append(tuple(orders))
    if not order_paths or sorted(set(order_paths)) != order_paths:
        raise ValueError(
            "cash continuation graph placement order or multiplicity differs"
        )
    for prefix, branches in seen_paths.items():
        parent = root
        if prefix:
            edge = edges[prefix[-1]]
            parent = edge["to_namespace"], edge["to_concept"]
        if branches != set(children[parent].values()):
            raise ValueError("cash continuation omits a terminal graph placement")


def compare_continuation_source(
    proof: dict, expected: dict, source_report: dict
) -> None:
    from fundamental_service.arelle_parser import ArelleParseReportV1
    from fundamental_service.statement_cash_contracts import StatementCashProvedV2
    from fundamental_service.xbrl_statement_structure import statement_cell_columns

    report = ArelleParseReportV1.model_validate_json(json.dumps(source_report))
    typed_proof = StatementCashProvedV2.model_validate_json(json.dumps(proof))
    structure = source_report.get("statement_structure")
    surface = structure.get("surface_evidence") if structure else None
    source = proof["source"]
    if (
        structure is None
        or surface is None
        or report.statement_structure is None
        or report.statement_structure.surface_evidence is None
        or report.source_content_hash != expected["parser_input_hash"]
        or structure["parser_input_hash"] != expected["parser_input_hash"]
        or surface["parser_input_hash"] != expected["parser_input_hash"]
        or report.replay_digest() != source["parser_report_digest"]
        or digest(structure) != source["structure_digest"]
        or digest(surface) != source["surface_digest"]
    ):
        raise ValueError("cash continuation retained parser report identity differs")

    if [item["table_index"] for item in proof["members"]] != expected.get(
        "continuation_member_indices"
    ) or len({item["document_name"] for item in proof["members"]}) != 1:
        raise ValueError(
            "cash continuation physical members differ from the source oracle"
        )

    occurrences = structure["occurrences"]
    by_table = defaultdict(list)
    by_occurrence_digest = defaultdict(list)
    for ordinal, occurrence in enumerate(occurrences):
        by_table[_table_key(occurrence)].append(ordinal)
        by_occurrence_digest[digest(occurrence)].append(occurrence)
    if sorted(
        {(item["document_name"], item["document_hash"]) for item in occurrences}
    ) != [tuple(item) for item in source["source_documents"]]:
        raise ValueError("cash continuation source document inventory differs")
    facts = {digest(fact): fact for fact in source_report["facts"]}
    rows_by_table = defaultdict(list)
    typed_rows_by_table = defaultdict(list)
    cells = {}
    for row, typed_row in zip(
        surface["rows"], report.statement_structure.surface_evidence.rows, strict=True
    ):
        key = _table_key(row)
        rows_by_table[key].append(row)
        typed_rows_by_table[key].append(typed_row)
        for cell in row["cells"]:
            cells[(*key, row["row_path"], cell["cell_path"])] = cell

    def source_cell(witness: dict) -> dict:
        key = (*_table_key(witness), witness["row_path"], witness["cell_path"])
        cell = cells.get(key)
        if cell is None or digest(cell) != witness["cell_digest"]:
            raise ValueError(
                "cash continuation cell differs from retained parser surface"
            )
        return cell

    columns_by_member = {}
    members = {member["member_digest"]: member for member in proof["members"]}
    for member in proof["members"]:
        key = _table_key(member)
        ordinals = by_table[key]
        if (
            member["occurrence_ordinals"] != ordinals
            or {occurrences[index]["table_index"] for index in ordinals}
            != {member["table_index"]}
            or Counter(member["covered_row_digests"])
            != Counter(digest(row) for row in rows_by_table[key])
        ):
            raise ValueError("cash continuation member source inventory differs")
        columns = statement_cell_columns(tuple(typed_rows_by_table[key]))
        columns_by_member[member["member_digest"]] = columns
        for witnesses in member["header_witnesses"].values():
            for witness in witnesses:
                cell = source_cell(witness)
                if cell["hidden"] or cell["nested_table"]:
                    raise ValueError(
                        "cash continuation member header cell is not visible"
                    )
        annual_cells = member["header_witnesses"]["annual_period_cells"]
        if not any(
            columns[witness["cell_path"]] == member["amount_column"]
            and member["amount_column_end"]
            == columns[witness["cell_path"]] + source_cell(witness)["colspan"]
            for witness in annual_cells
        ):
            raise ValueError("cash continuation annual column differs from its header")

    rows = {(*_table_key(row), row["row_path"]): row for row in surface["rows"]}
    selected_locations: dict[str, Counter[SourceLocation]] = defaultdict(Counter)
    selected_observations = {}
    period_start = source["period_start"]
    period_end = source["period_end"]
    opening = (date.fromisoformat(period_start) - timedelta(days=1)).isoformat()
    balances = {opening: "periodStartLabel", period_end: "periodEndLabel"}
    for placement in proof["placements"]:
        member = members[placement["member_digest"]]
        key = _table_key(member)
        row = rows.get((*key, placement["row_path"]))
        if (
            row is None
            or placement["row_digest"] != digest(row)
            or placement["row_index"] != row["row_index"]
        ):
            raise ValueError(
                "cash continuation placement differs from retained source row"
            )
        for binding in placement["occurrence_bindings"]:
            ordinal = binding["structure_ordinal"]
            witness = binding["source_cell"]
            cell = source_cell(witness)
            if ordinal >= len(occurrences):
                raise ValueError(
                    "cash continuation occurrence is absent from the parser report"
                )
            occurrence = occurrences[ordinal]
            fact = facts.get(occurrence["fact_digest"])
            column = columns_by_member[member["member_digest"]][witness["cell_path"]]
            if (
                _table_key(occurrence) != key
                or occurrence["row_path"] != row["row_path"]
                or occurrence["row_index"] != row["row_index"]
                or occurrence["hidden"]
                or cell["hidden"]
                or cell["nested_table"]
                or not occurrence["element_path"].startswith(cell["cell_path"] + "/")
                or occurrence["fact_digest"] not in cell["fact_digests"]
                or occurrence["fact_digest"] in cell["nil_fact_digests"]
                or binding["occurrence_digest"] != digest(occurrence)
                or binding["fact_digest"] != occurrence["fact_digest"]
                or fact is None
                or occurrence["concept"] != placement["concept"]
                or fact["concept"] != placement["concept"]
                or fact["context_id"] != occurrence["context_id"]
                or fact["namespace_uri"] != placement["namespace"]
                or binding["source_column"] != column
                or column < member["amount_column"]
                or column + cell["colspan"] > member["amount_column_end"]
            ):
                raise ValueError(
                    "cash continuation occurrence or cell binding differs from the source"
                )
            expected_label = balances.get(fact["instant"])
            if (
                not fact["is_numeric"]
                or fact["entity_scheme"] != "http://www.sec.gov/CIK"
                or (fact["entity_identifier"] or "").lstrip("0")
                != expected["issuer_id"].lstrip("0")
                or fact["consolidation_scope"] != "consolidated"
                or fact["dimensions"]
                or fact["unit"] != "iso4217:USD"
                or (
                    fact["instant"] is None
                    and (fact["period_start"], fact["period_end"])
                    != (period_start, period_end)
                )
                or (
                    fact["instant"] is not None
                    and (
                        expected_label is None
                        or placement["preferred_label"]
                        != "http://www.xbrl.org/2003/role/" + expected_label
                    )
                )
            ):
                raise ValueError(
                    "cash continuation placement fact has different period or source scope"
                )
            if (observation_digest := binding.get("observation_digest")) is not None:
                selected_observations[observation_digest] = binding
                selected_locations[placement["cash_row_id"]][
                    _source_location(occurrence)
                ] += 1

    for role, witness in expected["fields"].items():
        if witness["status"] != "missing" and (
            selected_locations[role] != _expected_locations(witness)
        ):
            raise ValueError(
                "cash continuation selected source occurrences differ: " + role
            )

    component_witnesses = {}
    for relation in proof["relations"]:
        if relation["status"] != "supported":
            continue
        required = expected["checks"][relation["check_id"]]
        for operand, concept in COMPONENTS.items():
            if operand in relation["operands"]:
                matches = [
                    item
                    for item in required.get("components", ())
                    if item["concept_qname"] == concept
                ]
                if len(matches) != 1:
                    raise ValueError(
                        "cash composition source oracle is missing or duplicated"
                    )
                component_witnesses[relation["operands"][operand]] = matches[0]

    for observation in proof["observations"]:
        observation_digest = observation["observation_digest"]
        fact = facts.get(observation_digest)
        if (
            fact is None
            or not fact["is_numeric"]
            or fact["entity_scheme"] != "http://www.sec.gov/CIK"
            or (fact["entity_identifier"] or "").lstrip("0")
            != expected["issuer_id"].lstrip("0")
            or fact["consolidation_scope"] != "consolidated"
            or fact["dimensions"]
            or number(fact["value"]) != number(observation["value"])
            or fact["namespace_uri"] != observation["namespace"]
            or any(
                fact[key] != observation[key]
                for key in (
                    "concept",
                    "context_id",
                    "period_start",
                    "period_end",
                    "instant",
                    "unit",
                    "decimals",
                )
            )
        ):
            raise ValueError("cash observation differs from its retained parser fact")
        selected = selected_observations.get(observation_digest)
        if selected is not None:
            if observation["occurrence_digests"] != [
                selected["occurrence_digest"]
            ] or observation["source_cells"] != [selected["source_cell"]]:
                raise ValueError(
                    "selected cash observation has different physical witnesses"
                )
        else:
            available = [
                occurrence
                for occurrence_digest in observation["occurrence_digests"]
                for occurrence in by_occurrence_digest[occurrence_digest]
                if not occurrence["hidden"]
                and occurrence["fact_digest"] == observation_digest
            ]
            locations: Counter[SourceLocation] = Counter()
            for witness in observation["source_cells"]:
                cell = source_cell(witness)
                matches = [
                    occurrence
                    for occurrence in available
                    if _table_key(occurrence) == _table_key(witness)
                    and occurrence["row_path"] == witness["row_path"]
                    and occurrence["element_path"].startswith(
                        witness["cell_path"] + "/"
                    )
                ]
                if (
                    cell["hidden"]
                    or observation_digest not in cell["fact_digests"]
                    or observation_digest in cell["nil_fact_digests"]
                    or len(matches) != 1
                ):
                    raise ValueError(
                        "cash observation source cell has no exact retained occurrence"
                    )
                locations[_source_location(matches[0])] += 1
            if observation_digest in component_witnesses and (
                locations
                != _expected_locations(component_witnesses[observation_digest])
                or any(
                    _table_key(witness)
                    in {_table_key(item) for item in proof["members"]}
                    for witness in observation["source_cells"]
                )
            ):
                raise ValueError(
                    "cash composition source differs from its independent note occurrence"
                )

    for diagnostic in typed_proof.candidate_diagnostics:
        key = diagnostic.document_name, diagnostic.document_hash, diagnostic.table_path
        if (
            not by_table[key]
            or diagnostic.table_index is not None
            and {occurrences[ordinal]["table_index"] for ordinal in by_table[key]}
            != {diagnostic.table_index}
        ):
            raise ValueError(
                "cash continuation excluded table differs from the parser report"
            )
        for item in diagnostic.occurrences:
            if item.structure_ordinal >= len(occurrences):
                raise ValueError("cash continuation excluded occurrence is absent")
            occurrence = occurrences[item.structure_ordinal]
            if (
                _table_key(occurrence) != key
                or digest(occurrence) != item.occurrence_digest
                or occurrence["fact_digest"] != item.fact_digest
            ):
                raise ValueError("cash continuation excluded occurrence differs")
            if item.source_cell is not None:
                witness = item.source_cell.model_dump(mode="json")
                if (
                    occurrence["row_path"] != witness["row_path"]
                    or not occurrence["element_path"].startswith(
                        witness["cell_path"] + "/"
                    )
                    or item.fact_digest not in source_cell(witness)["fact_digests"]
                ):
                    raise ValueError("cash continuation excluded cell differs")
        for witness in diagnostic.witnesses:
            if witness.source_cell is not None:
                source_cell(witness.source_cell.model_dump(mode="json"))

    _compare_placement_paths(proof, structure)


def verify_case(
    result: dict, expected: dict, *, source_report: dict | None = None
) -> dict:
    if (
        result.get("protocol") != "annual-statement-preparation-result-v1"
        or result.get("error")
        or result.get("errors")
    ):
        raise ValueError("required cash publication is missing or an error")
    statement = result["response"]["statements"]
    scope = statement["scope"]
    if (
        scope["issuer_id"] != expected["issuer_id"]
        or scope["currency"] != "USD"
        or scope["unit"] != "iso4217:USD"
        or scope["consolidation_scope"] != "consolidated"
        or instant(statement["cutoff_at"]) != instant(expected["cutoff_at"])
    ):
        raise ValueError("cash publication issuer, cutoff or currency differs")
    profile = statement["profile"]
    profiles = {
        "us-gaap-nonfinancial-annual-v3": "source-cash-relations-reported-decimals-v3",
        "us-gaap-nonfinancial-annual-v4": "source-cash-relations-reported-decimals-v4",
    }
    expected_policy = profiles.get(profile["profile_id"])
    if expected_policy is None or expected_policy != profile["reconciliation_policy"]:
        raise ValueError(
            "cash publication requires the current source accounting profile"
        )
    tables = statement["tables"]
    if (
        len(tables) != 3
        or {
            t["statement"]: tuple(r["definition"]["row_id"] for r in t["rows"])
            for t in tables
        }
        != EXPECTED_ROWS
    ):
        raise ValueError("the exact 25 rows and three statements are required")
    outcomes = statement["source_outcomes"]
    if (
        len(outcomes) != 1
        or outcomes[0]["kind"] != "available"
        or outcomes[0]["accession_number"] != expected["accession_number"]
    ):
        raise ValueError("required original outcome is missing, failed or misassigned")
    proofs = [
        p
        for p in statement.get("cash_evidence", [])
        if p["source"]["period_start"] == expected["period_start"]
        and p["source"]["period_end"] == expected["period_end"]
    ]
    if len(proofs) != 1 or proofs[0]["status"] != "proved":
        raise ValueError("required annual source cash proof is missing or ambiguous")
    proof = proofs[0]
    supported_policies = (
        {"source-primary-cash-relations-v1"}
        if profile["profile_id"] == "us-gaap-nonfinancial-annual-v3"
        else {"source-primary-cash-relations-v1", "source-primary-cash-relations-v2"}
    )
    if proof.get("policy_version") not in supported_policies:
        raise ValueError("cash proof policy does not belong to its annual profile")
    source = proof["source"]
    for key in (
        "issuer_id",
        "accession_number",
        "raw_content_hash",
        "parser_input_hash",
        "period_start",
        "period_end",
    ):
        if source[key] != expected[key]:
            raise ValueError("cash proof source identity differs: " + key)
    if (
        instant(source["cutoff_at"]) != instant(expected["cutoff_at"])
        or instant(source["available_at"])
        != instant(expected["original_sec_accepted_at"])
        or instant(outcomes[0]["available_at"]) != instant(source["available_at"])
    ):
        raise ValueError("cash proof source availability or cutoff differs")
    if proof["policy_version"] == "source-primary-cash-relations-v2":
        if source_report is None:
            raise ValueError(
                "cash continuation requires its exact retained parser report"
            )
        compare_continuation_source(proof, expected, source_report)
    elif "continuation_member_indices" in expected:
        raise ValueError("a required cash continuation used the singleton proof policy")
    observations = {item["observation_digest"]: item for item in proof["observations"]}
    decisions = {item["row_id"]: item for item in proof["rows"]}
    if (
        len(observations) != len(proof["observations"])
        or len(proof["rows"]) != len(decisions)
        or set(decisions) != set(EXPECTED_ROWS["cash_flow"])
    ):
        raise ValueError("cash proof inventory is incomplete or duplicated")
    table = next(t for t in tables if t["statement"] == "cash_flow")
    columns = [
        c
        for c in table["columns"]
        if c["period"].get("period_start") == expected["period_start"]
        and c["period"].get("period_end") == expected["period_end"]
    ]
    if len(columns) != 1:
        raise ValueError("required annual cash period is missing or ambiguous")
    period_id = columns[0]["period_id"]
    cells = {
        r["definition"]["row_id"]: next(
            c for c in r["cells"] if c["period_id"] == period_id
        )
        for r in table["rows"]
    }
    selected = compare_fields(proof, cells, expected)
    compare_checks(statement, proof, selected, period_id, expected)
    return {
        "case_id": expected["case_id"],
        "checked_rows": list(expected["fields"]),
        "statement_id": statement["statement_id"],
        "manifest_digest": result["response"]["data_release_manifest_digest"],
        "quality_status": statement["quality_status"],
    }


def verify_results(
    results: dict[str, dict],
    expected: dict[str, dict],
    *,
    source_reports: dict[str, dict] | None = None,
) -> dict:
    if not expected or set(results) != set(expected):
        raise ValueError(
            "required case identities differ; counts do not prove coverage"
        )
    reports = source_reports or {}
    if not reports.keys() <= expected.keys():
        raise ValueError("foreign cash source report case")
    return {
        "status": "pass",
        "cases": [
            verify_case(results[key], expected[key], source_report=reports.get(key))
            for key in sorted(expected)
        ],
        "whole_issue_accepted": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--oracle", type=Path, required=True)
    parser.add_argument(
        "--result", nargs=2, action="append", required=True, metavar=("CASE", "JSON")
    )
    parser.add_argument(
        "--source-report",
        nargs=2,
        action="append",
        default=[],
        metavar=("CASE", "JSON"),
        help="retained parser report from the original integrity audit (required for V2)",
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cases = json.loads(args.oracle.read_text())["cases"]
    expected = {case["case_id"]: case for case in cases}
    if len(expected) != len(cases):
        raise ValueError("duplicate oracle case identity")
    results = {}
    for identity, path in args.result:
        if identity in results:
            raise ValueError("duplicate result identity")
        results[identity] = json.loads(Path(path).read_text())
    reports = {}
    for identity, path in args.source_report:
        if identity in reports:
            raise ValueError("duplicate source report identity")
        reports[identity] = json.loads(Path(path).read_text())
    args.output.write_text(
        json.dumps(verify_results(results, expected, source_reports=reports), indent=2)
        + "\n"
    )


if __name__ == "__main__":
    main()
