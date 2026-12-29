# NewMarket Q3 2026 share-claims source preflight

This preflight updates the earlier NewMarket screen to the latest retained
quarterly filing for the September 30, 2026 measurement date. It does not
create an admitted share-claims coverage artifact, a release, or a valuation.

## Retained source identity

| Source | Identity | Raw SHA-256 | Availability |
| --- | --- | --- | --- |
| Form 10-Q primary `neu-20260930.htm` | CIK `0001282637`, accession `0001282637-26-000020`, report date `2026-09-30`, filed `2026-10-29` | `71e7a73ab20d0bd433e4f2bb82225612cb4d2ef2b1384092739f8f500507f408` | Before the prospective candidate cutoff |
| SEC accession index | Same accession | `afe8ddea49c9c9e3010710b81c014f58632ebab7d51211b1bfbbe4498cfeac93` | Retained filing identity |
| SEC submissions response | CIK `0001282637` | `f4c940c83f69d6c2c792defce9e6508da2610f2986098fb7cf462aea776ff6c5` | Retained filing-history scope |

The original response bodies are gzip-compressed with deterministic gzip
metadata under `originals/`. `originals/manifest.json` records raw and
compressed SHA-256 values, HTTP status, response metadata, and capture time.
The filing source id is
`sec-filing:71e7a73ab20d0bd433e4f2bb82225612cb4d2ef2b1384092739f8f500507f408`.

## Source disposition at September 30, 2026

| Required role | Status | Source observation | Disposition |
| --- | --- | --- | --- |
| `common_shares_outstanding` | Present in filing | Cover page and balance sheet report `9,196,910` common shares outstanding at `2026-09-30`. | Candidate fact only. No public mapping/release verification was performed. |
| `convertible_instruments` | Unresolved | The same-date balance sheet and debt note report three outstanding debt classes, with total long-term debt of `USD 830,054 thousand`. The filing does not provide a dated issuer-wide convertible-instrument absence witness or a source-bound instrument-terms disposition. | First unproved required role. Do not infer nonconvertibility from silence or from a debt label. |
| `equity_awards` | Present, incomplete | Note 6 reports `36,943` nonvested restricted shares at `2026-09-30`. The filing also reports stock-based compensation and stock-option dilution in EPS. | Nonempty award evidence exists. It does not supply a complete all-holder instrument and terms inventory for a formal dilution calculation. |
| `warrants` | Unresolved | No complete dated category disposition is established by this source. | No absence inferred. |
| `rights` | Unresolved | No complete dated category disposition is established by this source. | No absence inferred. |
| `other_share_claims` | Unresolved | No complete dated all-holder disposition is established by this source. | No absence inferred. |
| `other_share_classes` | Candidate single-class evidence | The balance sheet presents common stock and no preferred stock line. | No complete all-class owner admission was performed. |

The source reports 9,196,910 shares on the cover and balance sheet. EPS uses
weighted-average basic and diluted shares and is not treated as a substitute
for the all-holder inventory. The older contract originals retained in
`neumarket-share-claims-source-preflight-2025-12-31/originals/contracts/`
identify debt agreements named by the annual filing. They do not by themselves
establish a complete current-date instrument disposition through the public
share-claims owner.

## Reproduction

From the repository root, run

```sh
fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/neumarket-share-claims-source-preflight-2026-09-30/verify_preflight.py
```

Expected output begins with `PASS_SOURCE_PREFLIGHT_NO_GO`. The script verifies
all retained raw and compressed hashes, the accession and filing date, the
share and award anchors, and the disclosed debt rows. It does not call a
Service mapping, release, calculation, or Workspace entrypoint.

The initial capture-harness assertion used text anchors from a different
issuer's 10-Q and exited 1 after retaining the source bytes. The corrected
verifier above uses NewMarket-specific anchors and is the reproducible result.

## Next owner action and stop condition

The first unproved judgment is whether the instruments outstanding at
`2026-09-30` can be completely enumerated and classified from source-bound
contract terms through the public issuer-wide share-claims owner. The next
owner action is to establish that inventory and preserve instrument identity,
terms, source hash, and effective period. Stop this candidate if the retained
filings and applicable contract originals cannot prove the complete
same-date all-holder disposition. A future positive tuple remains unfrozen.
