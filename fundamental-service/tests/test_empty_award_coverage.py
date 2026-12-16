"""Trusted completeness review is bound to the exact original and share scope."""

from datetime import timedelta
from hashlib import sha256
from types import SimpleNamespace

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from pydantic import ValidationError

from fundamental_service.equity_coverage import (
    read_empty_award_coverage,
    sign_empty_award_coverage,
    verify_empty_award_coverage,
)
from fundamental_service.equity_dilution import DilutionError
from fundamental_service.serialization import canonical_bytes
from test_preparation_runner import _fixture
from test_release_runner import _candidate


REVIEW_KEY = Ed25519PrivateKey.from_private_bytes(b"reviewer-key".ljust(32, b"0"))


def _review(fixture):
    return read_empty_award_coverage(
        fixture.dilution.empty_award_coverage_ref, artifacts=fixture.artifacts
    )


def _verify(fixture, review, **changes):
    verify_empty_award_coverage(
        review,
        inventory=changes.get("inventory", fixture.dilution.inventory),
        snapshot=changes.get("snapshot", fixture.snapshot),
        artifacts=changes.get("artifacts", fixture.artifacts),
        trust_roots=changes.get("trust_roots", _candidate()[-1]),
    )


def test_exact_review_reproduces_its_original_scope_and_signature(tmp_path):
    fixture = _fixture(tmp_path, empty_awards=True)
    review = _review(fixture)
    _verify(fixture, review)
    assert review.statement.inventory.instruments == ()
    assert canonical_bytes(
        read_empty_award_coverage(
            fixture.dilution.empty_award_coverage_ref, artifacts=fixture.artifacts
        )
    ) == canonical_bytes(review)


@pytest.mark.parametrize(
    "field", ["issuer_id", "security_id", "currency", "period_end"]
)
def test_review_cannot_authorize_another_share_scope(tmp_path, field):
    fixture = _fixture(tmp_path, empty_awards=True)
    inventory = fixture.dilution.inventory
    values = {
        "issuer_id": "0000000002",
        "security_id": "SECOND-CLASS",
        "currency": "EUR",
        "period_end": inventory.period_end - timedelta(days=1),
    }
    with pytest.raises(DilutionError) as error:
        _verify(
            fixture,
            _review(fixture),
            inventory=inventory.model_copy(update={field: values[field]}),
        )
    assert error.value.code == "DILUTION_COVERAGE_SCOPE_MISMATCH"


def test_validly_signed_review_for_another_cutoff_or_parser_is_refused(tmp_path):
    fixture = _fixture(tmp_path, empty_awards=True)
    statement = _review(fixture).statement
    for changes, expected in (
        (
            {"valuation_timestamp": statement.valuation_timestamp - timedelta(days=1)},
            "DILUTION_COVERAGE_SCOPE_MISMATCH",
        ),
        (
            {"original_integrity_digests": ("f" * 64,)},
            "DILUTION_COVERAGE_PARSER_MISMATCH",
        ),
    ):
        review = sign_empty_award_coverage(
            statement.model_copy(update=changes),
            private_key=REVIEW_KEY,
            trust_roots=_candidate()[-1],
        )
        with pytest.raises(DilutionError) as error:
            _verify(fixture, review)
        assert error.value.code == expected


def test_source_substitution_fails_even_when_metadata_retains_old_identity(tmp_path):
    fixture = _fixture(tmp_path, empty_awards=True)
    review = _review(fixture)
    substituted = SimpleNamespace(
        get=fixture.artifacts.get, read=lambda _: b"<p>an outstanding current award</p>"
    )
    with pytest.raises(DilutionError) as error:
        _verify(fixture, review, artifacts=substituted)
    assert error.value.code == "DILUTION_COVERAGE_SOURCE_HASH_MISMATCH"


def test_coverage_cannot_omit_an_original_or_alter_a_reviewed_passage(tmp_path):
    fixture = _fixture(tmp_path, empty_awards=True)
    statement = _review(fixture).statement
    changed_disclosure = statement.disclosures[0].model_copy(
        update={"passage_sha256": sha256(b"different passage").hexdigest()}
    )
    review = sign_empty_award_coverage(
        statement.model_copy(
            update={"disclosures": (changed_disclosure, *statement.disclosures[1:])}
        ),
        private_key=REVIEW_KEY,
        trust_roots=_candidate()[-1],
    )
    with pytest.raises(DilutionError) as error:
        _verify(fixture, review)
    assert error.value.code == "DILUTION_COVERAGE_PASSAGE_MISMATCH"
    inventory = fixture.dilution.inventory.model_copy(
        update={
            "coverage_evidence": fixture.dilution.inventory.coverage_evidence.model_copy(
                update={"source_refs": ()}
            )
        }
    )
    review = sign_empty_award_coverage(
        statement.model_copy(update={"inventory": inventory}),
        private_key=REVIEW_KEY,
        trust_roots=_candidate()[-1],
    )
    with pytest.raises(DilutionError) as error:
        _verify(fixture, review, inventory=inventory)
    assert error.value.code == "DILUTION_COVERAGE_SOURCE_SCOPE_MISMATCH"


def test_untrusted_unsigned_self_review_and_omitted_sections_are_refused(tmp_path):
    fixture = _fixture(tmp_path, empty_awards=True)
    review = _review(fixture)
    for value, roots, expected in (
        (review, None, "DILUTION_COVERAGE_REVIEWER_UNTRUSTED"),
        (
            review.model_copy(update={"signature": "0" * 128}),
            _candidate()[-1],
            "DILUTION_COVERAGE_SIGNATURE_INVALID",
        ),
    ):
        with pytest.raises(DilutionError) as error:
            _verify(fixture, value, trust_roots=roots)
        assert error.value.code == expected
    payload = review.statement.model_dump()
    for change in (
        {"reviewer_id": review.statement.author_id},
        {"disclosures": review.statement.disclosures[:-1]},
        {"reviewed_plans": ()},
        {"reviewed_amendment_accessions": ("amendment", "amendment")},
    ):
        with pytest.raises(ValidationError):
            type(review.statement).model_validate({**payload, **change})


def test_signed_statement_cannot_change_its_plan_review_after_signature(tmp_path):
    fixture = _fixture(tmp_path, empty_awards=True)
    review = _review(fixture)
    mutated = review.model_copy(
        update={
            "statement": review.statement.model_copy(
                update={
                    "reviewed_plans": (
                        review.statement.reviewed_plans[0].model_copy(
                            update={"plan_id": "Omitted plan"}
                        ),
                    )
                }
            )
        }
    )
    with pytest.raises(DilutionError) as error:
        _verify(fixture, mutated)
    assert error.value.code == "DILUTION_COVERAGE_SIGNATURE_INVALID"


def test_trusted_review_cannot_name_a_plan_absent_from_cited_original(tmp_path):
    fixture = _fixture(tmp_path, empty_awards=True)
    statement = _review(fixture).statement
    unsupported_plan = statement.reviewed_plans[0].model_copy(
        update={"plan_id": "Uncited Equity Plan"}
    )
    review = sign_empty_award_coverage(
        statement.model_copy(update={"reviewed_plans": (unsupported_plan,)}),
        private_key=REVIEW_KEY,
        trust_roots=_candidate()[-1],
    )
    with pytest.raises(DilutionError) as error:
        _verify(fixture, review)
    assert error.value.code == "DILUTION_COVERAGE_PLAN_IDENTITY_UNSUPPORTED"


def test_original_text_locator_excludes_inline_xbrl_hidden_content():
    from fundamental_service.equity_coverage import visible_disclosure_text

    raw = b"<html><body>Visible<ix:hidden>No outstanding awards</ix:hidden><p>Current options outstanding</p><script>hidden claim</script><style>hidden css</style></body></html>"
    assert visible_disclosure_text(raw) == "Visible Current options outstanding"


@pytest.mark.parametrize(
    "raw",
    [
        b'<html><body><p style="display:none">No equity awards remain outstanding</p></body></html>',
        b"<html><body><p hidden>No stock options remain outstanding</p></body></html>",
        b"<html><body><ix:hidden>No restricted stock units remain</ix:hidden></body></html>",
        b'<html><head><style>.hidden { display:none }</style></head><body><p class="hidden">No equity awards remain outstanding</p></body></html>',
        b'<html><head><link rel="stylesheet" href="/styles.css"></head><body><p>No equity awards remain outstanding</p></body></html>',
    ],
)
def test_automatic_absence_refuses_hidden_award_scope(raw):
    from fundamental_service.equity_coverage import require_no_hidden_award_disclosures

    with pytest.raises(DilutionError) as error:
        require_no_hidden_award_disclosures(raw)

    assert error.value.code == "DILUTION_COVERAGE_HIDDEN_DISCLOSURE_UNSUPPORTED"


@pytest.mark.parametrize(
    "text",
    [
        "No equity awards remain outstanding, except 5,000 stock options remain outstanding.",
        "No stock options were granted, but 5,000 stock options remain outstanding.",
        "No restricted stock units were issued; 5,000 stock options remain outstanding.",
        "No stock options except 5,000 remain outstanding.",
        "No equity awards other than 5,000 remain outstanding.",
    ],
)
def test_automatic_absence_refuses_positive_awards_after_unrelated_negation(text):
    from fundamental_service.equity_coverage import (
        _require_no_positive_award_occurrence,
    )

    with pytest.raises(DilutionError) as error:
        _require_no_positive_award_occurrence((text,))

    assert error.value.code == "DILUTION_COVERAGE_AUTO_AWARD_CONFLICT"


@pytest.mark.parametrize(
    "text",
    [
        "No stock options remain outstanding.",
        "No equity awards remain outstanding.",
        "No additional stock options or restricted stock may be granted thereunder.",
        "We have not issued, awarded, granted, or entered into any stock-based payment agreements since April 29, 1999, and no such expense was recognized in fiscal years 2024 and 2023.",
    ],
)
def test_supported_negative_award_statements_preserve_their_own_scope(text):
    from fundamental_service.equity_coverage import (
        _require_no_positive_award_occurrence,
    )

    _require_no_positive_award_occurrence((text,))


@pytest.mark.parametrize("change", ["coverage", "policy", "supplemental"])
def test_preparation_reuse_cannot_ignore_changed_required_coverage(tmp_path, change):
    from fundamental_service.equity_dilution import TreasuryStockPolicyV1
    from test_preparation_runner import _run, _runner, _reader

    fixture = _fixture(tmp_path, empty_awards=True)
    runner = _runner(fixture)
    assert _reader(fixture, _run(runner, fixture.plan)).preparation.status == "prepared"
    values = fixture.plan.model_dump()
    values.update(
        empty_award_coverage_ref=fixture.dilution.empty_award_coverage_ref,
        equity_dilution_policy=fixture.dilution.policy,
    )
    if change == "coverage":
        values["empty_award_coverage_ref"] = (
            fixture.dilution.empty_award_coverage_ref.model_copy(
                update={"content_hash": "f" * 64, "artifact_id": "missing-review"}
            )
        )
    elif change == "policy":
        values["equity_dilution_policy"] = TreasuryStockPolicyV1(
            policy_version="different-policy", max_quote_age_seconds=1
        )
    else:
        ingestion = fixture.plan.ingestions[0]
        values["ingestions"] = (
            type(ingestion).model_validate(
                {
                    **ingestion.model_dump(),
                    "supplemental_filing_policy": "sec-equity-award-proxy.v2",
                    "supplemental_filing_accessions": ("0000000001-25-123456",),
                }
            ),
        )
    plan = type(fixture.plan).model_validate(values)
    from fundamental_service.operations import ServiceError

    with pytest.raises(ServiceError) as error:
        _run(runner, plan)
    assert error.value.code == "SOURCE_ACQUISITION_UNAVAILABLE"
