# Financial health metrics v1

Fundamental Service publishes diagnostic financial metrics from immutable annual,
quarterly and TTM statements. It owns the formulas, source mapping, calculation,
publication and saved read. Core's generated client decodes the published result.
This contract does not produce a health score or establish valuation eligibility.

## Read health in the workspace

The Core statement reader can attach an existing published health result while
creating an authenticated saved statement artifact. Deployment configuration
binds the publication to the organization, exact statement source result,
manifest, scope, cutoff and frequency. The browser supplies no health result ID,
amounts or organization authority. See the
[environment reference](../../docs/configuration/environment-reference.md).

The saved artifact retains the complete health result and the selected frequency
references. Reload and focus serve saved bytes through the normal thread/artifact
ownership boundary. A frequency change reads the pinned publication, rather than
preparing metrics or selecting a newer policy. A missing locator, failed health
read or policy-unsupported metric is visible without hiding successful statements.
Publishing new health still requires the service's explicit authorized operation.

The workspace groups all eleven metrics, keeps their actual periods and named
unavailable states, and opens formulas, operands and original sources in the shared
inspector. Displays round exact Decimal text; ratios, multiples and amounts have
separate formats. No score or financial formula is added by Core or frontend.

## Use the service

Both operations require the normal signed `internal.v1` envelope and service
credential described in the [operations runbook](operations-runbook.md).

`POST /v1/data/health-metrics/prepare` accepts
`HealthPrepareRequestV1`: an existing statement manifest digest, exact scope,
cutoff, frequency (`annual`, `quarter`, `ttm`) and
`policy_id=us-gaap-nonfinancial-health-v1`. The authenticated organization must
have the existing release-publisher permission. The request accepts no amounts,
raw facts, source URLs or caller mapping decisions. The operation reads the
published statements, resolves eligible retained originals, computes and saves
the input bundle and result. Repeating the same inputs and installed policy
returns the same result identity.

`POST /v1/data/health-metrics` accepts `HealthReadRequestV1`: the saved result ID
and its exact binding. It reads the organization's saved publication and checks
its own status, bytes, schema and binding. A different organization cannot access
the artifact. It does not call statement readers, source owners, parsers,
resource scans, replay or current-policy validation. Missing, corrupt or withdrawn
results return named errors and do not trigger preparation. New source data or
an installed build change does not rewrite a saved result. Withdraw the health
artifact explicitly when its serving permission changes; upstream dependency
revalidation is an operator action.

`HealthMetricsV1` includes the catalogue, all metrics, actual periods, comparison
period IDs, exact operand ledger, source references and policy identity. Fiscal
results also retain the complete source observation/node graph. Core exposes
`HttpFundamentalServiceClient.read_health_metrics`; it validates decimal strings,
result integrity and the requested binding without calculating financial values.

## Interpret the catalogue

Policy `us-gaap-nonfinancial-health-v1` defines these formulas. Every ratio is a
decimal fraction or multiple with unit `1`, not a value multiplied by 100. Amounts
use the binding's currency in base units. Original facts retain units, precision
and sign. Arithmetic uses a fresh Decimal context with precision 28 and
`ROUND_HALF_EVEN`; there is no intermediate presentation rounding or float path.

| Metric ID | Formula and denominator policy | Frequency |
| --- | --- | --- |
| `revenue_yoy_growth` | revenue / comparable prior revenue − 1; prior revenue > 0 | Annual, quarter, TTM |
| `operating_margin` | operating income / revenue; revenue > 0 | All three |
| `cfo_to_net_income` | CFO / net income; net income > 0 | All three |
| `cfo_minus_cash_capex` | CFO − gross cash PP&E purchases; CapEx >= 0 | Annual |
| `roic_reported_tax_ex_leases` | EBIT × (1 − reported ETR) / average opening and closing book invested capital; ETR in [0,1], average capital > 0 | Annual |
| `sbc_cash_flow_addback_to_revenue` | reported cash-flow SBC reconciliation amount / revenue; revenue > 0 | Annual |
| `period_end_common_shares_yoy` | fiscal-end common outstanding shares / comparable prior fiscal-end shares − 1; both counts > 0 | Annual |
| `diluted_weighted_average_shares_yoy` | full-period diluted weighted-average shares / comparable prior full-period shares − 1; both counts > 0 | Annual |
| `net_debt_ex_leases` | commercial paper + current term debt + noncurrent term debt − cash/equivalents; borrowing/cash inputs >= 0 | Annual |
| `ebit_to_gross_interest_expense` | EBIT / gross interest expense; interest > 0 | Annual |
| `current_ratio` | period-end current assets / period-end current liabilities; liabilities > 0 | All three |

The FCF measure is CFO minus cash CapEx; it is not FCFF. Positive XBRL purchase
amounts represent cash outflows. A negative purchase amount is refused instead
of converted with `abs()`. CFO retains its reported SBC reconciliation; this
metric makes no additional SBC subtraction or addback.

ROIC is an explicitly unadjusted book diagnostic. Invested capital is commercial
paper plus current/noncurrent term debt plus reported stockholders equity minus
balance-sheet cash/equivalents. Both endpoints are required; opening balances
must be the day before the annual duration. All leases are excluded, R&D remains
expensed, and other investments are not deducted. The numerator uses the original
reported ETR and its disclosed precision, rather than a normalized cash-tax rate.
Negative equity is permitted if average invested capital remains positive. This
policy does not change the valuation engine's tax, SBC or dilution policy.

Net debt excludes finance/operating leases, restricted cash and securities.
Current term debt and noncurrent term debt are separate from commercial paper;
the aggregate long-term-debt total is not added again. Unknown debt components
are never zero. Interest coverage uses gross expense; cash interest paid and net
nonoperating income are not substitutes.

Annual growth compares adjacent actual full fiscal years, retaining 52/53-week
differences without normalization. Quarter comparisons require the same fiscal
slot in the preceding fiscal year. TTM compares compatible year-earlier windows.
Each calculation requires actual periods and compatible accounting/revision
bases. TTM flow ratios use the published four-quarter flow; current ratio uses
only the endpoint balance sheet. This policy has no quarterly supplemental
CapEx, SBC, debt, share, interest or ROIC mapping, so those metrics have explicit
`unsupported` results at quarter/TTM frequency. A shorter history can leave YoY
unavailable without suppressing margin, cash quality or current ratio.

## Inspect missing results and provenance

Available and unavailable metrics are different tagged variants. An unavailable
result has no numeric value. Reasons distinguish missing input, extraction
failure, purpose unconfirmed, conflict, incomparable periods/bases,
not applicable, unsupported policy, invalid denominator and invalid input.
Zero and negative denominators have different reason codes. Negative CFO or EBIT
remains a signed numerator. Each affected metric lists its required inputs and
references existing refused operands when present. An unrelated missing FX row
does not suppress otherwise eligible ratios.

A reviewed nondisclosure input can carry `health_source_review` evidence. It
identifies the exact concept, target instant or duration, unit, mapping digest,
and nonempty admitted original metadata. This evidence asserts no numeric fact
or context. Only explicitly reviewed absent targets in the pinned registry can
produce it. An unrelated fact at the same endpoint cannot establish absence.
The workspace links the missing input to each supplied original. The conclusion
is limited to those reviewed originals, rather than every possible disclosure.
Existing null-evidence publications retain their saved bytes and identities.
New evidence requires an explicit new publication.

Annual inputs reference canonical facts with snapshot/mapping identities or
exact parsed facts in admitted originals. Supplemental mapping profile
`fundamental.health-source-mapping.v1` pins issuer, accession, primary hash,
QName, context, period and unit; it contains no expected amounts. It selects
only those reviewed contexts from the retained validation report. Consistent
numeric duplicates follow the existing XBRL precision owner and select greatest
precision; conflicting equal-precision facts refuse. The ledger retains selected
and alternate facts. A registered disclosure absent from the parser is a source
failure, not nondisclosure. This separate diagnostic profile does not expand
the valuation mappings or the historical 25-row statement release profile.

Fiscal inputs reference the published nodes and their original observation graph.
Their availability, quality and refusal reasons remain visible. Different
currency, issuer/share scope, periods or incompatible revision bases cannot
produce an available metric.

Each result pins the source manifest/result, company/security/currency/cutoff,
policy catalogue, mapping digest, executable digest and complete input digest.
Input or policy changes produce a new immutable result. The saved input bundle
supports deterministic replay under that implementation; ordinary reads do not
execute replay. `supported_history_threshold=null` and
`valuation_eligibility=not_evaluated` remain unchanged.

`POST /v1/data/health-metrics/replay` is an explicit publisher-authorized audit
operation using `HealthReadRequestV1`. It reads the saved input bundle, requires
the recorded implementation digest, recomputes without source access and compares
the entire result. A different implementation or changed result refuses by name.

## Supported source coverage

Initial supplemental coverage is limited to four reviewed SEC US-GAAP
nonfinancial originals: Apple FY2023/FY2024 and Microsoft FY2023/FY2024.
[The frozen source fixture](../tests/fixtures/health-metrics/issue496-source-freeze.json)
records actual periods, primary hashes, raw values, locators, precision,
availability and independent arithmetic fixed before implementation. Apple
FY2023 is a 371-day year; Microsoft uses a June year end. Other annual statement
periods retain independently available existing rows but have no implied
supplemental mapping coverage.

Apple FY2024 has no separately disclosed gross-interest input in this reviewed
profile. Microsoft FY2023 lacks an affirmed opening FY2022 commercial-paper
input for ROIC. Both refuse the affected metric. Microsoft's explicitly zero
FY2023 commercial paper is disclosed in the FY2024 original and is eligible only
after that original's SEC acceptance. These limits do not establish whole-market
coverage. Financial SIC industries remain outside the upstream statement
publication profile; the metric domain represents financial applicability as
`not_applicable`, rather than treating bank ratios as ordinary industrial ratios.

Regenerate the portable schema and Core DTOs with
`uv run --frozen --project fundamental-service python scripts/generate-health-wire-contract.py`.
The generator copies boundary declarations and integrity validators, not the
calculator or source selection policy. Focused controls live in
`fundamental-service/tests/test_health_metrics.py`. Real source/API and independent
review evidence belongs to issue #496 and its acceptance record.
