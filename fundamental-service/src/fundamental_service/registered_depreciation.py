"""Issuer/original-specific continuing D&A classifications, at reported precision.

This registry authorizes only the cited original fact multisets. It is not an
alias for aggregate D&A on an arbitrary issuer, filing, or parser result.
"""

from dataclasses import dataclass
import re

from .accounting_roles import (
    AccountingComponentV1,
    AccountingRoleError,
    evaluate_period_rule,
    AccountingPeriodRuleV1,
    AccountingPeriodV1,
    AccountingRoleRules,
    AccountingRoleRuleSetV1,
    DiscontinuedDepreciationExclusionV1,
    DiscontinuedDepreciationPassageV1,
    IssuerAccountingRoleRuleSetV1,
)
from .arelle_parser import fact_semantic_digest
from .parser_output_contracts import ParsedXbrlFactV1
from .original_issuer import (
    OriginalIssuerEvidenceV1,
    parser_input_matches_registered_original,
)
from .serialization import sha256_digest

DEPRECIATION = "us-gaap:DepreciationDepletionAndAmortization"
FIXED_ASSET_DEPRECIATION = "us-gaap:Depreciation"
ADJUSTED_DEPRECIATION = "registered:ContinuingDepreciationAndAmortization"
POLICY = "newmarket-original-continuing-depreciation-v1"


@dataclass(frozen=True)
class OriginalClassification:
    parser_input_hash: str
    fact_digest: str
    continuing_years: tuple[int, ...]
    discontinued_years: tuple[int, ...]
    direct_concept: str = DEPRECIATION


# The source audit and scope rationale are in docs/accounting-role-evidence.md.
# Only identities/classifications are pinned; amounts always come from facts.
_ORIGINALS = {
    ("0001282637", "0001282637-15-000004"): OriginalClassification(
        "d39dc0bc0bfe564d802422b7ece4d64845bd58e194208e2caccb0b7a9c72a2df",
        "fb3dfe48db99cd56e547a4b24349783f7d73f1b5fac7e0c4fb4d0a741ae591b3",
        (2014,),
        (2012, 2013),
    ),
    ("0001282637", "0001282637-16-000028"): OriginalClassification(
        "90b1f0fddb61415dab858235894745b2c2808ee598ac0594b0a28010b808e14c",
        "87cdac62baffd9c6810d93bec52c418fef016931c445fca0771ec597d3bef5f0",
        (2014, 2015),
        (2013,),
    ),
    ("0001282637", "0001282637-17-000005"): OriginalClassification(
        "baed1535c218e094d38daa1aca950bc29048a1935596d649a68d53348109a1b5",
        "67ab534c782b3412c77d57cdc2e6dd42a2809924488d85ea6d975a0d09c706a1",
        (2014, 2015, 2016),
        (),
    ),
    ("0000724910", "0001376474-23-000283"): OriginalClassification(
        "fbab4403625d475d594960fc11a39ef1be6dd079a854647c11243dba9bdb3469",
        "1ce5d69c3a2b560110b3cfffba644b15125475ce3531a99bdc5a5f5fd35ef90e",
        (2022, 2023),
        (),
        FIXED_ASSET_DEPRECIATION,
    ),
    ("0000724910", "0001376474-24-000214"): OriginalClassification(
        "9b08f22245c6dbe458fdc90ff1484e87af5e8900b41774be6f4d0d7d7bd8ae57",
        "21c4ebca39e56c934edded6065b4ac78a0f451de96a540afe5d49726c53b01c1",
        (2023, 2024),
        (),
        FIXED_ASSET_DEPRECIATION,
    ),
    ("0000019871", "0000019871-26-000004"): OriginalClassification(
        "59b6fcd05984a333f10b208a0e2d04277eb64720b20517ad22f065d500f01b8d",
        "650d99b99429f2960bc955310c533228e71e90f4afc190f8ab6aafe08a9a43a1",
        (2024, 2025),
        (),
        FIXED_ASSET_DEPRECIATION,
    ),
    ("0000019871", "0000950170-25-046656"): OriginalClassification(
        "02aaf445d36f5206361fa06d05fb4beb2902feb5f96653a95bbf01ecb1730226",
        "abb521df04690b9a3866f39e9553c3fc211ac0cced1e80ca4eaf97d233f8b405",
        (2023,),
        (),
        FIXED_ASSET_DEPRECIATION,
    ),
}


def registered_depreciation_concept(original: OriginalIssuerEvidenceV1) -> str:
    """Choose a proposal from a matched original; selection still rechecks it."""
    entry = _ORIGINALS.get((original.source.cik, original.source.accession_number))
    if (
        entry is not None
        and parser_input_matches_registered_original(original, entry.parser_input_hash)
        and fact_semantic_digest(original.report) == entry.fact_digest
    ):
        return entry.direct_concept
    return DEPRECIATION


@dataclass(frozen=True)
class DepreciationSelection:
    rules: AccountingRoleRules | None = None
    selected: tuple[ParsedXbrlFactV1, ...] = ()
    rejected: tuple[tuple[ParsedXbrlFactV1, str], ...] = ()
    reason_codes: tuple[str, ...] = ()


def select_registered_depreciation(
    original: OriginalIssuerEvidenceV1,
    *,
    adjusted: bool,
    source_concept: str = DEPRECIATION,
    security_id: str | None = None,
) -> DepreciationSelection:
    """Reproduce only the registered source classification, never infer absence."""
    source = original.source
    entry = _ORIGINALS.get((source.cik, source.accession_number))
    if entry is None or not parser_input_matches_registered_original(
        original, entry.parser_input_hash
    ):
        return DepreciationSelection(reason_codes=("MAPPING_DA_SCOPE_UNREVIEWED",))
    if fact_semantic_digest(original.report) != entry.fact_digest:
        return DepreciationSelection(reason_codes=("MAPPING_DA_SOURCE_MISMATCH",))
    totals = tuple(
        f
        for f in sorted(original.report.facts, key=sha256_digest)
        if f.concept == DEPRECIATION and not f.dimensions and f.is_numeric
    )
    if not adjusted and source_concept != entry.direct_concept:
        return DepreciationSelection(
            rejected=tuple(
                (f, "MAPPING_DA_OPERATING_SCOPE_UNRESOLVED") for f in totals
            ),
            reason_codes=("MAPPING_DA_CONCEPT_SCOPE_UNREVIEWED",),
        )
    rejected = tuple(
        (f, "MAPPING_DA_DISCONTINUED_ADJUSTMENT_REQUIRED")
        for f in totals
        if f.period_end is not None and f.period_end.year in entry.discontinued_years
    )
    if not adjusted:
        direct_by_digest = {
            sha256_digest(f): f
            for f in original.report.facts
            if f.concept == entry.direct_concept and not f.dimensions and f.is_numeric
        }
        direct = tuple(direct_by_digest[key] for key in sorted(direct_by_digest))
        if entry.direct_concept != DEPRECIATION:
            rejected = tuple(
                (f, "MAPPING_DA_DIFFERENT_ACCOUNTING_SCOPE") for f in totals
            )
        return DepreciationSelection(
            selected=tuple(
                f
                for f in direct
                if f.period_end is not None
                and f.period_end.year in entry.continuing_years
            ),
            rejected=rejected,
        )
    if not entry.discontinued_years:
        return DepreciationSelection(reason_codes=("MAPPING_NO_ELIGIBLE_OBSERVATIONS",))
    notes = tuple(
        f
        for f in original.report.facts
        if f.concept == "us-gaap:SegmentReportingDisclosureTextBlock"
        and not f.is_numeric
        and not f.dimensions
    )
    if len(notes) != 1:
        return DepreciationSelection(
            reason_codes=("MAPPING_DA_CLASSIFICATION_MISSING",)
        )
    note = notes[0]
    quotes = re.findall(
        rf"The amounts? for {max(entry.discontinued_years)}.*?Consolidated Statements of Income\.",
        note.value,
        re.S,
    )
    if len(quotes) != 1:
        return DepreciationSelection(
            reason_codes=("MAPPING_DA_CLASSIFICATION_MISSING",)
        )
    periods = []
    selected = {sha256_digest(note): note}
    for year in entry.discontinued_years:
        bases = tuple(
            f for f in totals if f.period_end is not None and f.period_end.year == year
        )
        exclusions = tuple(
            f
            for f in original.report.facts
            if f.concept == DEPRECIATION
            and f.is_numeric
            and dict(f.dimensions).get("us-gaap:IncomeStatementLocationAxis")
            == "neu:IncomeLossFromOperationsOfDiscontinuedBusinessNetOfTaxMember"
            and f.period_end is not None
            and f.period_end.year == year
        )
        if len(bases) != 1 or len(exclusions) != 1:
            return DepreciationSelection(
                reason_codes=("MAPPING_DA_COMPONENTS_INCOMPLETE",)
            )
        base, excluded = bases[0], exclusions[0]
        assert base.period_start is not None and base.period_end is not None
        selected.update({sha256_digest(f): f for f in (base, excluded)})
        periods.append(
            AccountingPeriodRuleV1(
                period=AccountingPeriodV1(
                    period_start=base.period_start, period_end=base.period_end
                ),
                disposition="derived",
                components=(
                    AccountingComponentV1(parsed_fact_digest=sha256_digest(base)),
                    AccountingComponentV1(
                        parsed_fact_digest=sha256_digest(excluded),
                        sign=-1,
                        discontinued_depreciation_exclusion=DiscontinuedDepreciationExclusionV1(
                            dimensions=excluded.dimensions,
                            consolidated_base_fact_digest=sha256_digest(base),
                            classification_passage=DiscontinuedDepreciationPassageV1(
                                parsed_fact_digest=sha256_digest(note),
                                exact_quote=quotes[0],
                            ),
                        ),
                    ),
                ),
                rationale=POLICY
                + ": reported continuing D&A; rounded exclusion remains rounded",
            )
        )
    rules: AccountingRoleRules = IssuerAccountingRoleRuleSetV1(
        policy_version=POLICY,
        normalized_field="depreciation_and_amortization",
        issuer_id=source.cik,
        accession_number=source.accession_number,
        raw_content_hash=source.content_hash,
        parser_input_hash=source.parser_input_hash,
        parser_fact_digest=entry.fact_digest,
        unit="iso4217:USD",
        currency="USD",
        periods=tuple(periods),
    )
    try:
        for rule in rules.periods:
            evaluate_period_rule(
                rules, rule, tuple(selected[k] for k in rule.source_references())
            )
    except AccountingRoleError as error:
        return DepreciationSelection(reason_codes=(error.code,))
    if security_id is not None:
        rules = AccountingRoleRuleSetV1.model_validate(
            {
                **rules.model_dump(exclude={"protocol", "security_id"}),
                "security_id": security_id,
            }
        )
    return DepreciationSelection(
        rules=rules,
        selected=tuple(selected[k] for k in sorted(selected)),
    )
