import { describe, expect, it } from 'vitest';
import { parseFundamentalAutomaticPreparation, parseFundamentalServiceArtifact, type FundamentalAutomaticPreparation } from './fundamental-service-facts';
import { baseDigest, boundFacts, calculation, canonicalFact, capitalBridge, companyFactsRoleEvidence, factsOnlyReport, identity, preparation, preparationOutcome, rootDigest, rootHash, sourceHash, timestamp, uncertaintyReport, valuationReport } from '@/features/workspace/outputs/fundamental-analysis/fundamental-report.test-fixtures';

describe('Fundamental artifact boundary', () => {
    it('retains the complete MC result, distinct root/base scopes and exact preparation', () => {
        const source = uncertaintyReport();
        const parsed = parseFundamentalServiceArtifact(source);
        expect(parsed).toEqual(source);
        if (parsed.projection_type !== 'valuation' || !('base' in parsed.service_result)) throw new Error('Expected uncertainty fixture.');
        expect(parsed.service_result.input_digest).toBe(rootDigest);
        expect(parsed.service_result.result_hash).toBe(rootHash);
        expect(parsed.service_result.base.input_digest).not.toBe(rootDigest);
        expect(parsed.automatic_preparation).toEqual(source.automatic_preparation);
        expect(parsed.service_result.quantiles?.p50).toBe('26.1234567890123456789');
    });
    it.each([9007199254740992, '1.5', '01', '-0', '+1'])('rejects a noncanonical public seed %s', (seed) => {
        const source = uncertaintyReport();
        expect(() => parseFundamentalServiceArtifact({ ...source, service_result: { ...source.service_result, seed } })).toThrow();
    });
    it('preserves omitted preparation collections', () => {
        const source = preparation();
        delete source.historical_metrics.working_capital_assessments;
        delete source.historical_metrics.working_capital_inputs;
        expect(parseFundamentalAutomaticPreparation(source)).toEqual(source);
        expect(parseFundamentalAutomaticPreparation(source).historical_metrics).not.toHaveProperty('working_capital_inputs');
    });
    it('accepts and preserves partial CompanyFacts provenance while keeping eligibility unevaluated', () => {
        const source = preparation({ base_preparation_digest: baseDigest, companyfacts_role_evidence: companyFactsRoleEvidence() });
        expect(parseFundamentalAutomaticPreparation(source)).toEqual(source);
        const altered = { ...source, companyfacts_role_evidence: { ...source.companyfacts_role_evidence!, eligibility: 'verified' } };
        expect(() => parseFundamentalAutomaticPreparation(altered)).toThrow();
        const missingSourceHash = { ...source, companyfacts_role_evidence: { ...source.companyfacts_role_evidence!, capture: { ...source.companyfacts_role_evidence!.capture!, source_hash: 'bad' } } };
        expect(() => parseFundamentalAutomaticPreparation(missingSourceHash)).toThrow();
    });
    it('accepts source-bound capital roles and checks their preparation input binding', () => {
        const source = preparation();
        const parsed = parseFundamentalAutomaticPreparation(source);
        expect(parsed.capital_bridge_evidence).toEqual(source.capital_bridge_evidence);
        expect(parsed.capital_bridge_evidence?.roles[0]?.fact_candidates[0]).toMatchObject({
            accession_number: 'accession-1', source_id: 'accession-1', content_hash: sourceHash,
            period_type: 'instant', unit: 'USD', currency: 'USD', available_at: timestamp,
        });
        expect(parsed.capital_bridge_evidence?.roles[0]?.assumption).toMatchObject({
            assumption_path: 'assumptions.capital_bridge.cash', transform_id: 'cash-selection-v1',
            method: 'derived', policy_version: 'policy-v1',
        });
        expect(() => parseFundamentalAutomaticPreparation({
            ...source,
            input: { ...source.input, input_digest: rootDigest },
        })).toThrow(/not bound to its prepared input/);
        expect(() => parseFundamentalAutomaticPreparation({
            ...source,
            capital_bridge_evidence: capitalBridge({ required_roles: ['cash_and_equivalents', 'common_shares_outstanding'] }),
        })).toThrow(/roles must partition/);
    });
    it('rejects eligible capital evidence without a matching formal assessment', () => {
        expect(() => parseFundamentalAutomaticPreparation(preparation({
            capital_bridge_evidence: capitalBridge({ eligibility_report: null }),
        }))).toThrow(/requires model and policy evidence/);
        expect(() => parseFundamentalAutomaticPreparation(preparation({
            capital_bridge_evidence: capitalBridge({ eligibility_report: {
                ...capitalBridge().eligibility_report!, status: 'abstain', selected_model: null,
            } }),
        }))).toThrow(/does not match its formal assessment/);
    });
    it.each(['eligible', 'not_eligible', 'not_evaluated'] as const)('validates legacy %s bridge artifacts without rewriting their saved payload', (eligibility) => {
        const legacyBridge = { ...capitalBridge({ valuation_eligibility: eligibility }) } as Record<string, unknown>;
        delete legacyBridge.calculation_readiness;
        delete legacyBridge.calculation_limitations;
        const legacy = preparation({
            capital_bridge_evidence: legacyBridge as unknown as FundamentalAutomaticPreparation['capital_bridge_evidence'],
        });

        expect(parseFundamentalAutomaticPreparation(legacy)).toEqual(legacy);
    });
    it.each(['0', '-0.25', '1e400', '123456789012345678901234567890.123456789'])('preserves canonical Decimal %s without numeric coercion', (value) => {
        const source = valuationReport({ service_result: calculation({ intrinsic_value: value, per_share_value: value }) });
        expect(parseFundamentalServiceArtifact(source)).toEqual(source);
    });
    it('retains valuation evidence even when no canonical fact was selectable', () => {
        const source = valuationReport({
            fact_ids: [],
            facts: {
                ...boundFacts(), facts: [], fact_ids: [], projection_type: 'valuation_evidence', snapshot_timestamp: timestamp,
                model_id: 'fcff_dcf', mapping_version: 'sec-mapping-v3', profile_id: 'industrial-v1', profile_digest: sourceHash,
                data_release_manifest_digest: sourceHash, missing_fields: ['revenue'], rejected_fact_ids: ['rejected-1'],
                provenance: {}, quality: { facts_status: 'degraded', issue_codes: [], missing_fields: ['revenue'], rejected_fact_ids: ['rejected-1'] },
                hashes: { snapshot_manifest_digest: boundFacts().snapshot_manifest_digest, data_release_manifest_digest: sourceHash, source_content_hashes: [] },
            },
        });
        source.valuation_trace.fact_ids = [];
        expect(parseFundamentalServiceArtifact(source)).toEqual(source);
    });
    it('retains the complete calculation source scope with repeated non-fact sources', () => {
        const source = uncertaintyReport();
        const hashes = [sourceHash, '1'.repeat(64), '1'.repeat(64), '2'.repeat(64)];
        source.valuation_trace.source_content_hashes = hashes;
        source.hashes.source_content_hashes = [...hashes];
        expect(parseFundamentalServiceArtifact(source)).toEqual(source);
    });
    it.each([
        { hashes: [sourceHash, '1'.repeat(64)] },
        { hashes: ['1'.repeat(64), sourceHash, '1'.repeat(64)] },
    ])('rejects a changed calculation source hash sequence $hashes', ({ hashes }) => {
        const source = uncertaintyReport();
        source.valuation_trace.source_content_hashes = [sourceHash, '1'.repeat(64), '1'.repeat(64)];
        source.hashes.source_content_hashes = hashes;
        expect(() => parseFundamentalServiceArtifact(source)).toThrow(/hashes.source_content_hashes identity mismatch/);
    });
    it('rejects calculation evidence that omits a selected fact source', () => {
        const source = valuationReport();
        source.hashes.source_content_hashes = source.valuation_trace.source_content_hashes = ['1'.repeat(64)];
        expect(() => parseFundamentalServiceArtifact(source)).toThrow(/missing a selected fact source hash/);
    });
    it('rejects additional source hashes in the facts-only scope', () => {
        const source = factsOnlyReport();
        source.hashes.source_content_hashes.push('1'.repeat(64));
        expect(() => parseFundamentalServiceArtifact(source)).toThrow(/hashes.source_content_hashes identity mismatch/);
    });
    it('preserves missing, boolean and nonnumeric text facts with period, unit and provenance', () => {
        const source = factsOnlyReport();
        const textFact = canonicalFact({ fact_id: 'text', normalized_field: 'issuer_description', unit: 'text', currency: null, value: 'Not applicable to this class' });
        textFact.context.unit_qname = textFact.context.measure = 'text';
        source.facts.facts = [canonicalFact({ value: { status: 'unresolved', reason: 'No verified period.' } }), canonicalFact({ fact_id: 'boolean', value: false }), textFact];
        source.facts.fact_ids = source.fact_ids = source.facts.facts.map((fact) => fact.fact_id);
        expect(parseFundamentalServiceArtifact(source)).toEqual(source);
    });
    it.each(['NaN', 'Infinity', '', 'not-a-number', '1,000', 42])('rejects malformed numeric fact value %s at the artifact boundary', (value) => {
        const source = factsOnlyReport();
        const fact = source.facts.facts[0];
        expect(() => parseFundamentalServiceArtifact({ ...source, facts: { ...source.facts, facts: [{ ...fact, value }] } })).toThrow(TypeError);
    });
    it.each(['2025-99-99', '2025-02-29', '2024-02-30', '2025-04-31', '2025-00-01'])('rejects invalid calendar date %s before history projection', (period) => {
        const source = factsOnlyReport();
        source.facts.facts = [canonicalFact({ period_end: period, context: { ...canonicalFact().context, end_date: period } })];
        expect(() => parseFundamentalServiceArtifact(source)).toThrow(/valid ISO calendar date/);
    });
    it('accepts a valid leap day and rejects impossible timestamp calendar days', () => {
        const source = factsOnlyReport();
        source.facts.facts = [canonicalFact({ period_end: '2024-02-29', context: { ...canonicalFact().context, end_date: '2024-02-29' } })];
        expect(parseFundamentalServiceArtifact(source)).toEqual(source);
        source.facts.facts = [canonicalFact({ available_at: '2025-02-29T12:00:00Z' })];
        expect(() => parseFundamentalServiceArtifact(source)).toThrow(/valid ISO calendar date/);
    });
    it.each(['requires_input', 'abstained', 'unsupported'] as const)('accepts the typed %s preparation outcome', (status) => {
        expect(parseFundamentalServiceArtifact(preparationOutcome(status))).toEqual(preparationOutcome(status));
    });
    it('accepts an explicit service failure', () => {
        const source = { projection_type: 'degraded', contract_version: 'fundamental.v1', valuation_status: 'service_unavailable', quality_status: 'degraded', issue_codes: ['SERVICE_TIMEOUT'], service_failure: { code: 'SERVICE_TIMEOUT', message: 'Service timed out.', retryable: true } };
        expect(parseFundamentalServiceArtifact(source)).toEqual(source);
    });
    it('accepts conditional EV while rejecting downstream equity nodes', () => {
        const source = {
            projection_type: 'conditional_enterprise_value', contract_version: 'fundamental.v1',
            output_digest: sourceHash, snapshot_id: 'snapshot-1', snapshot_manifest_digest: sourceHash,
            identity_binding_snapshot_id: 'snapshot-1', identity_binding_snapshot_manifest_digest: sourceHash,
            data_release_manifest_digest: null, model_id: 'fcff_dcf', model_version: 'fcff_dcf-v2',
            policy_id: 'policy-1', policy_version: 'policy-v1', mapping_version: 'mapping-v1',
            identity, valuation_timestamp: timestamp, source_facts: [canonicalFact()],
            quality_status: 'provisional', issue_codes: [],
            service_result: {
                output_digest: sourceHash,
                report: {
                    protocol: 'conditional-enterprise-research-report-v1', scope: 'conditional_enterprise_value_only',
                    identity, valuation_timestamp: timestamp, identity_binding_snapshot_id: 'snapshot-1', identity_binding_snapshot_manifest_digest: sourceHash, snapshot_manifest_digest: sourceHash,
                    source_facts: [canonicalFact()], unestablished_claims: [
                        'market_policy_authority', 'mapping_or_release_authentication', 'model_suitability',
                        'capital_claim_completeness', 'complete_award_inventory', 'quote_entitlement',
                        'common_equity_value', 'per_share_value', 'validated_history_threshold',
                    ],
                    operating_forecast: { snapshot_id: 'snapshot-1', data_release_manifest_digest: null, model_id: 'fcff_dcf', model_version: 'fcff_dcf-v2', policy_id: 'policy-1', policy_version: 'policy-v1', mapping_version: 'mapping-v1', selected_fact_ids: ['revenue-1'] },
                    results: [{ scenario: { scenario_id: 'baseline', rationale: 'Dated scenario assumptions retained for review.', evidence_digests: [sourceHash], market_policy: { policy_version: 'market-v1', capital_weight_basis: 'approved_policy', risk_free_rate: '0.04', beta: '1', equity_risk_premium: '0.05', pre_tax_cost_of_debt: '0.03', debt_weight: '0.2', equity_weight: '0.8', terminal_growth: '0.02', evidence: {}, evidence_methods: {} } }, status: 'provisional_conditional_enterprise_value', enterprise_value: '10', nodes: [{ node_id: 'enterprise_value', value: '10', formula: 'sum discounted cash flows', inputs: ['discounted_fcff_1'], unit: 'currency', trace: { source_refs: ['revenue-1'], inputs: [] } }], issue_codes: [] }],
                },
            },
        } as const;
        expect(parseFundamentalServiceArtifact(source)).toEqual(source);
        const capitalScenario = {
            protocol: 'conditional-share-scenario-v1', status: 'refused_complete_valuation',
            assumption_source: 'explicit_caller_input', input_digest: sourceHash,
            assumptions: {
                enterprise_scenario_id: 'baseline', capital_fact_set_digest: sourceHash,
                measurement_date: '2025-12-31', net_equity_adjustment: '-5',
                incremental_share_counts: ['0', '1'], rationale: 'Explicit sensitivity assumptions.',
            },
            enterprise_value: '10', common_shares: '4', scenario_equity_value: '5',
            accession_number: '0000000001-25-000001', source_sha256: sourceHash,
            source_uri: 'https://www.sec.gov/example', common_share_candidate_id: 'common-1',
            common_share_candidate_digest: sourceHash,
            unresolved_roles: ['issuer_wide_share_claims_inventory'],
            sensitivity: [
                { incremental_shares: '0', scenario_shares: '4', per_share: '1.25' },
                { incremental_shares: '1', scenario_shares: '5', per_share: '1' },
            ],
        };
        const withCapital = (scenario: typeof capitalScenario) => ({
            ...source, service_result: { ...source.service_result, report: { ...source.service_result.report, capital_scenario: scenario } },
        });
        expect(parseFundamentalServiceArtifact(withCapital(capitalScenario))).toEqual(withCapital(capitalScenario));
        const computed = withCapital(capitalScenario);
        const shareReport = {
            ...computed.service_result.report,
            scope: 'conditional_enterprise_value_with_share_scenario',
        };
        const withReport = (report: object) => ({ ...source, service_result: { ...source.service_result, report } });
        expect(() => parseFundamentalServiceArtifact(withReport(shareReport))).toThrow(/basic-share value/);
        const basicScenario = { ...capitalScenario, basic_per_share: '1.25' };
        const withBasic = withReport({ ...shareReport, capital_scenario: basicScenario });
        expect(parseFundamentalServiceArtifact(withBasic)).toEqual(withBasic);
        const abstention = { assumptions: capitalScenario.assumptions, issue_code: 'CAPITAL_SCENARIO_EVIDENCE_UNAVAILABLE' };
        const withAbstention = withReport({ ...source.service_result.report, capital_scenario_abstention: abstention });
        expect(parseFundamentalServiceArtifact(withAbstention)).toEqual(withAbstention);
        const [baseline] = source.service_result.report.results;
        const withheld = withReport({
            ...source.service_result.report,
            capital_scenario_abstention: abstention,
            results: [
                { ...baseline, status: 'abstained', enterprise_value: null, nodes: [] },
                { ...baseline, scenario: { ...baseline.scenario, scenario_id: 'other-computed-ev' } },
            ],
        });
        expect(() => parseFundamentalServiceArtifact(withheld)).toThrow(/unbound capital scenario abstention/);

        expect(() => parseFundamentalServiceArtifact(withReport({
            ...shareReport, capital_scenario: basicScenario, capital_scenario_abstention: abstention,
        }))).toThrow(/unbound capital scenario abstention/);
        const reordered = withCapital(capitalScenario);
        const reversedIdentity = Object.fromEntries(Object.entries(source.identity).reverse());
        expect(parseFundamentalServiceArtifact({
            ...reordered,
            service_result: { ...reordered.service_result, report: { ...reordered.service_result.report, identity: reversedIdentity } },
        })).toMatchObject({ identity: source.identity });
        expect(() => parseFundamentalServiceArtifact(withCapital({ ...capitalScenario, enterprise_value: '9' }))).toThrow(/unbound conditional share scenario/);
        expect(() => parseFundamentalServiceArtifact(withCapital({ ...capitalScenario, status: 'verified' }))).toThrow();
        expect(() => parseFundamentalServiceArtifact({ ...source, service_result: { ...source.service_result, report: { ...source.service_result.report, results: [{ ...source.service_result.report.results[0], nodes: [{ node_id: 'per_share_value' }] }] } } })).toThrow(/unsupported or duplicate calculation node/);
        expect(() => parseFundamentalServiceArtifact({ ...source, service_result: { ...source.service_result, report: { ...source.service_result.report, unestablished_claims: ['per_share_value'] } } })).toThrow(/unestablished claims/);
    });
    it.each(['input_digest', 'result_hash'] as const)('rejects a mismatched root %s', (key) => {
        const source = uncertaintyReport();
        source[key] = '0'.repeat(64);
        expect(() => parseFundamentalServiceArtifact(source)).toThrow(/identity mismatch/);
    });
    it('rejects a mixed root input digest and base result hash', () => {
        const source = uncertaintyReport();
        if (!('base' in source.service_result)) throw new Error('Expected uncertainty fixture.');
        source.hashes.result_hash = source.service_result.base.result_hash;
        expect(() => parseFundamentalServiceArtifact(source)).toThrow(/hashes.result_hash identity mismatch/);
    });
    it('rejects a snapshot/fact identity mismatch and duplicate facts', () => {
        const source = factsOnlyReport();
        source.snapshot_id = 'wrong-snapshot';
        expect(() => parseFundamentalServiceArtifact(source)).toThrow(/snapshot_id identity mismatch/);
        const duplicate = factsOnlyReport();
        duplicate.facts.facts.push(canonicalFact());
        expect(() => parseFundamentalServiceArtifact(duplicate)).toThrow(/duplicate fact_id/);
    });
    it('rejects truncated preparation markers and malformed Decimal values', () => {
        const source = preparation();
        expect(() => parseFundamentalAutomaticPreparation({ ...source, assumptions_evidence: [{ truncated_count: 1 }] })).toThrow();
        expect(() => parseFundamentalAutomaticPreparation({ ...source, assumptions_evidence: [{ ...source.assumptions_evidence[0], value: 'NaN' }] })).toThrow();
        expect(() => parseFundamentalAutomaticPreparation({ ...source, assumptions_evidence: [{ ...source.assumptions_evidence[0], value: 0.08 }] })).toThrow();
    });
    it('rejects unknown projections, absent service results and flattened numerical fallbacks', () => {
        expect(() => parseFundamentalServiceArtifact({ projection_type: 'unexpected' })).toThrow();
        expect(() => parseFundamentalServiceArtifact({ ...valuationReport(), service_result: undefined })).toThrow();
        expect(() => parseFundamentalServiceArtifact({ ...valuationReport(), intrinsic_value: 123 })).toThrow();
    });
});
