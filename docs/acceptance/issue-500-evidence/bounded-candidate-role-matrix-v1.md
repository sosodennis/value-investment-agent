# #500 bounded candidate role matrix

Status: **NO-GO — no retained candidate is valuation eligible**.

This matrix uses only retained #500/#669/#625/#507/#674 evidence. It does not
search for another issuer, create a new source adapter, or treat a statement
profile, CompanyFacts candidate, or equal amount as a canonical valuation role.
The required consumer is `fcff_dcf-v2`; the cutoff and security scope must be
fixed before a Service run.

| Candidate / cutoff | Cash and non-operating assets | Debt / leases / preferred / NCI | FCFF inputs | Dated shares and awards | Market quote / policy | Decision |
| --- | --- | --- | --- | --- | --- | --- |
| Tesla FY2023, 2023-12-31 | #625 statement release has a selected cash fact and retained SEC lineage; CompanyFacts duplicate remains candidate-only | Common/debt composite owner tests exist; finance lease inclusion is source evidence, not a complete valuation release. Preferred/NCI closure is not complete | Statement artifacts exist, but inactive publication is `not_evaluated`; no eligible calculation input | Shares can be selected after the `INF` owner fix; awards/convertibles and complete capital scope are not admitted | No trusted valuation-date quote/policy bundle in a positive release | **NO-GO** — statement and share fixes do not establish valuation eligibility |
| CVR FY2025, 2025-12-31 / V20 cutoff | Annual originals and proxy retained; no canonical release role set | FY2023 DQC refusal; preferred/NCI/debt/lease closure and current share scope incomplete | Required annual/FCFF role admission and market-source cutoff unavailable | Proxy has no exact 2025-12-31 or cutoff dated no-awards statement; March 2026 shares are not cutoff shares | Market inputs were unavailable or after cutoff | **NO-GO** — dated award/share scope is the first unproved judgment |
| Ennis FY2026, 2026-02-28 / V34 cutoff | Five annual originals retained and accession-bound | Capital/security scope is non-empty and conditional; no complete preferred/NCI closure | No formal Service preparation artifact | 39,560 options, 40,061 restricted shares, 67,976 time RSUs, 198,827 performance RSUs; 0–130% payout and post-cutoff committee decision; conditional RSU→option conversion | No complete approved market bundle | **NO-GO** — explicit `DILUTION_COVERAGE_CONDITIONAL_AWARD_UNSUPPORTED`; restart requires cutoff-resolved V3 evidence |
| MAYS FY2025/26 retained screen | Annual originals retained | Common + Class B multi-class security scope is outside #500 minimum model; no universal award absence | No formal Service role admission | “No shareholder-approved plans” does not cover all holders/instruments | No complete quote/release | **NO-GO** — security scope and award absence are unproved |
| GENC retained screen | Original disclosure retained | Common + Class B multi-class scope excluded by #500 decision | No formal Service role admission | No complete dated award/share scope | No complete quote/release | **NO-GO** — multi-class scope |
| NVE FY2023/24 retained screen | Original/proxy evidence retained | Aggregate option strike groups and remaining capital claims are not exact instrument inventory | No formal Service positive | Aggregate weighted-average strike is explicitly refused by existing dilution policy | No complete quote/release | **NO-GO** — aggregate award evidence cannot form exact dilution |
| NWPX / BWEN retained screens | Originals retained | NWPX has pooled RSU/PSA ranges; BWEN has pooled RSUs/PSUs and preferred purchase rights | No formal Service positive | Non-empty pooled/unresolved awards; no complete exact inventory | No complete quote/release | **NO-GO** — unresolved award and capital scope |
| PCSV 2026-09-30 retained screen | Cash and asset perimeter outside this source screen | Q3 balance sheet reports zero preferred; remaining capital roles unverified | Annual-role admission unverified | Q3 reports 9,484,430 common shares at 2026-09-30 and 9,475,497 on its 2026-11-13 cover. FY2026 10-K discloses a director's quarterly restricted-share compensation. June 30 no-dilution wording does not bind September 30 | No frozen candidate cutoff or approved market bundle | **NO-GO** at same-date issuer-wide share-claims coverage. See [PCSV source screen](pcsv-share-claims-source-screen-2026-11-13/README.md) |
| Nocopi Technologies 2026-09-30 retained-source preflight | Q3 reports 11,906,664 common shares; remaining assets not preflighted | Q3 reports no preferred shares outstanding; other capital roles unverified | Three-year annual FCFF and market policy not preflighted | Q3 reports 20,000 unvested RSUs. The only broad absence statement is in an unexecuted May 18 `FORM OF STOCK PURCHASE AGREEMENT`; it cannot establish September 30 claims status | No frozen candidate cutoff or approved market bundle | **NO-GO** at `convertible_instruments`; the positive tuple remains unfrozen. See [Nocopi source preflight](nnup-share-claims-source-preflight-2026-09-30/README.md) |
| TAYD FY2024–FY2026 source screen, FY end 2026-05-31 | 2026 10-K issued-share fact conflicts with treasury-share arithmetic; net is 3,225,003 at 2026-05-31 versus 3,225,015 on the 2026-08-18 cover; active preferred purchase rights agreement remains to 2028-10-05 unless redeemed | No complete capital-role release or all-holder claims admission | Full-DTS replay returns 541/541/538 facts, but active DQC findings block release in all three periods; FY2024 also has separate PP&E and intangible purchases | 382,445 options outstanding at 2026-05-31; full same-date all-holder category disposition and denominator not admitted | No approved policy bundle or eligible quote | **NO-GO** — annual source admission is refused by DQC, with share conflict and cutoff-bound claims also open; see [TAYD source screen](tayd-fcff-share-claims-source-screen-2026-05-31.md) |

The matrix has no positive row. Therefore the shortest valid restart is to
select one existing row only after its first missing owner is actually fixed,
then run one formal Service preparation, trusted release, calculation, real
workspace bridge, and independent Decimal oracle. Until then #500 remains
`OPEN` and PR #684 remains `Draft` / `Refs #500`.

The remaining generic capability issue is #674's source-owned conditional
award admission. Its V3 artifact/replay and typed refusal are useful controls,
but Ennis is not a positive because its performance period and committee
resolution are after the frozen cutoff. No candidate in this matrix currently
satisfies all required roles.
