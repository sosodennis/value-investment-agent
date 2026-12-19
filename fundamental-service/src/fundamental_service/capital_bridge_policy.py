"""Shared source-observation policy for exact and conditional equity bridges."""

from decimal import Decimal
from itertools import combinations
from collections.abc import Iterable, Mapping

from .contracts import CanonicalFactV1, SourceSnapshotV1
from .serialization import sha256_digest
from .valuation_requirements import valuation_requirements_profile


class CapitalBridgePolicyError(ValueError):
    def __init__(self, code: str, message: str, *, field: str | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.field = field


_SHARE_FIELDS = {
    "common_shares_outstanding",
    "other_share_classes",
}
_NONNEGATIVE_CAPITAL_FIELDS = {
    "cash_and_equivalents",
    "current_interest_bearing_debt",
    "long_term_interest_bearing_debt",
    "convertible_instruments",
    "preferred_claims",
    "current_operating_lease_liabilities",
    "long_term_operating_lease_liabilities",
    "current_finance_lease_liabilities",
    "long_term_finance_lease_liabilities",
}


def _normalized_unit(unit: str) -> str:
    return unit.replace("iso4217:", "").replace("xbrli:", "")


def require_capital_fact_units(
    capital_facts: Mapping[str, CanonicalFactV1], *, currency: str
) -> None:
    for role, fact in capital_facts.items():
        if not isinstance(fact.value, Decimal) or not fact.value.is_finite():
            raise CapitalBridgePolicyError(
                "CAPITAL_FACT_VALUE_INVALID",
                f"{role} requires a finite numeric source value",
                field=role,
            )
        is_share = role in _SHARE_FIELDS
        expected_unit = "shares" if is_share else currency
        normalized_unit = _normalized_unit(fact.unit)
        if (
            normalized_unit != expected_unit
            or _normalized_unit(fact.context.unit_qname) != expected_unit
            or fact.currency != (None if is_share else currency)
        ):
            raise CapitalBridgePolicyError(
                "CAPITAL_FACT_UNIT_MISMATCH",
                f"{role} requires {expected_unit} with matching currency and context unit",
                field=role,
            )
        if role in _NONNEGATIVE_CAPITAL_FIELDS and fact.value < 0:
            raise CapitalBridgePolicyError(
                "CAPITAL_FACT_SIGN_INVALID",
                f"{role} cannot be negative in the EV-to-equity bridge",
                field=role,
            )
        if role == "common_shares_outstanding" and fact.value <= 0:
            raise CapitalBridgePolicyError(
                "CAPITAL_FACT_SIGN_INVALID",
                "common shares outstanding must be positive",
                field=role,
            )
        if role == "other_share_classes" and fact.value < 0:
            raise CapitalBridgePolicyError(
                "CAPITAL_FACT_SIGN_INVALID",
                "other share classes cannot reduce diluted shares",
                field=role,
            )


def capital_role_overlap_pairs(
    role_facts: Mapping[str, Iterable[CanonicalFactV1]],
) -> dict[str, tuple[str, ...]]:
    observations: dict[str, set[str]] = {}
    for role, facts in role_facts.items():
        observations[role] = set()
        for fact in facts:
            if (
                isinstance(fact.value, Decimal)
                and fact.value.is_finite()
                and fact.value.is_zero()
            ):
                continue
            observations[role].update(_positive_observation_keys(fact))
    overlaps: dict[str, set[str]] = {}
    for left, right in combinations(sorted(observations), 2):
        if observations[left] & observations[right]:
            overlaps.setdefault(left, set()).add(right)
            overlaps.setdefault(right, set()).add(left)
    return {role: tuple(sorted(matches)) for role, matches in sorted(overlaps.items())}


def require_disjoint_capital_roles(
    role_facts: Mapping[str, Iterable[CanonicalFactV1]],
) -> None:
    overlaps = capital_role_overlap_pairs(role_facts)
    if overlaps:
        details = "; ".join(
            f"{role} overlaps {', '.join(matches)}"
            for role, matches in overlaps.items()
        )
        raise CapitalBridgePolicyError(
            "CAPITAL_BRIDGE_ROLE_OVERLAP",
            f"capital bridge roles cannot count the same source observation twice: {details}",
        )


def _positive_observation_keys(fact: CanonicalFactV1) -> set[str]:
    evidence = fact.accounting_evidence
    if evidence is None:
        return {
            sha256_digest(
                {
                    "issuer": fact.issuer_id,
                    "concept": fact.concept,
                    "instant": fact.instant,
                    "start": fact.period_start,
                    "end": fact.period_end,
                    "unit": fact.unit.removeprefix("iso4217:"),
                    "dimensions": tuple(
                        sorted(
                            (
                                (dimension["name"], dimension["member"])
                                if isinstance(dimension, dict)
                                else (dimension.name, dimension.member)
                            )
                            for dimension in fact.context.dimensions
                        )
                    ),
                }
            )
        }
    positive = {
        component.parsed_fact_digest
        for component in evidence.period_rule.components
        if component.sign == 1
    }
    return {
        sha256_digest(
            {
                "issuer": fact.issuer_id,
                "concept": observation.concept,
                "instant": observation.instant,
                "start": observation.period_start,
                "end": observation.instant or observation.period_end,
                "unit": (observation.unit or "").removeprefix("iso4217:"),
                "dimensions": tuple(sorted(observation.dimensions)),
            }
        )
        for observation in evidence.source_facts
        if observation.is_numeric and sha256_digest(observation) in positive
    }


def require_disjoint_non_operating_assets(
    capital_facts: dict[str, CanonicalFactV1],
    facts: tuple[CanonicalFactV1, ...],
    snapshot: SourceSnapshotV1,
) -> None:
    asset = capital_facts["non_operating_assets"]
    cash = capital_facts["cash_and_equivalents"]
    if (
        asset.instant != cash.instant
        or asset.source.content_hash != cash.source.content_hash
        or asset.accession_number != cash.accession_number
        or asset.currency != snapshot.identity.currency
        or asset.unit not in {asset.currency, f"iso4217:{asset.currency}"}
        or asset.context.dimensions
        or asset.context.consolidation_scope != "consolidated"
        or not isinstance(asset.value, Decimal)
        or not asset.value.is_finite()
        or asset.value < 0
    ):
        raise CapitalBridgePolicyError(
            "NON_OPERATING_ASSET_SCOPE_INVALID",
            "non-operating assets require a nonnegative consolidated currency amount at the cash balance date",
        )
    operating_fields = valuation_requirements_profile("fcff_dcf").annual_instant_fields
    used = _positive_observation_keys(cash)
    for fact in facts:
        if fact.normalized_field in operating_fields and fact.instant == asset.instant:
            used.update(_positive_observation_keys(fact))
    if _positive_observation_keys(asset) & used:
        raise CapitalBridgePolicyError(
            "NON_OPERATING_ASSET_OVERLAP",
            "non-operating assets cannot reuse cash or operating working-capital observations",
        )
