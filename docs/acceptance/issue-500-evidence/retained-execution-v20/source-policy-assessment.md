# Source and bridge policy assessment

This note records how the bounded source review informs #500. It does not admit
a new source, issuer, accounting fact, valuation assumption, or model input.

## Evidence sources

| Source | Finding used by #500 | Limit |
| --- | --- | --- |
| [SEC EDGAR APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) | CompanyFacts can help discover standard taxonomy observations and compare accession-bound values. | It omits the filing's complete custom concepts, dimensions, and relationship network. Candidate facts still need the owning Service's source selection, accounting-role admission, period, and cutoff checks. Frames use calendar periods and do not replace exact filing dates. |
| [XBRL Calculation 1.1 guidance](https://www.xbrl.org/guidance/adopting-calc1-1/) and [Recommendation](https://www.xbrl.org/Specification/calculation-1.1/REC-2023-02-22/calculation-1.1-REC-2023-02-22.html) | Calculation relationships can corroborate simple totals, subtotals, signs, and rounding. Duplicate facts should be examined as source occurrences. | An incomplete fact set can appear to pass. An incomplete tree can miss an error. Calculation 1.1 does not cover cross-dimensional or cross-period arithmetic. A pass does not prove complete role coverage or valuation eligibility. |
| [Tesla FY2023 10-K](https://www.sec.gov/Archives/edgar/data/1318605/000162828024002390/tsla-20231231.htm), balance sheet and Note 10 | The USD 2,373 million current and USD 2,857 million noncurrent debt-and-finance-lease subtotals include USD 398 million and USD 175 million finance leases. Note 10 reports USD 573 million total finance-lease liabilities. Subtracting both the subtotal and those component leases would double count. Operating leases are separately reported at USD 672 million current and USD 3,671 million noncurrent. | The filing proves this issuer's presentation and inclusion relation only. It does not prove that every company's similarly named row has the same scope. Broad other-liability rows are not automatically debt. |
| [Stout, ASC 842 and the Impact on Business Valuation](https://www.stout.com/en/insights/article/asc-842-impact-business-valuation) | Enterprise-value lease treatment depends on a consistent model. Operating rents, reinvestment, and discount-rate capital weights must use one policy. | The article illustrates alternative methods. It does not select this Service's model policy or admit a liability row. |
| [Damodaran, A tangled web of values](https://aswathdamodaran.blogspot.com/2013/06/a-tangled-web-of-values-enterprise.html) | Exclude non-operating assets only when they are not already valued in operations. Check consolidation scope and avoid counting an option both in the equity deduction and the diluted denominator. | The post is historical analysis, not a current accounting or Service rule. It does not determine the source-backed treatment of any current issuer. |
| [IFRS IAS 33](https://www.ifrs.org/issued-standards/list-of-standards/ias-33-earnings-per-share/) | Diluted EPS uses a period weighted-average denominator and reconciles basic to diluted shares. | An EPS denominator is not automatically the point-in-time valuation-date share count. The valuation denominator must follow the selected model's security scope and dilution policy. |
| [Arelle XULE plugin documentation](https://arelle.readthedocs.io/en/2.48.0/plugins/popular/xule.html) | Existing Arelle and DQC ownership is the place to reuse XBRL queries and validation. | DQC or calculation validation cannot replace canonical accounting admission, release qualification, or valuation eligibility. |
| [yfinance repository](https://github.com/ranaroussi/yfinance) and the existing Fundamental Service Yahoo adapter | The installed adapter can provide its supported latest-session equity close and market inputs already defined by its source profile. | A stock quote is not an equity-risk premium, industry beta, or dated industry-capital dataset. Do not relabel Yahoo prices as those inputs or add a second calculator in the report. |

## Rules applied

The selected model first defines the required economic roles, measurement basis,
lease treatment, and security scope. The Service then binds source facts to the
issuer, accession, dimensions, instant or duration, currency, filing
availability, cutoff, and source occurrence.

For each economic claim, the source-owned admission must show that the admitted
total or mutually exclusive components cover it once. Source-observation
deduplication alone does not prove that two different concepts are economically
disjoint. If the filing does not resolve a total/component relationship, the
result stays partial or refused.

The same discipline applies across the model. Cash already excluded from
operating value must not be removed again. Operating lease costs already kept
in FCFF must not be subtracted again unless the selected model consistently
recasts rent, reinvestment, and discount-rate capital. Equity awards must not be
counted both as an equity claim and again in shares.

Reusable support comes from the model's role and overlap rules. Each issuer's
filing supplies its own accounting evidence. This review adds no per-ticker tag
priority, no hidden zero, and no awards, convertibles, or multi-class inventory
beyond the role slice required by a named consumer.

## Current probe and disposition

The v12 retained Service result is a blocked CVR, CIK `0000019871`,
`fcff_dcf-v2` connectivity probe at `2026-12-16T13:02:47Z`. It is not the
separately screened historical `2026-04-15` candidate. Damodaran ERP,
industry-capital, and terms captures have `SOURCE_UNAVAILABLE` with no bytes or
availability time. BEA, Treasury, and terms responses captured after the cutoff
remain refused as `SOURCE_NOT_AVAILABLE_AT_VALUATION`.

The v16 reprobe at `2026-12-16T17:37:00Z` used the matching SEC DQC v31 profile
but stopped earlier. Both selected originals, FY2025
`0000019871-26-000004` and FY2024 `0000950170-25-046656`, returned
`REQUEST_DEADLINE_EXCEEDED` during validation. The Service also returned
`ORIGINAL_SOURCE_PLAN_IDENTITY_MISSING`; the reason for that separate identity
issue is unproved. No market-source acquisition, release, calculation, or
workspace publication followed, so v16 does not confirm or replace the v12
market-source refusal. It requested two originals; the three-of-five candidate
history rule requires at least three, so the input would not have qualified for
a provisional estimate even if the validation had completed.

No CompanyFacts candidate, Yahoo price, equal amount, statement-completeness
profile, or test fixture repairs that source gap. The official waterfall,
complete Decimal arithmetic oracle, and positive workspace result remain
unexecuted. Resume only after a named issuer and model have every required
source or explicitly permitted assumption available at a frozen future cutoff,
then reproduce the Service release and its calculation artifact.
