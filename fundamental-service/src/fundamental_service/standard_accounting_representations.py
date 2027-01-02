"""Typed dispatch for standard source-bound accounting representations."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

from .accounting_roles import AccountingRoleRules
from .parser_output_contracts import ParsedXbrlFactV1
from .award_disclosures import AWARD_DISCLOSURE_ROLES
from .award_disclosure_mapping import select_award_disclosure
from .common_stock_mapping import (
    COMMON_STOCK,
    common_stock_component_present,
    select_common_stock,
)
from .composite_debt_mapping import (
    ROLE_CURRENT as COMPOSITE_CURRENT_DEBT,
    ROLE_NONCURRENT as COMPOSITE_NONCURRENT_DEBT,
    composite_debt_present,
    select_composite_debt,
)
from .current_debt_mapping import (
    CURRENT_DEBT,
    current_debt_components_present,
    select_current_debt,
)
from .lease_liability_mapping import (
    lease_liability_concept,
    registered_finance_lease_absence_concept,
    select_lease_liability,
    select_registered_finance_lease_absence,
)
from .original_issuer import OriginalIssuerEvidenceV1

if TYPE_CHECKING:
    from .mapping_input_identity import MappingInputDigests


class AccountingSelection(Protocol):
    @property
    def rules(self) -> AccountingRoleRules | None: ...
    @property
    def selected(self) -> tuple[ParsedXbrlFactV1, ...]: ...
    @property
    def reason_codes(self) -> tuple[str, ...]: ...


@dataclass(frozen=True)
class AccountingRepresentation:
    source_concept: str
    select: Callable[[OriginalIssuerEvidenceV1, str | None], AccountingSelection]
    direct_overlap_exclusion: bool = False


def standard_accounting_representation(
    original: OriginalIssuerEvidenceV1,
    normalized_field: str,
    *,
    input_digests: MappingInputDigests | None = None,
) -> AccountingRepresentation | None:
    if normalized_field in AWARD_DISCLOSURE_ROLES:
        return AccountingRepresentation(
            f"classified:{normalized_field}",
            lambda evidence, security: select_award_disclosure(
                evidence, normalized_field, security_id=security
            ),
        )
    if (
        normalized_field == "current_interest_bearing_debt"
        and current_debt_components_present(original)
    ):
        return AccountingRepresentation(
            CURRENT_DEBT,
            lambda evidence, security: select_current_debt(
                evidence, security_id=security
            ),
        )
    if normalized_field in {
        COMPOSITE_CURRENT_DEBT,
        COMPOSITE_NONCURRENT_DEBT,
    } and composite_debt_present(original, normalized_field):
        return AccountingRepresentation(
            f"components:{normalized_field}:composite-debt-minus-finance-lease",
            lambda evidence, security: select_composite_debt(
                evidence, normalized_field, security_id=security
            ),
        )
    if (
        normalized_field == "common_shares_outstanding"
        and common_stock_component_present(original)
    ):
        return AccountingRepresentation(
            COMMON_STOCK,
            lambda evidence, security: select_common_stock(
                evidence, security_id=security
            ),
        )
    finance_lease_absence = registered_finance_lease_absence_concept(
        original, normalized_field
    )
    if finance_lease_absence is not None:
        return AccountingRepresentation(
            finance_lease_absence,
            lambda evidence, _security: select_registered_finance_lease_absence(
                evidence, normalized_field
            ),
        )
    lease = lease_liability_concept(original, normalized_field)
    if lease is not None:
        return AccountingRepresentation(
            lease,
            lambda evidence, security: select_lease_liability(
                evidence,
                normalized_field,
                security_id=security,
                input_digests=input_digests,
            ),
            direct_overlap_exclusion=True,
        )
    return None
