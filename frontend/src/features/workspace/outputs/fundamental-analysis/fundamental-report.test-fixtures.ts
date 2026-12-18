import type { components } from '@/types/generated/api-contract';

type Contracts = components['schemas'];
export const rootDigest = 'a'.repeat(64);
export const rootHash = 'b'.repeat(64);
export const baseDigest = 'c'.repeat(64);
export const baseHash = 'd'.repeat(64);
export const snapshotDigest = 'e'.repeat(64);
export const sourceHash = 'f'.repeat(64);
export const timestamp = '2026-11-23T00:00:00Z';
export const conditionalQuantileBasis: Contracts['FundamentalConditionalQuantileBasisV1'] = {
    conditioning: 'retained_base_joint_hypotheses',
    joint_scenarios_digest: rootDigest,
    conditioning_assumptions_digest: baseDigest,
    policy_version: 'conditional-fcff-monte-carlo-policy-v1',
    sampled_paths: ['assumptions.forecast.revenue_growth[0]', 'assumptions.forecast.operating_margin[0]', 'assumptions.terminal_growth'],
    hypothesis_probabilities: 'not_assigned',
};

export const identity: Contracts['FundamentalIdentityV1'] = {
    issuer_id: 'issuer-1', issuer_name: 'Example Corp', domicile: 'US', reporting_basis: 'us-gaap',
    security_id: 'EXAMPLE', share_class: 'Class A', currency: 'USD',
};
export function canonicalFact(overrides: Partial<Contracts['FundamentalCanonicalFactV1']> = {}): Contracts['FundamentalCanonicalFactV1'] {
    return {
        contract_version: 'fundamental.v1', fact_id: 'revenue-1', issuer_id: 'issuer-1',
        concept: 'us-gaap:Revenue', normalized_field: 'revenue', value: '1000000.00000000000001',
        unit: 'USD', scale: 6, currency: 'USD', period_start: '2025-01-01', period_end: '2025-12-31',
        context: {
            concept_qname: 'us-gaap:Revenue', period_type: 'duration', start_date: '2025-01-01', end_date: '2025-12-31',
            unit_qname: 'iso4217:USD', measure: 'iso4217:USD', dimensions: [{ name: 'SegmentAxis', member: 'CloudMember' }],
            entity_scope: 'issuer-1', consolidation_scope: 'consolidated', context_id: 'context-1',
        },
        as_of: timestamp, available_at: timestamp, captured_at: timestamp, is_amendment: false,
        taxonomy_version: 'us-gaap-2025',
        source: {
            source_url: 'https://www.sec.gov/Archives/example.xml', content_hash: sourceHash, source_role: 'filing',
            captured_at: timestamp, available_at: timestamp, parser_version: 'parser-1',
        },
        quality: 'verified', issue_codes: [], rejected_candidates: [], rejected_candidate_reasons: [],
        ...overrides,
    };
}
export function companyFactsRoleEvidence(overrides: Partial<Contracts['FundamentalCompanyFactsRoleEvidenceV1']> = {}): Contracts['FundamentalCompanyFactsRoleEvidenceV1'] {
    return {
        protocol: 'fundamental.sec-companyfacts-role-evidence.v1', identity: {
            issuer_id: '0001318605', issuer_name: 'Tesla, Inc.', domicile: 'US', reporting_basis: 'us-gaap', security_id: 'TSLA', share_class: 'TSLA', currency: 'USD',
        }, model_id: 'fcff_dcf', profile_id: 'fcff-valuation-requirements-v4', profile_digest: snapshotDigest,
        snapshot_id: 'snapshot-tesla-fy2023', snapshot_manifest_digest: baseDigest, data_release_manifest_digest: sourceHash,
        valuation_timestamp: '2024-03-01T00:00:00Z', role_map_version: 'sec-companyfacts-role-candidates-v1', role_map_digest: rootDigest,
        capture: {
            source_id: 'sec-companyfacts', source_uri: 'https://data.sec.gov/api/xbrl/companyfacts/CIK0001318605.json', source_hash: sourceHash,
            terms_reference: 'https://www.sec.gov/submit-filings/about-edgar-filer-access', http_status: 200, media_type: 'application/json', byte_count: 3700279, captured_at: timestamp, response_available_at: timestamp,
        },
        filing_witnesses: [{ accession_number: '0001628280-24-002390', form: '10-K', source_uri: 'https://www.sec.gov/Archives/edgar/data/1318605/000162828024002390/tsla-20231231.htm', source_hash: baseHash, filed_at: '2024-01-27T02:00:20Z', available_at: '2024-01-27T02:00:20Z', filing_date: null, periods: [] }],
        observations: [{
            observation_id: rootHash, source_occurrence_index: 0, role: 'cash_and_equivalents', mapping_identity: 'sec-companyfacts-role-candidates-v1:cash_and_equivalents:us-gaap:CashAndCashEquivalentsAtCarryingValue',
            concept: 'us-gaap:CashAndCashEquivalentsAtCarryingValue', label: 'Cash and Cash Equivalents, at Carrying Value', value: '16398000000', unit: 'USD', currency: 'USD', period_end: '2023-12-31', instant: '2023-12-31',
            fiscal_year: 2023, fiscal_period: 'FY', form: '10-K', accession_number: '0001628280-24-002390', filing_date: '2024-01-29', filed_at: '2024-01-29T21:34:42Z', available_at: '2024-01-29T21:34:42Z', captured_at: timestamp,
            content_hash: sourceHash, filing_source_hash: baseHash, cutoff_at: '2024-03-01T00:00:00Z', context_status: 'not_provided_by_companyfacts', dimensions_status: 'not_provided_by_companyfacts', observation_status: 'candidate', issue_codes: ['COMPANYFACTS_CONTEXT_UNAVAILABLE'],
        }],
        roles: [
            { role: 'cash_and_equivalents', status: 'partial', observation_ids: [rootHash], issue_codes: ['COMPANYFACTS_CONTEXT_UNAVAILABLE'] },
            { role: 'contract_assets', status: 'missing', observation_ids: [], issue_codes: ['COMPANYFACTS_OBSERVATION_NOT_FOUND'] },
        ],
        status: 'partial', eligibility: 'not_evaluated', issue_codes: ['COMPANYFACTS_CONTEXT_UNAVAILABLE'], artifact_digest: '9'.repeat(64), ...overrides,
    };
}
export function boundFacts(): Contracts['FundamentalBoundFactsV1'] {
    return {
        contract_version: 'fundamental.v1', snapshot_id: 'snapshot-1', snapshot_manifest_digest: snapshotDigest,
        data_release_manifest_digest: sourceHash, identity, valuation_timestamp: timestamp,
        quality_status: 'verified', issue_codes: [], facts: [canonicalFact()], fact_ids: ['revenue-1'],
    };
}
export function calculation(overrides: Partial<Contracts['FundamentalCalculationResultV1']> = {}): Contracts['FundamentalCalculationResultV1'] {
    const equityValue = '2500000000.1234567890123456789';
    const perShareValue = '25.1234567890123456789';
    const trace = { source_refs: [], source_ids: [], source_uris: [], source_versions: [], terms_references: [], inputs: [] };
    const defaultTrace: Contracts['FundamentalCalculationTraceV1'] = {
        assumptions_digest: baseDigest, calculation_version: 'calculator-1', data_release_manifest_digest: sourceHash,
        fact_ids: ['revenue-1'], fiscal_period_selector: { version: 'fundamental.fiscal-period-selector.v1', mode: 'latest_complete', count: 1, periods: [] },
        model_id: 'fcff_dcf', model_version: 'fcff-v1', policy_digest: snapshotDigest, policy_id: 'policy-1', policy_version: 'policy-v1',
        resolved_fiscal_periods: [{ fiscal_year: 2025, period_start: '2025-01-01', period_end: '2025-12-31', available_at: timestamp }],
        snapshot_id: 'snapshot-1', snapshot_manifest_digest: snapshotDigest, source_content_hashes: [sourceHash],
        source_selection_policy: 'pit-v1', source_selection_policy_version: 'pit-v1', valuation_timestamp: timestamp,
    };
    const result: Contracts['FundamentalCalculationResultV1'] = {
        contract_version: 'fundamental.v1', calculation_version: 'calculator-1', calculation_status: 'completed',
        quality_status: 'verified', input_digest: baseDigest, result_hash: baseHash,
        intrinsic_value: equityValue, per_share_value: perShareValue,
        nodes: [
            { node_id: 'enterprise_value', value: '3000000000', unit: 'USD', formula: 'sum(discounted_fcff) + discounted_terminal_value', inputs: ['discounted_terminal_value'], trace },
            { node_id: 'equity_value', value: equityValue, unit: 'USD', formula: 'enterprise_value + cash + non_operating_assets - debt - preferred - leases - NCI', inputs: ['enterprise_value', 'assumptions.capital_bridge.cash', 'assumptions.capital_bridge.non_operating_assets', 'assumptions.capital_bridge.debt', 'assumptions.capital_bridge.lease_liabilities', 'assumptions.capital_bridge.preferred_stock', 'assumptions.capital_bridge.non_controlling_interest'], trace },
            { node_id: 'diluted_shares', value: '99500000', unit: 'shares', formula: 'as-of diluted shares from capital bridge assumptions', inputs: ['assumptions.capital_bridge.diluted_shares'], trace },
            { node_id: 'per_share_value', value: perShareValue, unit: 'currency/share', formula: 'equity_value / diluted_shares', inputs: ['equity_value', 'diluted_shares'], trace },
        ],
        assumptions: { wacc: '0.08', currency: 'USD', capital_bridge: { diluted_shares: '99500000' } }, model_version: 'fcff-v1',
        trace: defaultTrace,
        artifact_references: [{ artifact_id: 'calculation-evidence', artifact_type: 'calculation_evidence', content_hash: baseHash, media_type: 'application/json' }],
        issue_codes: ['UNCALIBRATED'], missing_evidence: [], snapshot_id: 'snapshot-1',
        valuation_timestamp: timestamp, evaluated_at: timestamp, correlation_id: 'correlation-1', ...overrides,
    };
    if (overrides.nodes === undefined) {
        result.nodes = result.nodes.map((node) => node.node_id === 'equity_value'
            ? { ...node, value: result.intrinsic_value ?? null }
            : node.node_id === 'per_share_value'
                ? { ...node, value: result.per_share_value ?? null }
                : node);
    }
    if (overrides.trace === undefined && result.trace) {
        result.trace = { ...result.trace, model_version: result.model_version, calculation_version: result.calculation_version };
    }
    return result;
}
export function capitalBridge(overrides: Partial<Contracts['FundamentalCapitalBridgeEvidenceV1']> = {}): Contracts['FundamentalCapitalBridgeEvidenceV1'] {
    const eligibility = overrides.valuation_eligibility ?? 'eligible';
    const readiness = overrides.calculation_readiness ?? (eligibility === 'eligible' ? 'verified' : eligibility === 'not_evaluated' ? 'not_evaluated' : 'refused');
    return {
        contract_version: 'equity-bridge.v1', status: 'complete', valuation_eligibility: 'eligible',
        calculation_readiness: readiness,
        calculation_limitations: overrides.calculation_limitations ?? (readiness === 'refused' ? ['CALCULATION_NOT_ELIGIBLE'] : []),
        ...(eligibility === 'not_evaluated' ? {} : {
            eligibility_report: {
                contract_version: 'fundamental.v1', status: eligibility === 'eligible' ? 'verified' : 'abstain',
                selected_model: eligibility === 'eligible' ? (overrides.model_id ?? 'fcff_dcf') : null,
                candidates: ['fcff_dcf'], missing_fields: [], forbidden_conditions: [],
                issue_codes: eligibility === 'eligible' ? [] : ['INSUFFICIENT_QUALITY'],
                rationale: eligibility === 'eligible' ? 'All applicability and quality gates passed.' : 'Input quality is provisional.',
            },
            eligibility_policy_id: 'quality-policy-v1', model_spec_digest: sourceHash,
        }),
        issuer_id: 'issuer-1', security_id: 'EXAMPLE', currency: 'USD', model_id: 'fcff_dcf', model_version: 'fcff-v1',
        profile_id: 'fcff-valuation-requirements-v4', profile_digest: sourceHash,
        preparation_profile_id: 'industrial-v1', preparation_profile_digest: snapshotDigest,
        snapshot_id: 'snapshot-1', snapshot_manifest_digest: snapshotDigest, data_release_manifest_digest: sourceHash,
        valuation_timestamp: timestamp, required_roles: ['cash_and_equivalents'], supporting_roles: [],
        roles: [{
            role: 'cash_and_equivalents', calculation_path: 'assumptions.capital_bridge.cash', movement: 'add',
            status: 'present', value: '100', unit: 'USD', currency: 'USD', issue_codes: [],
            fact_candidates: [{
                source_kind: 'filing', source_id: 'accession-1', source_uri: 'https://sec.example/filing.xml', content_hash: sourceHash,
                fact_id: 'cash-1', accession_number: 'accession-1', concept: 'us-gaap:CashAndCashEquivalentsAtCarryingValue',
                normalized_field: 'cash_and_equivalents', mapping_decision_id: 'map-1', mapping_confidence: 'high',
                selection_reason: 'Selected by the point-in-time profile.', point_in_time_policy: 'pit-v1', issuer_id: 'issuer-1', security_id: 'EXAMPLE',
                period_type: 'instant', period_start: null, period_end: '2026-11-23', instant: '2026-11-23', unit: 'USD', currency: 'USD',
                scale: 0, dimensions: [], available_at: timestamp, captured_at: timestamp, filed_at: timestamp,
                parser_version: 'parser-v1', taxonomy_version: 'us-gaap-2025', source_version: 'sec-resource-v1',
                terms_reference: 'sec-public-data', value: '100', candidate_status: 'selected', rejection_reason: null,
            }],
            assumption: {
                assumption_path: 'assumptions.capital_bridge.cash', method: 'derived', transform_id: 'cash-selection-v1',
                expression: 'cash_and_equivalents', fact_ids: ['cash-1'], source_refs: [sourceHash], policy_version: 'policy-v1', as_of: timestamp,
                manual_author: null, manual_reason: null, manual_modified_at: null,
            },
        }],
        supporting_status: 'complete', supporting_issue_codes: [], supporting_missing_evidence: [],
        issue_codes: [], missing_evidence: [], evidence_digest: rootDigest, input_digest: baseDigest,
        ...overrides,
    };
}

export function preparation(overrides: Partial<Contracts['FundamentalValuationPreparationResultV1']> = {}): Contracts['FundamentalValuationPreparationResultV1'] {
    const base = {
        contract_version: 'fundamental.v1', status: 'prepared', model_id: 'fcff_dcf', model_version: 'fcff-v1',
        profile_id: 'industrial-v1', profile_digest: snapshotDigest, policy_id: 'policy-1', policy_version: 'policy-v1',
        quality_status: 'verified', issue_codes: [], missing_evidence: [],
        historical_metrics: {
            profile_id: 'industrial-v1', profile_digest: snapshotDigest, quality_status: 'verified', issue_codes: [], missing_evidence: [],
            metrics: [{ metric_id: 'revenue', fiscal_year: 2025, value: '1000000.00000000000001', unit: 'USD', formula: 'selected_revenue', fact_ids: ['revenue-1'], source_refs: [], period_end: '2025-12-31' }],
            working_capital_assessments: [], working_capital_inputs: [],
        },
        assumptions_evidence: [{ path: 'assumptions.wacc', value: '0.08', method: 'approved_policy', formula: 'policy.wacc', fact_ids: ['revenue-1'], source_refs: ['policy-1'], policy_version: 'policy-v1', as_of: timestamp, editable: true }],
        input: { snapshot_id: 'snapshot-1', assumptions: { wacc: '0.08', capital_bridge: { diluted_shares: '99500000' } }, retained: { optional: null, amount: '1e400' } },
        conditional_capital: { retained: [{ instrument_id: 'instrument-1', amount: '123.4567890123456789' }] },
        capital_bridge_evidence: capitalBridge(),
        preparation_digest: snapshotDigest,
        ...overrides,
    } satisfies Contracts['FundamentalValuationPreparationResultV1'];
    const bridge = base.capital_bridge_evidence;
    const input = base.input;
    if (!bridge || input == null) return { ...base, capital_bridge_evidence: bridge == null ? null : { ...bridge, input_digest: null }, input };
    const inputRecord = input as Record<string, unknown>;
    const assumptions = typeof inputRecord.assumptions === 'object' && inputRecord.assumptions !== null && !Array.isArray(inputRecord.assumptions)
        ? inputRecord.assumptions as Record<string, unknown>
        : {};
    const oldTrace = assumptions.trace as Record<string, unknown> | undefined;
    const sourceRefs = Array.isArray(oldTrace?.source_refs) ? oldTrace.source_refs : [];
    return {
        ...base,
        input: {
            ...inputRecord,
            input_digest: bridge.input_digest,
            assumptions: {
                ...assumptions,
                trace: { ...oldTrace, source_refs: [...sourceRefs, `equity-bridge.v1:${bridge.evidence_digest}`] },
            },
        },
    };
}
export function valuationReport(overrides: Partial<Contracts['FundamentalValuationReportV1']> = {}): Contracts['FundamentalValuationReportV1'] {
    const serviceResult = overrides.service_result ?? calculation();
    const baseResult = 'base' in serviceResult ? serviceResult.base : serviceResult;
    const reportQuality = overrides.quality_status ?? ('base' in serviceResult ? serviceResult.status : serviceResult.quality_status);
    const reportFacts = overrides.facts ?? boundFacts();
    return {
        projection_type: 'valuation', contract_version: 'fundamental.v1', calculation_version: 'calculator-1',
        calculation_status: baseResult.calculation_status, quality_status: reportQuality, input_digest: baseResult.input_digest, result_hash: serviceResult.result_hash,
        service_result: serviceResult, correlation_id: 'correlation-1', facts: reportFacts,
        snapshot_id: 'snapshot-1', snapshot_manifest_digest: snapshotDigest, fact_ids: ['revenue-1'],
        valuation_trace: {
            valuation_timestamp: timestamp, fiscal_period_selector: { version: 'fundamental.fiscal-period-selector.v1', mode: 'latest_complete', count: 1, periods: [] }, resolved_fiscal_periods: [],
            source_selection_policy: 'pit', source_selection_policy_version: 'pit-v1', snapshot_id: 'snapshot-1',
            snapshot_manifest_digest: snapshotDigest, fact_ids: ['revenue-1'], source_content_hashes: [sourceHash],
            policy_id: 'policy-1', policy_version: 'policy-v1', policy_digest: snapshotDigest,
            model_id: 'fcff_dcf', model_version: 'fcff-v1', assumptions_digest: baseDigest, calculation_version: 'calculator-1',
        },
        provenance: { snapshot_id: 'snapshot-1', fact_ids: ['revenue-1'] },
        quality: { input: { status: reportQuality }, validation_status: reportQuality, facts_status: reportFacts.quality_status, calculation_status: baseResult.quality_status, issue_codes: reportQuality === 'verified' ? [] : ['UNCALIBRATED'] },
        hashes: { input_digest: baseResult.input_digest, result_hash: serviceResult.result_hash, snapshot_manifest_digest: snapshotDigest, data_release_manifest_digest: sourceHash, source_content_hashes: [sourceHash] },
        valuation_input: { currency: 'USD' }, automatic_preparation: preparation(), ...overrides,
    };
}
export function uncertaintyReport(overrides: Partial<Contracts['FundamentalUncertaintyResultV1']> = {}): Contracts['FundamentalValuationReportV1'] {
    const automaticPreparation = preparation();
    if (automaticPreparation.input) automaticPreparation.input.input_digest = rootDigest;
    if (automaticPreparation.capital_bridge_evidence) automaticPreparation.capital_bridge_evidence.input_digest = rootDigest;
    const result: Contracts['FundamentalUncertaintyResultV1'] = {
        status: 'provisional', input_digest: rootDigest, result_hash: rootHash, base: calculation(), scenario_results: [],
        sensitivity: { 'assumptions.wacc': ['24.1234567890123', '25.9876543210123'] },
        requested_samples: 100, valid_samples: 98, invalid_samples: 2, invalid_reasons: { OUT_OF_BOUNDS: 2 },
        seed: '0', sampler_version: 'sampler-v1', invalid_draw_policy: 'discard',
        quantiles: { p05: '20.1234567890123456789', p50: '26.1234567890123456789', p95: '33.1234567890123456789' },
        quantile_contract: { bear: 'p05', base: 'p50', bull: 'p95' },
        convergence_diagnostics: { minimum_valid_samples: 10, invalid_ratio: '0.02', converged: true },
        dominant_drivers: ['assumptions.wacc'], artifact_references: [{ artifact_id: 'uncertainty-evidence', artifact_type: 'uncertainty_evidence', content_hash: rootHash, media_type: 'application/json' }], ...overrides,
    };
    return valuationReport({
        input_digest: rootDigest, result_hash: rootHash, quality_status: result.status, service_result: result,
        hashes: { input_digest: rootDigest, result_hash: rootHash, snapshot_manifest_digest: snapshotDigest, data_release_manifest_digest: sourceHash, source_content_hashes: [sourceHash] },
        automatic_preparation: automaticPreparation,
    });
}
export function factsOnlyReport(): Contracts['FundamentalFactsOnlyReportV1'] {
    return {
        projection_type: 'facts_only', contract_version: 'fundamental.v1', valuation_status: 'not_requested',
        snapshot_id: 'snapshot-1', snapshot_timestamp: timestamp, snapshot_manifest_digest: snapshotDigest, fact_ids: ['revenue-1'], facts: boundFacts(),
        snapshot_selector: { snapshot_id: 'snapshot-1' }, provenance: {}, quality: { facts_status: 'provisional', issue_codes: [], missing_fields: [], rejected_fact_ids: [] },
        hashes: { snapshot_manifest_digest: snapshotDigest, data_release_manifest_digest: sourceHash, source_content_hashes: [sourceHash] }, issue_codes: [],
    };
}
export function preparationOutcome(status: 'requires_input' | 'abstained' | 'unsupported' = 'requires_input'): Contracts['FundamentalPreparationOutcomeV1'] {
    const partialBridge = capitalBridge({
        status: 'partial', valuation_eligibility: 'not_evaluated',
        required_roles: ['cash_and_equivalents', 'common_shares_outstanding'],
        roles: [
            capitalBridge().roles[0]!,
            { role: 'common_shares_outstanding', calculation_path: 'assumptions.capital_bridge.diluted_shares', movement: 'denominator', status: 'missing', fact_candidates: [], assumption: null, issue_codes: ['CAPITAL_FACT_MISSING'] },
        ],
        issue_codes: ['CAPITAL_FACT_MISSING'], missing_evidence: ['common_shares_outstanding'],
    });
    return {
        projection_type: 'preparation_outcome', contract_version: 'fundamental.v1', valuation_status: status,
        quality_status: 'unsupported', automatic_preparation: preparation({ status, input: null, capital_bridge_evidence: { ...partialBridge, input_digest: null } }),
        identity, snapshot_selector: { snapshot_id: 'snapshot-1' }, issue_codes: ['MISSING_SHARES'],
        missing_evidence: ['shares_outstanding'], reason: 'Share count evidence is unavailable.',
    };
}
export const reference = { artifact_id: 'report-1', download_url: '/api/v1/artifacts/report-1?run_id=run-1', type: 'financial_reports' };

export function forecastTimeline(): Contracts['FundamentalForecastTimelineV1'] {
    return {
        policy_version: 'fcff-uniform-accrual-period-end-act365f-v1', calendar_basis: 'source-month-end', label_basis: 'period-end-year',
        valuation_date: '2026-11-23', source_period_start: '2025-07-01', source_period_end: '2026-06-30',
        source_revenue_fact_id: 'revenue-2026', calendar_fact_ids: ['revenue-2024', 'revenue-2025', 'revenue-2026'],
        periods: [2027, 2028, 2029, 2030, 2031].map((year, index) => ({
            ordinal: index + 1, period_start: `${year - 1}-07-01`, period_end: `${year}-06-30`,
            included_start: index === 0 ? '2026-11-24' : `${year - 1}-07-01`, cash_flow_date: `${year}-06-30`,
            full_period_days: year === 2028 ? 366 : 365, included_days: index === 0 ? 219 : year === 2028 ? 366 : 365,
            discount_days: [219, 585, 950, 1315, 1680][index],
        })),
    };
}

export function datedCalculation(): Contracts['FundamentalCalculationResultV1'] {
    const node = calculation().nodes[0];
    return calculation({
        calculation_version: 'calculator-v3-dated-fcff', model_version: 'fcff_dcf-v3',
        assumptions: { forecast: { timeline: forecastTimeline(), base_revenue: '300000000000.0000000000001' }, opaque: { preserved: null } },
        nodes: [
            { ...node, node_id: 'revenue_1', value: '331839000000', unit: 'currency' },
            { ...node, node_id: 'fcff_1', value: '100000000000', unit: 'currency' },
            { ...node, node_id: 'included_fcff_1', value: '60000000000', unit: 'currency', formula: 'fcff * included_days / full_period_days' },
            { ...node, node_id: 'discounted_fcff_1', value: '55000000000', unit: 'currency', formula: 'included_fcff / (1 + wacc)^(discount_days / 365)' },
        ],
    });
}
