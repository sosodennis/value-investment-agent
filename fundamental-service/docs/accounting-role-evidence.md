# Accounting role evidence

`CanonicalMappingV1.accounting_rules` binds an accounting classification to one
issuer/security, original accession, raw/parser input hashes, complete parsed
fact digest and policy version. `CanonicalFactV1.accounting_evidence` retains the
rule, its exact parsed observations and resulting value. Direct observed facts
and mappings omit these fields and preserve their existing canonical bytes.

Computed fact identities bind the original source record, actual provenance,
issuer/security, taxonomy version, mapping and evaluated accounting evidence.
Recapturing an original or changing the parser can preserve the accounting
amount while producing a distinct immutable fact with its own provenance.
Repeating the same source and evaluation reuses the fact identity. Automatic
policy `source-bound-us-gaap-v26` pins this identity rule. Retained earlier facts
remain readable; replaying their mapping approval requires its original
executable policy and runtime. Mapping approval is separate from the
authenticated calculation boundary.

New mappings use a supported deterministic automatic policy for semantic
approval. Unsupported classifications retain abstentions; this document does
not create a pending human approval step. Retained independent review records
remain an optional supported evidence path. Both paths must establish the full
role's meaning, currency, period, scope, completeness and lack of overlap;
structural source membership alone cannot approve a mapping.

## Logical cash statement evidence

Annual profile v4 uses automatic policy `source-bound-us-gaap-v54` and permits
`source-primary-cash-relations-v2` evidence. The primary and cash owners prove
physical members with a complete ordered presentation-leaf partition. Every
member retains its own header witnesses, annual amount column, rows, and exact
parser occurrence inventory. Physical row indexes remain independent of logical
placement ordinals. Repeated opening and closing QNames require distinct
preferred-label paths and the correct boundary instants.

An activity value, reported change, FX value, or boundary balance keeps its exact
taxonomy definition and source precision. Logical membership does not equate
different cash scopes or turn an absent FX disclosure into zero. Composition
uses separate evidence and excludes all primary members. An unresolved relation
does not remove an otherwise admitted observation.

V1 singleton evidence remains strict. Profile v3 retains the original single-table
policy. Profile v4 can use V1 only when the source has no continuation claimant
requiring V2. Failed or conflicting claimants cannot fall back to a convenient
subset. Source-backed disclosed-but-unadmitted evidence is distinct from absence
within the declared search scope.

The release owner reproduces cash evidence from the integrity-verified original.
The existing integrity owner still verifies the complete capture set and exact
raw-to-parser-member relationship. DTO validation checks internal consistency.
Ordinary saved reads consume the bounded published payload and do not repeat
source or release verification.

Automatic policy `source-bound-us-gaap-v15` changes the identity used by the
five registered selectors (D&A, capex, investment assets, liability residuals
and noncontrolling equity). They require the registered CIK/accession,
integrity-validated parser-input SHA-256 and complete fact multiset digest.
Both the source's parser-input hash and the report's source-content hash must
match that registered parser input. This supersedes the raw-hash registration
described in the earlier policy checkpoints below; those checkpoints remain
historical evidence.

SEC can append response scripts outside the XBRL filing representation. The
existing SEC integrity policy must still reproduce the permitted normalization
from retained raw, archive, index and parser bytes before any mapping approval.
Changing only the raw hash without matching integrity evidence abstains. Raw
hashes remain in acquisition/integrity evidence, mapping lineage and accounting
rules; a new raw response never overwrites a previous artifact. Unregistered
parser inputs, altered facts, periods, scope or precision remain unsupported.

The retained parser inputs for these existing classifications are:

| CIK | Original accession | Parser-input SHA-256 |
| --- | --- | --- |
| `0001282637` | `0001282637-15-000004` | `d39dc0bc0bfe564d802422b7ece4d64845bd58e194208e2caccb0b7a9c72a2df` |
| `0001282637` | `0001282637-16-000028` | `90b1f0fddb61415dab858235894745b2c2808ee598ac0594b0a28010b808e14c` |
| `0001282637` | `0001282637-17-000005` | `baed1535c218e094d38daa1aca950bc29048a1935596d649a68d53348109a1b5` |
| `0000724910` | `0001376474-23-000283` | `fbab4403625d475d594960fc11a39ef1be6dd079a854647c11243dba9bdb3469` |
| `0000724910` | `0001376474-24-000214` | `9b08f22245c6dbe458fdc90ff1484e87af5e8900b41774be6f4d0d7d7bd8ae57` |

## CVR FY2023 income before tax

CVR FY2024 accession `0000950170-25-046656` reports `Loss Before Income
Taxes` of USD 5,729,012 for January 1 through December 31, 2023. The parser
represents the consolidated, dimensionless observation as
`us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesDomestic`, with
context `C_3ac386dc-8c58-44f0-af49-c27ee1e4f4cc` and observation digest
`a6cd8699137ef9c6ebcd2c95c1c02f8e321dcc3d46f39af5076ef2e6c3a3906a`. The
fact appears twice with the same digest in the parser report. The selector
keeps one observation.

The 10-K's Item 1, Business, states that the company has no foreign operations.
Sales to foreign customers do not indicate foreign operations. The issuer's
income before tax therefore uses the domestic concept for FY2023. This
classification is restricted to the exact original and the FY2023 period.
The FY2024 domestic comparative is outside that registration. The FY2025
original reports FY2024 and FY2025 using the direct total pretax concept.

The registration binds raw content SHA-256
`9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503`,
parser-input SHA-256
`02aaf445d36f5206361fa06d05fb4beb2902feb5f96653a95bbf01ecb1730226`, and
complete fact digest
`abb521df04690b9a3866f39e9553c3fc211ac0cced1e80ca4eaf97d233f8b405`.
Other CVR accessions, changed parsed reports, units, dimensions, and periods
remain outside this classification.

## CVR annual depreciation and capex evidence

The CVR registrations are limited to two retained, DQC-passing originals and
their exact parser-input and complete fact-multiset digests. They authorize the
reported `us-gaap:Depreciation` fact as the direct depreciation observation and
`us-gaap:PaymentsToAcquireProductiveAssets` as cash capex. They do not authorize
other CVR filings or generalize the productive-assets concept to other issuers.

| Original | Parser-input SHA-256 | Fact digest | Eligible fiscal years |
| --- | --- | --- | --- |
| CIK `0000019871`, accession `0000019871-26-000004`, FY2025 | `59b6fcd05984a333f10b208a0e2d04277eb64720b20517ad22f065d500f01b8d` | `650d99b99429f2960bc955310c533228e71e90f4afc190f8ab6aafe08a9a43a1` | 2024, 2025 |
| CIK `0000019871`, accession `0000950170-25-046656`, FY2024 | `02aaf445d36f5206361fa06d05fb4beb2902feb5f96653a95bbf01ecb1730226` | `abb521df04690b9a3866f39e9553c3fc211ac0cced1e80ca4eaf97d233f8b405` | 2023 |

At FY2025, consolidated depreciation is USD 1,173,476 for 2024 and USD
1,217,647 for 2025. The parser report repeats each consolidated fact with the
same semantic digest. The selector keeps one copy per digest. At FY2024,
consolidated depreciation is USD 1,275,078 for 2023.

At FY2025, cash payments for productive assets are USD 651,398 for 2024 and
USD 331,669 for 2025. At FY2024, they are USD 1,078,367 for 2023. The FY2024
original also reports a 2023 `PaymentsToAcquirePropertyPlantAndEquipment`
total and segment representations. The 2023 total and its segment facts sum to
the productive-assets total. The FY2024 original's 2024 PP&E segment rows are
outside its registered eligible-year scope. The registered selector retains
only the in-scope 2023 alternate facts as overlap exclusions and does not add
them. For 2024, the selected source is the FY2025 original.

These registrations bind retained parser identities, not current Service
publication authority. A current-build original validation and mapping run,
canonical release, and all downstream role checks are still required before
these observations can support a valuation.

## CVR historical contract assets

The retained annual originals report consolidated, dimensionless
`us-gaap:ContractWithCustomerAssetNetCurrent` balances in USD at fiscal year-end.
The FY2024 original, accession `0000950170-25-046656`, raw SHA-256
`9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503`, reports
USD 118,301 at December 31, 2023 and USD 48,811 at December 31, 2024. The
FY2025 original, accession `0000019871-26-000004`, raw SHA-256
`570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1`, reports
USD 48,811 at December 31, 2024 and USD 55,497 at December 31, 2025.

The parser report repeats the dimensionless fact with the same semantic digest.
The automatic mapping owner keeps one observation digest. Segment-dimensioned
amounts remain rejected and cannot replace the consolidated balance.

## CVR deferred revenue

The retained annual originals report consolidated, dimensionless
`us-gaap:ContractWithCustomerLiabilityCurrent` balances in USD at fiscal
year-end. The FY2024 original, accession `0000950170-25-046656`, raw SHA-256
`9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503`, reports
USD 430,179 at December 31, 2023 and USD 265,789 at December 31, 2024. The
FY2025 original, accession `0000019871-26-000004`, raw SHA-256
`570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1`, reports
USD 262,950 at December 31, 2025 and repeats the FY2024 comparative.

Their parser-input SHA-256 values are
`02aaf445d36f5206361fa06d05fb4beb2902feb5f96653a95bbf01ecb1730226` and
`59b6fcd05984a333f10b208a0e2d04277eb64720b20517ad22f065d500f01b8d`. Their
complete fact digests are
`abb521df04690b9a3866f39e9553c3fc211ac0cced1e80ca4eaf97d233f8b405` and
`650d99b99429f2960bc955310c533228e71e90f4afc190f8ab6aafe08a9a43a1`.

The annual statement's `Unearned Revenue` balance corresponds to the current
contract-liability fact. Duration facts for liability changes and revenue
recognized on contracts remain separate and do not replace the instant balance.
Repeated dimensionless facts are deduplicated by observation digest. Segment
facts remain rejected.

## CVR accrued operating liabilities

The annual balance sheets report `Accrued Wages and Salaries` separately from
`Other Accrued Expenses` and accounts payable. The registered role sums the
consolidated `us-gaap:EmployeeRelatedLiabilitiesCurrent` and
`us-gaap:AccruedLiabilitiesCurrent` facts for the same fiscal year-end. It
keeps one observation for each repeated parser fact.

The FY2024 and FY2025 originals use the parser-input and complete fact
digests listed in the preceding sections. The selector pins both raw source
hashes, parser-input hashes, and fact digests to the same exact original
identities used for D&A and cash capex.

| Original | Raw SHA-256 | Eligible instant | Wages and salaries | Other accrued expenses | Role total |
| --- | --- | --- | ---: | ---: | ---: |
| FY2024 accession `0000950170-25-046656` | `9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503` | 2023-12-31 | USD 514,900 | USD 129,963 | USD 644,863 |
| FY2025 accession `0000019871-26-000004` | `570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1` | 2024-12-31 | USD 436,417 | USD 284,497 | USD 720,914 |
| FY2025 accession `0000019871-26-000004` | `570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1` | 2025-12-31 | USD 491,913 | USD 248,431 | USD 740,344 |

The `Other Accrued Expenses` subtotal includes separately tagged
`OtherAccruedLiabilitiesCurrent` and `SettlementLiabilitiesCurrent` components.
The selector retains those facts as overlap exclusions and does not add them to
the subtotal. Segment facts, changed originals, unsupported periods, missing
components and conflicting component totals remain ineligible.

Re-evaluation binds a new mapping/signature to v15 and its executable policy
digest. Prior mappings and failures remain retained. This identity correction
does not expand accounting classifications, change the formal forecast formulas
or establish a supported history threshold.

Policy `source-bound-us-gaap-v17` applies the same identity rule to registered
option-compensation disclosure and the standard US GAAP option-outstanding
quantity and weighted-average exercise-price concepts. Direct mappings retain
the issuer, accession, original bytes, parser input and exact observation scope.
They do not establish a complete award inventory, classify other award types,
or assert that unsupported awards or claims are absent.

Policy `source-bound-us-gaap-v18` selects standard operating/finance lease
liabilities reported at exactly `BalanceSheetLocationAxis` with
`OtherCurrentLiabilitiesMember`. The existing accounting evaluator classifies
that observation as current; noncurrent requires the same concept's consolidated
total minus its current portion. Both original observations keep their dimensions,
scope, reported precision and hashes. The rule binds the complete parsed report,
issuer, accession, raw/parser inputs and optional security identity.

This rule is reusable across issuers and does not require individual mapping
approval or an accession allowlist. It requires numeric nonnegative USD amounts,
the SEC issuer identifier, supported US GAAP namespace, an aligned instant no
later than the original report end, and known reported precision. Conflicting
duplicates, mismatched namespaces, a current portion exceeding its reported
total, and disagreement with a directly reported current/noncurrent concept
abstain. A missing total cannot supply a noncurrent amount. Additional dimensions
and custom location members are outside this rule; missing observations never
prove zero. Existing registered zero-residual rules remain available when this
standard current-location representation is absent. This adds lease liability
mapping only; debt, capital claims, expense scope and award completeness still
require their own evidence.

Policy `source-bound-us-gaap-v19` also requires the classified proposal when
that supported current-location representation is present. A submitted direct
proposal cannot bypass its component and representation conflict checks. Direct
lease rules remain available when the classified representation is absent.

Policy `source-bound-us-gaap-v20` additionally checks the same base lease concept
at standard `OtherNoncurrentLiabilitiesMember` against the derived residual.
It selects representations per instant: supported direct operating lease facts
at instants without a classified current observation remain separate scoped
mappings. Direct proposals must pass all overlapping classification checks and
exclude instants already supplied by the classified mapping. Historical note
presentation therefore cannot suppress a newer supported direct observation or
permit two mappings to supply the same instant.

Policy `source-bound-us-gaap-v21` carries these disjoint proposals through the
automatic batch and SEC ingestion resolver. Each role retains its primary
decision and an optional `additional_decisions` tuple, omitted when empty.
Every observed supported proposal gets its own retained decision and certificate;
when no observation is present the primary missing-source decision is still
retained. Batch dependencies include every child certificate. The resolver
publishes every approved mapping and retains any abstention as missing evidence.
The executable digest includes the batch, runner and resolver, so a signing
policy pin also binds this orchestration. This is an additive internal artifact
field and does not establish complete financial coverage.

Policy `source-bound-us-gaap-v22` also binds the source preparation consumer.
Preparation loads every approved proposal outcome, and fact selection and
release matching use the complete accession/field/mapping-ID tuple. A second
supported period mapping can neither replace the first in an index nor be
dropped before history or working-capital preparation. Foreign mapping IDs still
refuse; all original version, issuer, source and digest pins remain required.

The exact treasury-stock calculation refuses an exercise-price concept ending
in `WeightedAverageExercisePrice`, including retained accounting-role inputs,
with `DILUTION_AGGREGATE_STRIKE_UNRESOLVED`. Averaging strikes before applying
the per-instrument antidilution limit can hide dilutive awards: two options at
strikes 5/15 and a quote of 10 contribute 0.5 shares, while replacing both strikes
with their average of 10 incorrectly gives 0. A completeness assertion or signature
does not resolve that distribution. Aggregate facts remain retained. Grouping
exceptions or bounded estimates require separately versioned evidence and
policy; the current contract does not authorize them. This check identifies
known tagged averages and does not prove that every other price is homogeneous.

The signed release may retain award observations from several historical
instants. Inventory completeness compares all released award observations at
the inventory's own instant, while older observations retain their original
fact/mapping/source lineage without entering current dilution. An inventory
cannot predate a newer released award observation or omit a current class.
Award observations without a consistent instant refuse. A later explicitly
reviewed empty inventory can retain older awards; historical-only observations
do not themselves prove that the later inventory is empty. Coverage, source,
quote and exact released-fact checks still apply before the official composer.

A `derived` period adds or subtracts at least two distinct source observations.
Every component must match the same consolidated issuer, period and unit.
Repeated observations, repeated concepts, conflicting observations, nonfinite
values and foreign/future evidence fail. Classification runs under Decimal
precision 34 with half-even rounding. It performs accounting normalization;
forecast, tax, WACC, dilution and valuation formulas remain with the existing
Fundamental composer/calculator.

An optional `AccountingComponentV1.accrued_interest_swap_exclusion` can retain
an original dimensional interest-swap liability as a negative component of an
instant `accrued_operating_liabilities` rule. Its exact canonical dimension
tuple must contain balance-sheet location and interest-swap risk, with at most
one additional derivative-by-nature axis. Business, geographic and security
segments remain unsupported. The original fact stays dimensional and segmented
inside the evidence; it is never relabeled as a consolidated observation.

This exclusion requires a positive consolidated accrued-liability base and a
positive consolidated noncurrent derivative component from the same issuer,
instant, unit and original report. The exact original derivative classification
passage must include the applicable year and the accrued/noncurrent locations.
The evaluator permits one paired exclusion, rejects overlapping concepts, and
requires the resulting current portion to fit the nonnegative accrued balance.
All numeric and passage digests join the retained source set. Original precision
survives in the observations; no unrounded amount is inferred. A supported policy
or retained independent review must establish the location member's meaning,
matching coverage of the noncurrent component, completeness and remaining
operating scope. This representation alone establishes a partial accounting
relation, not a complete operating role. Unset scope is omitted from existing
component bytes.

The lease and swap scopes are mutually exclusive on one component. Separate
lease exclusions, swap exclusions and dated disclosure components may share a
rule when each passes its existing source, period and scope checks. Supporting
classification passages remain in the source set and do not enter arithmetic
or component-overlap checks. Unknown reported precision remains unknown.

An optional `AccountingComponentV1.finance_lease_expense_location` supports
two exact statement-location classifications: `FinanceLeaseRightOfUseAssetAmortization`
at `OperatingExpenseMember`, and `FinanceLeaseInterestExpense` at
`InterestExpenseMember`, all in the `us-gaap` namespace. Each observation must
have only `IncomeStatementLocationAxis` and retain its original segmented scope.
Range, business, geographic and security dimensions are rejected.

A duration `finance_lease_cost` rule adds exactly those two observations. An
`operating_lease_cost` rule subtracts them from one consolidated `us-gaap:LeaseCost`
total. Components must share issuer, period and monetary unit; observations and
result must be nonnegative. Missing pairs, overlaps, other bases and conflicting
scope flags fail. The result retains the coarsest reported precision, or unknown
precision when any source has unknown precision. The same evaluator supports
issuer-only normalization and security-bound normalization. Unset fields preserve
existing canonical bytes. A supported policy or retained independent review must
establish that the original total and finance components provide complete,
nonoverlapping coverage for the requested role. This representation does not
approve that mapping.

An optional `AccountingComponentV1.discontinued_depreciation_exclusion` retains
an original dimensional D&A observation as the negative component of a duration
`depreciation_and_amortization` rule. The rule permits exactly one positive
consolidated D&A base and one excluded D&A observation. Its exact dimensions
must identify discontinued income, with at most one business-segment axis;
an ordinary `AllOther` segment observation alone is insufficient. Other roles,
unrelated dimensions, overlapping components and a negative resulting amount
remain unsupported. A component cannot carry both swap and D&A scopes.

The same original report must supply the aligned issuer, duration and unit,
plus the exact original segment-reporting passage that identifies the target
year and discontinued D&A classification. The passage may describe an earlier
comparative period; it does not replace the duration on the numeric observation.
The evidence retains all original dimensions, classification text, source
digests and reported decimals. The derived candidate does not invent a new
decimal precision or substitute a more precise observation with another scope.
A rounded discontinued amount remains rounded. Independent semantic review
must establish coverage, inclusion in the consolidated base and continuing
business scope before approving any mapping. The representation supplies no
absence assertion, trusted release or verified forecast.

### Registered NEWMARKET continuing D&A policy

`registered_depreciation.py` proposes the bounded policy
`newmarket-original-continuing-depreciation-v1`, under automatic policy
`source-bound-us-gaap-v6`. This version also carries forward #408's historical
total `SalesRevenueNet` support and cross-concept conflict refusals, together
with #376's direct consolidated current-assets/current-liabilities totals and
the current security-bound stock-compensation policy. It registers CIK `0001282637` originals
`0001282637-15-000004`, `0001282637-16-000028` and
`0001282637-17-000005` by both retained source SHA-256 and the complete parsed
fact multiset digest. The registry pins classifications, never numeric amounts.
An unregistered original or changed observation, precision, dimension or passage
abstains. Existing source bytes, taxonomy, integrity, availability and optional
security-identity checks still apply before approval.

The original segment note says that segment PPE depreciation and intangible
amortization enter operating profit; its table reconciles petroleum additives,
All Other and corporate amounts to total D&A. The footnote explicitly assigns
Foundry Park I D&A in 2012/2013 to discontinued income. The 2014 original
contains both years; the 2015 original contains 2013. The exact consolidated
total minus the exact discontinued observation is a separate computed mapping.
It never substitutes the All Other observation: that category also contains TEL
and contract manufacturing. The later columns in those registered tables and
the 2016 original's 2014–2016 table supply the direct continuing periods. This
classification is specific to the complete pinned originals, not an inference
from a missing modern concept or a general aggregate-D&A alias.

Direct and computed mappings have disjoint periods. The direct proposal uses
`us-gaap:DepreciationDepletionAndAmortization`; the adjusted proposal uses
`registered:ContinuingDepreciationAndAmortization` and produces
`computed:depreciation_and_amortization`, anchored to that original QName.
Source text, numeric observations, dimensions and reported decimals survive
reconstruction. A derived amount using the reported USD 5 million exclusion
retains `decimals=-6`; it is a reported-value estimate, not unrounded truth.
Release canaries reproduce the mapping policy and arithmetic. The future
original remains label-only at the fixed 2016 origin.

Source review inventory: external report
`448d5edbfc814aba8aa7475b51c4b18d86c6dedd5920ca84d7c87c60d491a223`;
earlier rounded-D&A relation implementation
`ecb09fa8fec47dffc762ce51fb4dd951468c17dd` (PR #400). This increment preserves
that checkpoint and integrates its exclusion guard with the current lease and
dated-disclosure guards. Independent PR review remains pending. Machine
certificates demonstrate execution of the proposed versioned policy; they do
not establish complete working-capital/capex coverage, a full issuer release,
forecast accuracy or a supported history threshold.


### Registered continuing cash-capex scope

Under automatic policy `source-bound-us-gaap-v6`, cash purchases of PPE require
an original-specific continuing-operations classification in
`registered_capital_expenditure.py`. A consolidated annual QName establishes
cash-purchase shape; it does not establish that discontinued operations are
excluded. This closes the automatic-mapping gap recorded in #415.

The three NEWMARKET originals above are pinned by raw source hash and complete
parsed fact multiset. The original discontinued-operations note states that
cash flows combine continuing and discontinued activity. The disposal occurred
in 2013. Only the post-disposal periods (2014 in the 2014 original; 2014/2015 in
the 2015 original; 2014/2015/2016 in the label original) are classified here.
2012/2013 aggregate purchases retain
`MAPPING_CAPEX_CONTINUING_SCOPE_UNRESOLVED` and cannot enter the approved
observation scope. No amount is replaced, and no precise continuing capex is
inferred from the equality of segment asset additions and cash purchases.

Unregistered originals abstain with `MAPPING_CAPEX_SCOPE_UNREVIEWED`; a changed
fact set abstains with `MAPPING_CAPEX_SOURCE_MISMATCH`. Existing issuer, unit,
annual period, precision, consolidation, original integrity and availability
checks still apply. Other issuers need their own supported scope classification;
a source-shaped tag or missing discontinued tag cannot inherit this one.
The existing signed mapping replay reproduces the selection after restart.
This guards the release boundary; NEWMARKET 2013 continuing capex and the first
complete empirical forecast/label/error case remain unresolved.

### Registered NVE operating D&A and cash capex

Automatic policy `source-bound-us-gaap-v7` adds only CIK `0000724910` originals
[`0001376474-23-000283`](https://www.sec.gov/Archives/edgar/data/724910/000137647423000283/nvec-20230331.htm)
and
[`0001376474-24-000214`](https://www.sec.gov/Archives/edgar/data/724910/000137647424000214/nvec-20240331.htm).
Both selectors bind the raw source hash and complete parsed fact multiset.
This is a module edit to the existing accounting policy; provider acquisition,
storage, financial formulas and public contracts retain their existing owners.

The fixed-assets policy explicitly covers machinery/equipment depreciation and
leasehold-improvement amortization. The complete statements and operating note
classify those fixed assets within NVE's single operating business. The registered
operating D&A source is `us-gaap:Depreciation`, rather than a general alias for
the cash-flow `DepreciationDepletionAndAmortization` aggregate:

| Original | Annual periods | Operating fixed-asset D&A | Cash-flow D&A aggregate |
| --- | --- | --- | --- |
| 2023 | FY2022 / FY2023 | USD214,877 / USD196,738 | USD424,981 / USD257,606 |
| 2024 | FY2023 / FY2024 | USD196,738 / USD308,147 | USD196,738 / USD308,147 |

The 2024 cash-flow statement separately reports securities premium/discount
amortization, including USD60,868 in FY2023. The earlier original included that
amount in its FY2023 aggregate. This explains the comparative classification
difference; the evaluator uses the contemporaneous fixed-asset note directly.
It never derives an earlier amount from a future filing or infers an unreported
FY2022 component from the aggregate difference. Every original aggregate remains
in the report and the ordered rejection evidence. Matching numbers in a later
column do not make the concepts interchangeable. An aggregate proposal for
these registered originals abstains with `MAPPING_DA_CONCEPT_SCOPE_UNREVIEWED`.

The same complete originals classify the cash-flow PPE purchases as operating
fixed-asset investment: FY2022/FY2023 in the 2023 original and FY2023/FY2024 in
the 2024 original. This scope is specific to these original statements, fixed
assets policy and business disclosure; a single-segment tag or lack of a
discontinued-operations tag cannot authorize another original. Amounts, units,
periods and original reported precision are always read from source facts.

Automatic batch proposals now receive the original so they can choose its
registered direct concept. The existing signed mapping replay rechecks the same
registration. Unregistered or changed sources still abstain. These partial
classifications assert no missing balance, claim/award absence, complete release,
market policy, numerical valuation or history sufficiency. NVE remains an
additional service case; it does not replace a fixed replay-cohort member.

### Registered NVE non-operating investment assets

Automatic policy `source-bound-us-gaap-v8` extends only the 2024 NVE original
above. Its marketable-securities note explicitly puts money-market funds in
cash, corporate bonds in current/noncurrent marketable securities and accrued
investment-interest receivables in prepaid/other assets. The complete balance
sheet separates those investments from trade receivables, inventory, operating
fixed assets, operating leases and deferred taxes. The registered classification
consumes these three consolidated instant components:

| Original's instant | Current corporate bonds | Noncurrent corporate bonds | Investment interest receivable | Non-operating assets |
| --- | --- | --- | --- | --- |
| 2023-03-31 | USD15,513,095 | USD36,125,047 | USD425,372 | USD52,063,514 |
| 2024-03-31 | USD11,917,779 | USD30,788,301 | USD460,627 | USD43,166,707 |

The first two source concepts are `us-gaap:MarketableSecuritiesCurrent` and
`us-gaap:MarketableSecuritiesNoncurrent`. The third is the original extension
`fil:MarketableSecuritiesAccruedInterestReceivable`, bound to namespace
`http://nve.com/20240331` by the complete parsed-fact digest. Amounts come from
original facts, never a hard-coded amount table. The existing `derived`
accounting-role contract retains every component, period, unit, namespace,
reported precision and source reference. Its ordinary component evaluator
computes the sum; the existing formal composer/calculator consumes the role.

The available-for-sale aggregate includes money-market funds already counted
in cash and cannot substitute for this role. Omitting the investment-interest
receivable would also omit a non-operating asset. Neither that aggregate nor
cash enters the component sum. The earlier 2023 original has no equivalent
complete tagged-interest scope and receives no registration from this change;
the comparative interest amount in the 2024 original is available only when
that original was available. No earlier decision can use it retroactively.

The selection requires the exact CIK/accession, raw hash, complete fact multiset
and registered instants. Missing, conflicting, nonfinite, negative, wrong-unit,
wrong-issuer or imprecise components refuse. Equivalent duplicates select the
same fact regardless of input order. Signed approval and release replay repeat
the classification. No source adapter, provider port, public schema, valuation
formula, absence/award claim or history threshold changes.

### Registered CVR short-term investments as non-operating assets

The same owner registers `us-gaap:ShortTermInvestments` as the non-operating
asset component for the two retained Chicago Rivet & Machine originals. The FY2024
original has accession `0000950170-25-046656`, raw SHA-256
`9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503`, parser-input
SHA-256 `02aaf445d36f5206361fa06d05fb4beb2902feb5f96653a95bbf01ecb1730226`, and
fact digest `abb521df04690b9a3866f39e9553c3fc211ac0cced1e80ca4eaf97d233f8b405`.
It reports USD1,771,120 at 2023-12-31, observation digest
`571f8b608553a06bd0a5982d3f94b58eca20c6e3018a2958ab20a8a93d5d7cc7`, and
USD247,276 at 2024-12-31, observation digest
`e4a3ae303d40537db43449aed5e3af13749c1dff754c988c26592e020c44b0c9`.

The FY2025 original has accession `0000019871-26-000004`, raw SHA-256
`570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1`, parser-input
SHA-256 `59b6fcd05984a333f10b208a0e2d04277eb64720b20517ad22f065d500f01b8d`, and
fact digest `650d99b99429f2960bc955310c533228e71e90f4afc190f8ab6aafe08a9a43a1`.
It reports USD247,276 at 2024-12-31, observation digest
`90a873220b3dc2cdebbe12f4f1fe489807a1a700162c436985c32a1fb967080f`, and USD0 at
2025-12-31, observation digest
`ab499687eccb296919459b60a57c706f688e606825a6865eb2244ab5d0a96d6a`.

Each selected fact is a consolidated USD instant in the retained FASB taxonomy,
reported to USD1 precision. The selector binds the CIK, accession, raw bytes,
parser input, complete fact multiset, and fiscal instant before automatic mapping
admits the fact. Cash remains in the separate cash role. The owner admits only
the tagged short-term investment amount from each exact annual original and does
not infer other financial assets or an absence claim from it.

### Registered NVE cash and current-investment exclusion

Automatic policy `source-bound-us-gaap-v12` extends the same investment selector
(`registered_investment_assets.py`) to the existing
`cash_and_short_term_investments` working-capital exclusion role. The two exact
2023/2024 NVE originals above separately report cash and current corporate-bond
investments on their balance sheets. Only those registered original hashes,
complete parsed fact multisets and instant periods support the classification.

| Original | Instant | Cash and cash equivalents | Current corporate bonds | Combined current-asset exclusion |
| --- | --- | --- | --- | --- |
| 2023 | 2022-03-31 | USD10,449,510 | USD20,839,683 | USD31,289,193 |
| 2023 / 2024 | 2023-03-31 | USD1,669,896 | USD15,513,095 | USD17,182,991 |
| 2024 | 2024-03-31 | USD10,283,550 | USD11,917,779 | USD22,201,329 |

The source concepts are `us-gaap:CashAndCashEquivalentsAtCarryingValue` and
`us-gaap:MarketableSecuritiesCurrent`. Both must be nonnegative consolidated
USD instants at unit-or-finer precision in the same genuine US GAAP namespace.
The existing accounting component evaluator sums them and retains both original
observations, including namespace, precision, issuer/accession, period and
source hashes. Missing, conflicting, mixed-namespace, rounded, foreign or future
evidence refuses. Equivalent duplicates select deterministically.

The 2023 maturity analysis includes USD906,141 in money-market funds within its
USD16,419,236 short-duration total. Those funds are already cash equivalents;
using that total instead of balance-sheet current bonds would duplicate cash.
The all-maturity available-for-sale total, noncurrent bonds and investment
interest receivable therefore never enter this current-asset exclusion. The
separate `non_operating_assets` classification above still includes its three
registered components and remains available only for the 2024 original.

The existing composite recipe covers cash and short-term investments once with
this combined role. It still requires explicit current debt/lease exclusions,
source-bound gross parents and residual inclusion scenarios. No unknown amount
becomes zero, no expense/award/claim absence is inferred, and an exclusion alone
cannot establish a complete valuation. Signature/release replay verifies the
same executable policy. Provider contracts and #352 valuation formulas stay
with their existing owners; the history threshold remains null.

A `disclosed` duration transcribes one finite decimal literal from an exact
nonnumeric parsed fact. `DisclosedAmountV1` retains Unicode code-point offsets
for the exact quote, amount token, unit quote and scale token, plus reported
precision, covered classes and the proposed complete-role scope. Supported
scales are units, thousands, millions and billions. Transcription requires the
same consolidated issuer and duration as the rule; comparative periods,
dimensional disclosures and partial-role amounts remain unsupported. Reported
precision survives candidate selection and canonical fact decoding. Existing
rules omit the unset transcription field and keep their canonical bytes.

The unscaled `$` token is also valid when it is the exact unit and scale marker
for a USD integer. Automatic policy `source-bound-us-gaap-v3` admits only the
bounded annual total stock-compensation sentence documented in the operations
runbook. It builds the existing issuer-bound `disclosed` rule, or a security-bound
rule when the optional input identity passes the existing exact original DEI
validator. The release canary reproduces the identity check, sentence selection
and amount. Source reconstruction still rejects an issuer-only rule used as
security evidence, and rejects a different security. No human reviewer is impersonated.
Other accounting/absence classifications still need a supported policy decision
or retained authentic review. This rule authorizes annual expense, not awards.

A derived instant may combine numeric components with a
`DatedDisclosureComponentV1`. This explicitly typed component transcribes one
partial-role amount from an original annual duration passage, using the same
amount/unit/scale/precision spans. It additionally retains exact quote-relative
month/day and year tokens, including separately listed comparative years, bound
to the target instant. That instant must fall within the annual source period
or on its opening comparative date (start minus one day); the annual source
period itself cannot be future evidence. Dimensional, foreign-issuer, quarterly,
undated and mismatched-date passages fail. Components cannot repeat source facts
or declared covered classes. Numeric observations still use the canonical XBRL
precision selector; the sum retains the coarsest known component precision, or
unknown precision when a numeric component has no reported precision. The full
narrative remains in canonical evidence and survives persistence/restore checks.

Automatic policy `source-bound-us-gaap-v29` preserves reported decimals for a
single numeric `classified` component when its amount is unchanged by the
accounting evaluator's fixed 34-digit arithmetic. Reclassifying a reported lease
balance from its current balance-sheet location changes no amount or unit, so
its canonical fact retains the source decimals. Canonical decoding rechecks this
metadata against the retained component. Missing, invalid or `INF` source
decimals do not create a finite precision; neither does a rounded result.
General sums, residuals and confirmed absence retain their existing behavior.
Coarsest component resolution is not an error bound for a sum of rounded values.

`complete_component=true` declares completeness only for the cited component;
it cannot claim `complete_role`. Token membership validates transcription and
date spelling, while a supported policy or retained independent review must
establish that the particular amount belongs to that date, currency and operating
class, and that the proposed components cover the role without overlap. A
comparative "respectively" passage requires that semantic decision; position
alone cannot approve it.

Source membership and deterministic scaling establish transcription only. The
supported policy or retained independent review must establish currency, period,
scope, completeness and overlap. For example, a rounded RSU-only cost cannot
automatically supply total stock-based compensation. A provisional transcription
stays provisional; it grants no release, absence assertion or
numerical valuation.

A `confirmed_absent` period supplies zero only with exact cited original
nonnumeric disclosure for the same period. An exact quote establishes source
membership, not its financial meaning. A supported policy or retained independent
review must establish that the disclosure proves absence for this role, class and scope.
Missing tags, silence, unquantified immateriality or generated signatures cannot
establish absence. `unknown` and `unsupported` produce no numeric candidate;
ingestion retains their period-specific reasons and missing evidence.

The ingestion boundary matches the full report, source, issuer and original
accession before evaluation. Computed facts use `computed:<role>` concepts and
retain original QNames/context IDs in their source observations. Canonical decode
rechecks values and identity/period/source correspondence. Release canary,
valuation serving and backup verification compare each computed role with its
mapping and independently validated original integrity evidence. Restoring a
computed fact also requires its retained mapping and original snapshot.

These rules do not approve a mapping, waive EFM/DQC or activate a release.
Existing trusted reviews cover the entire mapping digest,
including its accounting rules. Numerical valuation still requires the existing
#352 preparation. `supported_history_threshold` remains null.

The Agent's fact projection preserves the JSON evidence as service-owned data;
it evaluates no accounting or valuation rules. No Agent/UI workflow changes are
part of this contract addition.

### Registered Microsoft total revenue

Automatic policy `source-bound-us-gaap-v23` classifies the consolidated
`us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax` observations in
the two Microsoft originals below as statement total revenue. Their complete
consolidated income statements explicitly place these observations on the
"Total revenue" row after product and service/other revenue. The 2025 statement
covers July-to-June annual periods ending 2023–2025; the 2026 statement covers
those ending 2024–2026. Original HTML, statement rows, context references and the
complete source audit remain outside Git.

| Original accession | Parser input SHA-256 | Complete parsed fact digest |
| --- | --- | --- |
| `0000950170-25-100235` | `7475ad82dc11fc5e27bdbea995b44da0545778b966725ba42524953e4ac9ce2c` | `f85516d9a48b94101325a022d724dc2176c27550ef604f3abfcabd3831cdb4ac` |
| `0001193125-26-323660` | `4561138eb81082fd06a693e6a2036eeae14e321d0c75a77aee5c28f1d4dc6d1d` | `f9abe2c5126979fd28814e9ac4088241833cf4c957f91e363141bbc7ffbde0f7` |

The [2026 FASB taxonomy definition](https://xbrl.fasb.org/us-gaap/2026/elts/us-gaap-doc-2026.xml)
limits this concept to satisfied customer performance obligations excluding
assessed taxes. It does not establish every issuer's total operating revenue.
Matching gross-profit and operating-profit arithmetic cannot establish scope:
an omitted revenue/cost branch can have zero net profit. The registry therefore
pins the complete original and exact classified annual periods; it stores no
revenue amounts and does not create a general alias. Changed bytes/facts,
unregistered originals and unclassified periods abstain. Namespace, issuer,
currency, finite amount, reported precision, annual duration, original cutoff
and consolidated base-context validation still apply to each observation.

The ordinary automatic batch proposes this registered concept, then uses the
existing integrity/taxonomy verification, machine signature and replay checks.
Canonical candidates retain the original values, concepts and scoped report
digests. This adds no manual mapping queue, calculation formula, source-use
permission, full financial coverage, or trusted release.

### Registered NVE noncontrolling equity

Automatic policy `source-bound-us-gaap-v9` registers the same complete NVE 2023
and 2024 originals for their reported noncontrolling-equity carrying amount.
The [2023](https://xbrl.fasb.org/us-gaap/2023/elts/us-gaap-doc-2023.xml) and
[2024](https://xbrl.fasb.org/us-gaap/2024/elts/us-gaap-doc-2024.xml) FASB taxonomy
definitions distinguish these consolidated instant concepts:

- `StockholdersEquity`: equity attributable to the parent, excluding temporary
  equity and equity attributable to noncontrolling interests.
- `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest`:
  equity attributable to the parent and noncontrolling interests, excluding
  temporary equity.

The retained taxonomy-document digests are
`288ed00809b3f84f62ee82c93db6f063d4db09bdc4ee6d1654207a1865ded5e7` (2023) and
`96b321b294493af54253a45e3694e85d501857cb4029ba2529089ad9d7880872` (2024).
These documents explain accounting meaning; they supply no issuer amount or
history-threshold ground truth. Source originals remain outside Git.

The two complete audited statements present the equity components and total,
without a separate temporary-equity claim outside this pair. Registration pins
CIK/accession, raw original hash, full parsed-fact digest and the balance-sheet
instants. The 2023 original supports March31 2022/2023; the 2024 original supports
March31 2023/2024. Parent and inclusive total report USD64,565,129 / USD67,079,502 /
USD65,568,517 at the respective instants. The existing accounting evaluator
subtracts reported parent equity from reported inclusive equity. The result is
zero at the reported unit precision, with both source observations retained.
This is a derived carrying amount, not a `confirmed_absent` assertion or a
claim that a missing tag means zero.

This classification is limited to these full original scopes. The two taxonomy
concepts alone cannot resolve temporary/redeemable noncontrolling claims for
another issuer. A changed or unregistered original refuses. Matching requires
USD, the same US GAAP namespace, consolidated issuer scope, an eligible instant,
nonnegative finite values and unit-or-finer reported precision. Missing or
conflicting components, rounded thousands, a total below the parent amount, or
future periods refuse. Equivalent duplicates select deterministically.

Automatic proposal, signed approval and retained-input canary reconstruction use
the same rule through the existing provider-neutral parser/fact contracts. No
provider request, valuation formula, financial selector, public schema or agent
implementation changes. The remaining accounting/award/market gaps still block
complete numerical valuation; supported-history thresholds stay null.

### Standard noncurrent debt carrying amount

Automatic policy `source-bound-us-gaap-v27` supports consolidated instant
`us-gaap:LongTermDebtNoncurrent` in the FASB 2024 and 2025 namespaces. The
[2024](https://xbrl.fasb.org/us-gaap/2024/elts/us-gaap-doc-2024.xml) and
[2025](https://xbrl.fasb.org/us-gaap/2025/elts/us-gaap-doc-2025.xml) official
definitions specify long-term debt classified as noncurrent, after unamortized
premium/discount and issuance costs, excluding lease obligations. Retained
document SHA-256 values are
`96b321b294493af54253a45e3694e85d501857cb4029ba2529089ad9d7880872` and
`27f1d4ba06b0dcb0c91225db2ac746d5adefc167518fa3948abbdfb944dab019`.

This reusable rule selects reported carrying amounts without an issuer/accession
allowlist. Existing original-integrity, taxonomy, SEC entity, USD, consolidation,
instant, availability and precision gates apply; negative amounts and other
namespace versions refuse. Conflicting observations abstain. The approved scope
binds exact original/parser/report/observation identities, and machine-signed
replay reproduces the same mapping. A residual proposal cannot override a
reported consolidated noncurrent-debt representation.

Current debt, total debt and lease-inclusive `DebtCurrent` cannot supply this
role. A missing balance remains unknown. This mapping establishes neither a
market value of debt, complete current debt, convertible treatment, award
completeness nor a full capital bridge. Reported rounding remains in the facts;
no accounting or valuation formula changes.

### Standard cash and short-term investment total

Automatic policy `source-bound-us-gaap-v28` additionally supports consolidated
instant `us-gaap:CashCashEquivalentsAndShortTermInvestments` in the same FASB
2024/2025 namespaces. The official documents above define cash, cash equivalents
and short-term investments together; short-term investments exclude cash
equivalents and generally comprise securities intended for sale within a year
or the longer operating cycle. This total supplies the existing composite
working-capital recipe's `cash_and_short_term_investments` exclusion.

The direct observation retains original precision, source identities and the
existing USD/issuer/scope/instant/PIT gates. Negative, conflicting or unsupported
observations refuse. A registered component proposal cannot override a reported
consolidated total. Cash alone or a current-securities balance alone cannot
implicitly supply the whole total. No missing component is assigned zero.
Existing original-bound component classifications remain available where this
direct representation is absent. The total does not classify long-term assets,
establish an entirely operating residual or supply a complete capital bridge.

### Standard 2023 balance concepts

Automatic policy `source-bound-us-gaap-v30` extends only the two standard direct
balance rules above to the FASB 2023 namespace. The [official 2023 definitions](https://xbrl.fasb.org/us-gaap/2023/elts/us-gaap-doc-2023.xml)
(retrieved SHA-256
`288ed00809b3f84f62ee82c93db6f063d4db09bdc4ee6d1654207a1865ded5e7`)
are identical to their 2024 and 2025 definitions. The corresponding XSD elements
also have identical monetary types, instant periods, nillability and debit/credit
balances. The 2023 XSD SHA-256 is
`5b23edf9ea3f1a6e35a50214e72d8a21acc2c262c6490d606a72cee0c3fb342e`.

This is a shared taxonomy rule, with the same original-bound observation and
strict scope, issuer, precision, conflict and signature checks. Unreviewed years,
foreign namespaces, partial balances and missing roles still refuse. It does not
classify issuer-extension concepts, combine current debt components, establish
D&A/reinvestment scope or change the history threshold.

### Standard 2026 balance concepts

Automatic policy `source-bound-us-gaap-v38` extends the two direct balance rules
above to FASB 2026. The [official 2026 definitions](https://xbrl.fasb.org/us-gaap/2026/elts/us-gaap-doc-2026.xml)
are identical to their reviewed 2025 definitions. The [2026 XSD](https://xbrl.fasb.org/us-gaap/2026/elts/us-gaap-2026.xsd)
also retains each concept's monetary item type, instant period, nillability and
debit/credit balance. Retained documentation and XSD SHA-256 values are
`320b4eb074533a8f939d3db104153e9870c24a20e89fb32037ac30b44d07abb2`
and `5df2d5054b8a37ef1a00bbbad621317833e7c2cb65a421a283128efbd707da7e`.

The same source-bound scope, issuer, unit, precision, conflict and signed-replay
checks apply across reviewed years. Unreviewed years and foreign namespaces
refuse. Noncurrent debt excludes leases; the cash/investment total is a composite
exclusion, not pure cash or all non-operating assets. These representations
establish neither complete capital claims nor model readiness.

### Registered NVE noncurrent liability partition

Automatic policy `source-bound-us-gaap-v10` also registers the same two complete
NVE originals for an exhaustive noncurrent liability reconciliation. At March31
2022/2023/2024, total liabilities are USD2,902,363 / USD2,175,668 / USD1,211,516;
current liabilities are USD2,456,345 / USD1,832,760 / USD1,035,741; noncurrent
operating lease liabilities are USD446,018 / USD342,908 / USD175,775. The full
statements present this partition without offsetting noncurrent liability
components. The original hashes and complete parsed-fact digests are pinned,
with the same original and comparative instants as the equity registration.

The existing accounting evaluator computes total liabilities minus current
liabilities minus noncurrent operating lease liabilities. Only an exactly zero
residual at unit-or-finer reported precision can supply both
`long_term_interest_bearing_debt` and `long_term_finance_lease_liabilities`.
These are nonnegative components of the registered residual; neither can carry
a positive balance when that exhaustive residual is zero. A positive or negative
residual refuses both classifications; the policy cannot allocate an unknown
aggregate between debt and finance leases. This does not authorize netting,
unreported liabilities, or this partition for another original.

Each derived fact retains all three source observations, their original
contexts, instants, units, reported precision and namespace, together with its
source/mapping/policy pins. Signed mapping approval and independent retained-input
reconstruction use this same source-neutral policy. Missing, conflicting,
rounded, mixed-currency, mixed-namespace, foreign-entity or future-period
components refuse. Equivalent duplicates and input order are deterministic.

These are reported carrying-amount zeros, not `confirmed_absent` assertions.
They prove neither current borrowing classifications nor annual finance lease
expense: a lease paid off during the year could have expense and no closing
balance. No award, market input, release or verified valuation
is inferred. The remaining gaps stay visible and history thresholds remain null.

### Direct observations at reported precision

Automatic policy `source-bound-us-gaap-v31` uses the existing
`sec_rebuild.parsed_facts_to_candidates` and `facts.select_fact` owners before
admitting direct observations of the same concept and period. A filing can
report a rounded narrative amount alongside a more precise statement amount.
The canonical selector determines the admitted value and precision; equally
precise disagreement still refuses. Lower-precision observations retain their
original bytes and an explicit `MAPPING_OBSERVATION_LOWER_PRECISION` disposition.
Equivalent contexts at the selected precision remain source evidence.

This rule runs after the existing namespace, issuer, unit, period and dimension
checks. It does not weaken original integrity, taxonomy or security validation,
the separate conflict check across alternative concepts, or computed accounting
perimeters. It adds no issuer or accession registration. New machine signatures
must bind the executable v31 policy digest; an older approval cannot authorize
the new decision.

The canonical candidate contract currently represents both an unavailable
decimals value and XBRL `INF` as `None`. Admission therefore refuses a group
mixing `INF` and finite precision with
`MAPPING_PRECISION_MIXED_EXACT_UNSUPPORTED`. Missing precision is already rejected
by the direct observation boundary. This policy does not invent a second
precision ranking or treat exact values as imprecise observations.

### Standard classified finance-lease balances

Automatic policy `source-bound-us-gaap-v32` admits the standard
`FinanceLeaseLiabilityCurrent` and `FinanceLeaseLiabilityNoncurrent` concepts for
the corresponding current and noncurrent finance-lease roles. The official
[FASB2023](https://xbrl.fasb.org/us-gaap/2023/elts/us-gaap-doc-2023.xml),
[2024](https://xbrl.fasb.org/us-gaap/2024/elts/us-gaap-doc-2024.xml),
[2025](https://xbrl.fasb.org/us-gaap/2025/elts/us-gaap-doc-2025.xml) and
[2026](https://xbrl.fasb.org/us-gaap/2026/elts/us-gaap-doc-2026.xml) definitions
describe discounted present-value lease-payment obligations, classified by
balance-sheet maturity. These four namespace versions are explicitly supported;
other versions require separate definition validation. No issuer or accession
registration is required.

Admission requires a nonnegative consolidated USD instant observation within
the original period, available reported precision and the existing original,
taxonomy and security evidence. Canonical direct precision selection applies;
equally precise conflicts refuse. Total `FinanceLeaseLiability`, undiscounted
payments and lease-inclusive `DebtCurrent` cannot directly substitute for either
classified role.
The existing classified current-location route retains precedence and checks
alternate direct representations for disagreement. A disclosed direct balance
cannot be replaced by a registered zero residual; missing disclosure alone
still supplies no zero.

This evidence establishes only the disclosed classified carrying balances. It
does not prove annual lease expense, other capital-claim completeness or a
complete valuation. The machine approval and signed replay must bind the new
executable policy digest; earlier certificates do not approve v32.

### Registered CVR finance-lease absence

Automatic policy `source-bound-us-gaap-v54` adds an original-bound absence
selector for the current and noncurrent finance-lease roles on two retained
CVR 10-Ks. Both originals pass the current original-issuer checks, and the
selector binds their complete parser fact digests and complete
`LesseeOperatingLeasesTextBlock` digests. It refuses if either identity changes,
the lease note changes, a finance-lease liability observation is present, or an
unregistered original is supplied.

The FY2024 note records the former headquarters agreement as a month-to-month
lease from July 1 through December 31, 2023, states the short-term lease
practical expedient, and says leases of 12 months or less are expensed without
balance-sheet reporting. The same note states that the new headquarters
agreement is an operating lease with a March 1, 2025 commencement date. The FY2025 note
classifies the commenced headquarters agreement as an operating lease and
separately records the former headquarters month-to-month lease under the
short-term exemption. The complete registered notes contain no finance-lease
liability observation. For FY2023 only, an exact date-token witness binds the
month-to-month statement in the FY2024 annual-duration passage to
`2023-12-31`. The short-term policy passage remains bound to the same exact
lease-note fact. The selector records these original disclosure passages as
`confirmed_absent` evidence and emits zero for both current and noncurrent
finance-lease roles at `2023-12-31`, `2024-12-31`, and `2025-12-31`.

| Original | Period end | Raw SHA-256 | Parser-input SHA-256 | Complete fact digest | Lease-note fact digest |
| --- | --- | --- | --- | --- | --- |
| CIK `0000019871`, accession `0000950170-25-046656` | `2023-12-31` comparative and `2024-12-31` report date | `9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503` | `02aaf445d36f5206361fa06d05fb4beb2902feb5f96653a95bbf01ecb1730226` | `abb521df04690b9a3866f39e9553c3fc211ac0cced1e80ca4eaf97d233f8b405` | `791f20850b8de655f23d24bebbddfef9c6b74beda7c0b89b57b49c564e8cc729` |
| CIK `0000019871`, accession `0000019871-26-000004` | `2025-12-31` | `570b8ec9dc6def07f675b0c2e1d723e85ac82a214289f020bc0853d3c01906a1` | `59b6fcd05984a333f10b208a0e2d04277eb64720b20517ad22f065d500f01b8d` | `650d99b99429f2960bc955310c533228e71e90f4afc190f8ab6aafe08a9a43a1` | `c73dbdb0986707ff726dc29ad89ef38c65c6bc237fe3434899982ac2b03f9801` |

The public automatic-mapping proposal and evaluator approve all six
role/period decisions and rebuild zero-valued canonical candidates from these
exact lease-note passages. Comparative absence passages require complete date
tokens inside an annual duration source context that contains the target
instant. The evaluator rechecks those tokens and source-period bounds when
rebuilding canonical facts. Tests cover both finance-lease roles, exact
comparative-date binding, date and context mismatch refusal, changed-report
refusal, and refusal when a finance-lease observation is present. This
registration establishes only CVR finance-lease absence for FY2023 through
FY2025. Operating lease liabilities, interest-bearing debt, preferred claims,
noncontrolling interests, working-capital admission, release trust and every
valuation output retain their separate owner gates.

### Whole-set duplicate consistency before precision selection

Automatic policy `source-bound-us-gaap-v33` requires numeric duplicates in the
same filing and availability group to pass
[OIM section6.2](https://www.xbrl.org/Specification/oim/REC-2021-10-13/oim-REC-2021-10-13.html#sec-consistent-duplicates)
before selecting the most precise observation. Both candidate selection and
canonical fact resolution use `xbrl_precision.numeric_duplicate_issue` with the
pinned Arelle `ValidateXbrlCalcs.rangeValue` implementation. Every reported
interval must share a common closed intersection; every equal-decimals subgroup
must report the same value. A wide interval cannot connect otherwise disjoint
facts. This is duplicate consistency, not proof of an accounting perimeter.

The adapter uses a fixed28-digit Decimal context and traps rounded or inexact
interval arithmetic. Unsupported arithmetic or differing values with unknown
precision refuse with `FACT_PRECISION_UNAVAILABLE`. The existing automatic
mixed `INF`/finite refusal remains because canonical nullable decimals do not
distinguish exact from missing precision. Arelle's
[CLI duplicate validation and consistent-set deduplication](https://arelle.readthedocs.io/en/latest/command_line.html)
also implement the standard; pair deduplication is insufficient for this gate.

All original observations stay in retained input evidence. An inconsistent
set retains rejection reasons and receives no automatic mapping certificate;
compatible lower-precision observations retain their existing dispositions.
The helper source is included in the executable mapping-policy digest. No
issuer rule, fact identity, valuation formula or source-integrity gate changes.

### Exact DQC assertion-date evidence

The official v31 executable assertion `DQC.US.0231.10924` binds its effective
date through the official `effective_dates.csv` entry10924:2026-06-01. The
adjacent official rule document names a different assertion10804; a family match
cannot authorize that date. The existing offline
`scripts/build_dqc_effective_dates.py` verifies the complete pinned Git tree,
the four2023–2026 XULE sources and their resources before producing the exact
assertion binding. The pinned source commit remains
`cd82706519e384fb209d74f13ccbe535be42da4b`; table SHA256 remains
`98dde485be1cc5814cb3f6a7cd6ebd9152742bfb42c314ba6fa876a82f2e4da8`.

The extended catalog retains0228.10921 and adds0231.10924. Existing filing-date
policy preserves the finding and its original error severity, classifies it as
future before2026-06-01, and blocks on or after that date. Conflicting or unknown
dates remain blocking. Its changed catalog pin creates a new validation-policy
digest; previously rejected originals remain retained evidence and require a
distinct validation replay. This supplies no mapping, release or completeness
approval, including when a calculation network passes.

### Registered NVE current liability principal partition

Automatic policy `source-bound-us-gaap-v11` moves the shared residual evaluator
to `registered_liability_residuals.py` and registers a separate current partition
for those same two original NVE statements. It retains the noncurrent policy
above. New executable dependencies change the approval digest; prior policy
certificates cannot authorize this version.

The complete original balance sheets present current liabilities as three
nonoverlapping lines: accounts payable, accrued payroll and other, and operating
lease liabilities. This original-specific classification treats vendor goods/
services payables and accrued costs separately from borrowing and finance-lease
principal. The evaluator requires all four consolidated, nonnegative USD
observations at unit-or-finer precision and computes:

```text
current principal residual = LiabilitiesCurrent
                          - AccountsPayableCurrent
                          - AccruedLiabilitiesCurrent
                          - OperatingLeaseLiabilityCurrent
```

Only an exactly zero residual supplies `current_interest_bearing_debt` and
`current_finance_lease_liabilities`. Every derived fact retains all four original
observations, reported precision, namespace, issuer, instant, accession, source
hash and mapping/policy pins. Missing, nonzero, conflicting, rounded, foreign,
future or mixed-namespace evidence refuses. Equivalent duplicates select
deterministically; an equivalent amount in another namespace also refuses.
Another issuer or changed original cannot inherit this classification.

External calibration uses the [official FASB2024 definitions](https://xbrl.fasb.org/us-gaap/2024/elts/us-gaap-doc-2024.xml)
(retrieved SHA256
`96b321b294493af54253a45e3694e85d501857cb4029ba2529089ad9d7880872`).
`AccountsPayableCurrent` describes vendor obligations for goods and services;
`AccruedLiabilitiesCurrent` describes costs, including taxes, interest, rent and
utilities. `FinanceLeaseLiabilityCurrent` describes the discounted lease-payment
obligation. The definitions alone establish no issuer amount: the registered
complete statements and their unnetted reconciled partition supply this scope.

The mixed accrued-cost line is not classified as entirely operating. Its
operating fraction remains an explicit estimate under the existing composite
working-capital policy. This instant carrying-amount result is not a
`confirmed_absent` assertion, does not establish annual finance-lease expense,
and supplies no preferred/convertible/share-class or award absence. Those gaps,
market/release requirements and the null history threshold remain.

### Single dated disclosure balances

`DisclosedInstantAmountV1` represents one complete balance quoted inside annual
prose. It uses the same exact amount, currency, scale, precision and date-token
checks as dated disclosure components. Its explicit date must match the target
instant and fall within the original annual or opening comparative period.
The parsed text fact keeps its original duration; normalization produces a
separate instant candidate with all original facts and source spans attached.
Existing undated duration disclosures retain their canonical representation.

Automatic policy `source-bound-us-gaap-v13` registers the NVE originals
`0001376474-23-000283` and `0001376474-24-000214` by original hash and complete
parsed-fact digest, using the same two pins documented above. Their complete
option notes state total unrecognized compensation related to nonvested options
as of March 31, 2023 and March 31, 2024: USD2,173 and USD4,181, respectively.
The exact sentence and its date/amount offsets enter the existing accounting
rule evaluator; the registry supplies classification, never numeric amounts.
Changed originals, other dates, unknown classes, partial/ambiguous sentences
and changed parsed observations abstain. Automatic mapping signs only after
retained original/integrity/taxonomy and the executable policy checks pass.

Policy `source-bound-us-gaap-v14` anchors this computed balance to
`us-gaap:DisclosureOfCompensationRelatedCostsShareBasedPaymentsTextBlock`.
The v13 dispatcher incorrectly retained the D&A default anchor; #437 records
that audit-lineage defect. Existing v13 artifacts remain immutable evidence.
Re-evaluation under v14 creates a distinct mapping and signature, even when
the transcribed balance and explicit date remain the same.

This role is `equity_award_unrecognized_compensation`. Its approval does not
establish award quantities, exercise-price distributions, complete company-wide
inventory, performance conditions, a quote or a trusted complete data release.
The annual option aggregate and the proxy's named-executive statements cannot
alone establish all those claims. Treasury-stock arithmetic, forecasts and
valuation remain with the existing formal composer/calculator; unsupported
history thresholds remain null.

### Standard current debt original-term totals

Automatic policy `source-bound-us-gaap-v34` admits one generic representation of
`current_interest_bearing_debt`: `LongTermDebtCurrent + ShortTermBorrowings`.
The owning accounting rule is
`standard-current-debt-original-term-totals-v1`; the proposal and provenance
anchor are `components:CurrentDebtOriginalTermTotals`. No issuer or accession
registration is required.

The [official FASB definitions](https://xbrl.fasb.org/us-gaap/2025/elts/us-gaap-doc-2025.xml)
describe `LongTermDebtCurrent` as the current carrying portion of long-term debt,
excluding lease obligations, and `ShortTermBorrowings` as the total carrying
amount of debt with initial terms shorter than one year or the operating cycle.
Those initial-term categories are disjoint. The inspected 2023–2026 definitions
are identical; only these exact FASB namespaces are supported. `CommercialPaper`
is a subtotal and cannot replace total short-term borrowings. `DebtCurrent`
includes leases and cannot substitute for this lease-exclusive representation.

Both explicit totals must exist at every selected instant, including an
explicit zero if applicable. They must share issuer, date, USD unit, taxonomy,
consolidated dimensionless scope and finite reported precision. Whole-set OIM
duplicate consistency precedes deterministic highest-precision selection for
each component. The existing accounting evaluator adds the two source-bound
components, retaining source precision in the accounting evidence; derived
reported decimals remain unknown under the existing arithmetic policy.
Original facts, all duplicate
contexts, selected digests, full parser digest and executable policy remain
bound to the retained input and signed decision.

Missing/partial, conflicting, invalid, mixed-namespace, future or unsupported
evidence refuses; partial standard totals also prevent a residual-zero fallback.
This proves only the two defined carrying-debt categories. It establishes no
lease balance, credit facility availability, capital/award inventory, unreported
debt amount, complete valuation input or release. Other disclosure representations
require their own supported scope rule; calculation-tree agreement is not an
independent completeness proof.

### Original printed security-title representation

Original identity selection policy `original-dei-paired-common-stock-v5` is the
default for automatic source preparation. The v3 policy extends the v2 printed common-stock
dollar-par forms to allow an omitted `per share` suffix, for example
`Common Stock, par value $1`. The exact original printed title is retained.
SEC's [DEI2025 schema](https://xbrl.sec.gov/dei/2025/dei-2025.xsd) defines
`Security12bTitle` as a normalized string of 1–150 characters; the suffix was an
application restriction. This change classifies the title only and infers no
par-value balance, share count, price or economic rights.

v4 additionally accepts the complete printed title `Common Stock, no par value`,
case-insensitively after existing whitespace normalization. It does not classify
preferred stock, named common classes, convertible terms or other title suffixes.
The retained original title remains the security identity; no par-value amount,
economic rights or equivalence between different printed titles is inferred.

v1/v2/v3 remain explicit historical policies with their existing behavior. v4
requests have a distinct policy identity and preparation digest. Complete paired
DEI contexts, one supported common-stock pair, supported fixed-coupon note
alternatives, and the existing namespace, entity, period, units and dimensions
checks still apply. Unknown, unpaired, conflicting, preferred and multiple common
classes refuse automatic selection. The rule interprets printed titles without
company/accession registration or inference from custom member names.

For unselected fixed-coupon-note pairs, v3/v4 support bounded uppercase
alphanumeric source symbols with periods, hyphens and spaces, up to the SEC
DEI `tradingSymbolItemType` limit of25 characters (for example `BOND 27`).
The selected common-stock ticker retains its strict15-character provider form.
All original scope checks still run on each note pair. This preserves a source
symbol; it does not translate symbols, retrieve note prices or value debt.

v5 additionally accepts a supported fixed-coupon note whose class context has
an explicit true `dei:NoTradingSymbolFlag` and no `dei:TradingSymbol`. SEC's
[DEI2026 definition](https://xbrl.sec.gov/dei/2026/dei-2026_doc.xsd) is
"Boolean flag that is true only for a security having no trading symbol."
The reviewed 2023–2026 definitions agree. The retained 2026 documentation and
schema SHA-256 values are
`b279fd36631237dc974fde3150cfe0e043e64c39ce5a26ec8783303d4de75a4c`
and `678f0bb9560a5c6a6679ecc134ead63e3a3b999946d1b8cfe59b29002098756e`.

The flag and note title must share a reviewed DEI namespace, issuer and annual
duration with the selected common security, with a distinct class dimension and
no numeric unit or instant. Missing, false, conflicting, orphan or misplaced flags
refuse automatic selection, as do unknown or additional equity titles. No note
symbol is invented. The common-stock ticker and all symbol-bearing note pairs
still pass their existing complete identity checks. v1–v4 retain their explicit
historical behavior; v39 automatic mapping binds this identity implementation.

### Standard common-equity component shares

Automatic policy `source-bound-us-gaap-v35` adds
`standard-common-equity-component-shares-v1`, anchored to
`classified:CommonStockEquityComponent`. The shared typed representation
dispatcher selects this rule, current-debt totals and classified leases; each
selector retains its own accounting scope and refusal reasons. No company,
accession or original digest requires registration in code.

The [FASB definitions](https://xbrl.fasb.org/us-gaap/2025/elts/us-gaap-doc-2025.xml)
define `CommonStockSharesOutstanding` as the number of common shares outstanding,
`StatementEquityComponentsAxis` as information by equity component, and
`CommonStockMember` as stock subordinate to the issuer's other stock. These
definitions are unchanged in the inspected FASB2023–2026 taxonomies. The rule
supports exactly this concept with this axis/member pair, and its equivalent
dimensionless issuer total. A stock-class, operating-segment, custom or additional
dimension cannot substitute for the issuer common-stock component.

Eligible observations require the exact issuer, SEC entity scheme, supported
namespace, shares unit, aligned instant, nonnegative finite value and finite
reported decimals. Every instant must be no later than the original's report
period. Whole-set OIM duplicate consistency applies to all observations of the
two equivalent representations at an instant before deterministic selection of
the most precise original. Mixed namespaces, incompatible duplicates, missing
precision and unsupported scope refuse. Unknown quantities remain unknown;
an explicit disclosed zero is allowed.

The accounting rule retains the selected original's exact dimensions, context,
precision and digest; the signed mapping input retains the complete original
parser report and its alternative observations. Rebuild and replay verify that
source-bound classification. `equity_component="common_stock"` is positive-only,
requires one component, and cannot combine with lease or exclusion flags. The
accounting owner validates the permitted representations independently of the
automatic selector.

This is an issuer common-stock count. It does not prove that the selected
security has all economic rights, that no other stock class exists, or that
preferred, convertible, noncontrolling or award claims are absent. Those remain
separate capital completeness and release gates. No share-price pairing,
dilution distribution or valuation formula is inferred here.

### Other share classes in interim statements

Do not treat an omitted equity class in a condensed interim balance sheet as
an issuer-wide absence witness. Regulation S-X § 210.10-01(a)(2) allows interim
balance sheets to show only major captions and permits certain captions to be
combined. A complete total-equity calculation therefore does not prove that
each common or preferred class has a separate row. Sections 210.5-02(28) and
(29) describe class-specific preferred- and common-share disclosures, but
their application to condensed interim statements must account for § 210.10-01.

For a structural absence witness, use a non-condensed balance sheet that
identifies the period and presents the complete shareholders' equity section,
including each class required by the applicable presentation rule. Otherwise
require a date-bound issuer statement or source artifact that explicitly
covers the full class population. Conflicting share facts, authorized classes
whose outstanding status is unknown, and incomplete filing scope remain
unresolved. Verify the result through the public share-claims entrypoint and
retain negative controls for condensed statements, wrong dates, preferred
classes, and multiple common classes.

### Automatic preparation fact inventory

An automatic source preparation report with a verified snapshot and retained
plan mappings includes `fact_evidence_inventory`. The versioned inventory binds
the snapshot manifest, configured requirements and canonical input fact digests.
It lists every required and supporting fact role. Each accepted observation
references its canonical fact, source, mapping decision, period and unit, and
retains whether it was observed, derived or supported by an explicit absence
rule. A disclosed numeric zero remains observed. An empty role is `unknown`;
ineligible candidates remain referenced separately.

The shared released-fact selector owns identity, source membership, availability
and quality checks. The inventory retains all eligible observations, including
conflicting candidates, for the accounting and model owners to resolve. Its
scope is `mapped_observations_not_completeness_or_model_readiness`: presence
does not establish a complete history, instrument inventory, component scope,
agreement, quote permission or release approval. A conditional model's unknown
historical supporting roles remain unknown. Existing binding, release, composer
and model-quality gates determine whether calculation can proceed.

The report is additive and omitted when the exact-plan snapshot or mappings are
unavailable. It uses no company registrations, source downloads, separate
mapping approvals or valuation formulas. The existing authenticated artifact API
returns the inventory as part of the source preparation evidence.

## Source preparation role diagnostics

The existing `source-fact-evidence-inventory-v1` now attaches optional
`mapping_refusals` to each role. Each entry identifies the exact SEC original
content hash and accession, retained automatic-mapping batch artifact, proposal
index (zero is the primary proposal), and refusal reason codes. Secondary
proposals remain visible even when another representation supplies an observation.
Multiple annual originals retain their separate diagnostic entries.

The preparation runner validates the batch artifact bytes and its input digest,
then binds the original to its stored source snapshot. Inventory assembly requires
the original accession/hash to belong to an available filing in the aggregate
snapshot and the role to belong to the service model requirements. Entries are
deduplicated and ordered deterministically. An empty diagnostic field is omitted
so previously retained inventories retain their canonical serialization.

These entries explain automatic mapping abstentions; they do not grant source
admission, validate financial completeness, allocate award compensation, infer
absent claims, or turn a missing observation into zero. An observation and a
refused alternative may coexist. Financial sufficiency and exact or conditional
model eligibility remain with the accounting, capital, dilution and model owners.

### Statement equity partitions

Annual profile v2 keeps the parent `StockholdersEquity` row and establishes a
separate `source-equity-partition-v1` balance-sheet composition. This evidence
belongs to statement accounting, not the registered NVE capital-claims rule.
The source owner requires exact originals, namespaces, issuer/instant/USD scope,
reported precision, visible amount-column coverage, presentation membership and
compatible calculation paths. Selected parent, permanent NCI and temporary
claims form a disjoint reported partition. Inclusive subtotals corroborate their
components and are never additional summands.

Official FASB schema/documentation pairs for 2020–2026 were independently checked.
The exact namespace is date-suffixed for 2020/2021 and unsuffixed for 2022–2026.
[2022 schema](https://xbrl.fasb.org/us-gaap/2022/elts/us-gaap-2022.xsd)
SHA256 is `e8c6b324f1b6f463eddee9d21f9e3daf13103165e8cc3ee107b4cec4d38f9693`.
[2025 documentation](https://xbrl.fasb.org/us-gaap/2025/elts/us-gaap-doc-2025.xml)
defines parent equity excluding NCI and temporary equity, inclusive permanent
equity excluding temporary equity, total temporary carrying amount including
parent and NCI, and temporary carrying amount attributable to parent.
The other reviewed years retain those inclusion boundaries.

`MinorityInterest` expressly excludes temporary equity in 2023–2026. Earlier
wording does not state that exclusion, so the older namespace requires a
source-reported inclusive permanent-equity subtotal and its relationship to the
NCI observation. `NonredeemableNoncontrollingInterest` and `MinorityInterest`
are alternative NCI scopes, not automatically disjoint claims.
Redeemable-NCI taxonomy documentation describes carrying amount and redemption
rights; it does not alone establish an issuer's temporary-equity classification
or absence of other temporary classes. The complete original partition and
source placement must also support that inclusion.

`CommitmentsAndContingencies` is a balance-sheet caption. Only an explicit nil
source fact and a corresponding primary disclosure row with no monetary amount
can be excluded as non-additive. It remains null. A visible primary caption
with an explicit reported numeric zero retains its exact observation in
`reported_zero_disclosures`, separately from nil captions and equity summands.
All same-instant candidates must agree at zero, pass source identity/precision
checks and lie in the current amount column between assets and the grand total.
This witness adds no rounding allowance to the equity partition. A blank ordinary component,
missing precision, unknown frontier, untagged monetary cell, overlapping scope,
wrong identity or conflicting observation refuses. Source absence is recorded
without constructing a zero observation. Material residuals retain the existing
reported half-unit precision gate.


Primary statement roles need not contain the literal word “consolidated”. The
selector combines statement-role classification, presentation descendants,
unique visible tables, current-period anchors and issuer/namespace/unit/scope
checks. Explicit parent, separate, standalone, company-only, registrant-only and
unconsolidated roles refuse, as do notes, details and parentheticals. Missing
dimensions alone does not establish a complete primary statement. Revenue
completeness uses the same gross-profit and operating-income relationships for
both the 2003 and Calculation 1.1 summation-item arcroles.

Structural selection policy `source-structural-primary-rows-v2` also records the
logical Inline XBRL text-block owners of each fact occurrence. Each owner binds
its exact parser occurrence, concept, expanded namespace, type, context,
document hash and continuation fragments. The parser marks an incomplete or
cyclic continuation chain as incomplete.

The income selector excludes a duplicate anchor occurrence only when every
text-block owner is one of the two standard US GAAP segment disclosure concepts,
uses the official DTR `textBlockItemType`, and appears under `SegmentReportingAbstract`
in a filed role whose definition says `Disclosure`. Every owner must also share
the anchor's issuer, unsegmented context and current annual period. The exclusion
record binds the exact owner and anchor source locations. Matching QName, amount,
table order or missing owner evidence cannot establish note purpose. A custom,
incomplete, conflicting or otherwise unclassified owner remains a candidate, so
multiple primary tables continue to refuse.

The rule changes table-purpose selection only. It does not establish revenue
completeness or expand the admitted revenue calculation networks. The issue
acceptance record documents the Netflix FY2024 selection and the later revenue
refusal separately.

Automatic policy `source-bound-us-gaap-v49` also supports the direct
`OperatingIncomeLoss = Revenues - CostsAndExpenses` representation. The same
primary accounting owner evaluates both fixed representations and every
applicable effective calculation network. Repeated contributors, unexpected
weights, incomplete networks and contradictory alternatives refuse, including
an additional positive contributor reported as zero. Each reported equation
must separately reconcile within the sum of its operands' reported half-units.
Arithmetic equality does not prove a complete revenue total.

Both representations require the complete visible amount column through
operating income. Source cells, parsed observations, exact annual periods,
expanded namespaces, issuer, USD, precision and presentation/calculation
membership must agree. Expense detail belongs to its reported subtotal only
through positive source relationships. Product/service detail is excluded from
summation only when an exact same-concept consolidated total follows it and
the primary role positively binds the context's expanded axis/member through
presentation and dimension-domain/member paths. This bounded evidence does not
claim full hypercube validation. Unknown, untagged, nil, dash or invalid amount
contenders and parser omissions refuse rather than disappearing behind a
selected fact. A period header requires the complete visible row to contain
only established period headings or empty cells. A year-like amount in a
labeled monetary row cannot be excluded as a header.

The exact official 2020–2026 schemas and documentation define
`CostsAndExpenses` as total costs of sales and operating expenses. It is not
`CostOfRevenue`. A direct bridge does not create cost of revenue or GrossProfit;
undisclosed or unsupported rows remain unavailable. Those editions retain the
relevant revenue/operating-total definitions. `SalesRevenueNet` is declared in
2020 and absent from the complete 2021–2026 schemas, so a later lexical name
does not acquire standard authority. New statements keep their installed profile
and complete source proof; generic valuation revenue keeps its separate rule.

The proof uses the existing retained original, primary-scope artifact, selected
observations and executable policy identity. The public 25-row annual wire
does not add another revenue proof schema. A separate #622 qualification
preserves the original certificate and #602/#613/#612 resources after actual
500-decision and four-envelope reproduction. Saved reads retain their existing
bounded publication path.

Retained execution qualification for #613 preserves the original certificate
and #602 qualification. It separately pins the union of their execution sources
and new dependencies, after reproducing the 500 retained decisions and four
historical statement envelopes. Old signing policies decode only within the
qualified manifest/revision/profile context; new publication still requires the
installed annual profile.

### CVR Q3 non-operating asset perimeter bounds

The FY2024/FY2025 registered short-term-investment rule above applies only to
its two exact annual originals. It does not authorize a Q3 amount or a Q3
absence conclusion. The Q3 owner in `q3_asset_perimeter_mapping.py` instead
binds accession `0000019871-26-000025`, the retained primary bytes, parser input,
complete parser-fact digest, and public statement-row evidence. Its ledger
records every top-level consolidated asset row from the same 2026-09-30
balance-sheet context, including source fact digests, precision, parent totals,
segment aliases, overlaps, and owner disposition.

The owner reconciles the reported current-asset subtotal and total assets using
Decimal amounts. Equivalent contract-asset observations retain both source
digests when their reported precision differs. Held-for-sale consolidated and
segment observations remain aliases of one balance-sheet row. The segment
`OtherAssets` residual reconciles to already reported balance-sheet rows and
does not become a second asset.

Cash, FCFF operating working-capital rows, PPE, and lease right-of-use assets
have dispositions that exclude their carrying amounts from this pool. An
unclassified row retains a range from zero to the reported carrying amount,
with any potential cash-tax, lease, or working-capital overlap recorded on
the row. The Q3 rows reconcile to USD 0–1,741,353 of unclassified carrying
amount. Held-for-sale carrying value can differ from net sale proceeds. The
range describes the filing's carrying amounts and has no valuation or release
authority.

The downstream capital fact set retains the persisted carrying-amount bounds
beside the missing scalar role. It remains partial, with
`complete_capital_claims=false` and `formal_release_authority=false`. Carrying
amount bounds do not establish economic-value bounds. Every unresolved asset
row must retain its source fact, amount, period, unit, parent/subtotal/alias
relations, overlap state, and owner disposition. A bridge may use an unresolved
row only after its attributable economic value has a source-supported finite
bound and every overlap has a disjoint or explicitly bounded treatment. The
owner then propagates the bound through the actual equity and per-share bridge.
A complete point result requires the maximum equity and per-share impacts to
fit a frozen, model-specific tolerance and to clear its qualitative triggers.
The policy cannot use a universal percentage. A bounded uncertainty may remain
an explicitly labeled range or partial result. An unbounded, overlapping, or
above-tolerance row withholds the dependent complete result and remains unknown.
This asset policy does not relax same-measurement-date cutoff-bound common
shares or complete issuer-wide award, convertible, warrant, and rights
inventory/absence evidence.

Issuer-wide share-claims admission binds the exact SEC submissions index and
all history shards to the snapshot with their availability and capture times no
later than the frozen cutoff. It requires every filing indexed from the share
measurement date through the valuation cutoff to be present in the release.
Passage checks replay retained source bytes, require the measurement
date in the same statement, reject narrow-holder statements as all-holder
evidence, and compare present-claim text and canonical facts against absence
dispositions. Complete coverage does not imply calculation support. Present
convertibles, other share classes, warrants, rights, and other claims remain
unsupported until an owning bridge calculation path admits their economic and
dilution treatment. The existing independent empty-award coverage verification
continues to apply.

For `convertible_instruments`, source text may establish the zero-debt and
zero-convertible-preferred portions only when the retained issuer disclosure
states both that no debt is outstanding at the measurement date and that no
preferred shares are outstanding at that date. Both dated witnesses are
required. A duration-period or undated debt statement, silence in a debt note,
or a preferred-share statement without the no-debt witness does not qualify.
This combination does not clear the independent warrants, rights,
other-share-class, or other-share-claims categories. The public share-claims
verifier still checks every retained filing and source conflict before
admitting the disposition.

An exact dated statement that no preferred shares are outstanding is not a
positive preferred-class conflict when the same complete filing already
supports the `other_share_classes` absence disposition. The absence statement
does not independently prove that no other class exists. A same-sentence
positive preferred-share count, conflicting fact, or other present-class
disclosure still refuses the class absence.

### CVR Q3 finance-lease absence

The lease owner admits Q3 current and long-term finance-lease absences only
from the exact 2026-09-30 CVR 10-Q. The registration binds accession
`0000019871-26-000025`, raw SHA-256
`fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce`, parser
input SHA-256
`f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e`, full
fact digest
`ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b`, and Note
7 fact digest
`c99f2af18eff79a546bb8a9f489a4b39320f7bf16fd320a92a58df30f48501cb`.

The note classifies the current headquarters agreement as an operating lease,
discloses the operating-liability maturity schedule as of September 30, 2026,
and describes the former headquarters month-to-month lease as terminated on
April 30, 2025. The registered dated passage anchors the two finance-lease
absence rules to the Q3 balance-sheet instant. The selector refuses the absence
when the parser report contains any recognized finance-lease liability tag or
when its source, note digest, period, or dated passage differs. The decision
then flows through the quarterly lease owner and contributes USD 0 only through
its source-backed `confirmed_absent` accounting rules.

### CVR Q3 wholly-owned NCI absence

The quarterly NCI owner registers the exact Q3 original
`0000019871-26-000025`, raw SHA-256
`fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce`, parser
input SHA-256
`f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e`, and full
parser fact digest
`ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b`. Note 1
fact digest `46f44fefc2d64db4fb84207c1885a79673a25bde373da33a54359219b56ac3b2`
names the parent and its wholly owned H & L Tool subsidiary.

At September 30, 2026 the source records parent equity USD 16,536,798, total
liabilities USD 6,929,621, total assets USD 23,466,419, and liabilities plus
stockholders' equity USD 23,466,419. The owner pins those facts and requires
liabilities plus parent equity to reconcile exactly to assets and the reported
liabilities-and-equity total. It also refuses the NCI absence if an inclusive,
permanent, redeemable, temporary, or minority-interest claim appears in that
instant. The registered Note 1 passage binds the `confirmed_absent` rule.

This owner registration applies to this CVR filing. Other issuers and other
filings require their own consolidation perimeter and complete balance-sheet
evidence. The admitted zero becomes an eligible accounting candidate in the
partial Q3 capital fact set. It does not authorize capital release.

### Evidence lineage and verification frequency

The #500 acceptance invariant requires each stage to preserve enough evidence
to follow an admitted role from the exact filing and accession through
raw-content SHA-256, parser build, taxonomy/profile, report identity, fact
concept/context/period/unit/dimensions, and then the role policy/version, sign,
rationale, disposition, and valuation use. Typed source-bound decisions and
retained artifact references should carry that lineage. A trust boundary should
verify parser identity and report digest once before reuse. An owner should
validate only the source facts it consumes. Qualification and release must
replay the retained source and full report at their own boundary.

A local owner microbenchmark reported at commit
6673bea7e495dc1b12e87307027bc55752af88ef used the 20-fact asset-owner test
fixture, eight warmups, and seven rounds of 40 calls. Its three paths produced
equal outputs. Median cost was 1.063 ms with a cached digest and mapping,
1.243 ms when recalculating the report digest, and 1.762 ms when revalidating
report JSON before digest and mapping. The extra costs were 0.180 ms and
0.699 ms per call for those paths. Digest-only repeated-fact synthetic runs
reported 0.173, 0.842, 8.549, and 85.293 ms for 20, 100, 1,000, and 10,000
facts. Those results do not include SEC I/O or Arelle parsing. They do not
represent real large filings, a production performance SLO, or a generalized
benchmark. Use a retained real large filing and the production parser profile
before setting a performance gate.
