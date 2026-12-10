# Issue #648 source and scope assessment

## Decision

**No-go.** Do not add a generic `Revenues - OperatingExpenses` representation. The official 2023 and 2024 US GAAP taxonomy documentation gives `OperatingExpenses` a scope that excludes production costs included in cost of sales. GM uses that QName for a reported total whose calculation includes `CostOfGoodsAndServicesSold`. GM's filing networks explain the reported total for these two years, but the taxonomy conflict and evidence from one issuer do not establish a reusable scope contract across issuers.

Keep the current fail-closed behavior. This assessment changes no mapping, source parser, selection rule, release policy, or published financial data.

## Premise tested

The hypothesis was: **`OperatingExpenses` can safely represent a complete operating expense total for a general primary income statement.**

I compared the exact FASB taxonomy editions used by the filings with the filed XBRL facts, the visible primary income statement, and every relevant calculation and definition relationship in GM's original XBRL packages. The FASB definitions do not support treating `OperatingExpenses` and `CostsAndExpenses` as interchangeable. GM's filing networks show how GM used the tag in these two filings, including its reported contributors and dimension domain. They do not establish a reusable meaning for other issuers. The observed calculation network, statement rows, and exact arithmetic do support the three disclosed contributors to GM's reported total in these two filings.

## Official taxonomy definitions

The GM FY2023 filing uses `http://fasb.org/us-gaap/2023`. The FY2024 filing uses `http://fasb.org/us-gaap/2024`. The official documentation gives the same definitions in both editions.

| Concept | Official definition |
| --- | --- |
| `OperatingExpenses` | "Generally recurring costs associated with normal operations except for the portion of these expenses which can be clearly related to production and included in cost of sales or services. Includes selling, general and administrative expense." |
| `OperatingCostsAndExpenses` | "Generally recurring costs associated with normal operations except for the portion of these expenses which can be clearly related to production and included in cost of sales or services. Excludes Selling, General and Administrative Expense." |
| `CostsAndExpenses` | "Total costs of sales and operating expenses for the period." |
| `OperatingIncomeLoss` | "The net result for the period of deducting operating expenses from operating revenues." |

In both editions, `OperatingExpenses` and `CostsAndExpenses` are monetary duration concepts with a debit balance. `OperatingIncomeLoss` is a monetary duration concept with a credit balance. Matching XBRL data types do not make their definitions equivalent.

The retrieved official FASB documents and schemas were checked by SHA-256:

| Edition | Official file | SHA-256 |
| --- | --- | --- |
| 2023 | [`us-gaap-doc-2023.xml`](https://xbrl.fasb.org/us-gaap/2023/elts/us-gaap-doc-2023.xml) | `288ed00809b3f84f62ee82c93db6f063d4db09bdc4ee6d1654207a1865ded5e7` |
| 2023 | [`us-gaap-2023.xsd`](https://xbrl.fasb.org/us-gaap/2023/elts/us-gaap-2023.xsd) | `5b23edf9ea3f1a6e35a50214e72d8a21acc2c262c6490d606a72cee0c3fb342e` |
| 2024 | [`us-gaap-doc-2024.xml`](https://xbrl.fasb.org/us-gaap/2024/elts/us-gaap-doc-2024.xml) | `96b321b294493af54253a45e3694e85d501857cb4029ba2529089ad9d7880872` |
| 2024 | [`us-gaap-2024.xsd`](https://xbrl.fasb.org/us-gaap/2024/elts/us-gaap-2024.xsd) | `6a5daf96dc96edf69876ac9a34a3cb076f23eec3e2899e88ae92c1cecae0d70f` |

## GM original filings

Both primary statements show the current fiscal year as USD amounts in millions. The selected `Revenues`, `OperatingExpenses`, and `OperatingIncomeLoss` facts use context `c-1`, an annual duration with no XBRL dimensions. Their inline facts have `unitRef="usd"`, `scale="6"`, `decimals="-6"`, and no `sign` attribute.

| Filing | Accession and original | Namespace | Primary fact IDs and reported values |
| --- | --- | --- | --- |
| FY2023 | [10-K](https://www.sec.gov/Archives/edgar/data/1467858/000146785824000031/gm-20231231.htm), [XBRL package](https://www.sec.gov/Archives/edgar/data/1467858/000146785824000031/0001467858-24-000031-xbrl.zip), `0001467858-24-000031` | `http://fasb.org/us-gaap/2023` | `f-43` Revenues `171,842`; `f-55` OperatingExpenses `162,544`; `f-58` OperatingIncomeLoss `9,298` |
| FY2024 | [10-K](https://www.sec.gov/Archives/edgar/data/1467858/000146785825000032/gm-20241231.htm), [XBRL package](https://www.sec.gov/Archives/edgar/data/1467858/000146785825000032/0001467858-25-000032-xbrl.zip), `0001467858-25-000032` | `http://fasb.org/us-gaap/2024` | `f-57` Revenues `187,442`; `f-69` OperatingExpenses `174,658`; `f-72` OperatingIncomeLoss `12,784` |

The raw SEC primary HTML hashes are `37424893e4668fe61a95efe3fbb849ea2d13055edbee3289ccc66c332addb15b` for FY2023 and `7a5eaaa9b711b6164b37b93ca758e4f6a7e3b2b901d5a24355e0a4e3ca34c481` for FY2024. The SEC XBRL package hashes are `1d349fde50640aa8a374b06929412151198be306b7ca9e6301440cc8ed7a3fe6` and `21c36e3bdecba3600d151ef69a46bf9ca0bd39ecbab618fc40512b63d1d829bf`. The corresponding calculation linkbase member hashes are `38ca446abb79a0a8598a7a531963f210e6ed920d8aaa25c27413a2f5bf03c669` and `724ce1fbaac0c88244dec3300664458bd7bf6e138cb0ad7b3d3f0c89512e9a77`; the definition linkbase member hashes are `ecdbe4d1dfb030fb01c25fc2b64980e6e3c9f7eb04c8ed01c0da84c9270be1cb` and `467d00e4341d91b4a3eb0d06f556372444df810b59b55016582fbab33788e680`.

The primary statement is parser table 56 in the `ConsolidatedIncomeStatements` role. Its rows identify `Total net sales and revenue`, `Total costs and expenses`, and `Operating income (loss)`. The selected inline facts are rows 6, 12, and 13. `Revenues` appears 66 times in the FY2023 original and 69 times in the FY2024 original. Four occurrences in each filing use the current-year context `c-1` and the consolidated amount. One is in the primary statement. Three are repeated in supporting segment and revenue tables. Other revenue facts carry segment or related-party dimensions, including intersegment elimination amounts. The exact current-year `OperatingExpenses` and `OperatingIncomeLoss` facts each appear once in the primary statement. Their two other occurrences in each filing are comparative years.

The calculation linkbases use the XBRL `summation-item` arcrole. Their relevant relationships are:

| Parent | Child | Weight |
| --- | --- | ---: |
| `OperatingIncomeLoss` | `Revenues` | +1 |
| `OperatingIncomeLoss` | `OperatingExpenses` | -1 |
| `OperatingExpenses` | `CostOfGoodsAndServicesSold` | +1 |
| `OperatingExpenses` | `OperatingCostsAndExpenses` | +1 |
| `OperatingExpenses` | `SellingGeneralAndAdministrativeExpense` | +1 |
| `Revenues` | `RevenueFromContractWithCustomerExcludingAssessedTax` | +1 |
| `Revenues` | `RevenueNotFromContractWithCustomer` | +1 |

The role URI is `http://www.gm.com/role/ConsolidatedIncomeStatements` in FY2023 and `http://www.gm.com/role/CONSOLIDATEDINCOMESTATEMENTS` in FY2024. The exact selected role and all its calculation relationships were inspected in each package.

The visible expense rows match the three expense children. The child facts carry `BusinessGroupAxis` dimensions. The unsegmented `OperatingExpenses` parent does not:

| Filing year | Cost of sales | GM Financial interest, operating, and other expenses | Selling, general, and administrative expense | Reported total |
| --- | ---: | ---: | ---: | ---: |
| FY2023 | `f-46`, `c-4`, 141,330 | `f-49`, `c-7`, 11,374 | `f-52`, `c-4`, 9,840 | 162,544 |
| FY2024 | `f-60`, `c-4`, 151,065 | `f-63`, `c-7`, 12,972 | `f-66`, `c-4`, 10,621 | 174,658 |

All values are USD millions. The child facts use `unitRef="usd"`, `scale="6"`, and `decimals="-6"`. They have no `sign` attribute. The cost of sales and selling expense facts use `gm:AutomotiveMember`. The `OperatingCostsAndExpenses` facts use `gm:GmFinancialMember`. GM reports automotive interest expense, interest income and other non-operating income, and equity income after operating income. GM Financial interest and other expenses are included in the `OperatingExpenses` total.

This expense sum crosses contexts. Each parent fact uses context `c-1` with no dimensions. The cost of sales and selling expense facts use context `c-4` with `gm:BusinessGroupAxis=gm:AutomotiveMember`. The `OperatingCostsAndExpenses` facts use context `c-7` with `gm:BusinessGroupAxis=gm:GmFinancialMember`.

In each filing, the primary statement definition role connects `us-gaap:StatementLineItems` to `us-gaap:StatementTable` with `xbrldt:closed="true"` and `contextElement="segment"`. That table binds `gm:BusinessGroupAxis`; its dimension domain lists `gm:AutomotiveMember` and `gm:GmFinancialMember`. Across all `BusinessGroupDomain` member arcs in each definition linkbase, these are the only two declared members. This is positive evidence for the dimensional structure GM filed. It does not establish that `OperatingExpenses` has the same meaning in another issuer's filing, or that the QName alone identifies a complete expense scope. The GM calculation arcs, visible rows, and exact sums support the three reported contributors in these two years. They do not provide a reusable accounting rule for other issuers or their dimension and elimination conventions.

The existing `_revenue_dimension_detail` proof in `primary_statement_scope.py` admits a narrower case. It accepts one `srt:ProductOrServiceAxis` detail only when a later unsegmented fact for the same concept is present and the role binds its members. It does not admit GM's `gm:BusinessGroupAxis` child facts. GM's network and rows explain the issuer's reported aggregation, but a generic rule would need an owner contract for how differently dimensioned expense facts reconcile to an unsegmented total across issuers. Calculation arcs and matching sums alone do not establish that broader contract.

The complete calculation subnetwork for `Revenues`, `OperatingExpenses`, and `OperatingIncomeLoss` was inspected across all roles in each calculation linkbase. No other calculation children for these parents appear in either package. FY2023 uses the `ConsolidatedIncomeStatements` role URI. FY2024 uses `CONSOLIDATEDINCOMESTATEMENTS` with uppercase letters.

I independently recomputed the source amounts with `Decimal`, using the original USD facts and no production helper:

```python
from decimal import Decimal

cases = (
    ("171842000000", "162544000000", "9298000000"),
    ("187442000000", "174658000000", "12784000000"),
)

for revenue, expenses, operating_income in cases:
	assert Decimal(revenue) - Decimal(expenses) == Decimal(operating_income)
```

Both equations reconcile exactly. The expense children also sum to each reported `OperatingExpenses` amount. This proves the filed GM equations and their stated contributors. It does not prove that the taxonomy QName has one reusable scope across issuers or that an `OperatingExpenses` value from another filing has the same accounting meaning.

## Why the current refusal remains

The primary accounting owner in [`primary_statement_scope.py`](../../fundamental-service/src/fundamental_service/primary_statement_scope.py) supports a gross profit bridge and the direct `OperatingIncomeLoss = Revenues - CostsAndExpenses` form. The direct form requires exactly the `Revenues` and `CostsAndExpenses` calculation children with weights `+1` and `-1`. The owner checks the complete applicable calculation network, visible statement rows, periods, units, dimensions, and contributors. It has no `OperatingExpenses` alternative.

If the primary revenue proof fails, the owner records `MAPPING_PRIMARY_REVENUE_TOTAL_UNPROVEN` with its specific reason. [`statement_release_builder.py`](../../fundamental-service/src/fundamental_service/statement_release_builder.py) turns that result into `STATEMENT_PRIMARY_SCOPE_UNRESOLVED` before publication. The existing fixture also treats `OperatingExpenses` as a child under `CostsAndExpenses`, which does not establish that the concepts are interchangeable.

The #625 installed `fundamental-prepare-statements` runs recorded both GM years as `correct_refusal` at `primary_revenue_representation_admission_before_release`. The terminal reasons were `MAPPING_PRIMARY_REVENUE_TOTAL_UNPROVEN` and `MAPPING_PRIMARY_REVENUE_NETWORK_UNRESOLVED`. The runs used source revision `4fd62cc71f15845c1d655a5a412ebc395f70d773`, exited with code 2, and did not publish a statement. The execution IDs are `a954c7d7-8e4a-48eb-9f3e-5d31cbbbe8b6` for FY2023 and `b45b2903-ff1f-4a6c-a9f7-e633011f6d7c` for FY2024. An independent source-oracle reviewer classified both outcomes as correct refusals in [`issue-625-results.json`](issue-625-results.json).

The direct revenue proof and the pre-publication refusal remain in the current code. Compared with #625 execution revision `4fd62cc71f15845c1d655a5a412ebc395f70d773`, `_prove_primary_revenue` and the `fundamental-prepare-statements` entry point are unchanged. The relevant intervening changes in `primary_statement_scope.py` and `statement_release_builder.py` update cash-evidence handling and dispatch. This assessment did not rerun the installed caller on the current commit, build a service image, or test a new publication. The #625 executions are the only installed-caller results reported here.

The unresolved decision is whether a distinct scope tied to primary-source evidence can safely admit `OperatingExpenses` and generalize beyond GM despite the official taxonomy definition. Neither a QName, a parent-child link, nor matching arithmetic resolves that question. No independent positive issuer-year was preregistered or examined; the two GM years remain known development cases, not unseen validation.

## Coverage, costs, and limits

The fixed #625 cohort remains eight issuers and sixteen issuer-years. It records one complete publication, six partial publications, and nine correct refusals. GM FY2023 and FY2024 are two known development cases from one issuer. This assessment adds no cases and claims no independent positive coverage for `OperatingExpenses`.

The historical GM cold runs took 453.308 seconds for FY2023 and 484.976 seconds for FY2024. Each made seven source requests and two parser calls. Repeat and saved-read checks did not run because both cases refused. These are single observations from the #625 runtime, not a performance estimate for this assessment. No Fundamental stack or current caller was started for #648. No service build, fresh publication, repeat, saved read, source reproduction, tamper check, or historical replay ran.

The source evidence gives no new publication benefit. The no-go preserves the current protection against reading a taxonomically defined operating expense as a complete cost-of-sales and operating-expense total. The #648 issue comment's 2–4 day initial estimate and 0.25–1 day maintenance estimate remain planning estimates. This assessment did not measure implementation or future maintenance cost. It did not measure how often other issuers use this scope.

## Conditions to reopen

Reopen this assessment when a named statement consumer needs this representation and an independent accounting review can reconcile the taxonomy definition with the source usage. The review must define any new scope explicitly and prove how its source dimensions cover an unsegmented total. It must not alias `OperatingExpenses` to `CostsAndExpenses` or silently treat `CostOfGoodsAndServicesSold` as an `OperatingExpenses` concept.

Before changing a rule, preregister an independent positive issuer-year and negative refusal controls. Record the eligibility criteria, expected source identities, expected values, and denominator before reading the answers. Keep every screened, failed, and incomplete attempt. A later implementation belongs in the existing primary revenue owner and must preserve the complete source proof and fail-closed behavior for unproved or conflicting scopes.
