# NewMarket FY2025 share-claims source preflight

This is a source preflight for NewMarket Corporation, CIK `0001282637`, common
stock `NEU`. It is not an admitted share-claims coverage artifact, a trusted
release, or a positive valuation result. The candidate stops at the first
unproved required category.

## Retained originals

| Source | Identity | Raw SHA-256 | Filed / availability | Evidence role |
| --- | --- | --- | --- | --- |
| Form 10-K primary `neu-20251231.htm` | Accession `0001282637-26-000005`, period end `2025-12-31` | `48a4999db331439736f190ffd1512ed3642b18eb858c7f7f266465e625c61343` | Filed `2026-02-12` | Shares, stock awards, equity-plan disclosures |
| SEC accession index | Same accession | Raw SHA-256 `9d7b1c8b851fdf6e435254c6940a21f906254b4e6eab5ce98b3a990f804374bc` | Captured for source identity | Primary-document identity |
| SEC submissions response | CIK `0001282637` | Raw SHA-256 `f4c940c83f69d6c2c792defce9e6508da2610f2986098fb7cf462aea776ff6c5` | Captured for filing history | Filing-scope input |

The original files are gzip-compressed under `originals/`. The hashes above
are for the decompressed response bytes. The filing primary's raw source id is
`sec-filing:48a4999db331439736f190ffd1512ed3642b18eb858c7f7f266465e625c61343`.

## Targeted debt-instrument originals

After the first text-only screen, I fetched the exact SEC accession indexes and
exhibits named by the NewMarket 10-K debt note. The original SEC responses are
retained under `originals/contracts/`, with their decompressed hashes in
`originals/contracts/manifest.json`. Capture time is
`2026-12-29T18:53:43.514755Z`. Capture time is later than the annual filing and
does not replace each accession's SEC filing-date availability.

| Debt source | Accession and document | Raw SHA-256 | Instrument lineage |
| --- | --- | --- | --- |
| 2017 note purchase agreement | `0001193125-17-003080`, `d325688dex101.htm`, filed `2017-01-05` | `88ba1fc547ab58bc64790847838bed9dee8230a85a481ec5571daf88571ea6ac` | NewMarket Corporation $250m Note Purchase Agreement. The 2025 10-K identifies the continuing 3.78% senior notes. |
| 2021 indenture | `0001193125-21-085408`, `d125756dex41.htm`, filed `2021-03-18` | `5753181b92bdba269930eb1f6861bf1159ca19448d4047e77154ecd0294041b0` | Base indenture for debt securities in series. It is generic and by itself does not prove that a specific series is nonconvertible. |
| 2021 first supplemental indenture | Same accession, `d125756dex42.htm`, filed `2021-03-18` | `69eda9e4d4ea28747c8051b12f82e5f765e89e584486429446a8fd1e05bc7a79` | Specifically establishes the $400m 2.700% Senior Notes due 2031. |
| 2024 revolving credit agreement | `0001193125-24-014859`, `d725603dex101.htm`, filed `2024-01-25` | `3720d8f4da0a482a4db4ccb65676d0f9e8debd17dc6ce4702993ebae9b20a773` | Revolving credit agreement dated `2024-01-22`. |
| 2024 term-loan credit agreement | Same accession, `d725603dex102.htm`, filed `2024-01-25` | `bacf997dd0837b6ed39d40bcc76e8001d60b961e540e92bc5efb1b4605277b29` | Term loan agreement dated `2024-01-22`; the 2025 10-K says it was repaid in 2025. |

The 2025 10-K debt note lists the 3.78% notes, 2.70% notes and revolving
facility. It reports the term loan repaid during 2025. The retained contract
set supports targeted review of the disclosed debt lineage. It does not yet
constitute a public-owner-admitted, exhaustive issuer-wide share-claims
inventory. The 2021 base indenture expressly contemplates that securities in
other series could be convertible, so only the series-specific supplemental
indenture can be used to classify the 2.70% series.

## Category disposition at `2025-12-31`

| Required role | Status | Source-bound observation | Owner disposition |
| --- | --- | --- | --- |
| `common_shares_outstanding` | Present in source | `us-gaap:CommonStockSharesOutstanding`, context `c-28`, 9,397,364 `shares`, instant `2025-12-31`. The filing separately reports the same count as `dei:EntityCommonStockSharesOutstanding` at `2026-01-31`, context `c-3`. | Candidate fact only. Public automatic-mapping and released-fact verification have not been run for this issuer. |
| `convertible_instruments` | Source lineage found, owner admission unresolved | The 10-K lists the debt classes above, and their referenced purchase / indenture / credit agreement sources are now retained. The 10-K and debt contracts do not contain an explicit dated “no convertible instruments outstanding” passage. | **First abstaining required role.** Existing coverage owner does not accept `instrument_refs` for calculation and refuses them with `DILUTION_SHARE_CLAIMS_INSTRUMENT_UNSUPPORTED`. No zero inventory is inferred from silence. |
| `equity_awards` | Present | `us-gaap:ShareBasedCompensationArrangementByShareBasedPaymentAwardEquityInstrumentsOtherThanOptionsNonvestedNumber`, context `c-159`, 38,459 `shares` at `2025-12-31`; the stock-award activity table reports this as unvested awards. | Positive award evidence exists. The complete instrument inventory and dilution calculation are not admitted. |
| `other_share_claims` | Missing / unresolved | No complete all-holder inventory or explicit dated absence witness is established by this preflight. | Do not infer absence from silence. |
| `other_share_classes` | Missing / unresolved | This preflight did not establish a source-owner-admitted complete share-class witness for the measurement date. | Do not infer a single-class capitalization from the common-share fact alone. |
| `rights` | Candidate absence wording only | The equity-plan table says, “There are no outstanding options, rights, or warrants.” The surrounding table is introduced as information as of `2025-12-31`. | Not separately admitted by the public owner entrypoint. |
| `warrants` | Candidate absence wording only | Same equity-plan table and statement as above. | Not separately admitted by the public owner entrypoint. |

The phrase about options, rights, and warrants does not prove absence of
convertible instruments or all other share claims. The 38,459 unvested awards
also prevent treating the issuer as an empty-award case.

## Verification boundary

The decompressed hashes for the 10-K primary, accession index, submissions
response and targeted contracts were independently recomputed and match their
recorded source identities. Fact values, units, contexts and dates above were
read from the retained Inline XBRL source. No NewMarket Service snapshot,
release, parser report or normalized fact admission was produced. A separate
synthetic diagnostic called the public
`verify_issuer_wide_share_claims_coverage` entrypoint and confirmed that an
enumerated `convertible_instruments` category with `instrument_refs` is
refused as `DILUTION_SHARE_CLAIMS_INSTRUMENT_UNSUPPORTED`. It uses the existing
CVR test fixture, so it proves current owner behavior only. It does not admit
NewMarket data.

Exact command and result from the dedicated worktree
`/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync`:

```sh
fundamental-service/.venv/bin/python - <<'PY'
import gzip, hashlib, pathlib
from lxml import html
p = pathlib.Path("docs/acceptance/issue-500-evidence/neumarket-share-claims-source-preflight-2025-12-31/originals/neu-20251231.htm.gz")
raw = gzip.decompress(p.read_bytes())
assert hashlib.sha256(raw).hexdigest() == "48a4999db331439736f190ffd1512ed3642b18eb858c7f7f266465e625c61343"
text = " ".join(html.fromstring(raw).text_content().split())
assert "Unvested stock awards at December 31, 2025" in text and "38,459" in text
assert "There are no outstanding options, rights, or warrants." in text
assert "convertible" not in text.lower()
print("PASS source SHA, award row and value, option/right/warrant disclosure, no convertible term")
PY
# exit 0
```

An initial text probe assumed whitespace between table cells and failed its
assertion (exit 1). The corrected check uses independent text anchors and
passed. This serialization issue did not change the raw bytes or their hash.

The public-owner diagnostic ran from the same cwd:

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/neumarket-share-claims-source-preflight-2025-12-31/probe-instrument-refusal.py
# exit 0
# DILUTION_SHARE_CLAIMS_INSTRUMENT_UNSUPPORTED
# enumerated convertible_instruments instrument artifacts have no calculation owner
```

The first invocation of this diagnostic omitted the repository's Core import
root and exited 1 with `ModuleNotFoundError: No module named 'src'`. Adding
`finance-agent-core` to `PYTHONPATH` fixed only the harness import; the
successful diagnostic output is the owner refusal above.

The retained-source verifier command passed from this worktree:

```sh
fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/neumarket-share-claims-source-preflight-2025-12-31/verify_preflight.py
# exit 0
# PASS 11 raw source hashes, share-claims anchors and debt-contract terms
```

The first lint invocation used a nonexistent venv executable and exited 127.
`uv run --frozen --project fundamental-service ruff check ...` also exited 2
because `ruff` is not installed in this worktree environment. Both evidence
scripts passed Python syntax compilation. No production source or test file
was changed.

## Owner action and stop condition

The first unproved judgment is whether the disclosed debt-instrument lineage,
combined with source-bound contract terms and the 10-K debt table, can be
admitted as a complete nonconvertible-instrument inventory. The public owner
currently refuses all enumerated `instrument_refs` before contract-level
classification. The next owner action is a red test for a typed, source-bound
contract inventory through the public verification entrypoint. It must verify
filing membership, instrument identity, terms, effective period and complete
debt-table coverage. If the evidence cannot establish the disposition without
inferring absence from silence, keep NewMarket stopped. Passing this role
alone would not clear the other unresolved issuer-wide categories or any
other #500 acceptance criteria.
