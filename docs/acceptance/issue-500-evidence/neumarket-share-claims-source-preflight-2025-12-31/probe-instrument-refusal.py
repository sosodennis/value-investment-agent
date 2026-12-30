"""Show the current public owner disposition for enumerated instrument refs."""

from __future__ import annotations

import pathlib
import sys
import tempfile

sys.path.insert(0, "fundamental-service/tests")

from fundamental_service.equity_coverage import (  # noqa: E402
    verify_issuer_wide_share_claims_coverage,
)
from fundamental_service.equity_dilution import DilutionError  # noqa: E402
from test_issuer_share_claims_coverage import _release_bound_fixture  # noqa: E402


def main() -> None:
    with tempfile.TemporaryDirectory() as directory:
        coverage, snapshot, artifacts, facts = _release_bound_fixture(
            pathlib.Path(directory)
        )
        categories = tuple(
            item.model_copy(
                update={
                    "disposition": "enumerated",
                    "rule_id": None,
                    "disclosures": (),
                    "instrument_refs": (item.disclosures[0].source,),
                }
            )
            if item.category == "convertible_instruments"
            else item
            for item in coverage.categories
        )
        candidate = coverage.model_copy(update={"categories": categories})

        try:
            verify_issuer_wide_share_claims_coverage(
                candidate,
                snapshot=snapshot,
                artifacts=artifacts,
                released_facts=facts,
            )
        except DilutionError as error:
            if error.code != "DILUTION_SHARE_CLAIMS_INSTRUMENT_UNSUPPORTED":
                raise
            print(error.code)
            print(error)
            return

        raise AssertionError("expected the current instrument-owner refusal")


if __name__ == "__main__":
    main()
