# Precision Optics September 30, 2026 source preflight

This is a bounded source preflight for Precision Optics Corporation (`POCI`,
CIK `0000867840`, SIC `3845`). It is not an admitted share-claims artifact,
trusted release, formal calculation, or positive #500 result.

## Proposed tuple

- Measurement date: `2026-09-30`
- Security: `POCI`
- Model candidate: `fcff_dcf-v2`
- Q3 common shares: `10,994,430`

## Retained originals

| Source | Accession / period | Raw SHA-256 | Use |
| --- | --- | --- | --- |
| FY2024 10-K | `0001683168-24-006760`, 2024-06-30 | `13eceda51d13d7ff96c105a518d88e862086c8a3c298fe05cdaedda97abf54ac` | Annual FCFF source screen |
| FY2025 10-K | `0001683168-25-007305`, 2025-06-30 | `5b2c1a0867bc5b49201536cfb67fb02b37468a34258b2c9b2abc27991cdaea5c` | Annual FCFF source screen |
| FY2026 10-K | `0001683168-26-007462`, 2026-06-30 | `40c0836d77f763461409f8297bc1a8a6e5d2007aa819c995ef1535a6a70fe0cc` | Annual FCFF source screen |
| Q3 10-Q | `0001683168-26-008853`, 2026-09-30 | `1c2b3834e41c9985459a58585a5edfff0e4b7e9b262174cf0d801d587b466234` | Common shares, awards, warrants, Q3 financial facts |

## Role disposition at September 30, 2026

| Required role | Status | Source observation | Disposition |
| --- | --- | --- | --- |
| `common_shares_outstanding` | Present | Balance sheet reports `10,994,430` issued and outstanding shares at 2026-09-30. | Candidate fact only. Public automatic mapping and release admission have not run. |
| `equity_awards` | Present and non-empty | Q3 option roll-forward reports `1,709,909` options outstanding, weighted-average exercise price `$4.81`, and weighted-average contractual life `6.50 years`. | Strong candidate inventory evidence. Grant-level terms and public dilution admission remain unverified. |
| `warrants` | Present and non-empty | Q3 reports `159,722` underwriter warrants, exercise price `$4.21`, expiration March 27, 2031, and all outstanding/unexercised at 2026-09-30. | Strong candidate inventory evidence. Public owner admission remains unverified. |
| `convertible_instruments` | Unresolved | Q3 does not provide a dated issuer-wide absence witness or convertible-instrument inventory. | First unproved required role. Do not infer zero from silence. |
| `rights` | Unresolved | No complete same-date rights disposition is established by this source. | No absence inferred. |
| `other_share_claims` | Unresolved | No complete all-holder disposition is established. | No absence inferred. |
| `other_share_classes` | Candidate single-class evidence | Balance sheet presents one common-stock class and no preferred-stock line. | Structural evidence only. Public class-scope admission remains unverified. |

The Q3 source is stronger than an empty-award candidate because it gives exact
same-period options and warrants quantities and terms. It still cannot be
frozen as a positive tuple until the public share-claims owner admits every
required category, especially convertible instruments, rights and other
claims. A non-empty award inventory will also require an eligible quote under
the existing treasury-stock dilution policy.

The three annual filings contain operating cash-flow statements for the
FY2024-FY2026 history window. This preflight does not claim that the FCFF
roles have passed annual mapping, tax, capex, D&A, market policy or release
owners.

## Annual FCFF source screen

The retained annual originals expose the following aligned source rows. Values
are USD and period ends are June 30. The capex row is an investing-cash-flow
total where the filing combines property/equipment and patent costs, so it is
not yet a registered capital-expenditure role.

| Period | Accession | Operating loss | Income-tax provision | D&A | Investing cash used / capex candidate | Owner status |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| FY2024 | `0001683168-24-006760` | `-2,724,333` | `1,936` | `212,382` | `293,883` | Source present, mapping not run |
| FY2025 | `0001683168-25-007305` | `-5,551,291` | `1,936` | `212,439` | `233,473` | Source present, mapping not run |
| FY2026 | `0001683168-26-007462` | `-3,508,608` | `4,958` | `279,277` | `429,350` | Source present, mapping not run |

The Q3 10-Q separately reports D&A of `65,271` for the three months ended
September 30, 2026 and operating loss / net loss for the quarter. Those Q3
facts are not substituted into the annual FCFF history. Tax normalization,
capex perimeter, working capital, forecast composition and the three-year
annual mapping release remain unproved.

## Reproduction

```sh
fundamental-service/.venv/bin/python \
docs/acceptance/issue-500-evidence/poci-share-claims-preflight-2026-09-30/verify_preflight.py
```

Expected output begins with `PASS_SOURCE_PREFLIGHT_CONDITIONAL_NO_GO`. The
verifier checks all four raw and compressed hashes and the Q3/annual source
anchors. It does not call Service, release, calculation, Workspace or Decimal
entrypoints.

## Next owner action and stop condition

Run the retained Q3 source through the public issuer-wide share-claims and
award-evidence entrypoints. Preserve exact fact IDs, grant/warrant terms,
source hashes, periods and cutoff. Stop the candidate if convertible
instruments, rights or other claims cannot be admitted without inferring
absence. If share claims pass, independently verify the quote policy, three
annual FCFF roles, capital bridge, market policy and release before freezing a
positive tuple.

## Retained Main Street Bank debt lineage

The Q3 note identifies the following current debt perimeter: the October 4,
2021 term loan, the associated revolver (with no borrowings at the measurement
date), and the June 2, 2023 permanent working-capital loan. It says there
were no other changes or modifications beyond the September 25, 2026 third
amendment. The following SEC originals are retained under
`originals/debt-contracts/` and independently hash-verified by the source
verifier.

| Instrument source | Accession | Effective date | Raw SHA-256 |
| --- | --- | --- | --- |
| Original Loan Agreement | `0001683168-21-004762` | 2021-10-04 | `c160bc09599c44e6bbae191ddb6e01ead8975edba2588bebd425061b969ea12f` |
| Demand Revolving Line of Credit Note | `0001683168-21-004762` | 2021-10-04 | `590a587c57d8c994d87982503f3d1fc5c14e943f84052ff826233c4fb7d116c1` |
| Term Note | `0001683168-21-004762` | 2021-10-04 | `8764ffbf2d731ec5b100e32431be712b48e922605f830b937fd78d4b1ed4babc` |
| Second Loan Agreement Amendment | `0001683168-23-003966` | 2023-06-02 | `8fa5a7d46f6a096202ed92352f2315788ddc51432d7c9899afaadfe87784c583` |
| Permanent Working Capital Promissory Note | `0001683168-23-003966` | 2023-06-02 | `6eef1e87649b6f2205ac04f8fd7bd74a238b61b98fac287a3a3ce1eda0820809` |
| Second Revolver Amendment | `0001683168-23-003966` | 2023-06-02 | `aa8283e10087f7b12f4794629a0d43ba7aa1e3f7cde8081eba1c3c05f7e152f5` |
| Term Note Modification | `0001683168-24-006760` | 2024-09-30 | `9def0135efb16faec143f0f153444197f9a33300b7bc905249106e9a72c3b261` |
| Working Capital Note Modification | `0001683168-24-006760` | 2024-09-30 | `78452b1b357c2e139cd06a2badeee9fa955a9e1dd9b766540d76283ffa3489ce` |
| Third Loan Agreement Amendment | `0001683168-26-007462` | 2026-09-25 | `a253fe049d7807687fa53fe23ff2f55aeb970252d79d1b2b70e1c788021565f9` |
| Bank waiver letter | `0001683168-26-007462` | 2026-09-25 | `32603eff41058dbdff3ae50470b661901ef2da6c6d674156c75ede18738fb2bc` |

The 2023 second amendment and Q3 disclosure refer to a first amendment dated
May 17, 2022. A standalone exhibit for that amendment was not found in the
issuer's targeted 2022 SEC filing indexes and is not included here. The
retained contract packet therefore does not establish a complete amendment
chain.

The source screen found no `convertible`, `conversion`, `convert into`, or
`exchangeable` wording in these contract bodies. That lexical result is not an
issuer-wide absence witness. The public share-claims owner currently refuses
all enumerated `instrument_refs` because it has no calculation owner for
contract instrument artifacts. The first unproved judgment is whether this
partial contract lineage, including the missing May 2022 amendment, can be
completed and reconciled to the Q3 debt rows, then classified through a typed
public owner contract without relying on silence. The retained artifacts make
that a concrete owner design question. They do not support
`convertible_instruments=0` yet.

## Public owner audit

The retained Q3 filing was also checked against the existing source-review
helpers without constructing a synthetic POCI release. At measurement date
2026-09-30, `_balance_sheet_has_only_common_class` returned `False` for the
retained Q3 filing. The whole-source `_has_conflicting_claim_disclosure`
returned `True` for `equity_awards` and `warrants`, matching the disclosed
1,709,909 outstanding options and 159,722 outstanding warrants. The absence
matcher only returns true for a supplied witness passage; the Q3 filing has no
convertible-instrument absence passage. No `IssuerWideShareClaimsCoverageV1`
was constructed or submitted through the public verification entrypoint, so
these helper outputs are owner diagnostics rather than admission.

Exact command from the PR worktree:

```sh
PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python - <<'PY'
import gzip
from datetime import date
from pathlib import Path

from fundamental_service.equity_coverage import (
    _balance_sheet_has_only_common_class,
    _has_conflicting_claim_disclosure,
    visible_disclosure_text,
)

source = Path(
    "docs/acceptance/issue-500-evidence/"
    "poci-share-claims-preflight-2026-09-30/originals/"
    "poci_i10q-093026.htm.gz"
)
text = visible_disclosure_text(gzip.decompress(source.read_bytes()))
measurement_date = date(2026, 9, 30)
print(
    "single_common_class_structural=",
    _balance_sheet_has_only_common_class(
        text, measurement_date=measurement_date
    ),
)
for category in ("equity_awards", "warrants"):
    print(
        category,
        _has_conflicting_claim_disclosure(
            category, text, measurement_date=measurement_date
        ),
    )
PY
```

Result was `single_common_class_structural=False`,
`equity_awards=True`, `warrants=True`, exit 0. This confirms that the
source-only packet has not passed share-class or positive-instrument owner
admission. POCI remains conditional NO-GO at `convertible_instruments`.
