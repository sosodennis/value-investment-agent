import { describe, expect, it } from 'vitest';
import { parseFundamentalServiceArtifact } from '@/types/agents/fundamental-service-facts';
import { buildFundamentalEvidenceInventory, fundamentalReportSourceKey, projectFundamentalReport } from './fundamental-report-model';
import { baseDigest, baseHash, calculation, canonicalFact, capitalBridge, conditionalQuantileBasis, factsOnlyReport, identity, preparation, preparationOutcome, reference, rootDigest, rootHash, snapshotDigest, sourceHash, timestamp, uncertaintyReport, valuationReport } from './fundamental-report.test-fixtures';
import type { components } from '@/types/generated/api-contract';

function project(artifact: unknown) {
    return projectFundamentalReport({ artifact: parseFundamentalServiceArtifact(artifact), reference, threadId: 'thread-1', ticker: 'EXAMPLE' });
}

describe('Fundamental report projection', () => {
    it('projects conditional EV and withholds equity and per-share output', () => {
        const evidence = {
            source_refs: ['market-source'], source_ids: ['market-source'], source_uris: ['https://market.example/rate'],
            source_versions: ['market-v1'], terms_references: ['terms-v1'], as_of: timestamp,
            available_at: timestamp, captured_at: timestamp, expression: null, inputs: [], description: 'Dated approved policy input',
        };
        const fields = ['risk_free_rate', 'beta', 'equity_risk_premium', 'pre_tax_cost_of_debt', 'debt_weight', 'equity_weight', 'terminal_growth'];
        const marketPolicy = Object.fromEntries([
            ['policy_version', 'policy-v1'], ['capital_weight_basis', 'approved_policy'],
            ...fields.map((field) => [field, '0.04']), ['evidence', Object.fromEntries(fields.map((field) => [field, evidence]))],
            ['evidence_methods', Object.fromEntries(fields.map((field) => [field, 'approved_policy']))],
        ]);
        const report = project({
            projection_type: 'conditional_enterprise_value', contract_version: 'fundamental.v1',
            output_digest: sourceHash, snapshot_id: 'snapshot-1', snapshot_manifest_digest: snapshotDigest,
            identity_binding_snapshot_id: 'snapshot-1', identity_binding_snapshot_manifest_digest: rootDigest,
            data_release_manifest_digest: null, model_id: 'fcff_dcf', model_version: 'fcff_dcf-v2',
            policy_id: 'policy-1', policy_version: 'policy-v1', mapping_version: 'mapping-v1',
            identity, valuation_timestamp: timestamp, source_facts: [canonicalFact()],
            quality_status: 'provisional', issue_codes: [],
            service_result: { output_digest: sourceHash, report: {
                protocol: 'conditional-enterprise-research-report-v1', scope: 'conditional_enterprise_value_only',
                snapshot_manifest_digest: snapshotDigest, input_digest: rootDigest, model_spec_digest: sourceHash,
                identity, valuation_timestamp: timestamp, identity_binding_snapshot_id: 'snapshot-1', identity_binding_snapshot_manifest_digest: rootDigest, source_facts: [canonicalFact()],
                supported_history_threshold: null, unestablished_claims: [
                    'market_policy_authority', 'mapping_or_release_authentication', 'model_suitability',
                    'capital_claim_completeness', 'complete_award_inventory', 'quote_entitlement',
                    'common_equity_value', 'per_share_value', 'validated_history_threshold',
                ],
                operating_forecast: { snapshot_id: 'snapshot-1', data_release_manifest_digest: null, model_id: 'fcff_dcf', model_version: 'fcff_dcf-v2', policy_id: 'policy-1', policy_version: 'policy-v1', mapping_version: 'mapping-v1', selected_fact_ids: ['revenue-1'] },
                results: [{ scenario: { scenario_id: 'baseline', market_policy: marketPolicy, rationale: 'Dated scenario assumptions retained for review.', evidence_digests: [sourceHash] }, status: 'provisional_conditional_enterprise_value', enterprise_value: '123.45', nodes: [{ node_id: 'enterprise_value', value: '123.45', formula: 'sum discounted cash flows', inputs: ['discounted_fcff_1'], unit: 'currency', trace: evidence }], issue_codes: [] }],
            } },
        });
        if (report.kind !== 'conditional-enterprise-value') throw new Error('Expected conditional EV.');
        expect(report.currency).toBe('USD');
        expect(report.valuationTimestamp).toBe(timestamp);
        expect(report.identityBindingSnapshotId).toBe('snapshot-1');
        expect(report.scenarioValues[0]).toMatchObject({ scenarioId: 'baseline', enterpriseValue: { raw: '123.45' } });
        expect(report.scenarioValues[0]?.nodes[0]?.sourceRefs).toContain('market-source');
        expect(report.facts[0]?.id).toBe('revenue-1');
        expect(report.limitations).toContain('per_share_value');
    });
    it('projects each capital role to its retained source and shows complete totals only for an eligible bound result', () => {
        const report = project(valuationReport());
        if (report.kind !== 'valuation') throw new Error('Expected valuation.');
        const bridge = report.preparationSummary?.capitalBridge;
        expect(bridge).toMatchObject({ status: 'complete', valuationEligibility: 'eligible', boundToCalculation: true, displayEquity: true, displayPerShare: true, displayAsComplete: true });
        expect(bridge?.rows[0]?.evidence).toMatchObject({
            title: 'Capital bridge · cash_and_equivalents', value: '100', unit: 'USD', currency: 'USD',
            assumptionId: 'assumptions.capital_bridge.cash', transformId: 'cash-selection-v1',
            bridgeEvidenceDigest: rootDigest, inputDigest: baseDigest,
        });
        expect(bridge?.rows[0]?.witnesses[0]).toMatchObject({
            sourceId: 'accession-1', accessionNumber: 'accession-1', sourceHash: 'f'.repeat(64),
            period: 'Instant · 2026-11-23', unit: 'USD', availableAt: '2026-11-23T00:00:00Z',
            availabilityCutoff: '2026-11-23T00:00:00Z', mappingDecisionId: 'map-1', sourceVersion: 'sec-resource-v1',
        });
        expect(buildFundamentalEvidenceInventory(report).items.map((item) => item.id)).toContain(bridge?.rows[0]?.witnesses[0]?.id);
        expect(report.base.perShare?.raw).toBe('25.1234567890123456789');
    });
    it.each([
        ['eligible', 'refused', false],
        ['not_eligible', 'refused', false],
        ['not_evaluated', 'not_evaluated', false],
    ] as const)('keeps legacy %s report display behavior', (eligibility, readiness, displaysValues) => {
        const legacyBridge = { ...capitalBridge({ valuation_eligibility: eligibility }) } as Record<string, unknown>;
        delete legacyBridge.calculation_readiness;
        delete legacyBridge.calculation_limitations;
        const automatic = preparation({
            capital_bridge_evidence: legacyBridge as unknown as components['schemas']['FundamentalCapitalBridgeEvidenceV1'],
        });
        const report = project(valuationReport({ automatic_preparation: automatic }));
        if (report.kind !== 'valuation') throw new Error('Expected valuation.');
        expect(report.preparationSummary?.capitalBridge).toMatchObject({
            calculationReadiness: readiness,
            calculationLimitations: eligibility !== 'not_evaluated' ? ['CALCULATION_READINESS_UNAVAILABLE'] : [],
            displayEquity: displaysValues,
            displayPerShare: displaysValues,
        });
    });
    it('withholds a legacy eligible bridge when its preparation and result quality are provisional', () => {
        const legacyBridge = { ...capitalBridge({ valuation_eligibility: 'eligible' }) } as Record<string, unknown>;
        delete legacyBridge.calculation_readiness;
        delete legacyBridge.calculation_limitations;
        const automatic = preparation({
            quality_status: 'provisional',
            issue_codes: ['HISTORY_THRESHOLD_UNVALIDATED'],
            capital_bridge_evidence: legacyBridge as unknown as components['schemas']['FundamentalCapitalBridgeEvidenceV1'],
        });
        const result = calculation({ quality_status: 'provisional' });
        const report = project(valuationReport({ automatic_preparation: automatic, service_result: result }));
        if (report.kind !== 'valuation') throw new Error('Expected valuation.');

        expect(report.preparationSummary?.capitalBridge).toMatchObject({
            calculationReadiness: 'refused',
            calculationLimitations: ['CALCULATION_READINESS_UNAVAILABLE'],
            displayEquity: false,
            displayPerShare: false,
        });
        expect(report.base.equity).toBeNull();
        expect(report.base.perShare).toBeNull();
    });
    it.each(['not_evaluated', 'not_eligible'] as const)('withholds equity and per-share outputs when Service eligibility is %s', (eligibility) => {
        const automatic = preparation({ capital_bridge_evidence: capitalBridge({ valuation_eligibility: eligibility }) });
        const report = project(valuationReport({ automatic_preparation: automatic }));
        if (report.kind !== 'valuation') throw new Error('Expected valuation.');
        expect(report.preparationSummary?.capitalBridge).toMatchObject({
            status: 'complete', valuationEligibility: eligibility, boundToCalculation: true, displayEquity: false, displayPerShare: false, displayAsComplete: false,
        });
        expect(report.base.equity).toBeNull();
        expect(report.base.perShare).toBeNull();
        expect(report.base.nodes.find((node) => node.id === 'enterprise_value')?.value?.raw).toBe('3000000000');
        expect(report.base.nodes.find((node) => node.id === 'equity_value')?.value).toBeNull();
        expect(report.base.nodes.find((node) => node.id === 'per_share_value')?.evidence.displayValue).toBe('Withheld until eligible capital evidence is bound to this calculation');
    });
    it('shows a complete provisional estimate when only declared history limitations remain', () => {
        const bridge = capitalBridge({
            valuation_eligibility: 'not_eligible',
            calculation_readiness: 'provisional',
            calculation_limitations: ['HISTORY_THRESHOLD_UNVALIDATED'],
        });
        const automatic = preparation({
            quality_status: 'provisional',
            issue_codes: ['HISTORY_THRESHOLD_UNVALIDATED'],
            capital_bridge_evidence: bridge,
        });
        const result = calculation({ quality_status: 'provisional' });
        const report = project(valuationReport({ automatic_preparation: automatic, service_result: result }));
        if (report.kind !== 'valuation') throw new Error('Expected valuation.');
        expect(report.preparationSummary?.capitalBridge).toMatchObject({
            calculationReadiness: 'provisional',
            calculationLimitations: ['HISTORY_THRESHOLD_UNVALIDATED'],
            displayEquity: true,
            displayPerShare: true,
            displayAsComplete: true,
            displayVerified: false,
        });
        expect(report.preparationSummary?.capitalBridge?.valuationEligibility).toBe('not_eligible');
        expect(report.base.quality).toBe('provisional');
        expect(report.base.perShare?.raw).toBe('25.1234567890123456789');
    });
    describe('provisional preparation with missing issuer-wide share claims', () => {
        const role = 'issuer_wide_share_claims_inventory';
        const issue = 'ISSUER_WIDE_SHARE_CLAIMS_COVERAGE_MISSING';
        const history = ['HISTORY_THRESHOLD_UNVALIDATED', 'HISTORY_WINDOW_PARTIALLY_UNAVAILABLE'];
        const missingClaims: components['schemas']['FundamentalCapitalBridgeRoleV1'] = {
            role, movement: 'memo', status: 'missing', fact_candidates: [], issue_codes: [issue],
        };
        const bridge = capitalBridge({
            valuation_eligibility: 'not_eligible',
            calculation_readiness: 'provisional',
            calculation_limitations: [...history, issue],
            supporting_roles: [role],
            roles: [...capitalBridge().roles, missingClaims],
            supporting_status: 'missing',
            supporting_issue_codes: ['AWARD_ROLE_NOT_APPLICABLE', issue],
            supporting_missing_evidence: [role],
        });
        const automatic = (evidence = bridge) => preparation({
            quality_status: 'provisional', issue_codes: history, capital_bridge_evidence: evidence,
        });
        const outcome = {
            ...preparationOutcome('abstained'),
            quality_status: 'abstain',
            automatic_preparation: automatic(),
            issue_codes: [...history, issue],
            missing_evidence: [role],
        };

        it('reads back an abstention with its original prepared input and no execution result', () => {
            const retained = parseFundamentalServiceArtifact(JSON.parse(JSON.stringify(outcome)));
            expect(retained).toEqual(outcome);
            const report = project(retained);
            expect(report).toMatchObject({ kind: 'preparation-outcome', outcome: 'abstained', missingEvidence: [role] });
            expect(report).not.toHaveProperty('base');
            expect(() => project({ ...outcome, missing_evidence: [] })).toThrow(/valuation_status/);
        });

        it('withholds derived equity, diluted shares and per-share output in a retained valuation', () => {
            const report = project(valuationReport({
                automatic_preparation: automatic(),
                service_result: calculation({ quality_status: 'provisional' }),
            }));
            if (report.kind !== 'valuation') throw new Error('Expected valuation.');
            expect(report.preparationSummary?.capitalBridge).toMatchObject({
                boundToCalculation: true, displayEquity: false, displayPerShare: false, displayAsComplete: false,
            });
            expect(report.base.equity).toBeNull();
            expect(report.base.perShare).toBeNull();
            expect(report.base.nodes.find((node) => node.id === 'diluted_shares')?.value).toBeNull();
        });

        const otherRole = 'equity_award_inventory';
        const extraGap = {
            supporting_roles: [role, otherRole],
            roles: [...bridge.roles, { ...missingClaims, role: otherRole }],
        };
        const invalidCases = [
            ['missing limitation', { calculation_limitations: history }],
            ['limitation without a missing role', {
                supporting_roles: [], roles: capitalBridge().roles, supporting_status: 'complete',
                supporting_issue_codes: [], supporting_missing_evidence: [],
            }],
            ['second declared gap', { ...extraGap, supporting_missing_evidence: [role, otherRole] }],
            ['second unlisted gap', extraGap],
            ['conflicting role', {
                roles: [...capitalBridge().roles, { ...missingClaims, status: 'conflict' }],
                supporting_status: 'conflict',
            }],
        ] satisfies [string, Partial<typeof bridge>][];

        it.each(invalidCases)('rejects provisional evidence with %s', (_case, overrides) => {
            expect(() => project({
                ...outcome, automatic_preparation: automatic({ ...bridge, ...overrides }),
            })).toThrow(/provisional calculation readiness/);
        });
    });
    it('keeps long-tail role gaps in supporting evidence without expanding required bridge roles', () => {
        const supportingRole: components['schemas']['FundamentalCapitalBridgeRoleV1'] = {
            role: 'other_share_classes', calculation_path: 'assumptions.capital_bridge.diluted_shares', movement: 'denominator', status: 'missing',
            fact_candidates: [], assumption: null, issue_codes: ['OTHER_SHARE_CLASS_EVIDENCE_MISSING'],
        };
        const bridge = capitalBridge({
            status: 'complete', valuation_eligibility: 'not_eligible',
            calculation_readiness: 'refused', calculation_limitations: ['CAPITAL_BRIDGE_INCOMPLETE'],
            required_roles: ['cash_and_equivalents'], supporting_roles: ['other_share_classes'],
            roles: [...capitalBridge().roles, supportingRole], supporting_status: 'missing',
            supporting_issue_codes: ['OTHER_SHARE_CLASS_EVIDENCE_MISSING'], supporting_missing_evidence: ['other_share_classes'],
        });
        const report = project(valuationReport({ automatic_preparation: preparation({ capital_bridge_evidence: bridge }) }));
        if (report.kind !== 'valuation') throw new Error('Expected valuation.');
        expect(report.preparationSummary?.capitalBridge).toMatchObject({
            status: 'complete', supportingStatus: 'missing',
            supportingMissingEvidence: ['other_share_classes'], displayAsComplete: false,
        });
        expect(report.preparationSummary?.capitalBridge?.rows.find((row) => row.role === 'other_share_classes')?.requiredForOutput).toBe(false);
        expect(report.base.equity).toBeNull();
        expect(report.base.perShare).toBeNull();
    });
    it('links the enterprise base-revenue node through its assumption to the exact source fact', () => {
        const automatic = preparation({
            assumptions_evidence: [
                ...preparation().assumptions_evidence,
                {
                    path: 'assumptions.forecast.base_revenue', value: '1000000.00000000000001',
                    method: 'derived', formula: 'latest annual revenue fact', fact_ids: ['revenue-1'],
                    source_refs: [sourceHash], policy_version: 'policy-v1', as_of: timestamp, editable: false,
                },
            ],
        });
        const result = calculation({
            nodes: [
                { node_id: 'base_revenue', value: '1000000.00000000000001', unit: 'USD', formula: 'historical revenue fact', inputs: ['assumptions.forecast.base_revenue'], trace: { source_refs: [], source_ids: [], source_uris: [], source_versions: [], terms_references: [], inputs: ['assumptions.forecast.base_revenue'] } },
                ...calculation().nodes,
            ],
        });
        const report = project(valuationReport({ automatic_preparation: automatic, service_result: result }));
        if (report.kind !== 'valuation') throw new Error('Expected valuation.');
        const baseRevenue = report.base.nodes.find((node) => node.id === 'base_revenue');
        const assumption = report.preparationSummary?.assumptions.find((item) => item.path === 'assumptions.forecast.base_revenue');
        expect(baseRevenue?.evidence.evidenceLinks?.map((link) => link.label)).toEqual(['assumptions.forecast.base_revenue']);
        expect(assumption?.evidence.evidenceLinks?.map((link) => link.label)).toEqual(['revenue-1']);
        expect(buildFundamentalEvidenceInventory(report).items.map((item) => item.id)).toContain(assumption?.evidence.evidenceLinks?.[0]?.id);
    });
    it('keeps bridge values unavailable when the Service evidence belongs to another calculation input', () => {
        const automatic = preparation({ capital_bridge_evidence: capitalBridge({ input_digest: rootDigest }) });
        const report = project(valuationReport({ automatic_preparation: automatic }));
        if (report.kind !== 'valuation') throw new Error('Expected valuation.');
        expect(report.preparationSummary?.capitalBridge).toMatchObject({ boundToCalculation: false, displayEquity: false, displayPerShare: false });
    });
    it('withholds full output when the release identity is absent or share units disagree', () => {
        const withoutRelease = valuationReport();
        const bound = withoutRelease.facts;
        const noReleaseFacts = { ...bound, data_release_manifest_digest: null };
        const noRelease = project(valuationReport({
            facts: noReleaseFacts,
            hashes: { ...withoutRelease.hashes, data_release_manifest_digest: null },
        }));
        if (noRelease.kind !== 'valuation') throw new Error('Expected valuation.');
        expect(noRelease.preparationSummary?.capitalBridge).toMatchObject({ boundToCalculation: false, displayAsComplete: false });

        const mismatchedUnits = calculation();
        mismatchedUnits.nodes = mismatchedUnits.nodes.map((node) => node.node_id === 'diluted_shares' ? { ...node, unit: 'USD' } : node);
        const wrongUnit = project(valuationReport({ service_result: mismatchedUnits }));
        if (wrongUnit.kind !== 'valuation') throw new Error('Expected valuation.');
        expect(wrongUnit.preparationSummary?.capitalBridge).toMatchObject({ displayEquity: true, displayPerShare: false, displayAsComplete: false });
        expect(wrongUnit.base.perShare).toBeNull();
    });
    it('links enterprise value through discount nodes to each WACC and terminal assumption', () => {
        const automatic = preparation({ capital_bridge_evidence: capitalBridge({ input_digest: rootDigest }) });
        const baseAssumption = automatic.assumptions_evidence[0];
        if (!baseAssumption) throw new Error('Expected assumption fixture.');
        const paths = [
            ['assumptions.wacc.risk_free_rate', '0.04'],
            ['assumptions.wacc.beta', '1.1'],
            ['assumptions.wacc.equity_risk_premium', '0.05'],
            ['assumptions.wacc.pre_tax_cost_of_debt', '0.05'],
            ['assumptions.wacc.tax_rate', '0.1'],
            ['assumptions.wacc.equity_weight', '0.8'],
            ['assumptions.wacc.debt_weight', '0.2'],
            ['assumptions.terminal_growth', '0.02'],
        ] as const;
        automatic.assumptions_evidence.push(...paths.map(([path, value]) => ({ ...baseAssumption, path, value })));
        const result = calculation();
        const sourceNode = result.nodes[0]!;
        const nodes = result.nodes.filter((node) => node.node_id !== 'enterprise_value');
        result.nodes = [
            ...nodes,
            { ...sourceNode, node_id: 'cost_of_equity', value: '0.095', unit: 'rate', formula: 'risk_free_rate + beta * equity_risk_premium', inputs: ['assumptions.wacc.risk_free_rate', 'assumptions.wacc.beta', 'assumptions.wacc.equity_risk_premium'] },
            { ...sourceNode, node_id: 'after_tax_debt', value: '0.045', unit: 'rate', formula: 'pre_tax_cost_of_debt * (1 - tax_rate)', inputs: ['assumptions.wacc.pre_tax_cost_of_debt', 'assumptions.wacc.tax_rate'] },
            { ...sourceNode, node_id: 'wacc', value: '0.085', unit: 'rate', formula: 'equity_weight * cost_of_equity + debt_weight * after_tax_debt', inputs: ['cost_of_equity', 'after_tax_debt', 'assumptions.wacc.equity_weight', 'assumptions.wacc.debt_weight'] },
            { ...sourceNode, node_id: 'fcff_1', value: '1000000000', unit: 'currency', formula: 'service FCFF', inputs: ['assumptions.forecast.operating_margin[0]'] },
            { ...sourceNode, node_id: 'terminal_value', value: '2000000000', unit: 'currency', formula: 'last_fcff * (1 + terminal_growth) / (wacc - terminal_growth)', inputs: ['fcff_1', 'assumptions.terminal_growth', 'wacc'] },
            { ...sourceNode, node_id: 'discounted_fcff_1', value: '1000000000', unit: 'currency', formula: 'fcff / (1 + wacc)^period', inputs: ['fcff_1', 'wacc'] },
            { ...sourceNode, node_id: 'discounted_terminal_value', value: '2000000000', unit: 'currency', formula: 'terminal_value / (1 + wacc)^forecast_periods', inputs: ['terminal_value', 'wacc'] },
            { ...sourceNode, node_id: 'enterprise_value', value: '3000000000', unit: 'currency', formula: 'sum(discounted_fcff) + discounted_terminal_value', inputs: ['discounted_fcff_1', 'discounted_terminal_value'] },
        ];
        const report = project(valuationReport({ automatic_preparation: automatic, service_result: result }));
        if (report.kind !== 'valuation') throw new Error('Expected valuation.');
        const inventory = buildFundamentalEvidenceInventory(report).items;
        const byId = new Map(inventory.map((item) => [item.id, item]));
        const enterprise = report.base.nodes.find((node) => node.id === 'enterprise_value');
        expect(enterprise?.evidence.evidenceLinks?.map((link) => link.label)).toEqual(['discounted_fcff_1', 'discounted_terminal_value']);
        const terminal = report.base.nodes.find((node) => node.id === 'terminal_value');
        expect(terminal?.evidence.evidenceLinks?.map((link) => link.label)).toContain('assumptions.terminal_growth');
        const cost = report.base.nodes.find((node) => node.id === 'cost_of_equity');
        const sourceLinks = cost?.evidence.evidenceLinks ?? [];
        expect(sourceLinks.map((link) => link.label)).toEqual(paths.slice(0, 3).map(([path]) => path));
        expect(sourceLinks.every((link) => byId.has(link.id))).toBe(true);
        const dilutedShares = report.base.nodes.find((node) => node.id === 'diluted_shares');
        expect(dilutedShares?.evidence.sourceIds).not.toContain('revenue-1');
        expect(dilutedShares?.evidence.sourceHashes).not.toContain(sourceHash);
        expect(enterprise?.evidence).toMatchObject({
            policyId: 'policy-1', policyDigest: snapshotDigest, dataReleaseManifestDigest: sourceHash,
            sourceSelectionPolicy: 'pit-v1', availabilityCutoff: timestamp,
        });
    });
    it('retains typed missing values and the metadata needed to assess historical comparability', () => {
        const source = factsOnlyReport();
        source.facts.facts = [canonicalFact({ value: { status: 'not_applicable', reason: 'No inventory for this issuer.' }, filing_version: 'original', accession_number: 'accession-1' })];
        const fact = project(source).facts[0];
        expect(fact?.normalizedField).toBe('revenue');
        expect(fact?.value).toEqual({ kind: 'unavailable', status: 'not_applicable', reason: 'No inventory for this issuer.' });
        expect(fact?.evidence.displayValue).toBe('Not applicable · No inventory for this issuer.');
        expect(fact?.context).toMatchObject({ issuerId: 'issuer-1', entityScope: 'issuer-1', consolidationScope: 'consolidated', periodType: 'duration', start: '2025-01-01', end: '2025-12-31', unitQname: 'iso4217:USD', accession: 'accession-1', filingVersion: 'original' });
    });

    it('marks only the service contract aliases while retaining equal canonical quantiles and all evidence', () => {
        const quantiles = { p05: '20', p50: '20', p95: '20', lower: '20', median: '20', upper: '20' };
        const report = project(uncertaintyReport({ quantiles, quantile_basis: conditionalQuantileBasis }));
        if (report.kind !== 'valuation' || report.uncertainty.kind !== 'provided') throw new Error('Expected uncertainty.');
        expect(report.uncertainty.quantiles.filter((item) => item.aliasOf === null).map((item) => item.label)).toEqual(['p05', 'p50', 'p95']);
        expect(buildFundamentalEvidenceInventory(report).items.filter((item) => item.title.startsWith('Model quantile'))).toHaveLength(6);
        const unbound = project(uncertaintyReport({ quantiles }));
        if (unbound.kind !== 'valuation' || unbound.uncertainty.kind !== 'provided') throw new Error('Expected uncertainty.');
        expect(unbound.uncertainty.quantiles.every((item) => item.aliasOf === null)).toBe(true);
    });

    it('binds result actions to their own base or scenario calculation and keeps manual origin', () => {
        const source = uncertaintyReport({ scenario_results: [calculation({ input_digest: rootDigest, result_hash: rootHash })] });
        const automatic = source.automatic_preparation;
        if (!automatic) throw new Error('Expected automatic preparation.');
        const original = automatic.assumptions_evidence[0];
        if (!original) throw new Error('Expected assumption.');
        automatic.assumptions_evidence = [{ ...original, method: 'manual', manual_provenance: { author: 'user-1', automatic_preparation_digest: baseDigest, modified_at: original.as_of, reason: 'Retained origin.' } }];
        source.automatic_preparation = automatic;
        const report = project(source);
        if (report.kind !== 'valuation' || report.uncertainty.kind !== 'provided') throw new Error('Expected valuation.');
        expect(report.base.perShare?.evidence).toMatchObject({ value: '25.1234567890123456789', displayValue: 'USD 25.12 / share', inputDigest: baseDigest, resultHash: baseHash });
        expect(report.base.nodes.every((node) => node.evidence.category === 'node')).toBe(true);
        expect(report.facts.every((fact) => fact.evidence.category === 'fact')).toBe(true);
        expect(report.preparationSummary?.assumptions[0]?.evidence.category).toBe('assumption');
        expect(report.uncertainty.scenarios[0]?.nodes.every((node) => node.evidence.category === 'scenario')).toBe(true);
        expect(report.uncertainty.scenarios[0]?.perShare?.raw).toBe('25.1234567890123456789');
        expect(report.uncertainty.scenarios[0]?.nodes.find((node) => node.id === 'per_share_value')?.evidence.displayValue).toBe('USD 25.12 / share');
        expect(report.base.perShare?.evidence.id).not.toBe(report.uncertainty.scenarios[0]?.perShare?.evidence.id);
        expect(report.preparationSummary?.assumptions[0]?.originalPreparationDigest).toBe(baseDigest);
    });
    it('preserves service conditional quantile provenance and rejects changes to its sampled paths', () => {
        const source = uncertaintyReport({ quantile_basis: conditionalQuantileBasis });
        const report = project(source);
        if (report.kind !== 'valuation' || report.uncertainty.kind !== 'provided') throw new Error('Expected uncertainty.');
        expect(report.uncertainty.quantileBasis).toEqual(conditionalQuantileBasis);
        expect(() => project({ ...source, service_result: { ...source.service_result, quantile_basis: { ...conditionalQuantileBasis, sampled_paths: [] } } })).toThrow();
    });
    it('keeps deterministic base, median, root/base bindings and identities independent', () => {
        const report = project(uncertaintyReport());
        if (report.kind !== 'valuation' || report.uncertainty.kind !== 'provided') throw new Error('Expected valuation.');
        expect(report.identity).toMatchObject({ threadId: 'thread-1', runId: 'run-1', artifactId: 'report-1' });
        expect(report.reportBinding).toEqual({ inputDigest: rootDigest, resultHash: rootHash });
        expect(report.base.binding).toEqual({ inputDigest: baseDigest, resultHash: baseHash });
        expect(report.base.equity?.basis).toBe('equity-total');
        expect(report.base.perShare?.raw).toBe('25.1234567890123456789');
        expect(report.uncertainty.quantiles.find((item) => item.label === 'p50')?.value.raw).toBe('26.1234567890123456789');
        expect(report.uncertainty.evidenceReferences[0]?.artifact_type).toBe('uncertainty_evidence');
        expect(report.base.evidenceReferences[0]?.artifact_type).toBe('calculation_evidence');
        expect(report.uncertainty.seed).toBe('0');
        expect(report.facts[0]?.value).toEqual({ kind: 'number', raw: '1000000.00000000000001', semantic: { kind: 'money', currency: 'USD' } });
        expect(report.facts[0]?.evidence.displayValue).toBe('USD 1.00M');
        expect(report.facts[0]?.scale).toBe(6);
        expect(report.facts[0]?.dimensions).toEqual([{ name: 'SegmentAxis', member: 'CloudMember' }]);
    });
    it('binds bridge display through the uncertainty envelope to its base and scenarios', () => {
        const automatic = preparation({ capital_bridge_evidence: capitalBridge({ input_digest: rootDigest }) });
        const serviceResult = uncertaintyReport({
            base: calculation({ input_digest: baseDigest }),
            scenario_results: [calculation({ input_digest: baseDigest, result_hash: 'b'.repeat(64) })],
        });
        serviceResult.automatic_preparation = automatic;

        const report = project(serviceResult);
        if (report.kind !== 'valuation' || report.uncertainty.kind !== 'provided') throw new Error('Expected valuation.');

        expect(report.preparationSummary?.capitalBridge).toMatchObject({
            inputDigest: rootDigest,
            boundToCalculation: true,
            displayEquity: true,
            displayPerShare: true,
        });
        expect(report.reportBinding.inputDigest).toBe(rootDigest);
        expect(report.base.binding.inputDigest).toBe(baseDigest);
        expect(report.base.perShare?.raw).toBe('25.1234567890123456789');
        expect(report.uncertainty.scenarios[0]?.perShare?.raw).toBe('25.1234567890123456789');
    });
    it.each(['0', '-0.25', '1e400'])('retains exact amount %s even when plotting is unavailable', (raw) => {
        const report = project(valuationReport({ service_result: calculation({ intrinsic_value: raw, per_share_value: null }) }));
        if (report.kind !== 'valuation') throw new Error('Expected valuation.');
        expect(report.base.equity?.raw).toBe(raw);
        expect(report.base.equity?.coordinate).toBe(raw === '1e400' ? null : Number(raw));
        expect(report.base.perShare).toBeNull();
    });
    it.each(['9007199254740993', '-18446744073709551615'])('keeps the exact seed %s through parsing and projection', (seed) => {
        const report = project(uncertaintyReport({ seed }));
        if (report.kind !== 'valuation' || report.uncertainty.kind !== 'provided') throw new Error('Expected uncertainty.');
        expect(report.uncertainty.seed).toBe(seed);
    });
    it('identifies zero-sample results as scenarios rather than Monte Carlo', () => {
        const report = project(uncertaintyReport({ requested_samples: 0, valid_samples: 0, invalid_samples: 0, quantiles: {} }));
        if (report.kind !== 'valuation' || report.uncertainty.kind !== 'provided') throw new Error('Expected uncertainty.');
        expect(report.uncertainty.mode).toBe('scenarios');
        expect(report.uncertainty.quantiles).toEqual([]);
        expect(report.base.perShare?.raw).toBe('25.1234567890123456789');
    });
    it('keeps a valid base visible when uncertainty abstains and supplies partial quantiles', () => {
        const report = project(uncertaintyReport({ status: 'abstain', quantiles: { p05: '10.123' }, valid_samples: 1, invalid_samples: 99 }));
        if (report.kind !== 'valuation' || report.uncertainty.kind !== 'provided') throw new Error('Expected uncertainty.');
        expect(report.quality).toBe('abstain');
        expect(report.base.status).toBe('completed');
        expect(report.base.perShare?.raw).toBe('25.1234567890123456789');
        expect(report.uncertainty.quantiles.map((item) => item.label)).toEqual(['p05']);
        expect(report.uncertainty.sensitivity[0]?.values.map((value) => value.raw)).toEqual(['24.1234567890123', '25.9876543210123']);
    });
    it('distinguishes facts-only and preparation refusals from execution', () => {
        expect(project(factsOnlyReport()).kind).toBe('facts-only');
        const report = project(preparationOutcome());
        expect(report).toMatchObject({ kind: 'preparation-outcome', outcome: 'requires_input', reason: 'Share count evidence is unavailable.', missingEvidence: ['shares_outstanding'] });
        expect(report).not.toHaveProperty('base');
    });
    it('builds one inventory with distinct automatic/manual and base/scenario evidence scopes', () => {
        const source = uncertaintyReport({ scenario_results: [calculation(), calculation()] });
        const automatic = source.automatic_preparation;
        if (!automatic) throw new Error('Expected automatic preparation.');
        const assumption = automatic.assumptions_evidence[0];
        if (!assumption) throw new Error('Expected assumption fixture.');
        automatic.assumptions_evidence.push({ ...assumption, method: 'manual', value: '0.09', manual_provenance: {
            author: 'user-1', automatic_preparation_digest: automatic.preparation_digest, modified_at: assumption.as_of, reason: 'Updated expectation.',
            forward_reference: { claim_id: 'claim-1', source_url: 'https://source.example/outlook', source_content_hash: rootHash, citation: 'The exact retained passage used for this revision.', license_reference: 'issuer-terms-v1' },
        } });
        source.automatic_preparation = automatic;
        const report = project(source);
        const inventory = buildFundamentalEvidenceInventory(report);
        expect(inventory.sourceKey).toBe(fundamentalReportSourceKey({ threadId: 'thread-1', reference }));
        expect(new Set(inventory.items.map((item) => item.id)).size).toBe(inventory.items.length);
        expect(inventory.items.filter((item) => item.title.startsWith('Assumption'))).toHaveLength(2);
        expect(inventory.items.find((item) => item.author === 'user-1')).toMatchObject({ source: 'https://source.example/outlook', sourceHash: rootHash, citation: 'The exact retained passage used for this revision.', licenseReference: 'issuer-terms-v1', rationale: 'Updated expectation.' });
        expect(inventory.items.filter((item) => item.title.startsWith('Calculation'))).toHaveLength(12);
        expect(inventory.items.find((item) => item.title === 'Calculation · equity_value')).toMatchObject({
            inputs: ['enterprise_value', 'assumptions.capital_bridge.cash', 'assumptions.capital_bridge.non_operating_assets', 'assumptions.capital_bridge.debt', 'assumptions.capital_bridge.lease_liabilities', 'assumptions.capital_bridge.preferred_stock', 'assumptions.capital_bridge.non_controlling_interest'], source: '', inputDigest: baseDigest, resultHash: baseHash,
        });
        expect(inventory.items.find((item) => item.title === 'Model quantile · p50')).toMatchObject({ value: '26.1234567890123456789', inputDigest: rootDigest, resultHash: rootHash });
        expect(inventory.items.every((item) => item.threadId === 'thread-1' && item.runId === 'run-1' && item.artifactId === 'report-1')).toBe(true);
        if (report.kind !== 'valuation') throw new Error('Expected valuation.');
        expect(report.preparationSummary?.assumptions[1]).toMatchObject({ editable: true, method: 'manual', isManual: true });
    });
    it('never reuses fact selection keys across thread or run identities', () => {
        const artifact = parseFundamentalServiceArtifact(factsOnlyReport());
        const first = project(artifact);
        const next = projectFundamentalReport({ artifact, reference: { ...reference, download_url: '/api/v1/artifacts/report-1?run_id=run-2' }, threadId: 'thread-2', ticker: 'EXAMPLE' });
        expect(first.facts[0]?.evidence.id).not.toBe(next.facts[0]?.evidence.id);
    });
    it.each([
        { input: { assumptions: { terminal_growth: '0.025' } }, label: 'Applied manual assumption' },
        { input: { assumptions: { terminal_growth: '0.0250' } }, label: 'Manual assumption · application unconfirmed' },
        { input: { assumptions: { terminal_growth: 0.025 } }, label: 'Manual assumption · application unconfirmed' },
        { input: {}, label: 'Manual assumption · application unconfirmed' },
    ])('confirms each terminal-growth manual value against exact preparation input $input', ({ input, label }) => {
        const automatic = preparation({ input });
        const original = automatic.assumptions_evidence[0];
        if (!original) throw new Error('Expected assumption fixture.');
        automatic.assumptions_evidence = [
            { ...original, path: 'assumptions.terminal_growth', value: '0.0492' },
            { ...original, path: 'assumptions.terminal_growth', method: 'manual', value: '0.025', manual_provenance: { author: 'user-1', automatic_preparation_digest: automatic.preparation_digest, modified_at: original.as_of, reason: 'Updated outlook.' } },
        ];
        const report = project(valuationReport({ automatic_preparation: automatic }));
        if (report.kind !== 'valuation') throw new Error('Expected valuation.');
        const rows = report.preparationSummary?.assumptions;
        expect(rows?.map((item) => [item.value.raw, item.revisionLabel])).toEqual([
            ['0.0492', 'Original retained assumption'], ['0.025', label],
        ]);
        expect(rows?.[0]?.evidence.title).toBe('Original retained assumption · assumptions.terminal_growth');
        expect(rows?.[1]?.evidence.title).toBe(`${label} · assumptions.terminal_growth`);
        expect(rows?.map((item) => JSON.parse(item.evidence.id).slice(-2))).toEqual([
            ['assumption', 'assumptions.terminal_growth:0'], ['assumption', 'assumptions.terminal_growth:1'],
        ]);
    });
    it('confirms matching manual evidence independently of order and leaves other paths unchanged', () => {
        const automatic = preparation({ input: { assumptions: { terminal_growth: '0.025' } } });
        const original = automatic.assumptions_evidence[0];
        if (!original) throw new Error('Expected assumption fixture.');
        const manual = { ...original, path: 'assumptions.terminal_growth', method: 'manual', manual_provenance: { author: 'user-1', automatic_preparation_digest: automatic.preparation_digest, modified_at: original.as_of, reason: 'Updated outlook.' } } satisfies typeof original;
        automatic.assumptions_evidence = [original, { ...original, path: 'assumptions.terminal_growth' }, { ...manual, value: '0.025' }, { ...manual, value: '0.03' }];
        const report = project(valuationReport({ automatic_preparation: automatic }));
        if (report.kind !== 'valuation') throw new Error('Expected valuation.');
        expect(report.preparationSummary?.assumptions.map((item) => item.revisionLabel)).toEqual([
            null, 'Original retained assumption', 'Applied manual assumption', 'Manual assumption · application unconfirmed',
        ]);
        expect(report.preparationSummary?.assumptions[0]?.evidence.title).toBe('Assumption · assumptions.wacc');
    });
    it('leaves an original terminal-growth assumption unchanged when no manual evidence exists', () => {
        const automatic = preparation();
        automatic.assumptions_evidence = automatic.assumptions_evidence.map((item) => ({ ...item, path: 'assumptions.terminal_growth' }));
        const report = project(valuationReport({ automatic_preparation: automatic }));
        if (report.kind !== 'valuation') throw new Error('Expected valuation.');
        expect(report.preparationSummary?.assumptions[0]).toMatchObject({ revisionLabel: null, evidence: { title: 'Assumption · assumptions.terminal_growth' } });
    });
    it('keeps manual application unconfirmed when a preparation outcome has no input', () => {
        const source = preparationOutcome();
        const automatic = source.automatic_preparation;
        const original = automatic.assumptions_evidence[0];
        if (!original) throw new Error('Expected assumption fixture.');
        automatic.assumptions_evidence = [{ ...original, path: 'assumptions.terminal_growth', method: 'manual', value: '0.025', manual_provenance: { author: 'user-1', automatic_preparation_digest: automatic.preparation_digest, modified_at: original.as_of, reason: 'Updated outlook.' } }];
        const report = project(source);
        if (report.kind !== 'preparation-outcome') throw new Error('Expected preparation outcome.');
        expect(report.preparationSummary.assumptions[0]?.revisionLabel).toBe('Manual assumption · application unconfirmed');
    });
});
