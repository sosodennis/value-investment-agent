"""The acceptance comparator must reject incomplete and misassigned success."""

import copy
import importlib
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pytest

from fundamental_service.annual_statements import project_annual_statements
from fundamental_service.arelle_parser import ArelleParseReportV1
from fundamental_service.primary_statement_scope import select_primary_statement_scope
from fundamental_service.statement_profiles import statement_executable_digest
from test_statement_cash import (
    cash_original,
    cash_projection,
    INCLUSIVE,
    BALANCE,
    CHANGE,
    FX,
    ACTIVITIES,
)
from test_statement_cash_refusals import make_note


@pytest.fixture
def verifier(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[1] / "scripts"))
    return importlib.import_module("verify_statement_cash")


def case(tmp_path, *, inclusive=True, reported_fx=True, original=None):
    if original is None:
        original = cash_original(tmp_path, inclusive=inclusive, reported_fx=reported_fx)
        if inclusive:
            original = make_note(original)
    proof = select_primary_statement_scope(original, cash_relations=True).cash_evidence[
        0
    ]
    statement = project_annual_statements(
        cash_projection(original, proof),
        executable_digest=statement_executable_digest(),
    )
    fields = {}
    for role, concept, amount, index, instant in (
        ("operating_cash_flow", ACTIVITIES[0], "120", 0, None),
        ("investing_cash_flow", ACTIVITIES[1], "-30", 1, None),
        ("financing_cash_flow", ACTIVITIES[2], "-70", 2, None),
        ("effect_of_exchange_rates_on_cash", FX, "4", 3, None),
        (
            "net_change_in_cash",
            CHANGE,
            "24" if reported_fx else "20",
            4 if reported_fx else 3,
            None,
        ),
        (
            "cash_flow_beginning_balance",
            INCLUSIVE if inclusive else BALANCE,
            "100",
            5 if reported_fx else 4,
            "2024-12-31",
        ),
        (
            "cash_flow_ending_balance",
            INCLUSIVE if inclusive else BALANCE,
            "124" if reported_fx else "120",
            6 if reported_fx else 5,
            "2025-12-31",
        ),
    ):
        if role == "effect_of_exchange_rates_on_cash" and not reported_fx:
            fields[role] = {"status": "missing"}
            continue
        if role.endswith("_cash_flow"):
            scope = {
                "kind": "activity",
                "activity": role.removesuffix("_cash_flow"),
                "discontinued_operations": "including",
            }
        else:
            qualifier = (
                "not_specified"
                if role == "net_change_in_cash"
                else "including"
                if inclusive or role == "effect_of_exchange_rates_on_cash"
                else "excluding"
            )
            scope = {
                "kind": "cash_measure",
                "measure": "balance"
                if instant
                else "reported_change"
                if role == "net_change_in_cash"
                else "exchange_effect",
                "restricted_cash": "including",
                "disposal_group": qualifier,
                "discontinued_operations": qualifier,
            }
        fields[role] = {
            "status": "reported",
            "concept_qname": concept,
            "concept_namespace": "http://fasb.org/us-gaap/2024",
            "context_id": f"cash-context-{index}",
            "value_usd": amount,
            "decimals": "INF",
            "unit": "iso4217:USD",
            "dimensions": [],
            "instant": instant,
            "period_start": None if instant else "2025-01-01",
            "period_end": None if instant else "2025-12-31",
            "scope": scope,
        }
    checks = {
        "cash_categories_to_reported_change": {
            "status": "passed",
            "kind": "activities_with_fx" if reported_fx else "activities_only",
        },
        "reported_cash_change": {"status": "passed", "kind": "reported_cash_change"}
        if inclusive or not reported_fx
        else {"status": "unresolved"},
        "cash_rollforward_with_fx": {
            "status": "passed",
            "kind": "cash_rollforward_with_fx",
        }
        if inclusive and reported_fx
        else {"status": "unresolved"},
        "opening_cash_composition": {"status": "unresolved"},
        "closing_cash_composition": {"status": "unresolved"},
    }
    if inclusive:
        checks["closing_cash_composition"] = {
            "status": "passed",
            "kind": "closing_cash_composition",
            "components": [
                {
                    "status": "reported",
                    "concept_qname": concept,
                    "concept_namespace": "http://fasb.org/us-gaap/2024",
                    "context_id": f"probe-{concept}-{index}",
                    "value_usd": value,
                    "decimals": "INF",
                    "unit": "iso4217:USD",
                    "period_start": None,
                    "period_end": None,
                    "instant": "2025-12-31",
                    "scope": {
                        "kind": "cash_measure",
                        "measure": "balance",
                        "restricted_cash": "not_specified",
                        "disposal_group": "excluding",
                        "discontinued_operations": "excluding",
                    }
                    if index == 0
                    else {
                        "kind": "component",
                        "component": "restricted_cash_current"
                        if index == 1
                        else "restricted_cash_noncurrent",
                    },
                }
                for index, (concept, value) in enumerate(
                    (
                        ("us-gaap:CashAndCashEquivalentsAtCarryingValue", "100"),
                        ("us-gaap:RestrictedCashCurrent", "10"),
                        ("us-gaap:RestrictedCashNoncurrent", "14"),
                    )
                )
            ],
        }
    expected = {
        "case_id": "one",
        "issuer_id": "0000000001",
        "accession_number": "0000000001-26-000001",
        "cutoff_at": "2026-03-01T00:00:00Z",
        "original_sec_accepted_at": "2026-02-01T00:00:00Z",
        "raw_content_hash": original.source.content_hash,
        "parser_input_hash": original.source.parser_input_hash,
        "period_start": "2025-01-01",
        "period_end": "2025-12-31",
        "fields": fields,
        "checks": checks,
    }
    result = {
        "protocol": "annual-statement-preparation-result-v1",
        "response": {
            "statements": statement.model_dump(mode="json"),
            "data_release_manifest_digest": "1" * 64,
        },
    }
    return result, expected


@pytest.mark.parametrize(
    "inclusive,reported_fx", [(True, True), (False, False), (False, True)]
)
def test_numeric_missing_and_unresolved_scope_are_distinct_successes(
    tmp_path, verifier, inclusive, reported_fx
):
    result, expected = case(tmp_path, inclusive=inclusive, reported_fx=reported_fx)
    assert (
        verifier.verify_results({"one": result}, {"one": expected})["status"] == "pass"
    )


def test_composition_component_scope_is_required_even_when_its_amount_matches(
    tmp_path, verifier
):
    result, expected = case(tmp_path)
    proof = result["response"]["statements"]["cash_evidence"][0]
    witness = expected["checks"]["closing_cash_composition"]["components"][0]
    observation = next(
        item
        for item in proof["observations"]
        if item["concept"] == witness["concept_qname"]
    )
    verifier.compare_observation(observation, witness)
    observation["scope"]["restricted_cash"] = "including"
    with pytest.raises(ValueError, match="scope differs"):
        verifier.compare_observation(observation, witness)


def test_old_profile_cannot_gain_new_cash_eligibility_from_matching_amounts(
    tmp_path, verifier
):
    result, expected = case(tmp_path)
    proof = result["response"]["statements"]["cash_evidence"][0]
    proof["policy_version"] = "source-primary-cash-relations-v2"
    with pytest.raises(ValueError, match="policy does not belong"):
        verifier.verify_case(result, expected)


def test_unknown_profile_and_missing_policy_cannot_match_as_two_unknowns(
    tmp_path, verifier
):
    result, expected = case(tmp_path)
    profile = result["response"]["statements"]["profile"]
    profile.update(profile_id="unknown", reconciliation_policy=None)
    with pytest.raises(ValueError, match="source accounting profile"):
        verifier.verify_case(result, expected)


@pytest.mark.parametrize(
    "failure",
    [
        "mixed_error",
        "error_with_protocol",
        "missing_case",
        "identity_swap",
        "missing_numeric",
        "missing_scope",
        "wrong_scope",
        "missing_check",
        "wrong_input",
        "wrong_unit",
        "wrong_context",
        "wrong_precision",
        "wrong_source",
        "wrong_namespace",
        "wrong_period",
        "missing_component",
        "duplicate_operand",
        "balanced_scope_tamper",
    ],
)
def test_false_success_cannot_pass_the_independent_comparator(
    tmp_path, verifier, failure
):
    result, expected = case(tmp_path)
    statement = result["response"]["statements"]
    cells = [
        cell
        for table in statement["tables"]
        if table["statement"] == "cash_flow"
        for row in table["rows"]
        for cell in row["cells"]
    ]
    cell = cells[0]
    proof = statement["cash_evidence"][0]
    checks = statement["reconciliations"]
    results, answers = {"one": result}, {"one": expected}
    if failure in {"mixed_error", "missing_case", "identity_swap"}:
        second = copy.deepcopy(expected)
        second["case_id"] = "two"
        answers["two"] = second
        if failure != "missing_case":
            results["two"] = (
                {"error": "failed"}
                if failure == "mixed_error"
                else copy.deepcopy(result)
            )
        if failure == "identity_swap":
            second["issuer_id"] = "0000000002"
    elif failure == "error_with_protocol":
        result["error"] = "failed"
    elif failure == "missing_numeric":
        cell.update(status="unavailable", missing={"status": "missing"})
    elif failure == "missing_scope":
        cell.pop("cash_scope")
    elif failure == "wrong_scope":
        cell["cash_scope"]["discontinued_operations"] = "excluding"
    elif failure == "missing_check":
        checks.remove(
            next(c for c in checks if c["check_id"] == "reported_cash_change")
        )
    elif failure == "wrong_input":
        next(c for c in checks if c["check_id"] == "reported_cash_change")[
            "input_fact_ids"
        ] = []
    elif failure == "wrong_unit":
        cell["fact"]["unit"] = "iso4217:EUR"
    elif failure == "wrong_context":
        cell["fact"]["context"]["context_id"] = "other"
    elif failure == "wrong_precision":
        cell["fact"]["decimals"] = -9
    elif failure == "wrong_source":
        proof["source"]["raw_content_hash"] = "a" * 64
    elif failure == "wrong_namespace":
        proof["observations"][0]["namespace"] = "https://foreign.example/taxonomy"
    elif failure == "wrong_period":
        cell["fact"]["period_start"] = "2025-02-01"
    elif failure == "missing_component":
        expected["checks"]["closing_cash_composition"]["components"].pop()
    elif failure == "duplicate_operand":
        proof["relations"][0]["operands"]["investing"] = proof["relations"][0][
            "operands"
        ]["operating"]
    else:
        for obs in proof["observations"]:
            if obs["scope"]["kind"] == "cash_measure":
                obs["scope"]["disposal_group"] = "excluding"
        for c in cells:
            if c.get("cash_scope", {}).get("kind") == "cash_measure":
                c["cash_scope"]["disposal_group"] = "excluding"
    with pytest.raises((ValueError, KeyError)):
        verifier.verify_results(results, answers)


def _rebind_cash_digest(verifier, statement, proof):
    proof_digest = verifier.digest(proof)
    for table in statement["tables"]:
        for row in table["rows"]:
            for cell in row["cells"]:
                if ref := cell.get("cash_proof_ref"):
                    ref["proof_digest"] = proof_digest
    for check in statement["reconciliations"]:
        if check.get("cash_evidence_digest"):
            check["cash_evidence_digest"] = proof_digest


def _continuation_case(tmp_path, verifier):
    from fundamental_service.statement_cash_contracts import (
        statement_cash_member_digest,
    )

    original = make_note(cash_original(tmp_path))
    result, expected = case(tmp_path, original=original)
    report = original.report.model_dump(mode="json")
    structure = report["statement_structure"]
    surface = structure["surface_evidence"]
    statement = result["response"]["statements"]
    statement["profile"].update(
        profile_id="us-gaap-nonfinancial-annual-v4",
        reconciliation_policy="source-cash-relations-reported-decimals-v4",
    )
    proof = statement["cash_evidence"][0]
    first_table = proof.pop("table_path")
    document = proof.pop("document_name")
    proof.pop("amount_column")
    proof["policy_version"] = "source-primary-cash-relations-v2"
    document_hash = original.source.parser_input_hash
    member_paths = (first_table, "/html/body/table[4]")
    expected["continuation_member_indices"] = [1, 3]

    primary_rows = [row for row in surface["rows"] if row["table_path"] == first_table]
    note_rows = [row for row in surface["rows"] if row["table_path"] != first_table]
    primary_occurrences = {
        occurrence["row_path"]: (index, occurrence)
        for index, occurrence in enumerate(structure["occurrences"])
        if occurrence["document_name"] == document
        and occurrence["table_path"] == first_table
    }
    observations = {item["observation_digest"]: item for item in proof["observations"]}
    role_by_observation = {
        row["selected_observation_digests"][0]: row["row_id"] for row in proof["rows"]
    }
    edges = [
        edge
        for edge in structure["relationships"]
        if edge["role_uri"] == proof["role_uri"]
        and edge["arcrole"] == "http://www.xbrl.org/2003/arcrole/parent-child"
    ]
    assert len(edges) == len(primary_rows) == 7
    members, placements = [], []

    def source_cell(row, cell):
        return {
            **{
                key: row[key]
                for key in ("document_name", "document_hash", "table_path", "row_path")
            },
            "cell_path": cell["cell_path"],
            "cell_digest": verifier.digest(cell),
        }

    new_rows = []
    for member_number, (table, rows) in enumerate(
        zip(member_paths, (primary_rows[:5], primary_rows[5:]), strict=True)
    ):
        member_digest = statement_cash_member_digest(document, document_hash, table)
        amount_column = member_number + 1
        table_index = expected["continuation_member_indices"][member_number]
        header_rows = []
        header_witnesses = {}
        for local_index, (kind, caption) in enumerate(
            (
                ("issuer_cells", "Example Co"),
                ("title_cells", "Consolidated statements of cash flows"),
                ("unit_cells", "In dollars"),
                ("annual_period_cells", "2025"),
            )
        ):
            row_path = f"{table}/tr[{local_index + 1}]"
            cell = dict(
                rows[0]["cells"][0],
                cell_path=row_path + "/td[1]",
                text=caption,
                colspan=amount_column,
                unmapped_text=[],
            )
            header = [cell]
            if kind == "annual_period_cells":
                cell["text"] = ""
                cell = dict(
                    cell,
                    cell_path=row_path + "/td[2]",
                    text=caption,
                    colspan=1,
                    column_index=amount_column,
                )
                header.append(cell)
            header_row = dict(
                rows[0],
                table_path=table,
                row_path=row_path,
                row_index=local_index,
                cells=header,
            )
            header_rows.append(header_row)
            header_witnesses[kind] = [source_cell(header_row, cell)]

        data_rows, ordinals = [], []
        for local_index, previous in enumerate(rows, start=4):
            ordinal = len(placements)
            old_path = previous["row_path"]
            row_path = f"{table}/tr[{local_index + 1}]"
            cells = [
                dict(cell, cell_path=cell["cell_path"].replace(old_path, row_path))
                for cell in previous["cells"]
            ]
            cells[0]["colspan"] = amount_column
            cells[1]["column_index"] = amount_column
            row = dict(
                previous,
                table_path=table,
                row_path=row_path,
                row_index=local_index,
                cells=cells,
            )
            structure_ordinal, occurrence = primary_occurrences[old_path]
            occurrence.update(
                table_path=table,
                row_path=row_path,
                row_index=local_index,
                table_index=table_index,
                element_path=cells[1]["cell_path"] + "/ix:nonFraction",
                element_id=f"primary-{ordinal}",
            )
            edge = edges[ordinal]
            edge["order"] = str(ordinal + 1)
            assert occurrence["concept"] == edge["to_concept"]
            fact_digest = occurrence["fact_digest"]
            role = role_by_observation[fact_digest]
            occurrence_digest = verifier.digest(occurrence)
            witness = source_cell(row, cells[1])
            observations[fact_digest].update(
                occurrence_digests=[occurrence_digest],
                source_cells=[witness],
            )
            expected["fields"][role]["source_occurrences"] = [
                {
                    "element_id": f"primary-{ordinal}",
                    "table_index": table_index,
                    "row_index": local_index,
                }
            ]
            placements.append(
                {
                    "member_digest": member_digest,
                    "logical_ordinal": ordinal,
                    "row_index": local_index,
                    "row_path": row_path,
                    "row_digest": verifier.digest(row),
                    "cash_row_id": role,
                    "concept": occurrence["concept"],
                    "namespace": edge["to_namespace"],
                    "preferred_label": edge["preferred_label"],
                    "presentation_edge_digests": [verifier.digest(edge)],
                    "occurrence_bindings": [
                        {
                            "structure_ordinal": structure_ordinal,
                            "occurrence_digest": occurrence_digest,
                            "fact_digest": fact_digest,
                            "member_digest": member_digest,
                            "source_cell": witness,
                            "source_column": amount_column,
                            "observation_digest": fact_digest,
                        }
                    ],
                }
            )
            ordinals.append(structure_ordinal)
            data_rows.append(row)
        member_rows = [*header_rows, *data_rows]
        new_rows.extend(member_rows)
        members.append(
            {
                "member_digest": member_digest,
                "document_name": document,
                "document_hash": document_hash,
                "table_path": table,
                "table_index": table_index,
                "amount_column": amount_column,
                "amount_column_end": amount_column + 1,
                "header_witnesses": header_witnesses,
                "covered_row_digests": sorted(
                    verifier.digest(row) for row in member_rows
                ),
                "occurrence_ordinals": ordinals,
            }
        )

    for index, component in enumerate(
        expected["checks"]["closing_cash_composition"]["components"]
    ):
        occurrence = next(
            item
            for item in structure["occurrences"]
            if item["concept"] == component["concept_qname"]
            and item["table_path"] == "/html/body/table[3]"
        )
        occurrence["table_index"] = 2
        assert occurrence["row_index"] == index
        occurrence["element_id"] = f"component-{index}"
        component["source_occurrences"] = [
            {"element_id": f"component-{index}", "table_index": 2, "row_index": index}
        ]
        observations[occurrence["fact_digest"]]["occurrence_digests"] = [
            verifier.digest(occurrence)
        ]

    surface["rows"] = [*new_rows, *note_rows]
    proof.update(
        members=members,
        placements=placements,
        candidate_diagnostics=[],
        covered_row_digests=sorted(verifier.digest(row) for row in new_rows),
    )
    proof["source"].update(
        parser_report_digest=ArelleParseReportV1.model_validate(report).replay_digest(),
        structure_digest=verifier.digest(structure),
        surface_digest=verifier.digest(surface),
    )
    _rebind_cash_digest(verifier, statement, proof)
    return result, expected, report


def test_v2_requires_and_reproduces_exact_retained_parser_source(tmp_path, verifier):
    result, expected, report = _continuation_case(tmp_path, verifier)
    with pytest.raises(ValueError, match="requires its exact retained parser report"):
        verifier.verify_case(result, expected)
    assert (
        verifier.verify_case(result, expected, source_report=report)["case_id"] == "one"
    )


@pytest.mark.parametrize(
    "mutation,reason",
    (
        ("member-census", "member source inventory differs"),
        ("member-cell", "cell differs from retained parser surface"),
        ("occurrence-ordinal", "occurrence or cell binding differs"),
        ("member-oracle", "physical members differ"),
        ("row-oracle", "selected source occurrences differ"),
        ("graph-path", "graph path is absent or disconnected"),
        ("graph-omission", "omits a terminal graph placement"),
        ("balanced-components", "observation differs from its retained parser fact"),
    ),
)
def test_rehashed_v2_proof_does_not_outrank_source_witnesses(
    tmp_path, verifier, mutation, reason
):
    result, expected, report = _continuation_case(tmp_path, verifier)
    assert (
        verifier.verify_case(result, expected, source_report=report)["case_id"] == "one"
    )
    statement = result["response"]["statements"]
    proof = statement["cash_evidence"][0]
    if mutation == "member-census":
        proof["members"][0]["occurrence_ordinals"].append(999)
    elif mutation == "member-cell":
        proof["members"][0]["header_witnesses"]["issuer_cells"][0]["cell_digest"] = (
            "e" * 64
        )
    elif mutation == "occurrence-ordinal":
        first, second = (
            placement["occurrence_bindings"][0] for placement in proof["placements"][:2]
        )
        first["structure_ordinal"], second["structure_ordinal"] = (
            second["structure_ordinal"],
            first["structure_ordinal"],
        )
    elif mutation == "member-oracle":
        expected["continuation_member_indices"] = [1, 2]
    elif mutation == "row-oracle":
        expected["fields"]["operating_cash_flow"]["source_occurrences"][0][
            "row_index"
        ] += 1
    elif mutation == "graph-path":
        proof["placements"][0]["presentation_edge_digests"] = ["e" * 64]
    elif mutation == "graph-omission":
        structure = report["statement_structure"]
        edge = next(
            item
            for item in structure["relationships"]
            if item["role_uri"] == proof["role_uri"]
        )
        structure["relationships"].append(
            dict(edge, to_concept="us-gaap:InterestPaidNet", order="100")
        )
        proof["source"].update(
            parser_report_digest=ArelleParseReportV1.model_validate(
                report
            ).replay_digest(),
            structure_digest=verifier.digest(structure),
        )
    else:
        changed = {
            "us-gaap:RestrictedCashCurrent": "11",
            "us-gaap:RestrictedCashNoncurrent": "13",
        }
        for observation in proof["observations"]:
            if observation["concept"] in changed:
                observation["value"] = changed[observation["concept"]]
        # All relation arithmetic and reference digests still agree with the changed output.
        for component in expected["checks"]["closing_cash_composition"]["components"]:
            if component["concept_qname"] in changed:
                component["value_usd"] = changed[component["concept_qname"]]

    _rebind_cash_digest(verifier, statement, proof)
    with pytest.raises(ValueError, match=reason):
        verifier.verify_case(result, expected, source_report=report)


def test_original_integrity_rejects_a_rehashed_parser_member_substitution(tmp_path):
    import json

    from fundamental_service.contracts import (
        SecInlineDocumentIntegrityV1,
        SecIntegrityEvidenceV1,
    )
    from fundamental_service.data_releases import DataReleaseError
    from fundamental_service.inline_xbrl import (
        InlineDocumentInputV1,
        InlineDocumentSetInputV1,
    )
    from fundamental_service.issuer_release_evidence import verify_original_bytes
    from fundamental_service.serialization import canonical_bytes
    from test_inline_xbrl import documents
    from test_issuer_operating_release import fixture

    _, _, evidence, _, _ = fixture(tmp_path)
    base = SecIntegrityEvidenceV1.model_validate_json(
        evidence.read("synthetic-integrity")
    )
    members = documents()
    archive = BytesIO()
    with ZipFile(archive, "w") as package:
        for name, content in members.items():
            package.writestr(name, content)
    archive_bytes = archive.getvalue()
    archive_name = f"{base.accession_number}-xbrl.zip"
    index = json.dumps(
        {
            "directory": {
                "item": [
                    {"name": name, "size": str(len(content))}
                    for name, content in (
                        members | {archive_name: archive_bytes}
                    ).items()
                ]
            }
        }
    ).encode()
    directory = base.primary_document_uri.rsplit("/", 1)[0]
    primary = members["cover.htm"]
    primary_hash = sha256(primary).hexdigest()
    archive_hash = sha256(archive_bytes).hexdigest()
    index_hash = sha256(index).hexdigest()
    stable_content = {
        primary_hash: primary,
        archive_hash: archive_bytes,
        index_hash: index,
    }

    def inputs(parser_members):
        inline = []
        contents = dict(stable_content)
        for filename, content in sorted(parser_members.items()):
            content_hash = sha256(content).hexdigest()
            contents[content_hash] = content
            inline.append(
                SecInlineDocumentIntegrityV1(
                    document=InlineDocumentInputV1(
                        filename=filename, content_hash=content_hash
                    ),
                    declared_primary_size=len(content),
                    raw_content_hash=content_hash,
                    raw_received_size=len(content),
                    archive_member_hash=content_hash,
                    archive_member_size=len(content),
                    integrity_relation="exact",
                )
            )
        manifest = InlineDocumentSetInputV1(
            documents=tuple(item.document for item in inline)
        )
        contents[manifest.digest] = canonical_bytes(manifest)
        integrity = SecIntegrityEvidenceV1.model_validate(
            base.model_dump()
            | {
                "primary_document_uri": directory + "/cover.htm",
                "archive_index_uri": directory + "/index.json",
                "archive_uri": directory + "/" + archive_name,
                "archive_index_hash": index_hash,
                "archive_hash": archive_hash,
                "declared_primary_size": len(primary),
                "raw_received_size": len(primary),
                "archive_size": len(archive_bytes),
                "archive_member_name": "cover.htm",
                "archive_member_size": len(primary),
                "archive_member_hash": primary_hash,
                "raw_content_hash": primary_hash,
                "normalized_content_hash": primary_hash,
                "normalized_content_size": len(primary),
                "parser_input_hash": manifest.digest,
                "inline_documents": tuple(inline),
                "validation_evidence": (
                    *base.validation_evidence,
                    f"sec-inline-document-set-v1:{manifest.digest}",
                ),
            }
        )
        return integrity, contents

    original, contents = inputs(members)
    verify_original_bytes(original, contents)
    changed_member = members["financials.htm"].replace(b">200<", b">201<")
    assert changed_member != members["financials.htm"]
    substituted, contents = inputs(members | {"financials.htm": changed_member})
    assert substituted.parser_input_hash != original.parser_input_hash
    assert all(sha256(content).hexdigest() == key for key, content in contents.items())
    assert substituted.archive_hash == original.archive_hash
    assert substituted.archive_index_hash == original.archive_index_hash

    with pytest.raises(DataReleaseError) as refusal:
        verify_original_bytes(substituted, contents)
    assert refusal.value.code == "SOURCE_INTEGRITY_MISMATCH"
