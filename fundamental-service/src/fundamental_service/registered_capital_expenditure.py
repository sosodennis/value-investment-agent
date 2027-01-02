"""Continuing cash-capex scope for explicitly classified original fact sets."""

from dataclasses import dataclass

from .arelle_parser import fact_semantic_digest
from .parser_output_contracts import ParsedXbrlFactV1
from .original_issuer import (
    OriginalIssuerEvidenceV1,
    parser_input_matches_registered_original,
)
from .serialization import sha256_digest

CAPITAL_EXPENDITURE = "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment"
PRODUCTIVE_ASSET_PURCHASES = "us-gaap:PaymentsToAcquireProductiveAssets"


@dataclass(frozen=True)
class OriginalCapitalExpenditureScope:
    parser_input_hash: str
    fact_digest: str
    continuing_years: tuple[int, ...]
    direct_concept: str = CAPITAL_EXPENDITURE


# The original discontinued-operations note combines cash-flow scopes. Only the
# post-disposal years are classified; equal cash/segment totals do not classify
# the disposal year. See docs/accounting-role-evidence.md and issue #415.
_ORIGINALS = {
    ("0001282637", "0001282637-15-000004"): OriginalCapitalExpenditureScope(
        "d39dc0bc0bfe564d802422b7ece4d64845bd58e194208e2caccb0b7a9c72a2df",
        "fb3dfe48db99cd56e547a4b24349783f7d73f1b5fac7e0c4fb4d0a741ae591b3",
        (2014,),
    ),
    ("0001282637", "0001282637-16-000028"): OriginalCapitalExpenditureScope(
        "90b1f0fddb61415dab858235894745b2c2808ee598ac0594b0a28010b808e14c",
        "87cdac62baffd9c6810d93bec52c418fef016931c445fca0771ec597d3bef5f0",
        (2014, 2015),
    ),
    ("0001282637", "0001282637-17-000005"): OriginalCapitalExpenditureScope(
        "baed1535c218e094d38daa1aca950bc29048a1935596d649a68d53348109a1b5",
        "67ab534c782b3412c77d57cdc2e6dd42a2809924488d85ea6d975a0d09c706a1",
        (2014, 2015, 2016),
    ),
    ("0000724910", "0001376474-23-000283"): OriginalCapitalExpenditureScope(
        "fbab4403625d475d594960fc11a39ef1be6dd079a854647c11243dba9bdb3469",
        "1ce5d69c3a2b560110b3cfffba644b15125475ce3531a99bdc5a5f5fd35ef90e",
        (2022, 2023),
    ),
    ("0000724910", "0001376474-24-000214"): OriginalCapitalExpenditureScope(
        "9b08f22245c6dbe458fdc90ff1484e87af5e8900b41774be6f4d0d7d7bd8ae57",
        "21c4ebca39e56c934edded6065b4ac78a0f451de96a540afe5d49726c53b01c1",
        (2023, 2024),
    ),
    ("0000019871", "0000019871-26-000004"): OriginalCapitalExpenditureScope(
        "59b6fcd05984a333f10b208a0e2d04277eb64720b20517ad22f065d500f01b8d",
        "650d99b99429f2960bc955310c533228e71e90f4afc190f8ab6aafe08a9a43a1",
        (2024, 2025),
        PRODUCTIVE_ASSET_PURCHASES,
    ),
    ("0000019871", "0000950170-25-046656"): OriginalCapitalExpenditureScope(
        "02aaf445d36f5206361fa06d05fb4beb2902feb5f96653a95bbf01ecb1730226",
        "abb521df04690b9a3866f39e9553c3fc211ac0cced1e80ca4eaf97d233f8b405",
        (2023,),
        PRODUCTIVE_ASSET_PURCHASES,
    ),
}


@dataclass(frozen=True)
class CapitalExpenditureSelection:
    selected: tuple[ParsedXbrlFactV1, ...] = ()
    rejected: tuple[tuple[ParsedXbrlFactV1, str], ...] = ()
    reason_codes: tuple[str, ...] = ()


def registered_capital_expenditure_concept(
    original: OriginalIssuerEvidenceV1,
) -> str:
    """Choose only a concept bound to this validated issuer original."""
    source = original.source
    entry = _ORIGINALS.get((source.cik, source.accession_number))
    if (
        entry is not None
        and parser_input_matches_registered_original(original, entry.parser_input_hash)
        and fact_semantic_digest(original.report) == entry.fact_digest
    ):
        return entry.direct_concept
    return CAPITAL_EXPENDITURE


def select_registered_capital_expenditure(
    original: OriginalIssuerEvidenceV1,
    *,
    source_concept: str | None = None,
) -> CapitalExpenditureSelection:
    """Bind period classification to validated parser input and complete facts."""
    source = original.source
    entry = _ORIGINALS.get((source.cik, source.accession_number))
    if entry is None or not parser_input_matches_registered_original(
        original, entry.parser_input_hash
    ):
        return CapitalExpenditureSelection(
            reason_codes=("MAPPING_CAPEX_SCOPE_UNREVIEWED",)
        )
    if fact_semantic_digest(original.report) != entry.fact_digest:
        return CapitalExpenditureSelection(
            reason_codes=("MAPPING_CAPEX_SOURCE_MISMATCH",)
        )
    if source_concept is not None and source_concept != entry.direct_concept:
        return CapitalExpenditureSelection(
            reason_codes=("MAPPING_CAPEX_CONCEPT_SCOPE_UNREVIEWED",)
        )
    selected: list[ParsedXbrlFactV1] = []
    rejected: list[tuple[ParsedXbrlFactV1, str]] = []
    direct_totals: dict[tuple[object, object], dict[str, ParsedXbrlFactV1]] = {}
    for fact in sorted(original.report.facts, key=sha256_digest):
        if fact.concept not in {
            CAPITAL_EXPENDITURE,
            PRODUCTIVE_ASSET_PURCHASES,
        }:
            continue
        if (
            fact.period_end is None
            or fact.period_end.year not in entry.continuing_years
        ):
            rejected.append((fact, "MAPPING_CAPEX_CONTINUING_SCOPE_UNRESOLVED"))
            continue
        if (
            fact.concept == entry.direct_concept
            and not fact.dimensions
            and fact.is_numeric
        ):
            key = (fact.period_start, fact.period_end)
            direct_totals.setdefault(key, {})[sha256_digest(fact)] = fact
        elif fact.concept != entry.direct_concept:
            rejected.append((fact, "MAPPING_CAPEX_OVERLAPPING_REPRESENTATION"))
        elif fact.dimensions:
            rejected.append((fact, "MAPPING_CAPEX_OVERLAPPING_REPRESENTATION"))
        else:
            rejected.append((fact, "MAPPING_CAPEX_CONTINUING_SCOPE_UNRESOLVED"))
    for facts_by_digest in direct_totals.values():
        if len(facts_by_digest) != 1:
            return CapitalExpenditureSelection(
                rejected=tuple(rejected)
                + tuple(
                    (fact, "MAPPING_CAPEX_DUPLICATE_OR_CONFLICTING_TOTAL")
                    for fact in facts_by_digest.values()
                ),
                reason_codes=("MAPPING_CAPEX_DUPLICATE_OR_CONFLICTING_TOTAL",),
            )
        selected.extend(facts_by_digest.values())
    return CapitalExpenditureSelection(
        selected=tuple(sorted(selected, key=sha256_digest)),
        rejected=tuple(
            sorted(rejected, key=lambda item: (sha256_digest(item[0]), item[1]))
        ),
    )
