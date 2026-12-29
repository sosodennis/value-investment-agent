# OFLX September 30, 2026 share-claims source preflight

## Decision

**NO-GO for a complete diluted-share denominator.** The Q3 filing supplies a
dated parent common-share balance and useful instrument-specific terms, but it
does not establish a complete same-date, all-holder inventory or absence
witness for every parent and consolidated-issuer share-claim category. This
preflight has not been submitted as an admitted `issuer_wide_share_claims_inventory`
artifact, and no positive issuer/model/cutoff tuple is frozen.

The first unproved judgment is the complete scope of other share classes,
convertibles, warrants, rights, and any other claims at September 30, 2026.
The 10-Q's silence on those categories is not an absence witness. Its filing
index contains the 10-Q and officer certifications, not a charter or
security-description exhibit. Older charter and security-description records
were found and retained below, but the current charter and complete amendment
chain through 2026-09-30 were not established. The FY2026 10-K index also has
no charter exhibit.

## Source identities

| Source | Accession and identity | Measurement/date | Unit and retained result | SHA-256 | Owner disposition |
| --- | --- | --- | --- | --- | --- |
| Omega Flex Q3 2026 Form 10-Q | `0001493152-26-049387`, `form10-q.htm`, [SEC original](https://www.sec.gov/Archives/edgar/data/1317945/000149315226049387/form10-q.htm) | Balance sheet at 2026-09-30; cover count at 2026-10-30 | `10,153,633` parent common shares issued and `10,094,322` outstanding at 2026-09-30; `10,094,322` outstanding on the 2026-10-30 cover page | Raw SHA-256 `31761d01c41443feb881e39504cd20b0741a73f41b84cca20850c39df9a14e20`; retained gzip SHA-256 `40dfe5909a10f2cd6e4b85c4e112f67c31a58b66264798e2c98b89e2289789f0` | Present as a raw source fact. Candidate for common-share owner admission; not admitted by the public all-holder coverage entrypoint in this preflight. |
| Omega Flex Amended and Restated Articles of Incorporation | `0000065195-05-000028`, Exhibit 3.(I), [SEC original](https://www.sec.gov/Archives/edgar/data/1317945/000006519505000028/ex3-1arartinc.htm) | Filed 2005-06-22; no amendment chain through 2026-09-30 retained here | Authorizes 20,000,000 common shares and 5,000,000 preferred shares. The board may designate preferred series and set conversion, redemption, voting, dividend, and liquidation rights. | `959c1713f39ccbf10fe0249f33aa14c45ee4e6f90d91b898728831f5f1598950` | Establishes an authorized preferred class and potential terms, but does not establish issued/outstanding preferred at the 2026 measurement date or prove the current charter text. |
| Omega Flex Description of Common Stock | `0001493152-20-003592`, Exhibit 4.1, [SEC original](https://www.sec.gov/Archives/edgar/data/1317945/000149315220003592/ex4-1.htm) | Filed 2020-03-09; summary refers to charter and bylaws | Repeats 20,000,000 authorized common shares and 5,000,000 authorized preferred shares with board authority to designate series and terms. | `a0ba64061c1232fd06bacf7e3be20f484e49324c7c65ad90c0c9d9bb03580221` | Supports the older charter reading. It is a security description summary, not a 2026 issued/preferred balance or complete amendment-chain witness. |
| Omega Flex 2006 Phantom Stock Plan, amended and restated 2023 | `0001493152-22-030807`, Exhibit 10.20, `ex10-20.htm`, [SEC original](https://www.sec.gov/Archives/edgar/data/1317945/000149315222030807/ex10-20.htm) | Contract terms effective 2023-01-01; Q3 plan application described at 2026-09-30 | Phantom units settle as compensation in cash. The plan denies shareholder rights and rights to acquire Omega Flex common shares. It does not create parent diluted shares; the Q3 filing records the units as liabilities. | `2594864cbe344c4a43952abb3f6f41189b1c4f1b0ecabf28b2fe55c993f18661` | Terms support exclusion from parent share dilution. The liability amount and all-unit balance remain capital-liability owner inputs, not a zero-share absence witness for other categories. |
| Flex-Trac, Inc. 2025 Equity Incentive Plan | `0001493152-25-009512`, Exhibit 10.16, `ex10-16.htm`, [SEC original](https://www.sec.gov/Archives/edgar/data/1317945/000149315225009512/ex10-16.htm) | Contract filed 2025-03-07; Q3 balance at 2026-09-30 | Subsidiary common-stock plan permits up to `818,458` shares. Q3 reports `370,000` nonvested subsidiary restricted shares issued and outstanding, with `448,458` shares available for future awards. | `0445717b717c597fff57949341f2accea7e22055bc5091678ad2fbab48b54783` | Known subsidiary equity and noncontrolling-interest claim. Requires NCI and subsidiary-capital disposition. It is not parent common-share dilution. |

## Category disposition

| Required category | Status | Evidence and limit | Owner |
| --- | --- | --- | --- |
| Parent common shares | Present; source eligible for owner review | Q3 balance-sheet instant is 2026-09-30, 10,094,322 outstanding shares. The 10-Q also reports 10,153,633 issued. | Common-share denominator / issuer-wide share-claims owner |
| Parent stock-linked awards | Partially resolved | The amended Phantom Plan creates cash compensation tied to the parent share price, and denies shareholder and share-acquisition rights. The 10-Q does not by itself establish that every possible parent award instrument is in scope. | Award and share-claims owners; phantom liability also needs capital-liability disposition |
| Subsidiary equity awards and claims | Present | 370,000 Flex-Trac restricted shares are already issued, outstanding, and nonvested. 448,458 plan shares remain available. The 10-Q identifies the restricted stock as a noncontrolling interest. | NCI and subsidiary-capital owners |
| Other parent share classes, including preferred | Unsupported at the 2026 date | The 2005 Articles and 2020 description authorize 5,000,000 preferred shares and permit series with conversion, redemption, and other rights. The Q3 10-Q does not state whether preferred shares were issued or outstanding. The current charter amendment chain is not retained. | Issuer-wide share-claims owner |
| Convertibles | Unsupported | No convertible instrument is described in the 10-Q. Filing silence does not establish absence. | Issuer-wide share-claims owner |
| Warrants | Unsupported | The 10-Q's four textual matches are customer product warranties, not securities warrants. No complete securities-warrant absence witness is present. | Issuer-wide share-claims owner |
| Subscription rights and other claims | Unsupported | The 10-Q does not provide an all-holder statement covering rights and other potential claims. | Issuer-wide share-claims owner |

## Owner contract

The relevant owner is
`fundamental_service.equity_coverage.verify_issuer_wide_share_claims_coverage`
in `fundamental-service/src/fundamental_service/equity_coverage.py`. Its
public contract requires all seven categories: common shares outstanding,
convertible instruments, equity awards, other share claims, other share
classes, rights, and warrants. It binds the witness to an issuer-wide,
all-holder scope, the exact source snapshot and cutoff, and every filing
original available in that snapshot. The date-bound absence tests are in
`fundamental-service/tests/test_issuer_share_claims_coverage.py`, including
`test_silent_category_does_not_replay_as_explicit_absence`,
`test_absence_date_must_bind_the_same_statement`, and
`test_narrow_officer_absence_does_not_cover_all_holders`.

This source set cannot satisfy that owner contract. It includes no exact-date
preferred-share count or complete witness for convertibles, rights, warrants,
and other claims. No owner test was run because the source evidence itself
does not support a complete admission judgment.

## Post-measurement filing screen through 2026-12-29

The retained SEC submissions response, captured on 2026-12-29, is
`originals/0001317945-2026-12-29-submissions.json`, raw SHA-256
`47b4e7713a5e3721ee78398cd658356773bf6c319a4371cfce7ee45216f6d78d`. From
September 30 through December 29 it lists the October 28 8-K, October 30
10-Q, November 19 S-8 POS, November 19 Form 15, December 4 8-K, and December 9
Form 4. The 10-Q and all other originals in this list are retained under
`originals/` with their raw hashes.

| Filing | Accession and SHA-256 | Scope and disposition | Owner |
| --- | --- | --- | --- |
| 2026-10-28 8-K and Exhibit 99.1 | `0001493152-26-048979`; form SHA-256 `33066a3b8c7241c9c7fcb64d46afe7c2c6cf5f343bdd2e0c3ac728dbea9a5e31`; exhibit SHA-256 `934f6984c3a18445476d7f2e4cb8798a037d539d7c30aec8e14228472e075e0f` | Earnings announcement. The retained text screen found no share issuance, class, award, convertible, warrant, or rights term. | Share-claims source screen |
| 2026-11-19 S-8 POS | `0001493152-26-053247`; raw SHA-256 `1492e461ab77f820bb8124b8c9dae18440aefeb8072220eb380a37c1a8744faa` | Post-effective amendment deregisters unsold securities from a 100,000-share common-stock registration for the Omega Flex 401(k) Plan. The common-share fund stopped accepting new contributions effective 2026-11-02. Existing participant balances may remain invested. This resolves new issuance under that registration, not all plan balances or issuer-wide awards. | Equity-award and common-share owners |
| 2026-11-19 Form 15 | `0001493152-26-053263`; raw SHA-256 `a43ffc4e40dc4128e93febab26f6bc3ddde5866173c632d1c50624e6a18c4b9c` | Applies to interests in the 401(k) Plan and reports approximately 18 holders of record for those plan interests. It is not an issuer-wide holder or claims witness. | Share-claims owner |
| 2026-12-04 8-K and Exhibit 99.1 | `0001493152-26-055396`; form SHA-256 `c6ec11adc568a2177501e06b976310504b62c517ca4a63f9c92bc178ee046ddb`; exhibit SHA-256 `5786ebfdcf239887a558eb20c05635cd917bb4ddc7f6593affbe6e0b556b03c9` | Declares a regular USD 0.34 per-share dividend, record date 2026-12-18, payable 2027-01-06. No new share-class or dilution instrument is disclosed. | Common-share and capital owners |
| 2026-12-09 Form 4 | `0001317945-26-000012`; raw SHA-256 `1c10be4050dfc9d622a1c0f7cdd87c3892357360d9125508b2a980ff9d021ed1` | Reports a 275-share common-stock purchase at USD 21.48 through a corporation. This is a reported common-share transaction, not an issuer issuance or an all-holder inventory. | Common-share owner |

These filings add no complete witness for preferred stock outstanding,
convertibles, warrants, rights, other claims, or all-holder award coverage.
The S-8 POS removes unsold registered shares from that specific plan's
registration while preserving existing participant share balances. The
December Form 4 is one holder's transaction. Neither can be used as an
issuer-wide denominator or absence witness. The latest filing list does not
change the NO-GO decision.

The Flex-Trac plan's available share reserve and nonvested restricted stock
cannot be added to the parent denominator. They remain relevant to the
subsidiary's noncontrolling-interest claim and require a separate capital
bridge disposition. The cash-settled Phantom Plan cannot be treated as a
share-count instrument, though its liability still needs an admitted amount
and valuation treatment.

## Reproduction

Working directory:
`/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync`.

Each SEC original was retrieved with Python `urllib.request.Request`,
`User-Agent: Valuation Research contact research@openai.com`,
`Accept-Encoding: identity`, and a 15-second `urlopen` timeout. The five
requests returned HTTP 200. Four originals are retained byte-for-byte. The
999,628-byte 10-Q is retained as deterministic gzip because the repository's
large-file hook rejects uncompressed files over 500 KB. Decompressing it
reproduces the raw source SHA above.

```sh
python3 - <<'PY'
from gzip import compress, decompress
from hashlib import sha256
from pathlib import Path
from urllib.request import Request, urlopen

sources = {
    "0001493152-26-049387-form10-q.htm": ("https://www.sec.gov/Archives/edgar/data/1317945/000149315226049387/form10-q.htm", "31761d01c41443feb881e39504cd20b0741a73f41b84cca20850c39df9a14e20"),
    "0000065195-05-000028-ex3-1-amended-restated-articles.htm": ("https://www.sec.gov/Archives/edgar/data/1317945/000006519505000028/ex3-1arartinc.htm", "959c1713f39ccbf10fe0249f33aa14c45ee4e6f90d91b898728831f5f1598950"),
    "0001493152-20-003592-ex4-1-common-stock-description.htm": ("https://www.sec.gov/Archives/edgar/data/1317945/000149315220003592/ex4-1.htm", "a0ba64061c1232fd06bacf7e3be20f484e49324c7c65ad90c0c9d9bb03580221"),
    "0001493152-22-030807-ex10-20-phantom-plan.htm": ("https://www.sec.gov/Archives/edgar/data/1317945/000149315222030807/ex10-20.htm", "2594864cbe344c4a43952abb3f6f41189b1c4f1b0ecabf28b2fe55c993f18661"),
    "0001493152-25-009512-ex10-16-flextrac-plan.htm": ("https://www.sec.gov/Archives/edgar/data/1317945/000149315225009512/ex10-16.htm", "0445717b717c597fff57949341f2accea7e22055bc5091678ad2fbab48b54783"),
}
output = Path("docs/acceptance/issue-500-evidence/oflx-share-claims-preflight-2026-09-30/originals")
for filename, (url, expected_hash) in sources.items():
    request = Request(url, headers={
        "User-Agent": "Valuation Research contact research@openai.com",
        "Accept-Encoding": "identity",
    })
    with urlopen(request, timeout=15) as response:
        body = response.read()
        digest = sha256(body).hexdigest()
        assert response.status == 200 and digest == expected_hash
        print(response.status, filename, len(body), digest)
    if filename == "0001493152-26-049387-form10-q.htm":
        packed = compress(body, mtime=0)
        assert sha256(decompress(packed)).hexdigest() == expected_hash
        assert sha256(packed).hexdigest() == "40dfe5909a10f2cd6e4b85c4e112f67c31a58b66264798e2c98b89e2289789f0"
        (output / f"{filename}.gz").write_bytes(packed)
    else:
        (output / filename).write_bytes(body)
PY
```

```sh
python3 - <<'PY'
from gzip import decompress
from hashlib import sha256
from pathlib import Path

root = Path("docs/acceptance/issue-500-evidence/oflx-share-claims-preflight-2026-09-30/originals")
compressed = (root / "0001493152-26-049387-form10-q.htm.gz").read_bytes()
raw = decompress(compressed)
assert sha256(raw).hexdigest() == "31761d01c41443feb881e39504cd20b0741a73f41b84cca20850c39df9a14e20"
assert sha256(compressed).hexdigest() == "40dfe5909a10f2cd6e4b85c4e112f67c31a58b66264798e2c98b89e2289789f0"
print("PASS retained 10-Q raw and gzip hashes")
PY
shasum -a 256 docs/acceptance/issue-500-evidence/oflx-share-claims-preflight-2026-09-30/originals/*
```

The SEC retrieval and hash-verification command exited 0 and reproduced all
five raw hashes in the source table. The local 10-Q decompression and hash
check exited 0. The other four saved-original hashes were rechecked with
`shasum -a 256` and matched their source-table identities.
Text review used Python's standard-library HTML-tag removal and entity
decoding against the retained originals. It found zero `preferred stock`,
`preferred shares`, `convertible`, `subscription right`, and securities-warrant
references in the 10-Q. Its four `warrant` substring hits all belong to
customer product warranties. Absence of those terms is only a screen and does
not pass the issuer-wide coverage owner.

## Next action and stop condition

The next owner action is to retain the current Omega Flex charter and its
complete amendment chain, plus any applicable security descriptions, then
submit the resulting source-bound all-holder inventory through the public
issuer-wide share-claims entrypoint. Stop this candidate if those records or
a complete dated issuer witness cannot establish the remaining categories.
Resume candidate preflight only after that owner admits complete coverage.
The current filing alone cannot support a positive diluted-share denominator.
