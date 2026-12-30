# SCIA September 30, 2026 share-class preflight

## Disposition

SCIA remains NO-GO as a positive valuation candidate. The retained filing has
a same-period share-count conflict, so no point-in-time common-share
denominator is admitted. The balance-sheet text names one common class, but
this Form 10-Q calls its statements condensed. The share-class owner therefore
does not treat the omitted preferred/other-class rows as a complete absence
witness.

## Source identity

- Issuer: SCI Engineered Materials, Inc., CIK `0000830616`
- Filing: Form 10-Q, accession `0001104659-26-119901`, filed 2026-10-29
- Measurement date reviewed: 2026-09-30
- SEC original: `originals/0001104659-26-119901-scia-20260930x10q.htm.gz`
- Original bytes SHA-256 after gzip decompression:
  `4b9b2eb815b11a4de3e3aa91f0967beca8ecf4be57af5b6962a16216a90c4654`
- Retained gzip SHA-256:
  `b4aa5e11d4030ab4ca4b6aeb821453d2b339f24328383500fe2303d8081110f1`
- SEC URL: <https://www.sec.gov/Archives/edgar/data/830616/000110465926119901/scia-20260930x10q.htm>
- Retrieved: 2026-12-29 UTC using the SEC archive URL and a research User-Agent

## Share-count conflict

The balance-sheet text says 4,600,003 common shares were issued at September
30, 2026, and 4,583,407 were issued at December 31, 2025. It separately states
that treasury stock includes 150,000 and 100,000 common shares on those dates.
The inline XBRL facts do not agree with that comparative row: `us-gaap:CommonStockSharesIssued`
is 4,600,003 for both date contexts, and `us-gaap:CommonStockSharesOutstanding`
is 4,583,407 for both date contexts. The cover-page
`dei:EntityCommonStockSharesOutstanding` fact is 4,450,003 at October 28, 2026.
The balance-sheet arithmetic of 4,600,003 issued less 150,000 treasury shares
also gives 4,450,003, but that arithmetic and later cover value do not erase the
conflicting September 30 XBRL fact. The exact-date denominator remains
unadmitted pending an owning source-mapping disposition.

The filing states that no stock options or other potentially dilutive
securities were outstanding during the three- and nine-month periods ended
September 30, 2026. This supports the existing dated-absence passage matcher
for the corresponding claims categories. It does not resolve the share-count
conflict.

The issuer's 2025 Form 10-K, accession `0001104659-26-015820`, states that
260,000 preferred shares are authorized and that none were outstanding at
December 31, 2025. Its original SEC response SHA-256 was
`30d11ae510211a37c780d7d6d3745c941335e97bf68e1ba276e8104f8d715ed4` when
retrieved for this preflight. It does not establish preferred-share status at
September 30, 2026. The December 8, 2026 Form 8-K, accession
`0001104659-26-135418`, was an officer appointment filing and contains no
capitalization update. Its in-memory SEC response SHA-256 was
`efc633c4cecdb99b50df677cafce4ff2505265202571fae1fd7d66f7d57b2050`. Neither
later-period fact is used as a same-date absence witness, and these two
responses are not retained source-admission artifacts.

## Disclosure-rule cross-check

Official eCFR text was retrieved on 2026-12-29 from
<https://www.ecfr.gov/current/title-17/chapter-II/part-210/section-210.5-02>
and has SHA-256
`f5d048c57441ccbd02d2669e05c09ec8d3f8bbb3fa2d6f7d2e50b2a92efaa041`.
Sections 210.5-02(28) and (29) require class-specific preferred and common
share disclosures in a balance sheet or notes.

Official eCFR § 210.10-01 was retrieved on 2026-12-29 from
<https://www.ecfr.gov/current/title-17/chapter-II/part-210/section-210.10-01>
and has SHA-256
`b1d8a80f1d017b42f0d80ec8951ac132ae699b0be55b70f6bb3c96959be98603`.
Section 210.10-01(a)(2) permits interim balance sheets to include only major
captions and permits some captions to be combined. The structural absence rule
therefore rejects this condensed statement as a complete other-share-class
absence witness.

## Reproduction

Run from the PR worktree root to verify the retained original and reproduce the
owner's current disposition

```sh
PYTHONPATH=fundamental-service/src fundamental-service/.venv/bin/python -B docs/acceptance/issue-500-evidence/scia-share-class-preflight-2026-09-30/verify-scia-preflight.py
```

The verifier checks the original hash, extracts the face-of-statement share
rows and inline XBRL facts from the retained gzip, and calls the owning
share-class passage matcher.
It exits 0, reports `other_share_classes_witness_detected: false` for the
condensed balance sheet, prints the share-count conflict, and returns the
candidate disposition as NO-GO. This preflight does not create a parser report,
signed source release, complete issuer-wide share-claims artifact, capital
bridge, or valuation.

The affected owner test command is

```sh
fundamental-service/.venv/bin/python -B -m pytest -p no:cacheprovider -q fundamental-service/tests/test_issuer_share_claims_coverage.py
```

The change first failed the new
`test_balance_sheet_class_absence_witness_rejects_incomplete_or_conflicting_rows[condensed-balance-sheet]`
negative control against the prior owner rule with exit 1. After the owner
fix, the focused share-claims, equity bridge, award evidence, valuation
preparation, and conditional-capital suites passed 198 tests in 8.96 seconds.
The individual owner file passed 30 tests in 1.72 seconds. `ruff check
--select E4,E7,E9,F` passed for the modified Python files. `git diff --check`
also passed. These checks validate this owner slice only.
