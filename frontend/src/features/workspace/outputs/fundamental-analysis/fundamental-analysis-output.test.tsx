import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { SWRConfig } from 'swr';
import { FundamentalAnalysisOutput, FundamentalReport } from './fundamental-analysis-output';
import { parseEnterpriseSensitivityGrid, parseFundamentalServiceArtifact } from '@/types/agents/fundamental-service-facts';
import { projectFundamentalReport } from './fundamental-report-model';
import { baseDigest, calculation, capitalBridge, companyFactsRoleEvidence, conditionalQuantileBasis, factsOnlyReport, preparation, preparationOutcome, reference, rootDigest, sourceHash, timestamp, uncertaintyReport, valuationReport } from './fundamental-report.test-fixtures';
import { editableReport } from './valuation-revision.test-fixtures';
import type { components } from '@/types/generated/api-contract';
import type { FundamentalReportModel } from './fundamental-report-model';

function model(artifact: unknown) {
    return projectFundamentalReport({ artifact: parseFundamentalServiceArtifact(artifact), reference, threadId: 'thread-1', ticker: 'EXAMPLE' });
}

describe('Fundamental report', () => {
    afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
    it('shows each conditional EV scenario with its cutoff and source bindings', () => {
        const report: FundamentalReportModel = {
            kind: 'conditional-enterprise-value',
            identity: { threadId: 'thread-1', runId: 'run-1', artifactId: 'artifact-1', artifactUrl: null, preparationDigest: null },
            company: 'Example Corp', ticker: 'EXAMPLE', issuerId: 'issuer-1', shareClass: 'Class A', currency: 'USD',
            quality: 'provisional', issueCodes: [], facts: [], modelId: 'fcff_dcf', modelVersion: 'fcff_dcf-v2',
            identityBindingSnapshotId: 'ticker-snapshot-1', identityBindingSnapshotDigest: rootDigest,
            snapshotId: 'snapshot-1', snapshotDigest: rootDigest, releaseDigest: sourceHash,
            valuationTimestamp: timestamp, outputDigest: baseDigest, limitations: ['per_share_value'],
            enterpriseSensitivity: parseEnterpriseSensitivityGrid({
                policy: 'conditional-ev-wacc-growth-grid-v1', numerical_policy: 'decimal-50-end-of-year-v1',
                scenario_id: 'baseline', input_digest: baseDigest, model_version: 'fcff_dcf-v2',
                valuation_timestamp: timestamp, currency: 'USD', rate_unit: 'fraction', shock_unit: 'basis_points',
                terminal_dependence_policy: 'signed-terminal-pv-over-positive-ev-v1',
                status: 'computed', period_ordinals: [1, 2, 3, 4, 5], issue_codes: [],
                cells: [-100, 0, 100].flatMap((wacc) => [-50, 0, 50].map((growth) => {
                    const coordinate = {
                        wacc_shock_bp: wacc, terminal_growth_shock_bp: growth,
                        wacc: '0.08', terminal_growth: '0.02',
                    };
                    return wacc === -100 && growth === 50 ? {
                        coordinate, status: 'refused', reason: 'DISCOUNT_RATE_INVALID',
                    } : {
                        coordinate, status: 'computed', enterprise_value: '-123.45',
                        discounted_terminal_value: '-200.12',
                        terminal_dependence: { status: 'unavailable', reason: 'nonpositive_enterprise_value' },
                    };
                })),
            }, 'test grid'),
            capitalScenario: {
                protocol: 'conditional-share-scenario-v1', status: 'refused_complete_valuation',
                assumption_source: 'explicit_caller_input', input_digest: rootDigest,
                assumptions: {
                    enterprise_scenario_id: 'baseline', capital_fact_set_digest: sourceHash,
                    measurement_date: '2025-12-31', net_equity_adjustment: '-23.45',
                    incremental_share_counts: ['0', '100'], rationale: 'Explicit dilution stress; claims remain unresolved.',
                },
                enterprise_value: '28112580.741481415310260997355688699473835607075143',
                scenario_equity_value: '28112557.291481415310260997355688699473835607075143', common_shares: '100',
                accession_number: '0000000001-25-000001', source_sha256: sourceHash,
                source_uri: 'https://www.sec.gov/example', common_share_candidate_id: 'common-1',
                common_share_candidate_digest: baseDigest, basic_per_share: '281125.5729',
                unresolved_roles: ['issuer_wide_share_claims_inventory'],
                sensitivity: [
                    { incremental_shares: '0', scenario_shares: '100', per_share: '1' },
                    { incremental_shares: '100', scenario_shares: '200', per_share: '0.5' },
                ],
            },
            scenarioValues: [{
                scenarioId: 'baseline', status: 'provisional_conditional_enterprise_value',
                enterpriseValue: { raw: '28112580.741481415310260997355688699473835607075143', coordinate: 28112580.74 }, issueCodes: [],
                rationale: 'Dated scenario assumptions retained for review.', evidenceDigests: [sourceHash],
                marketPolicy: {
                    version: 'market-v1', capitalWeightBasis: 'approved_policy',
                    inputs: [{ field: 'terminal_growth', value: '0.02' }],
                    evidence: [{
                        field: 'terminal_growth', method: 'approved_policy', sourceRefs: ['market-policy-source'],
                        sourceIds: ['policy-source-1'], sourceUris: ['https://policy.example/market'],
                        sourceVersions: ['market-v1'], termsReferences: ['terms-v1'],
                        asOf: timestamp, availableAt: timestamp, capturedAt: timestamp,
                        expression: null, description: 'Approved terminal growth policy evidence.',
                    }],
                },
                nodes: [{ id: 'enterprise_value', value: { raw: '123.45', coordinate: 123.45 }, unit: 'currency', formula: 'sum discounted cash flows', inputs: ['discounted_fcff_1'], sourceRefs: ['revenue-1'] }],
            }],
        };
        const { rerender } = render(<FundamentalReport report={report} />);

        expect(screen.getByText('USD 28,112,580.74').getAttribute('title')).toBe(report.scenarioValues[0]?.enterpriseValue?.raw);
        const grid = within(screen.getByRole('region', { name: 'Enterprise value sensitivity' }));
        expect(grid.getByRole('table', { name: 'Conditional enterprise value by WACC and terminal growth' })).toBeTruthy();
        expect(grid.getByText('Unavailable · EV is zero or negative')).toBeTruthy();
        const invalid = grid.getByRole('button', { name: 'WACC -100 bp, growth +50 bp. Withheld' });
        fireEvent.mouseEnter(invalid);
        expect(grid.getByText('WACC must exceed growth and zero')).toBeTruthy();
        fireEvent.mouseLeave(invalid);
        fireEvent.focus(invalid);
        expect(grid.getByText('WACC must exceed growth and zero')).toBeTruthy();
        fireEvent.click(invalid);
        fireEvent.blur(invalid);
        expect(invalid.getAttribute('aria-pressed')).toBe('true');
        expect(grid.getByText('WACC must exceed growth and zero')).toBeTruthy();
        const shareScenario = screen.getByRole('region', { name: 'Conditional share scenario' });
        expect(shareScenario.textContent).toContain('Complete valuation refused');
        expect(within(shareScenario).getByText('USD 28,112,557.29').getAttribute('title')).toBe(report.capitalScenario?.scenario_equity_value);
        expect(shareScenario.textContent).toContain('100 source-reported common shares');
        expect(shareScenario.textContent).toContain('Basic-share scenario · USD 281,125.57 / share');
        expect(shareScenario.textContent).toContain('issuer_wide_share_claims_inventory');
        expect(shareScenario.textContent).toContain('USD 0.50 / share');
        screen.getByText(/Operating source · snapshot-1 · ticker identity snapshot · ticker-snapshot-1/);
        expect(screen.queryByText('History')).toBeNull();
        fireEvent.click(screen.getByText('Sources & method', { selector: 'summary' }));
        screen.getByText('Operating source snapshot digest');
        screen.getByText('Ticker identity snapshot digest');
        screen.getByText('Output digest');
        screen.getByText('terminal growth · approved_policy');
        screen.getByText(/policy\.example\/market/);
        screen.getByText(/sum discounted cash flows/);

        rerender(<FundamentalReport report={{
            ...report,
            capitalScenario: undefined,
            capitalScenarioAbstention: {
                assumptions: report.capitalScenario!.assumptions,
                issue_code: 'CAPITAL_SCENARIO_EVIDENCE_UNAVAILABLE',
            },
        }} />);
        expect(screen.getByText('USD 28,112,580.74')).toBeTruthy();
        expect(screen.getByText('Equity and per-share scenario unavailable')).toBeTruthy();
        expect(screen.queryByRole('region', { name: 'Conditional share scenario' })).toBeNull();
    });
    it.each([true, false])('distinguishes retained and manual terminal-growth sources with application confirmed=%s', (confirmed) => {
        const source = editableReport();
        const automatic = source.automatic_preparation;
        if (!automatic) throw new Error('Expected preparation fixture.');
        const original = automatic.assumptions_evidence[0];
        if (!original) throw new Error('Expected assumption fixture.');
        const bridge = automatic.capital_bridge_evidence;
        automatic.input = {
            input_digest: bridge?.input_digest ?? null,
            assumptions: {
                ...(confirmed ? { terminal_growth: '0.025' } : {}),
                trace: { source_refs: bridge ? [`equity-bridge.v1:${bridge.evidence_digest}`] : [] },
            },
        };
        automatic.assumptions_evidence = [
            { ...original, value: '0.0492' },
            { ...original, value: '0.025', method: 'manual', manual_provenance: { author: 'user-1', automatic_preparation_digest: automatic.preparation_digest, modified_at: original.as_of, reason: 'Updated outlook.' } },
        ];
        const report = model(source);
        const selectEvidence = vi.fn();
        render(<FundamentalReport report={report} onSelectEvidence={selectEvidence} />);
        const manualLabel = confirmed ? 'Applied manual assumption' : 'Manual assumption · application unconfirmed';
        screen.getByText('Original retained assumption');
        screen.getByText(manualLabel);
        const allAssumptions = within(screen.getByRole('region', { name: 'Assumptions' }));
        fireEvent.click(allAssumptions.getByRole('button', { name: 'Inspect Original retained assumption · assumptions.terminal_growth' }));
        fireEvent.click(allAssumptions.getByRole('button', { name: `Inspect ${manualLabel} · assumptions.terminal_growth` }));
        if (report.kind !== 'valuation') throw new Error('Expected valuation.');
        const rows = report.preparationSummary?.assumptions;
        expect(selectEvidence.mock.calls.map(([item]) => item)).toEqual(rows?.map((item) => item.evidence));
        expect(selectEvidence.mock.calls[0]?.[0]).toMatchObject({ value: '0.0492', title: 'Original retained assumption · assumptions.terminal_growth' });
        expect(selectEvidence.mock.calls[1]?.[0]).toMatchObject({ value: '0.025', title: `${manualLabel} · assumptions.terminal_growth`, author: 'user-1' });
        expect(selectEvidence.mock.calls[0]?.[0].id).not.toBe(selectEvidence.mock.calls[1]?.[0].id);
    });
    it('keeps identity, key assumptions and preparation limitations visible while folding complete inventories', () => {
        const source = editableReport();
        if (!source.automatic_preparation) throw new Error('Expected preparation.');
        source.automatic_preparation.issue_codes = ['CONDITIONAL_CAPITAL_HYPOTHESES', 'HISTORY_WINDOW_PARTIALLY_UNAVAILABLE'];
        source.automatic_preparation.missing_evidence = ['preferred_claims'];
        source.automatic_preparation.conditional_capital = { policy: { complete_capital_claims: false, complete_award_inventory: false, unknowns: ['complete_award_inventory'] } };
        render(<FundamentalReport report={model(source)} />);
        screen.getByText('EXAMPLE · Class A · USD');
        screen.getByText('Valuation date · 2026-11-23T00:00:00Z');
        screen.getByRole('region', { name: 'Key assumptions' });
        const limitation = screen.getByText(/Capital claims or award inventory are incomplete/);
        expect(limitation.closest('details')).toBeNull();
        expect(screen.getByText(/HISTORY_WINDOW_PARTIALLY_UNAVAILABLE/).closest('details')).toBeNull();
        expect(screen.getByText('Missing evidence · preferred_claims').closest('details')).toBeNull();
        expect(screen.getByText('All assumptions (1)').closest('details')?.open).toBe(false);
        expect(screen.getByText('All financial facts (1)').closest('details')?.open).toBe(false);
    });
    it('shows conditional capital limits and withholds outputs when bridge readiness is refused', () => {
        const supportingRole: components['schemas']['FundamentalCapitalBridgeRoleV1'] = {
            role: 'equity_award_inventory', calculation_path: null, movement: 'memo', status: 'unsupported', value: null, unit: null, currency: null,
            issue_codes: ['AWARD_INVENTORY_INCOMPLETE'], fact_candidates: [], assumption: null,
        };
        const bridge = capitalBridge({
            valuation_eligibility: 'not_eligible', calculation_readiness: 'refused',
            calculation_limitations: ['CONDITIONAL_CAPITAL_HYPOTHESES'],
            supporting_roles: ['equity_award_inventory'], supporting_status: 'unsupported',
            supporting_issue_codes: ['AWARD_INVENTORY_INCOMPLETE'], supporting_missing_evidence: ['equity_award_inventory'],
            input_digest: rootDigest,
            roles: [...capitalBridge().roles, supportingRole],
        });
        const automatic = preparation({
            quality_status: 'provisional', issue_codes: ['CONDITIONAL_CAPITAL_HYPOTHESES'],
            missing_evidence: ['equity_award_inventory'],
            conditional_capital: { policy: { complete_capital_claims: false, complete_award_inventory: false, unknowns: ['equity_award_inventory'] } },
            capital_bridge_evidence: bridge,
        });
        const conditional = uncertaintyReport({
            base: calculation({ quality_status: 'provisional', input_digest: rootDigest }), quantile_basis: conditionalQuantileBasis,
        });
        const report = model(valuationReport({
            automatic_preparation: automatic, service_result: conditional.service_result, quality_status: 'provisional',
        }));
        if (report.kind !== 'valuation') throw new Error('Expected valuation.');

        expect(report.preparationSummary?.capitalBridge).toMatchObject({
            calculationReadiness: 'refused', displayEquity: false, displayPerShare: false, displayAsComplete: false,
        });
        expect(report.base.equity).toBeNull();
        expect(report.base.perShare).toBeNull();
        expect(report.base.nodes.find((node) => node.id === 'diluted_shares')?.value).toBeNull();
        expect(report.uncertainty.kind === 'provided' ? report.uncertainty.quantiles : []).toEqual([]);

        render(<FundamentalReport report={report} />);
        screen.getByText('Partial valuation output');
        screen.getByText(/Capital claims or award inventory are incomplete/);
        const dilutedSharesLabel = screen.getByText('Diluted shares', { exact: true });
        expect(dilutedSharesLabel.parentElement?.textContent).toContain('withheld');
        expect(dilutedSharesLabel.parentElement?.textContent).toContain('denominator');
        screen.getByText('Per-share value · withheld');
        expect(screen.queryByText('USD 25.12 / share')).toBeNull();
    });
    it('shows CompanyFacts role state and source provenance without creating valuation values', () => {
        const source = valuationReport({
            automatic_preparation: preparation({
                status: 'abstained', input: null,
                base_preparation_digest: baseDigest,
                companyfacts_role_evidence: companyFactsRoleEvidence(),
            }),
        });
        const report = model(source);
        if (report.kind !== 'valuation') throw new Error('Expected valuation report.');
        expect(report.preparationSummary?.companyFactsRoleEvidence?.eligibility).toBe('not_evaluated');
        render(<FundamentalReport report={report} />);
        fireEvent.click(screen.getByText('Sources & method', { selector: 'summary' }));
        screen.getByText('SEC CompanyFacts observations · partial · eligibility not_evaluated');
        expect(screen.getAllByText(sourceHash)).toHaveLength(2);
        screen.getByText('contract_assets · missing');
        screen.getByText(/Cash and Cash Equivalents, at Carrying Value · us-gaap:CashAndCashEquivalentsAtCarryingValue/);
        screen.getByText(/0001628280-24-002390 · filed date unavailable in retained filing witness/);
        screen.getByText(/0001628280-24-002390 · filed 2024-01-29/);
        screen.getByText(/Context and dimensions · not_provided_by_companyfacts · not_provided_by_companyfacts/);
        expect(screen.queryByText('USD 16.40B')).toBeNull();
        expect(report.base.nodes.some((node) => node.id.includes('cash_and_equivalents'))).toBe(false);
    });
    it.each(['history', 'revised'] as const)('keeps the %s report read-only even when the service field is editable', async (mode) => {
        const source = editableReport();
        if (mode === 'revised' && source.automatic_preparation) source.automatic_preparation.input = { ...source.automatic_preparation.input, provenance: { conditional_revision_ref: 'source-revision' } };
        vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify({
            kind: 'financial_reports', version: 'v1', produced_by: 'fundamental_analysis', created_at: '2026-11-23T00:00:00Z',
            data: { ticker: 'EXAMPLE', model_type: 'fcff_dcf', status: 'done', financial_reports: [], fundamental_service: source },
        }), { status: 200 })));
        await act(async () => render(<SWRConfig value={{ provider: () => new Map() }}><FundamentalAnalysisOutput reference={reference} resolvedTicker="EXAMPLE" status="done" threadId="thread-1" runId="run-1" revisionControl={mode === 'history' ? { kind: 'read-only', reason: 'Historical reports are read-only.' } : { kind: 'available', isPending: false, attempt: null, onRecalculate: vi.fn() }} /></SWRConfig>));
        await screen.findByText(mode === 'history' ? 'Historical reports are read-only.' : 'Revised and manual reports are read-only. Start from an original automatic report for one revision.');
        expect(screen.queryByLabelText('Terminal growth (%)')).toBeNull();
        expect(screen.queryByRole('button', { name: 'Recalculate' })).toBeNull();
    });
    it('labels conditional quantiles and keeps their binding available for inspection', () => {
        render(<FundamentalReport report={model(uncertaintyReport({ quantile_basis: conditionalQuantileBasis }))} />);
        screen.getByText('Conditional on the retained base hypotheses');
        screen.getByText(/Capital and reinvestment hypotheses remain fixed/);
        screen.getByText(`Joint scenarios digest ${conditionalQuantileBasis.joint_scenarios_digest}`);
    });
    it('shows numeric share scenarios with source provenance and an incomplete-dilution label', () => {
        const source = uncertaintyReport({
            quantiles: {},
            sensitivity: {
                'assumptions.capital_bridge.diluted_shares': ['25.1234567890123456789', '24.876543210987654321'],
            },
        });
        source.automatic_preparation = preparation({
            quality_status: 'provisional',
            share_claims_scenario_policy: {
                protocol: 'share-claim-scenario-policy-v1',
                policy_id: 'basic-share-only-unit-increment-v1',
                policy_version: 'issuer-share-claims-scenario-v1',
                interpretation: 'conditional_scenario_not_inventory_or_bound',
                basic_share_count: '100',
                assumed_incremental_award_shares: '0',
                assumed_other_share_class_shares: '0',
                other_share_class_source_digests: [sourceHash],
                scenario_share_count: '100',
                award_evidence_digest: null,
                incremental_share_sensitivity: ['0', '1'],
                common_share_fact: {
                    source_kind: 'filing',
                    source_id: '0000000001-26-000001',
                    source_uri: 'https://www.sec.gov/Archives/edgar/data/1/000000000126000001/example.htm',
                    content_hash: sourceHash,
                    fact_id: 'common-shares-2026-09-30',
                    accession_number: '0000000001-26-000001',
                    concept: 'us-gaap:CommonStockSharesOutstanding',
                    normalized_field: 'common_shares_outstanding',
                    candidate_status: 'selected',
                    issuer_id: 'issuer-1',
                    security_id: 'EXAMPLE',
                    period_type: 'instant',
                    instant: '2026-09-30',
                    period_end: '2026-09-30',
                    unit: 'xbrli:shares',
                    currency: 'USD',
                    value: '100',
                    available_at: timestamp,
                    captured_at: timestamp,
                    source_version: 'parser-v1',
                },
                policy_digest: rootDigest,
            },
        });
        render(<FundamentalReport report={model(source)} />);
        screen.getByText('Conditional basic-share scenario');
        screen.getByText(/Unresolved claims are assumed to add zero shares in the base scenario/);
        screen.getByText(/not a complete diluted-share inventory, an upper bound, or a verified per-share result/);
        screen.getByText(/0000000001-26-000001/);
        screen.getByText('Sensitivity results per share');
        expect(screen.getAllByText(/assumptions.capital_bridge.diluted_shares/).length).toBeGreaterThan(0);
        screen.getByText(/25\.12/);
        screen.getByText(/24\.88/);
        expect(screen.queryByText('Verified per-share value')).toBeNull();
    });
    it('announces the readable financial value with each source action', () => {
        render(<FundamentalReport report={model(uncertaintyReport())} onSelectEvidence={() => undefined} />);
        const summary = within(screen.getByRole('region', { name: 'Valuation result' }));
        const source = summary.getByRole('button', { name: 'Inspect Deterministic base per share' });
        const descriptionId = source.getAttribute('aria-describedby');
        expect(descriptionId && document.getElementById(descriptionId)?.textContent).toBe('USD 25.12 / share');
    });
    it('shows source roles while withholding a full waterfall when eligibility is not evaluated', () => {
        const automatic = preparation({ capital_bridge_evidence: capitalBridge({ valuation_eligibility: 'not_evaluated' }) });
        const report = model(valuationReport({ automatic_preparation: automatic }));
        const selectEvidence = vi.fn();
        render(<FundamentalReport report={report} onSelectEvidence={selectEvidence} />);
        screen.getByText('Required bridge roles · complete');
        screen.getByText('Supporting evidence · complete');
        screen.getByText('Eligibility · not evaluated');
        screen.getByText('Partial valuation output');
        screen.getByText('cash and equivalents');
        expect(screen.getByText('Per-share value · withheld')).toBeTruthy();
        expect(screen.queryByText('USD 25.12 / share')).toBeNull();
        fireEvent.click(screen.getByRole('button', { name: 'Inspect Capital bridge · cash_and_equivalents' }));
        expect(selectEvidence).toHaveBeenCalledWith(expect.objectContaining({
            sourceBindingDigest: rootDigest, assumptionId: 'assumptions.capital_bridge.cash',
            evidenceLinks: [expect.objectContaining({ label: 'selected', relationship: 'candidate' })],
        }));
    });
    it('formats retained historical ratios and money while preserving their exact evidence', () => {
        const source = valuationReport();
        const preparation = source.automatic_preparation;
        if (!preparation) throw new Error('Expected preparation.');
        const metric = preparation.historical_metrics.metrics[0];
        if (!metric) throw new Error('Expected metric fixture.');
        preparation.historical_metrics.metrics = [
            { ...metric, metric_id: 'operating_margin', value: '0.417728123456789', unit: 'ratio' },
            { ...metric, metric_id: 'nopat', value: '123456789012.123456789', unit: 'currency' },
        ];
        const select = vi.fn();
        render(<FundamentalReport report={model(source)} onSelectEvidence={select} />);
        fireEvent.click(screen.getByText('Historical metrics used in preparation'));
        screen.getByText('41.77%');
        screen.getByText('USD 123.46B');
        fireEvent.click(screen.getByRole('button', { name: 'Inspect Historical metric · operating_margin · FY2025' }));
        expect(select).toHaveBeenCalledWith(expect.objectContaining({ value: '0.417728123456789', displayValue: '41.77%', formula: metric.formula, inputs: metric.fact_ids }));
    });
    it('separates formatted sample counts from the unmodified seed identity', () => {
        render(<FundamentalReport report={model(uncertaintyReport({ requested_samples: 10000, valid_samples: 9998, invalid_samples: 2, seed: '10000' }))} />);
        screen.getByText('Samples requested 10,000 · valid 9,998 · invalid 2');
        screen.getByText(/Seed 10000/);
    });
    it('shows canonical MC values and a distinct deterministic base without a synthetic price curve', () => {
        render(<FundamentalReport report={model(uncertaintyReport())} />);
        const valuation = within(screen.getByRole('region', { name: 'Valuation result' }));
        valuation.getByText('Verified per-share value');
        expect(valuation.getAllByText('USD 25.12 / share').length).toBeGreaterThanOrEqual(1);
        valuation.getByText('USD 26.12 / share');
        expect(valuation.getAllByText('USD 2.50B').length).toBeGreaterThanOrEqual(1);
        screen.getByText('Samples requested 100 · valid 98 · invalid 2');
        screen.getByText(/minimum valid samples 10/);
        screen.getByText('OUT_OF_BOUNDS · 2');
        expect(screen.queryByText(/current price|upside|p25|p75/i)).toBeNull();
        expect(document.querySelector('svg.recharts-surface')).toBeNull();
        expect(screen.queryByRole('button', { name: /recalculate|edit|continue/i })).toBeNull();
        const markers = screen.getByRole('figure', { name: 'Service quantile markers' });
        expect(within(markers).getAllByRole('button')).toHaveLength(4);
        within(markers).getByRole('button', { name: 'Read P50 · USD 26.12 / share' });
        within(markers).getByRole('button', { name: 'Read Deterministic base · USD 25.12 / share' });
        within(markers).getByRole('img', { name: 'Supplied P05–P95 interval' });
    });
    it('keeps the base marker outside P95 and retains equal canonical quantiles while removing contract aliases', () => {
        const source = uncertaintyReport({
            base: calculation({ per_share_value: '229.8824253968596' }),
            quantiles: { p05: '144.665049', p50: '173.100589', p95: '197.999837', lower: '144.665049', median: '173.100589', upper: '197.999837' },
            quantile_basis: conditionalQuantileBasis,
        });
        const { rerender } = render(<FundamentalReport report={model(source)} />);
        const valuation = within(screen.getByRole('region', { name: 'Valuation result' }));
        expect(valuation.getAllByText('USD 229.88 / share').length).toBeGreaterThanOrEqual(1);
        expect(valuation.getAllByText('USD 173.10 / share').length).toBeGreaterThanOrEqual(1);
        const markers = screen.getByRole('figure', { name: 'Service quantile markers' });
        expect(within(markers).getAllByRole('button')).toHaveLength(4);
        within(markers).getByRole('button', { name: 'Read P95 · USD 198.00 / share' });
        within(markers).getByRole('button', { name: 'Read Deterministic base · USD 229.88 / share' });
        expect(screen.queryByText('Model quantile LOWER')).toBeNull();
        rerender(<FundamentalReport report={model(uncertaintyReport({ quantiles: { p05: '20', p50: '20', p95: '20' } }))} />);
        const repeatedValuation = within(screen.getByRole('region', { name: 'Valuation result' }));
        repeatedValuation.getByText('Model quantile P05');
        repeatedValuation.getByText('Monte Carlo median · P50');
        repeatedValuation.getByText('Model quantile P95');
        expect(repeatedValuation.getAllByText('USD 20.00 / share')).toHaveLength(3);
    });
    it('displays huge canonical values and missing per-share values honestly', () => {
        render(<FundamentalReport report={model(valuationReport({ service_result: calculation({ intrinsic_value: '1e400', per_share_value: null }) }))} />);
        const valuation = within(screen.getByRole('region', { name: 'Valuation result' }));
        expect(valuation.getAllByText('USD 1.00e+400').length).toBeGreaterThanOrEqual(1);
        screen.getAllByText('Unavailable');
        expect(screen.queryByText('Infinity')).toBeNull();
    });
    it('keeps a valid base visible with a partial abstaining uncertainty result and no inferred markers', () => {
        render(<FundamentalReport report={model(uncertaintyReport({ status: 'abstain', quantiles: { p05: '1e400' } }))} />);
        const valuation = within(screen.getByRole('region', { name: 'Valuation result' }));
        expect(valuation.getAllByText('USD 25.12 / share').length).toBeGreaterThanOrEqual(1);
        expect(valuation.getAllByText('USD 1.00e+400 / share').length).toBeGreaterThanOrEqual(1);
        screen.getAllByText('abstain');
        const chart = within(screen.getByRole('figure', { name: 'Service quantile markers' }));
        chart.getByRole('button', { name: 'Read P05 · USD 1.00e+400 / share' });
        expect(chart.queryByRole('img', { name: 'Supplied P05–P95 interval' })).toBeNull();
        expect(chart.queryByRole('button', { name: /P50/ })).toBeNull();
    });
    it('renders zero-sample scenarios without labeling the result Monte Carlo', () => {
        render(<FundamentalReport report={model(uncertaintyReport({ requested_samples: 0, valid_samples: 0, invalid_samples: 0, quantiles: {}, scenario_results: [calculation()] }))} />);
        screen.getByText('Scenario and sensitivity results · no Monte Carlo samples requested in this result');
        screen.getByText('Scenario 1 · completed · verified');
        expect(screen.queryByRole('figure')).toBeNull();
        expect(screen.queryByText('Monte Carlo sampling')).toBeNull();
    });
    it('keeps the loading layout visible until the artifact body arrives', () => {
        vi.stubGlobal('fetch', vi.fn(() => new Promise<Response>(() => undefined)));
        render(<SWRConfig value={{ provider: () => new Map() }}><FundamentalAnalysisOutput reference={reference} resolvedTicker="EXAMPLE" status="done" /></SWRConfig>);
        expect(screen.getByRole('status', { name: 'Loading Fundamental report' }).getAttribute('aria-busy')).toBe('true');
        expect(screen.queryByRole('article')).toBeNull();
    });
    it.each(['requires_input', 'abstained', 'unsupported'] as const)('renders %s reasons without a fake resume or calculation result', (status) => {
        render(<FundamentalReport report={model(preparationOutcome(status))} />);
        screen.getByText('Calculation skipped.');
        screen.getByText('Share count evidence is unavailable.');
        screen.getByText(/Missing evidence · shares_outstanding/);
        expect(screen.queryByText('Valuation result')).toBeNull();
        expect(screen.queryByRole('button', { name: /continue|approve|recalculate/i })).toBeNull();
    });
    it('shows facts-only values and selects the exact source evidence', () => {
        const selectEvidence = vi.fn();
        render(<FundamentalReport report={model(factsOnlyReport())} onSelectEvidence={selectEvidence} />);
        screen.getByText('Valuation not requested');
        screen.getByText('USD · source scale 10^6');
        fireEvent.click(screen.getByRole('button', { name: 'Inspect Service fact · revenue' }));
        expect(selectEvidence).toHaveBeenCalledWith(expect.objectContaining({ value: '1000000.00000000000001', scale: 6, snapshotId: 'snapshot-1', artifactId: 'report-1', artifactUrl: reference.download_url }));
    });
    it('reads the same canonical report from an authenticated persisted artifact without previews', async () => {
        const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({
            kind: 'financial_reports', version: 'v1', produced_by: 'fundamental_analysis', created_at: '2026-11-23T00:00:00Z',
            data: { ticker: 'EXAMPLE', model_type: 'fcff_dcf', status: 'done', financial_reports: [], fundamental_service: uncertaintyReport() },
        }), { status: 200 }));
        vi.stubGlobal('fetch', fetchMock);
        const inventory = vi.fn();
        await act(async () => render(<SWRConfig value={{ provider: () => new Map() }}><FundamentalAnalysisOutput reference={reference} resolvedTicker="EXAMPLE" status="done" threadId="thread-1" runId="different-run" onEvidenceInventory={inventory} /></SWRConfig>));
        await screen.findByText('USD 26.12 / share');
        screen.getByText('Previous result');
        expect(fetchMock).toHaveBeenCalledWith(reference.download_url, { credentials: 'include' });
        expect(inventory).toHaveBeenCalledWith(expect.objectContaining({ items: expect.arrayContaining([
            expect.objectContaining({ title: 'Service fact · revenue' }),
            expect.objectContaining({ title: 'Assumption · assumptions.wacc' }),
            expect.objectContaining({ title: 'Calculation · equity_value' }),
        ]) }));
    });
});
