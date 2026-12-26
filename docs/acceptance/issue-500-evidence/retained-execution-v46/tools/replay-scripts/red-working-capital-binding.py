from __future__ import annotations

import json
from datetime import UTC, date, datetime
from decimal import Decimal

from fundamental_service.contracts import (
    IdentityV1,
    QualityStatus,
    SourceRecordV1,
    SourceRole,
    SourceSnapshotV1,
)
from fundamental_service.serialization import sha256_digest
from fundamental_service.valuation_requirements import (
    composite_working_capital_requirements_profile,
)
from fundamental_service.working_capital import InclusionScenariosV1
from fundamental_service.working_capital_preparation import (
    ValuationWorkingCapitalRecipeV1,
    WorkingCapitalExclusionRecipeV1,
    WorkingCapitalPeriodRecipeV1,
    bind_working_capital_recipe,
)


def retained_snapshot() -> SourceSnapshotV1:
    valuation_timestamp = datetime(2026, 12, 16, 13, 2, 47, tzinfo=UTC)
    source = SourceRecordV1(
        source_id="sec-filing",
        uri="https://www.sec.gov/Archives/edgar/data/19871/000001987126000004/cvr-20251231.htm",
        role=SourceRole.FILING,
        available_at=datetime(2026, 3, 24, 19, 31, 53, tzinfo=UTC),
        captured_at=valuation_timestamp,
        http_status=200,
        media_type="text/html",
        terms_reference="https://www.sec.gov/terms.htm",
        content_hash="570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1",
        parser_input_hash="59b6fcd05984a333f10b208a0e2d04277eb64720b20517ad22f065d500f01b8d",
        parser_version="arelle-2.47.4",
        accession_number="0000019871-26-000004",
        form="10-K",
        filing_date=date(2026, 3, 24),
        filed_at=datetime(2026, 3, 24, 19, 31, 53, tzinfo=UTC),
        filing_version="original",
    )
    payload = {
        "contract_version": "fundamental.v1",
        "snapshot_id": "retained-cvr-red-bind",
        "identity": IdentityV1(
            issuer_id="0000019871",
            issuer_name="Chicago Rivet & Machine Co.",
            domicile="US",
            reporting_basis="us-gaap",
            security_id="CVR",
            share_class="common_stock",
            currency="USD",
        ),
        "valuation_timestamp": valuation_timestamp,
        "captured_at": valuation_timestamp,
        "source_records": (source,),
        "parser_version": "arelle-2.47.4",
        "policy_version": "source-bound-us-gaap-v53",
        "coverage_status": QualityStatus.PROVISIONAL,
    }
    candidate = SourceSnapshotV1.model_construct(**payload)
    payload["manifest_digest"] = sha256_digest(
        candidate.model_dump(exclude={"manifest_digest", "snapshot_id"})
    )
    return SourceSnapshotV1(**payload)


def retained_red_recipe() -> ValuationWorkingCapitalRecipeV1:
    exclusions = tuple(
        WorkingCapitalExclusionRecipeV1(
            account_class=role,
            mapped_fact_role=role,
            state="reported",
            rationale="retained audit has no canonical exclusion fact",
        )
        for role in sorted(
            (
                "cash_and_equivalents",
                "short_term_investments",
                "current_interest_bearing_debt",
                "current_operating_lease_liabilities",
                "current_finance_lease_liabilities",
            )
        )
    )
    periods = tuple(
        WorkingCapitalPeriodRecipeV1(
            accession_number="0000019871-26-000004",
            period_end=date(year, 12, 31),
            exclusions=exclusions,
            asset_residual=InclusionScenariosV1(
                low=Decimal("0.8"),
                central=Decimal("0.9"),
                high=Decimal("1.0"),
                rationale="explicit retained audit red control",
            ),
            liability_residual=InclusionScenariosV1(
                low=Decimal("0.8"),
                central=Decimal("0.9"),
                high=Decimal("1.0"),
                rationale="explicit retained audit red control",
            ),
            perimeter_rationale="retained audit red control requires explicit exclusions",
        )
        for year in (2023, 2024, 2025)
    )
    return ValuationWorkingCapitalRecipeV1(
        model_id="fcff_dcf",
        model_version="fcff_dcf-v2",
        requirements_profile_digest=composite_working_capital_requirements_profile(
            "fcff_dcf", operating_only=False
        ).digest,
        mapping_version="source-bound-us-gaap-v53",
        periods=periods,
    )


def main() -> None:
    binding = bind_working_capital_recipe(
        retained_red_recipe(), (), snapshot=retained_snapshot()
    )
    print(
        json.dumps(
            {
                "status": "BLOCKED",
                "first_required_role": "operating_current_receivables",
                "candidate_fact_count": len(binding.candidate_facts),
                "missing_count": len(binding.missing_evidence),
                "missing_evidence": binding.missing_evidence,
                "policy_bound": binding.policy is not None,
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
