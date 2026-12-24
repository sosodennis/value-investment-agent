# V43 retained annual execution qualification

V43 preserves V42 and requalifies the retained annual mapping closure after a mypy-only selection-variable correction in automatic_mapping.py. It grants no new filing, mapping, release, publication, calculation, or valuation authority.

## Qualification identity

- Candidate source revision fe733c03583a5a82bff2fb0649cda24e65c9869d.
- Predecessor V42 resource SHA-256 55de5cf1715bdf6b5226cb2f6db4f036dd87761a8063b5e2c49942076314223f.
- V43 resource SHA-256 97c07c6886a774457aecf18bb85ac13226f49965941d0fafce6721f1e112a58c.
- Executing closure contains 80 files with digest 9f69cb4b8e37fdd1ae1bc912d34626e828777922ab1af21e802605a880777107.
- The only changed executing source is automatic_mapping.py, from c0039f7284d3fc84fbbc1cd1518e5e3aa41f3999b7efc4149edf82cb8b5aa5e7 to 036c8d057a8d98354c0ff1fd730e37193d8cce0024e362bebcaf2e66a448e8c1.
- Qualification input SHA-256 d028557df7bdfa6a77c8fab89adef3c8174f10abdce8ff12e285638a52e337f4.
- Qualification output SHA-256 5caebc0b9b31d02fbb281555b63fe2d46a0dd052265063585aecd2447aa63953.
- Installed-loader replays ran at source revision 119294a5c68c469558c4e3d887454ec2d2186f00 with loader SHA-256 790c218845e0950bf7f6c23b6fbe901d2bfda50c8befe4782439f79e7e5379bd.

Candidate and installed-loader replays each reproduced 500 mapping decisions, 490 approved and 10 abstained. Candidate and installed-loader historical replays reproduced four annual publications and 20 issuer classifications. verify-v43.py exited 0 with PASS_CANDIDATE_AND_INSTALLED_LOADER. Mapping output SHA-256 is 60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225. Candidate historical output SHA-256 is 6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa. Installed historical output SHA-256 is bb5469da37f0c8bb50a0a10931eecc20b7462fe2d1bcfa4312ec5b1cc4f605e4. The candidate and installed historical artifacts carry different retained_reprojection labels.

The retained annual owner suite exited 0 with 432 passed and 1 skipped. Ruff format checks passed for the changed Python files. Mypy passed for automatic_mapping.py and retained_annual_mapping.py. The new loader regression first reproduced the stale V42 refusal before the V43 resource was installed. It passed after installation.

## CVR annual FCFF history

The frozen tuple is Chicago Rivet & Machine Co., CIK 0000019871, ticker CVR, common stock, model fcff_dcf-v2, USD, cutoff 2026-12-16T13:02:47Z.

Each period is January 1 through December 31. All six required historical roles are present and eligible at the automatic-mapping owner. Their source facts are not yet admitted into a canonical valuation release or formal FCFF calculation.

| Role, USD | FY2023 | FY2024 | FY2025 |
| --- | ---: | ---: | ---: |
| Revenue | 31,507,722 | 26,986,627 | 27,890,260 |
| Operating income | -5,837,246 | -5,164,054 | -1,196,717 |
| Income before tax | -5,729,012 | -5,043,388 | -1,178,310 |
| Income tax expense | -1,327,428 | 572,226 | -95,096 |
| Depreciation | 1,275,078 | 1,173,476 | 1,217,647 |
| Cash capex | 1,078,367 | 651,398 | 331,669 |

FY2023 uses accession 0000950170-25-046656, raw filing SHA-256 9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503, available 2025-03-28T19:03:09Z. FY2024 and FY2025 use accession 0000019871-26-000004, raw filing SHA-256 570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1, available 2026-03-24T19:31:53Z. Both originals were available before the cutoff.

The detailed 18-row disposition records each period and role, exact concept and observation digest, parser validation artifact ID and SHA-256, mapping batch artifact ID and SHA-256, period, value, unit, availability, and owner function in [fcff-role-disposition-v43.json](fcff-role-disposition-v43.json). Its updated SHA-256 is `c0a15091d9f5387785e4789c902816c440ff754236768f2874c32250cfaa6554`. It includes the exhaustive term-stem review artifact [retained-original-convertible-text-review-v2.json](retained-original-convertible-text-review-v2.json), SHA-256 `0b9f3b067a5282152d9078ffc4531a41d3624f894eceae9799085be487a4d088`. tools/build-fcff-role-disposition.py rebuilds it from the retained parser validation, source-preparation artifact, and raw-original text review.

The FY2023 source mapping batch is automatic-mapping-batch-decision-055cfb8872109cac9134b7a69066d93d17ce513aab3355f1ab8e225557bf1077. The FY2024/FY2025 source mapping batch is automatic-mapping-batch-decision-462796f6e6266560dcc5dd52ae8fd49cb4f7c923a2897a0723ae8cb576560223. Revenue, operating income, pretax, tax, depreciation, and cash capex are owner-level annual observations. This result establishes historical mapping only.

## First abstaining source-preparation role

The retained source-preparation artifact is source-preparation:087f6465c995e19642dd07d9fbf65941f54bd129bdf5cfb37993dff2726dab97, artifact-file SHA-256 cfd20d6b86227f4a92e6edfe61514fdf428be4bcdf16e317f08ff554400cc408. It is blocked with HISTORY_ORIGINAL_UNAVAILABLE, preparation=null, and calculation=null.

For this annual source-preparation role walk, the first missing required role is convertible_instruments. The FY2024 source has parser validation artifact original-validation:4fe81400623c8316cfa64e6be6fee58e6a6c0f23368746f5981094105fad400a:9f6c4048986cd43778266a58d3f6eecf7f154a340ff69c188151928e6c45f806, artifact SHA-256 ef512e03ffab5c462c6e3379b15d2083e39359e7e238415158a91da2d62b260f. The FY2025 source has parser validation artifact original-validation:0c20c1aab05b6e1d12b49cbbade611337057939ead9513608143731180a53f13:9f6c4048986cd43778266a58d3f6eecf7f154a340ff69c188151928e6c45f806, artifact SHA-256 f2714ea64dc396ab5aac8d746edca9c623c1f31940a0087e5f85cb52aac2f223. Their raw filing SHAs are the two values above.

The retained parser fact arrays contain 664 and 722 facts. Neither contains a fact whose concept name or text value includes convert. Taxonomy statement structure contains convertible member names. Those names provide no reported issuer observation.

The exact retained raw HTML originals were inspected from the V41 Fundamental Service data volume. FY2024 accession `0000950170-25-046656` was 1,629,155 bytes with SHA-256 `9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503`. FY2025 accession `0000019871-26-000004` was 1,929,260 bytes with SHA-256 `570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1`. Exhaustive full-HTML text matching of `convert\w*`, `debenture\w*`, and `exchangeable\w*` found zero matches in each file. The reproducible result is in [retained-original-convertible-text-review-v2.json](retained-original-convertible-text-review-v2.json). It still provides no explicit all-holder absence witness.

This text review supplies no explicit all-holder absence witness. The raw originals therefore do not establish a registered zero role. No CVR registered all-holder absence rule is available. Preserve the missing and unsupported disposition and stop this role walk here. A separate attempt to re-fetch the same SEC URLs returned different raw hashes and was excluded from the retained-source disposition. See [attempts/current-sec-recheck-mismatch.json](attempts/current-sec-recheck-mismatch.json).

## #500 acceptance disposition

| Criterion | Status | Evidence |
| --- | --- | --- |
| Cutoff and security-scope-bound common shares | NO-GO | The retained proxy reports 966,132 shares on 2026-03-13. The frozen cutoff is 2026-12-16T13:02:47Z. No admitted denominator binds that cutoff and the complete security scope. |
| Same-instant issuer-wide award and convertible scope | NO-GO | The proxy statements cover named officers and directors. The annual no-plan wording is not a dated all-holder outstanding-award absence witness. The current parser and source-preparation owners do not admit complete convertible scope. |
| Formal three-year FCFF series | PARTIAL | All six historical roles for FY2023–FY2025 are eligible at automatic mapping. No canonical valuation release or formal FCFF calculation exists. |
| Complete capital roles | NO-GO | Source preparation is blocked at its first missing required role, convertible_instruments. No later role is classified in this V43 role walk. |
| Approved quote and market policy with frozen cutoff | NO-GO | Retained quote evidence lacks a cutoff-eligible source receipt and approved policy for the frozen valuation instant. |
| Trusted release and formal calculation | NO-GO | Source preparation is blocked and has no preparation or calculation artifact. |
| Workspace positive and refusal controls | NO-GO | No complete official valuation artifact exists for a positive bridge. |
| Independent Decimal whole-bridge oracle | NO-GO | No real calculation artifact exists to compare. |
| Exact-head CI, runtime tuple, and cleanup | PASS / bounded | Run 51390264229 passed every applicable check on head 8534af918bd96673b031f8c774e2062d8a5d539c. The workflow-conditional fundamental-release-gate was skipped. The exhaustive original-text review and its receipt are a documentation follow-up that requires CI on its final head. V41 source-inspection containers were stopped and their named volumes were preserved. No positive valuation runtime was started. |

At the overall #500 level, the first unproved product judgment remains a cutoff-bound common-share denominator and issuer-wide award/convertible scope at the same measurement instant. All eight candidates in bounded-candidate-role-matrix-v1.md remain NO-GO. #500 remains OPEN and PR #682 remains Draft/Refs #500.

One next owner action is to admit a retained source artifact that binds the common-share measurement instant to complete issuer-wide award and convertible inventory, or an explicit all-holder absence witness, through the owning source and mapping functions. Resume this candidate only when that exact artifact changes the required-role disposition. Stop if the retained originals cannot support that witness. Do not produce a valuation release, calculation, positive workspace result, or Decimal oracle while the scope judgment is unresolved.

The preceding V42 role evidence and cleanup receipt remain in [V42 README](../retained-execution-v42/README.md). The exact raw filing bytes came from the retained V41 Service volume. No other issuer or accession was acquired. No release, calculation, workspace positive, or Decimal oracle was run.
