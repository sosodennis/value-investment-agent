import type { components } from '@/types/generated/api-contract';
import type { ArtifactReference } from '@/types/agents';
import { isRecord } from '@/types/preview';
import { isFundamentalDecimalText, isRevisedFundamentalPreparation, parseConditionalShareScenario, parseConditionalShareScenarioAbstention, parseEnterpriseSensitivityGrid, type FundamentalServiceArtifact } from '@/types/agents/fundamental-service-facts';
import { getArtifactRunId } from '@/features/artifacts/api';
import type { EvidenceSelection } from '../../workspace-evidence-inspector';
import { assumptionNumberSemantic, factNumberSemantic, formatReportDatum, formatReportNumber, nodeNumberSemantic, type NumberSemantic, type ReportDatum } from './fundamental-number-format';

type Contracts = components['schemas'];
type Calculation = Contracts['FundamentalCalculationResultV1'];
type Fact = Contracts['FundamentalCanonicalFactV1'];
type CapitalBridgeEvidence = Contracts['FundamentalCapitalBridgeEvidenceV1'];
type CapitalBridgeRoleEvidence = Contracts['FundamentalCapitalBridgeRoleV1'];
type CapitalBridgeSourceWitness = Contracts['FundamentalBridgeSourceWitnessV1'];
const MATERIAL_SUPPORTING_CAPITAL_ROLES = new Set([
    'convertible_instruments',
    'other_share_classes',
    'equity_award_quantity',
    'equity_award_unrecognized_compensation',
    'equity_award_exercise_price',
    'equity_award_inventory',
    'issuer_wide_share_claims_inventory',
    'valuation_date_common_share_quote',
]);
type Quality = Calculation['quality_status'];
type Binding = { inputDigest: string; resultHash: string };
type AssumptionRevisionLabel = 'Original retained assumption' | 'Applied manual assumption' | 'Manual assumption · application unconfirmed';

export type ExactNumber = { raw: string; coordinate: number | null };
export type ExactAmount = ExactNumber & { currency: string; basis: 'equity-total' | 'per-share'; evidence: EvidenceSelection };
export type FundamentalReportIdentity = {
    threadId: string | null;
    runId: string | null;
    artifactId: string | null;
    artifactUrl: string | null;
    preparationDigest: string | null;
};
export type FundamentalFactModel = {
    id: string;
    normalizedField: string;
    label: string;
    value: ReportDatum;
    period: string;
    context: {
        issuerId: string; securityId: string | null; securityScope: string | null; entityScope: string; consolidationScope: string;
        periodType: 'instant' | 'duration'; start: string | null; end: string;
        unitQname: string; measure: string; conceptQname: string;
        accession: string | null; filingVersion: string | null; isAmendment: boolean;
        amendsAccession: string | null; supersedesAccession: string | null;
        amendmentScope: 'valuation_relevant' | 'unrelated' | 'unknown' | null;
    };
    unit: string;
    scale: number;
    currency: string | null;
    dimensions: { name: string; member: string }[];
    quality: Quality;
    issueCodes: string[];
    evidence: EvidenceSelection;
};
type CalculationModel = {
    forecastTimeline: { kind: 'ordinal' } | { kind: 'dated'; timeline: Contracts['FundamentalForecastTimelineV1'] };
    assumptionsJson: string;
    binding: Binding;
    status: Calculation['calculation_status'];
    quality: Quality;
    equity: ExactAmount | null;
    perShare: ExactAmount | null;
    evaluatedAt: string;
    valuationDate: string;
    issueCodes: string[];
    missingEvidence: string[];
    nodes: { id: string; value: ExactNumber | null; semantic: NumberSemantic; unit: string; formula: string; inputs: string[]; evidence: EvidenceSelection }[];
    evidenceReferences: Contracts['FundamentalServiceEvidenceReferenceV1'][];
};
export type CapitalBridgeRowModel = {
    role: string;
    calculationPath: string | null;
    requiredForOutput: boolean;
    movement: CapitalBridgeRoleEvidence['movement'];
    status: CapitalBridgeRoleEvidence['status'];
    value: ExactNumber | null;
    unit: string | null;
    currency: string | null;
    issueCodes: string[];
    evidence: EvidenceSelection;
    witnesses: EvidenceSelection[];
};
export type CapitalBridgeModel = {
    status: CapitalBridgeEvidence['status'];
    supportingStatus: CapitalBridgeEvidence['supporting_status'];
    valuationEligibility: CapitalBridgeEvidence['valuation_eligibility'];
    calculationReadiness: CapitalBridgeEvidence['calculation_readiness'];
    calculationLimitations: string[];
    issuerId: string;
    securityId: string;
    modelId: string;
    modelVersion: string;
    profileId: string;
    profileDigest: string;
    preparationProfileId: string;
    preparationProfileDigest: string;
    snapshotId: string;
    snapshotDigest: string;
    releaseDigest: string;
    valuationTimestamp: string;
    evidenceDigest: string;
    inputDigest: string | null;
    boundToCalculation: boolean;
    displayEquity: boolean;
    displayPerShare: boolean;
    displayAsComplete: boolean;
    displayVerified: boolean;
    issueCodes: string[];
    missingEvidence: string[];
    supportingRoles: string[];
    supportingIssueCodes: string[];
    supportingMissingEvidence: string[];
    rows: CapitalBridgeRowModel[];
};
export type CapitalCompleteness =
    | { kind: 'not-supplied' }
    | { kind: 'provided'; completeClaims: boolean | null; completeAwards: boolean | null; unknowns: string[]; limitations: string[] };

export type PreparationSummary = {
    digest: string;
    canApplyResearch: boolean;
    capitalCompleteness: CapitalCompleteness;
    capitalBridge: CapitalBridgeModel | null;
    shareClaimsScenarioPolicy: {
        policyId: string;
        policyVersion: string;
        policyDigest: string;
        interpretation: string;
        basicShareCount: ExactNumber;
        assumedIncrementalAwardShares: ExactNumber;
        assumedOtherShareClassShares: ExactNumber;
        scenarioShareCount: ExactNumber;
        otherShareClassSourceDigests: string[];
        awardEvidenceDigest: string | null;
        incrementalShareSensitivity: ExactNumber[];
        factId: string;
        sourceId: string;
        sourceHash: string;
        sourceUri: string;
        measurementDate: string;
    } | null;
    status: Contracts['FundamentalValuationPreparationResultV1']['status'];
    modelId: Contracts['FundamentalValuationPreparationResultV1']['model_id'];
    modelVersion: string;
    policyId: string;
    policyVersion: string;
    quality: Quality;
    isRevised: boolean;
    issueCodes: string[];
    missingEvidence: string[];
    companyFactsRoleEvidence: Contracts['FundamentalCompanyFactsRoleEvidenceV1'] | null;
    basePreparationDigest: string | null;
    assumptions: { path: string; value: ExactNumber; semantic: NumberSemantic; method: string; editable: boolean; isManual: boolean; originalPreparationDigest: string | null; revisionLabel: AssumptionRevisionLabel | null; formula: string; evidence: EvidenceSelection }[];
    historicalMetrics: { id: string; year: number; value: ExactNumber; semantic: NumberSemantic; evidence: EvidenceSelection; unit: string; periodEnd: string; formula: string; factIds: string[] }[];
};
type UncertaintyModel = {
    kind: 'provided';
    mode: 'sampled' | 'scenarios';
    binding: Binding;
    quality: Quality;
    quantiles: { label: string; aliasOf: string | null; value: ExactAmount; evidence: EvidenceSelection }[];
    quantileContract: { label: string; quantile: string }[];
    quantileBasis: Contracts['FundamentalConditionalQuantileBasisV1'] | null;
    requestedSamples: number;
    validSamples: number;
    invalidSamples: number;
    invalidReasons: { code: string; count: number }[];
    seed: string | null;
    samplerVersion: string | null;
    invalidDrawPolicy: string | null;
    convergence: { minimumValidSamples: number | null; invalidRatio: ExactNumber | null; converged: boolean | null };
    sensitivity: { path: string; values: ExactNumber[] }[];
    dominantDrivers: string[];
    scenarios: CalculationModel[];
    evidenceReferences: Contracts['FundamentalServiceEvidenceReferenceV1'][];
};
type ReportBase = {
    identity: FundamentalReportIdentity;
    company: string;
    ticker: string;
    issuerId: string | null;
    shareClass: string | null;
    currency: string | null;
    quality: Quality;
    issueCodes: string[];
    facts: FundamentalFactModel[];
};
export type FundamentalReportModel =
    | (ReportBase & {
        kind: 'valuation';
        modelId: string;
        modelVersion: string;
        calculationVersion: string;
        snapshotId: string;
        snapshotDigest: string;
        releaseDigest: string | null;
        reportBinding: Binding;
        base: CalculationModel;
        uncertainty: UncertaintyModel | { kind: 'not-requested' };
        preparationSummary: PreparationSummary | null;
    })
    | (ReportBase & { kind: 'facts-only'; snapshotId: string; valuationDate: string })
    | (ReportBase & {
        kind: 'preparation-outcome';
        outcome: 'requires_input' | 'abstained' | 'unsupported';
        reason: string | null;
        missingEvidence: string[];
        preparationSummary: PreparationSummary;
    })
    | (ReportBase & {
        kind: 'conditional-enterprise-value';
        modelId: string;
        modelVersion: string;
        identityBindingSnapshotId: string;
        identityBindingSnapshotDigest: string;
        snapshotId: string;
        snapshotDigest: string;
        releaseDigest: string | null;
        valuationTimestamp: string;
        outputDigest: string;
        capitalScenario?: ReturnType<typeof parseConditionalShareScenario>;
        enterpriseSensitivity?: ReturnType<typeof parseEnterpriseSensitivityGrid>;
        capitalScenarioAbstention?: ReturnType<typeof parseConditionalShareScenarioAbstention>;
        scenarioValues: {
            scenarioId: string;
            status: string;
            enterpriseValue: ExactNumber | null;
            issueCodes: string[];
            rationale: string;
            evidenceDigests: string[];
            marketPolicy: {
                version: string;
                capitalWeightBasis: string;
                inputs: { field: string; value: string }[];
                evidence: {
                    field: string;
                    method: string;
                    sourceRefs: string[];
                    sourceIds: string[];
                    sourceUris: string[];
                    sourceVersions: string[];
                    termsReferences: string[];
                    asOf: string | null;
                    availableAt: string | null;
                    capturedAt: string | null;
                    expression: string | null;
                    description: string | null;
                }[];
            };
            nodes: {
                id: string;
                value: ExactNumber | null;
                unit: string;
                formula: string;
                inputs: string[];
                sourceRefs: string[];
            }[];
        }[];
        limitations: string[];
    })
    | (ReportBase & { kind: 'service-error'; code: string; message: string; retryable: boolean });

export type FundamentalValuationModel = Extract<FundamentalReportModel, { kind: 'valuation' }>;
export type FundamentalEvidenceInventory = { sourceKey: string; items: EvidenceSelection[] };

export function fundamentalReportSourceKey({ threadId, reference }: { threadId?: string | null; reference: ArtifactReference | null }): string {
    return JSON.stringify([threadId ?? null, getArtifactRunId(reference), reference?.artifact_id ?? null, reference?.download_url ?? null]);
}

function evidenceKey(identity: FundamentalReportIdentity, kind: string, id: string): string {
    return JSON.stringify([identity.threadId, identity.runId, identity.artifactId, identity.preparationDigest, kind, id]);
}

export function buildFundamentalEvidenceInventory(report: FundamentalReportModel): FundamentalEvidenceInventory {
    const items = report.facts.map((fact) => fact.evidence);
    if (report.kind === 'valuation' || report.kind === 'preparation-outcome') {
        items.push(...(report.preparationSummary?.assumptions.map((item) => item.evidence) ?? []));
        items.push(...(report.preparationSummary?.historicalMetrics.map((item) => item.evidence) ?? []));
        for (const row of report.preparationSummary?.capitalBridge?.rows ?? []) {
            items.push(row.evidence);
            items.push(...row.witnesses);
        }
    }
    if (report.kind === 'valuation') {
        if (report.base.perShare) items.push(report.base.perShare.evidence);
        if (report.base.equity) items.push(report.base.equity.evidence);
        items.push(...report.base.nodes.map((node) => node.evidence));
        if (report.uncertainty.kind === 'provided') {
            items.push(...report.uncertainty.quantiles.map((quantile) => quantile.evidence));
            items.push(...report.uncertainty.scenarios.flatMap((scenario) => scenario.nodes.map((node) => node.evidence)));
            for (const scenario of report.uncertainty.scenarios) {
                if (scenario.perShare) items.push(scenario.perShare.evidence);
                if (scenario.equity) items.push(scenario.equity.evidence);
            }
        }
    }
    return {
        sourceKey: JSON.stringify([report.identity.threadId, report.identity.runId, report.identity.artifactId, report.identity.artifactUrl]),
        items,
    };
}

export function exactNumber(raw: string): ExactNumber {
    const coordinate = Number(raw);
    return { raw, coordinate: Number.isFinite(coordinate) ? coordinate : null };
}

function amount(
    raw: string | null | undefined,
    currency: string,
    basis: ExactAmount['basis'],
    result: Calculation,
    identity: FundamentalReportIdentity,
    scope: string,
    capitalBridge: CapitalBridgeModel | null,
): ExactAmount | null {
    if (raw == null) return null;
    const node = result.nodes.find((item) => item.node_id === (basis === 'per-share' ? 'per_share_value' : 'equity_value'));
    const semantic: NumberSemantic = { kind: basis === 'per-share' ? 'per-share' : 'money', currency };
    const title = `${scope === 'base' ? 'Deterministic base' : `Service scenario ${scope.slice('scenario:'.length)}`} ${basis === 'per-share' ? 'per share' : 'total equity value'}`;
    return {
        ...exactNumber(raw), currency, basis,
        evidence: {
            category: scope === 'base' ? 'node' : 'scenario',
            id: evidenceKey(identity, 'result', `${scope}:${result.result_hash}:${basis}`), title,
            value: raw, displayValue: formatReportNumber(raw, semantic), unit: `${currency}${basis === 'per-share' ? ' / share' : ''}`,
            formula: node?.formula, inputs: node?.inputs,
            period: result.trace?.resolved_fiscal_periods.map((period) => `FY${period.fiscal_year} · ${period.period_start} → ${period.period_end}`).join('; ') || result.valuation_timestamp,
            availabilityCutoff: result.valuation_timestamp,
            calculationVersion: result.trace?.calculation_version ?? result.calculation_version,
            policyId: result.trace?.policy_id ?? result.policy_id ?? undefined,
            policyVersion: result.trace?.policy_version ?? result.policy_version ?? undefined,
            policyDigest: result.trace?.policy_digest,
            sourceSelectionPolicy: result.trace?.source_selection_policy,
            sourceSelectionPolicyVersion: result.trace?.source_selection_policy_version,
            dataReleaseManifestDigest: result.trace?.data_release_manifest_digest ?? undefined,
            sourceIds: node?.trace.source_ids ?? [],
            sourceVersions: [...new Set([...(node?.trace.source_versions ?? []), ...(result.trace?.source_selection_policy_version ? [result.trace.source_selection_policy_version] : [])])],
            sourceHashes: (node?.trace.source_refs ?? []).filter((reference) => /^[0-9a-f]{64}$/.test(reference)),
            termsReference: node?.trace.terms_references.join(', '),
            asOf: result.valuation_timestamp,
            source: result.artifact_references.map((item) => `${item.artifact_type} · ${item.artifact_id} · ${item.content_hash}`).join(', '),
            dataQuality: result.quality_status, inputDigest: result.input_digest, resultHash: result.result_hash,
            evidenceLinks: [
                ...(node ? [{ id: evidenceKey(identity, 'node', `${scope}:${result.result_hash}:${node.node_id}`), label: node.node_id, relationship: 'calculation node' }] : []),
                ...(node?.inputs.flatMap((input) => {
                    if (result.nodes.some((candidate) => candidate.node_id === input)) {
                        return [{ id: evidenceKey(identity, 'node', `${scope}:${result.result_hash}:${input}`), label: input, relationship: 'calculation input' }];
                    }
                    return (capitalBridge?.rows.filter((row) => row.calculationPath === input) ?? [])
                        .map((row) => ({ id: row.evidence.id, label: row.role, relationship: 'capital input' }));
                }) ?? []),
            ],
            ...evidenceIdentity(identity),
        },
    };
}

function binding(result: Pick<Calculation, 'input_digest' | 'result_hash'>): Binding {
    return { inputDigest: result.input_digest, resultHash: result.result_hash };
}

function evidenceIdentity(identity: FundamentalReportIdentity) {
    return {
        threadId: identity.threadId ?? undefined,
        runId: identity.runId ?? undefined,
        preparationDigest: identity.preparationDigest ?? undefined,
        artifactId: identity.artifactId ?? undefined,
        artifactUrl: identity.artifactUrl ?? undefined,
    };
}

function factModel(fact: Fact, snapshotId: string, snapshotDigest: string, identity: FundamentalReportIdentity): FundamentalFactModel {
    const label = fact.normalized_field.replaceAll('_', ' ');
    const value: ReportDatum = typeof fact.value === 'string' ? isFundamentalDecimalText(fact.value)
        ? { kind: 'number', raw: fact.value, semantic: factNumberSemantic(fact) }
        : { kind: 'text', value: fact.value }
        : typeof fact.value === 'boolean' ? { kind: 'boolean', value: fact.value }
            : { kind: 'unavailable', status: fact.value.status, reason: fact.value.reason };
    const rawValue = value.kind === 'number' ? value.raw : value.kind === 'boolean' || value.kind === 'text' ? String(value.value) : `${value.status}: ${value.reason}`;
    const period = fact.context.period_type === 'instant'
        ? `Instant · ${fact.instant ?? fact.context.instant ?? fact.period_end}`
        : `${fact.period_start ?? fact.context.start_date ?? 'Start unavailable'} → ${fact.period_end}`;
    return {
        id: fact.fact_id, normalizedField: fact.normalized_field, label, value, period,
        context: {
            issuerId: fact.issuer_id, securityId: fact.security_id ?? null, securityScope: fact.security_scope ?? null, entityScope: fact.context.entity_scope, consolidationScope: fact.context.consolidation_scope,
            periodType: fact.context.period_type, start: fact.period_start ?? fact.context.start_date ?? null,
            end: fact.instant ?? fact.context.instant ?? fact.period_end,
            unitQname: fact.context.unit_qname, measure: fact.context.measure, conceptQname: fact.context.concept_qname,
            accession: fact.accession_number ?? fact.source.accession_number ?? null, filingVersion: fact.filing_version ?? null,
            isAmendment: fact.is_amendment, amendsAccession: fact.amends_accession ?? null,
            supersedesAccession: fact.supersedes_accession ?? null, amendmentScope: fact.amendment_scope ?? null,
        },
        unit: fact.unit, scale: fact.scale, currency: fact.currency ?? null,
        dimensions: fact.context.dimensions, quality: fact.quality, issueCodes: fact.issue_codes,
        evidence: {
            category: 'fact',
            id: evidenceKey(identity, 'fact', fact.fact_id), title: `Service fact · ${label}`,
            value: rawValue, displayValue: formatReportDatum(value), period, source: `${fact.source.source_role} · ${fact.source.source_url}`,
            sourceUrl: fact.source.source_url, dataQuality: fact.quality, ...evidenceIdentity(identity),
            factId: fact.fact_id, concept: fact.concept,
            accessionNumber: fact.accession_number ?? fact.source.accession_number ?? undefined,
            capturedAt: fact.captured_at, availableAt: fact.available_at,
            filedAt: fact.filed_at ?? fact.source.filed_at ?? undefined,
            parserVersion: fact.source.parser_version, taxonomyVersion: fact.taxonomy_version,
            sourceHash: fact.source.content_hash, snapshotId, snapshotManifestDigest: snapshotDigest,
            unit: fact.unit, scale: fact.scale, issueCodes: fact.issue_codes,
            dimensions: fact.context.dimensions.map((dimension) => `${dimension.name}: ${dimension.member}`),
        },
    };
}

function calculationModel(
    result: Calculation,
    currency: string,
    identity: FundamentalReportIdentity,
    scope: string,
    showEquity: boolean,
    showPerShare: boolean,
    capitalBridge: CapitalBridgeModel | null,
    facts: FundamentalFactModel[],
    assumptions: PreparationSummary['assumptions'],
    capitalBridgeBindingInputDigest?: string,
): CalculationModel {
    const timeline = result.assumptions.forecast?.timeline;
    const trace = result.trace;
    const resultBoundToCapitalBridge = capitalBridge !== null
        && (capitalBridgeBindingInputDigest ?? result.input_digest) === capitalBridge.inputDigest;
    const allowEquity = showEquity && resultBoundToCapitalBridge;
    const allowPerShare = showPerShare && resultBoundToCapitalBridge;
    const factEvidenceIds = new Map(facts.map((fact) => [fact.id, fact.evidence.id]));
    const factEvidenceByHash = new Map(facts.filter((fact) => fact.evidence.sourceHash).map((fact) => [fact.evidence.sourceHash!, fact.evidence.id]));
    const assumptionEvidenceIds = new Map(assumptions.map((assumption) => [assumption.path, assumption.evidence.id]));
    const nodeEvidenceId = (nodeId: string) => evidenceKey(identity, 'node', `${scope}:${result.result_hash}:${nodeId}`);
    const nodes = result.nodes.map((node) => {
        const ordinal = /^(?:revenue|fcff|included_fcff|discounted_fcff)_(\d+)$/.exec(node.node_id)?.[1];
        const period = ordinal === undefined ? null : timeline?.periods.find((item) => item.ordinal === Number(ordinal));
        const calculationInputs = node.inputs.flatMap((input) => {
            if (result.nodes.some((candidate) => candidate.node_id === input)) {
                return [{ id: nodeEvidenceId(input), label: input, relationship: 'calculation input' }];
            }
            const assumptionEvidenceId = assumptionEvidenceIds.get(input);
            if (assumptionEvidenceId) return [{ id: assumptionEvidenceId, label: input, relationship: 'assumption input' }];
            if (input === 'wacc') {
                return assumptions.filter((assumption) => assumption.path.startsWith('assumptions.wacc.'))
                    .map((assumption) => ({ id: assumption.evidence.id, label: assumption.path, relationship: 'WACC assumption' }));
            }
            return (capitalBridge?.rows.filter((row) => row.calculationPath === input) ?? [])
                .map((row) => ({ id: row.evidence.id, label: row.role, relationship: 'capital input' }));
        });
        const selectedFactIds = node.trace.source_ids;
        const factLinks = selectedFactIds.flatMap((factId) => {
            const targetId = factEvidenceIds.get(factId);
            return targetId ? [{ id: targetId, label: factId, relationship: 'source fact' }] : [];
        });
        const sourceHashes = node.trace.source_refs.filter((reference) => /^[0-9a-f]{64}$/.test(reference));
        const hashLinks = sourceHashes.flatMap((hash) => {
            const targetId = factEvidenceByHash.get(hash);
            return targetId && !factLinks.some((link) => link.id === targetId)
                ? [{ id: targetId, label: hash, relationship: 'source content' }]
                : [];
        });
        const withheld = node.value == null || (node.node_id === 'equity_value' && !allowEquity)
            || (['diluted_shares', 'per_share_value'].includes(node.node_id) && !allowPerShare);
        return {
            id: node.node_id,
            value: withheld ? null : exactNumber(node.value!),
            semantic: nodeNumberSemantic(node.node_id, node.unit, currency),
            unit: node.unit,
            formula: node.formula,
            inputs: node.inputs,
            evidence: {
                category: scope === 'base' ? 'node' as const : 'scenario' as const,
                id: nodeEvidenceId(node.node_id),
                title: `Calculation · ${node.node_id}`,
                value: withheld ? 'Withheld' : node.value ?? 'Unavailable',
                unit: node.unit,
                displayValue: withheld ? 'Withheld until eligible capital evidence is bound to this calculation'
                    : node.value == null ? 'Unavailable' : formatReportNumber(node.value, nodeNumberSemantic(node.node_id, node.unit, currency)),
                formula: node.formula,
                source: [...node.trace.source_refs, ...node.trace.source_ids, ...node.trace.source_uris].join(', '),
                sourceIds: node.trace.source_ids,
                sourceVersions: [...new Set([...node.trace.source_versions, ...(trace?.source_selection_policy_version ? [trace.source_selection_policy_version] : [])])],
                sourceHashes,
                termsReference: node.trace.terms_references.join(', '),
                asOf: node.trace.as_of ?? result.valuation_timestamp,
                availabilityCutoff: result.valuation_timestamp,
                calculationVersion: trace?.calculation_version ?? result.calculation_version,
                policyId: trace?.policy_id ?? result.policy_id ?? undefined,
                policyVersion: trace?.policy_version ?? result.policy_version ?? undefined,
                policyDigest: trace?.policy_digest,
                sourceSelectionPolicy: trace?.source_selection_policy,
                sourceSelectionPolicyVersion: trace?.source_selection_policy_version,
                dataReleaseManifestDigest: trace?.data_release_manifest_digest ?? undefined,
                releaseDigest: trace?.data_release_manifest_digest ?? undefined,
                ...evidenceIdentity(identity),
                capturedAt: node.trace.captured_at ?? undefined,
                availableAt: node.trace.available_at ?? undefined,
                snapshotId: result.snapshot_id,
                dataQuality: result.quality_status,
                inputDigest: result.input_digest,
                resultHash: result.result_hash,
                inputs: node.inputs,
                evidenceLinks: [...calculationInputs, ...factLinks, ...hashLinks],
                ...(period ? {
                    period: `${period.period_start} → ${period.period_end}; included ${period.included_start} → ${period.period_end}; settlement ${period.cash_flow_date}`,
                    assumptionMethod: timeline?.policy_version,
                    rationale: `Uniform annual FCFF accrual, settled at period end. Included ${period.included_days}/${period.full_period_days} days; discounted ${period.discount_days} days using ACT/365F. Calendar anchor ${timeline?.source_revenue_fact_id}.`,
                } : trace?.resolved_fiscal_periods.length ? {
                    period: trace.resolved_fiscal_periods.map((resolved) => `FY${resolved.fiscal_year} · ${resolved.period_start} → ${resolved.period_end} · available ${resolved.available_at}`).join('; '),
                } : {}),
            } satisfies EvidenceSelection,
        };
    });
    return {
        forecastTimeline: timeline == null ? { kind: 'ordinal' } : { kind: 'dated', timeline },
        assumptionsJson: JSON.stringify(result.assumptions, null, 2),
        binding: binding(result), status: result.calculation_status, quality: result.quality_status,
        equity: allowEquity ? amount(result.intrinsic_value, currency, 'equity-total', result, identity, scope, capitalBridge) : null,
        perShare: allowPerShare ? amount(result.per_share_value, currency, 'per-share', result, identity, scope, capitalBridge) : null,
        evaluatedAt: result.evaluated_at, valuationDate: result.valuation_timestamp,
        issueCodes: result.issue_codes, missingEvidence: result.missing_evidence,
        nodes,
        evidenceReferences: result.artifact_references,
    };
}

function capitalCompleteness(preparation: Contracts['FundamentalValuationPreparationResultV1']): CapitalCompleteness {
    const policy = preparation.conditional_capital?.policy;
    if (typeof policy !== 'object' || policy === null || Array.isArray(policy)) return { kind: 'not-supplied' };
    return {
        kind: 'provided',
        completeClaims: 'complete_capital_claims' in policy && typeof policy.complete_capital_claims === 'boolean' ? policy.complete_capital_claims : null,
        completeAwards: 'complete_award_inventory' in policy && typeof policy.complete_award_inventory === 'boolean' ? policy.complete_award_inventory : null,
        unknowns: 'unknowns' in policy && Array.isArray(policy.unknowns) ? policy.unknowns.filter((item): item is string => typeof item === 'string') : [],
        limitations: 'limitations' in policy && Array.isArray(policy.limitations) ? policy.limitations.filter((item): item is string => typeof item === 'string') : [],
    };
}

function bridgeWitnessEvidence(witness: CapitalBridgeSourceWitness, role: CapitalBridgeRoleEvidence, bridge: CapitalBridgeEvidence, identity: FundamentalReportIdentity, result: Calculation | null): EvidenceSelection {
    const period = witness.period_type === 'instant'
        ? `Instant · ${witness.instant ?? witness.period_end ?? 'Unavailable'}`
        : witness.period_type === 'duration'
            ? `${witness.period_start ?? 'Start unavailable'} → ${witness.period_end ?? 'End unavailable'}`
            : witness.period_end ? `Observation · ${witness.period_end}` : `Observation · available ${witness.available_at}`;
    const semantic = nodeNumberSemantic(witness.normalized_field ?? role.role, witness.unit, witness.currency ?? bridge.currency);
    const rawValue = witness.value ?? witness.rejection_reason ?? witness.candidate_status;
    return {
        category: witness.fact_id ? 'fact' : 'other',
        id: evidenceKey(identity, 'capital-source', `${bridge.evidence_digest}:${role.role}:${witness.fact_id ?? witness.source_id}:${witness.candidate_status}`),
        title: `Capital source · ${witness.normalized_field ?? role.role}`,
        value: rawValue,
        displayValue: witness.value == null ? `${witness.candidate_status}${witness.rejection_reason ? ` · ${witness.rejection_reason}` : ''}` : formatReportNumber(witness.value, semantic),
        source: `${witness.source_kind} · ${witness.source_id} · ${witness.source_uri}`,
        sourceUrl: witness.source_uri,
        sourceId: witness.source_id,
        sourceKind: witness.source_kind,
        sourceVersion: witness.source_version ?? witness.taxonomy_version ?? witness.parser_version ?? undefined,
        termsReference: witness.terms_reference ?? undefined,
        period,
        availabilityCutoff: bridge.valuation_timestamp,
        unit: witness.unit,
        currency: witness.currency ?? undefined,
        factId: witness.fact_id ?? undefined,
        concept: witness.concept ?? undefined,
        accessionNumber: witness.accession_number ?? undefined,
        availableAt: witness.available_at,
        asOf: witness.instant ?? witness.period_end ?? witness.available_at,
        capturedAt: witness.captured_at,
        filedAt: witness.filed_at ?? undefined,
        parserVersion: witness.parser_version ?? undefined,
        taxonomyVersion: witness.taxonomy_version ?? undefined,
        sourceHash: witness.content_hash,
        candidateStatus: witness.candidate_status,
        rejectionReason: witness.rejection_reason ?? undefined,
        mappingDecisionId: witness.mapping_decision_id ?? undefined,
        mappingConfidence: witness.mapping_confidence ?? undefined,
        selectionReason: witness.selection_reason ?? undefined,
        pointInTimePolicy: witness.point_in_time_policy ?? undefined,
        issuerId: witness.issuer_id,
        securityId: witness.security_id ?? undefined,
        dimensions: witness.dimensions.map((dimension) => `${dimension.name}: ${dimension.member}`),
        snapshotId: bridge.snapshot_id,
        snapshotManifestDigest: bridge.snapshot_manifest_digest,
        sourceBindingDigest: bridge.evidence_digest,
        inputDigest: bridge.input_digest ?? undefined,
        resultHash: result?.result_hash,
        dataQuality: witness.candidate_status,
        ...evidenceIdentity(identity),
    };
}

function capitalBridgeModel(
    preparation: Contracts['FundamentalValuationPreparationResultV1'],
    identity: FundamentalReportIdentity,
    result: Calculation | null,
    expectedIdentity: { issuerId: string; securityId: string; modelId: string; modelVersion: string; snapshotId: string; snapshotDigest: string; releaseDigest: string | null } | null,
    bridgeBindingInputDigest: string | null = result?.input_digest ?? null,
): CapitalBridgeModel | null {
    const bridge = preparation.capital_bridge_evidence;
    if (!bridge) return null;
    const boundToCalculation = result !== null && expectedIdentity !== null
        && bridge.input_digest === bridgeBindingInputDigest
        && bridge.issuer_id === expectedIdentity.issuerId
        && bridge.security_id === expectedIdentity.securityId
        && bridge.model_id === expectedIdentity.modelId
        && bridge.model_version === expectedIdentity.modelVersion
        && bridge.preparation_profile_id === preparation.profile_id
        && bridge.preparation_profile_digest === preparation.profile_digest
        && bridge.snapshot_id === expectedIdentity.snapshotId
        && bridge.snapshot_manifest_digest === expectedIdentity.snapshotDigest
        && expectedIdentity.releaseDigest !== null
        && bridge.data_release_manifest_digest === expectedIdentity.releaseDigest
        && result.trace?.data_release_manifest_digest === bridge.data_release_manifest_digest
        && result.trace.model_id === expectedIdentity.modelId
        && result.trace.model_version === expectedIdentity.modelVersion
        && result.trace.snapshot_id === expectedIdentity.snapshotId
        && result.trace.snapshot_manifest_digest === expectedIdentity.snapshotDigest
        && result.model_version === expectedIdentity.modelVersion
        && Date.parse(bridge.valuation_timestamp) === Date.parse(result.valuation_timestamp);
    const findOneNode = (nodeId: string) => {
        const nodes = result?.nodes.filter((node) => node.node_id === nodeId) ?? [];
        return nodes.length === 1 ? nodes[0] : null;
    };
    const enterpriseValueNode = findOneNode('enterprise_value');
    const equityValueNode = findOneNode('equity_value');
    const dilutedSharesNode = findOneNode('diluted_shares');
    const perShareNode = findOneNode('per_share_value');
    const hasMaterialSupportingGap = bridge.roles.some((role) =>
        MATERIAL_SUPPORTING_CAPITAL_ROLES.has(role.role)
        && !['present', 'not_applicable'].includes(role.status));
    const moneyUnitMatches = (unit: string | undefined) => unit === 'currency'
        || unit === bridge.currency
        || unit === `iso4217:${bridge.currency}`;
    const dilutedSharesAssumption = preparation.input?.assumptions;
    const capitalAssumptions = typeof dilutedSharesAssumption === 'object' && dilutedSharesAssumption !== null && !Array.isArray(dilutedSharesAssumption)
        ? (dilutedSharesAssumption as Record<string, unknown>).capital_bridge
        : undefined;
    const preparedDilutedShares = typeof capitalAssumptions === 'object' && capitalAssumptions !== null && !Array.isArray(capitalAssumptions)
        ? (capitalAssumptions as Record<string, unknown>).diluted_shares
        : undefined;
    const calculationReadiness = bridge.calculation_readiness ?? (bridge.valuation_eligibility === 'not_evaluated'
        ? 'not_evaluated'
        : 'refused');
    const calculationLimitations = bridge.calculation_limitations ?? (calculationReadiness === 'refused'
        ? ['CALCULATION_READINESS_UNAVAILABLE']
        : []);
    const verifiedReadiness = calculationReadiness === 'verified'
        && bridge.valuation_eligibility === 'eligible'
        && preparation.quality_status === 'verified'
        && result?.quality_status === 'verified';
    const provisionalReadiness = calculationReadiness === 'provisional'
        && bridge.valuation_eligibility === 'not_eligible'
        && preparation.quality_status === 'provisional'
        && result?.quality_status === 'provisional'
        && calculationLimitations.length > 0;
    const displayEquity = boundToCalculation
        && bridge.status === 'complete'
        && !hasMaterialSupportingGap
        && (verifiedReadiness || provisionalReadiness)
        && result?.calculation_status === 'completed'
        && enterpriseValueNode?.value != null
        && moneyUnitMatches(enterpriseValueNode.unit)
        && equityValueNode?.value != null
        && moneyUnitMatches(equityValueNode.unit)
        && result.intrinsic_value === equityValueNode.value;
    const displayPerShare = displayEquity
        && dilutedSharesNode?.value != null
        && dilutedSharesNode.unit === 'shares'
        && preparedDilutedShares === dilutedSharesNode.value
        && perShareNode?.value != null
        && perShareNode.unit === 'currency/share'
        && perShareNode.formula === 'equity_value / diluted_shares'
        && perShareNode.inputs.length === 2
        && perShareNode.inputs[0] === 'equity_value'
        && perShareNode.inputs[1] === 'diluted_shares'
        && result?.per_share_value === perShareNode.value;
    const displayAsComplete = displayEquity && displayPerShare;
    const displayVerified = displayAsComplete && verifiedReadiness;
    const requiredRoles = new Set(bridge.required_roles);
    const rows = bridge.roles.map((role) => {
        const witnesses = role.fact_candidates.map((witness) => bridgeWitnessEvidence(witness, role, bridge, identity, result));
        const semantic = nodeNumberSemantic(role.role, role.unit ?? '', role.currency ?? bridge.currency);
        const roleValue = role.value;
        const roleStatusText = role.status === 'not_applicable' ? 'Not applicable'
            : role.status === 'present' && role.movement === 'memo' && roleValue == null ? 'Evidence recorded'
                : `${role.status}${role.issue_codes.length ? ` · ${role.issue_codes.join(', ')}` : ''}`;
        return {
            role: role.role,
            calculationPath: role.calculation_path ?? null,
            requiredForOutput: requiredRoles.has(role.role),
            movement: role.movement,
            status: role.status,
            value: roleValue == null ? null : exactNumber(roleValue),
            unit: role.unit ?? null,
            currency: role.currency ?? null,
            issueCodes: role.issue_codes,
            witnesses,
            evidence: {
                category: 'other' as const,
                id: evidenceKey(identity, 'capital-role', `${bridge.evidence_digest}:${role.role}`),
                title: `Capital bridge · ${role.role}`,
                value: roleValue ?? roleStatusText,
                displayValue: roleValue == null ? roleStatusText : formatReportNumber(roleValue, semantic),
                unit: role.unit ?? undefined,
                currency: role.currency ?? bridge.currency,
                source: witnesses.map((witness) => witness.sourceId).filter(Boolean).join(', '),
                sourceBindingDigest: bridge.evidence_digest,
                bridgeEvidenceDigest: bridge.evidence_digest,
                profileId: bridge.profile_id,
                profileDigest: bridge.profile_digest,
                releaseDigest: bridge.data_release_manifest_digest,
                snapshotId: bridge.snapshot_id,
                snapshotManifestDigest: bridge.snapshot_manifest_digest,
                inputDigest: bridge.input_digest ?? undefined,
                resultHash: result?.result_hash,
                dataQuality: role.status,
                availabilityCutoff: bridge.valuation_timestamp,
                assumptionId: role.assumption?.assumption_path,
                assumptionMethod: role.assumption?.method,
                transformId: role.assumption?.transform_id,
                policyVersion: role.assumption?.policy_version,
                formula: role.assumption?.expression,
                inputs: role.assumption?.fact_ids,
                sourceHash: role.assumption?.source_refs.join(', '),
                author: role.assumption?.manual_author ?? undefined,
                modifiedAt: role.assumption?.manual_modified_at ?? undefined,
                rationale: role.assumption?.manual_reason ?? undefined,
                valuationEligibility: bridge.valuation_eligibility,
                eligibilityPolicyId: bridge.eligibility_policy_id ?? undefined,
                eligibilityRationale: bridge.eligibility_report?.rationale,
                modelSpecDigest: bridge.model_spec_digest ?? undefined,
                issuerId: bridge.issuer_id,
                securityId: bridge.security_id,
                issueCodes: role.issue_codes,
                ...evidenceIdentity(identity),
                evidenceLinks: witnesses.map((witness) => ({ id: witness.id, label: witness.candidateStatus ?? 'source', relationship: 'candidate' })),
            } satisfies EvidenceSelection,
        };
    });
    return {
        status: bridge.status,
        supportingStatus: bridge.supporting_status,
        valuationEligibility: bridge.valuation_eligibility,
        calculationReadiness,
        calculationLimitations,
        issuerId: bridge.issuer_id,
        securityId: bridge.security_id,
        modelId: bridge.model_id,
        modelVersion: bridge.model_version,
        profileId: bridge.profile_id,
        profileDigest: bridge.profile_digest,
        preparationProfileId: bridge.preparation_profile_id,
        preparationProfileDigest: bridge.preparation_profile_digest,
        snapshotId: bridge.snapshot_id,
        snapshotDigest: bridge.snapshot_manifest_digest,
        releaseDigest: bridge.data_release_manifest_digest,
        valuationTimestamp: bridge.valuation_timestamp,
        evidenceDigest: bridge.evidence_digest,
        inputDigest: bridge.input_digest ?? null,
        boundToCalculation,
        displayEquity,
        displayPerShare,
        displayAsComplete,
        displayVerified,
        issueCodes: [...new Set([...bridge.issue_codes, ...(bridge.eligibility_report?.issue_codes ?? [])])],
        missingEvidence: [...new Set([...bridge.missing_evidence, ...(bridge.eligibility_report?.missing_fields ?? [])])],
        supportingRoles: bridge.supporting_roles,
        supportingIssueCodes: bridge.supporting_issue_codes,
        supportingMissingEvidence: bridge.supporting_missing_evidence,
        rows,
    };
}

function preparationSummary(
    preparation: Contracts['FundamentalValuationPreparationResultV1'],
    identity: FundamentalReportIdentity,
    currency: string,
    result: Calculation | null = null,
    expectedIdentity: { issuerId: string; securityId: string; modelId: string; modelVersion: string; snapshotId: string; snapshotDigest: string; releaseDigest: string | null } | null = null,
    bridgeBindingInputDigest?: string | null,
): PreparationSummary {
    const hasManualTerminalGrowth = preparation.assumptions_evidence.some((item) => item.path === 'assumptions.terminal_growth' && (item.method === 'manual' || item.manual_provenance != null));
    const assumptions = preparation.input?.assumptions;
    const appliedTerminalGrowth = typeof assumptions === 'object' && assumptions !== null && !Array.isArray(assumptions) && 'terminal_growth' in assumptions
        ? assumptions.terminal_growth
        : undefined;
    return {
        digest: preparation.preparation_digest, status: preparation.status,
        capitalCompleteness: capitalCompleteness(preparation),
        capitalBridge: capitalBridgeModel(preparation, identity, result, expectedIdentity, bridgeBindingInputDigest),
        shareClaimsScenarioPolicy: preparation.share_claims_scenario_policy == null
            ? null
            : {
                policyId: String(preparation.share_claims_scenario_policy.policy_id),
                policyVersion: String(preparation.share_claims_scenario_policy.policy_version),
                policyDigest: String(preparation.share_claims_scenario_policy.policy_digest),
                interpretation: String(preparation.share_claims_scenario_policy.interpretation),
                basicShareCount: exactNumber(String(preparation.share_claims_scenario_policy.basic_share_count)),
                assumedIncrementalAwardShares: exactNumber(String(preparation.share_claims_scenario_policy.assumed_incremental_award_shares)),
                assumedOtherShareClassShares: exactNumber(String(preparation.share_claims_scenario_policy.assumed_other_share_class_shares)),
                scenarioShareCount: exactNumber(String(preparation.share_claims_scenario_policy.scenario_share_count)),
                otherShareClassSourceDigests: Array.isArray(preparation.share_claims_scenario_policy.other_share_class_source_digests)
                    ? preparation.share_claims_scenario_policy.other_share_class_source_digests.filter((value): value is string => typeof value === 'string')
                    : [],
                awardEvidenceDigest: typeof preparation.share_claims_scenario_policy.award_evidence_digest === 'string'
                    ? preparation.share_claims_scenario_policy.award_evidence_digest
                    : null,
                incrementalShareSensitivity: Array.isArray(preparation.share_claims_scenario_policy.incremental_share_sensitivity)
                    ? preparation.share_claims_scenario_policy.incremental_share_sensitivity.map((value) => exactNumber(String(value)))
                    : [],
                factId: String((preparation.share_claims_scenario_policy.common_share_fact as Record<string, unknown>).fact_id),
                sourceId: String((preparation.share_claims_scenario_policy.common_share_fact as Record<string, unknown>).source_id),
                sourceHash: String((preparation.share_claims_scenario_policy.common_share_fact as Record<string, unknown>).content_hash),
                sourceUri: String((preparation.share_claims_scenario_policy.common_share_fact as Record<string, unknown>).source_uri),
                measurementDate: String((preparation.share_claims_scenario_policy.common_share_fact as Record<string, unknown>).instant),
            },
        canApplyResearch: preparation.conditional_capital != null || preparation.conditional_operating != null,
        modelId: preparation.model_id, modelVersion: preparation.model_version,
        policyId: preparation.policy_id, policyVersion: preparation.policy_version,
        quality: preparation.quality_status, isRevised: isRevisedFundamentalPreparation(preparation), issueCodes: preparation.issue_codes, missingEvidence: preparation.missing_evidence,
        companyFactsRoleEvidence: preparation.companyfacts_role_evidence ?? null,
        basePreparationDigest: preparation.base_preparation_digest ?? null,
        assumptions: preparation.assumptions_evidence.map((item, index) => {
            const isManual = item.method === 'manual' || item.manual_provenance != null;
            const revisionLabel: AssumptionRevisionLabel | null = item.path !== 'assumptions.terminal_growth' || !hasManualTerminalGrowth
                ? null
                : !isManual
                    ? 'Original retained assumption'
                    : typeof appliedTerminalGrowth === 'string' && item.value === appliedTerminalGrowth
                        ? 'Applied manual assumption'
                        : 'Manual assumption · application unconfirmed';
            return {
                path: item.path, value: exactNumber(item.value), semantic: assumptionNumberSemantic(item.path, currency), method: item.method, editable: item.editable,
                isManual, originalPreparationDigest: item.manual_provenance?.automatic_preparation_digest ?? null, revisionLabel, formula: item.formula,
                evidence: {
                    category: 'assumption',
                    id: evidenceKey(identity, 'assumption', `${item.path}:${index}`), title: `${revisionLabel ?? 'Assumption'} · ${item.path}`,
                    value: item.value, displayValue: formatReportNumber(item.value, assumptionNumberSemantic(item.path, currency)), formula: item.formula,
                    source: item.manual_provenance?.forward_reference?.source_url ?? item.source_refs.join(', '),
                    sourceIds: item.fact_ids,
                    sourceHashes: item.source_refs.filter((reference) => /^[0-9a-f]{64}$/.test(reference)),
                    citation: item.manual_provenance?.forward_reference?.citation,
                    licenseReference: item.manual_provenance?.forward_reference?.license_reference,
                    sourceHash: item.manual_provenance?.forward_reference?.source_content_hash,
                    author: item.manual_provenance?.author,
                    originalPreparationDigest: item.manual_provenance?.automatic_preparation_digest,
                    sourceUrl: item.manual_provenance?.forward_reference?.source_url,
                    modifiedAt: item.manual_provenance?.modified_at,
                    rationale: item.manual_provenance?.reason,
                    period: item.as_of, asOf: item.as_of, assumptionMethod: item.method, inputs: item.fact_ids,
                    evidenceLinks: item.fact_ids.map((factId) => ({
                        id: evidenceKey(identity, 'fact', factId), label: factId, relationship: 'source fact',
                    })),
                    ...evidenceIdentity(identity),
                },
            };
        }),
        historicalMetrics: preparation.historical_metrics.metrics.map((metric, index) => {
            const semantic = nodeNumberSemantic(metric.metric_id, metric.unit, currency);
            return {
                id: metric.metric_id, year: metric.fiscal_year, value: exactNumber(metric.value), semantic,
                unit: metric.unit, periodEnd: metric.period_end, formula: metric.formula, factIds: metric.fact_ids,
                evidence: {
                    category: 'node',
                    id: evidenceKey(identity, 'historical-metric', `${metric.metric_id}:${metric.fiscal_year}:${index}`),
                    title: `Historical metric · ${metric.metric_id} · FY${metric.fiscal_year}`,
                    value: metric.value, displayValue: formatReportNumber(metric.value, semantic), unit: metric.unit,
                    period: `FY${metric.fiscal_year} · period ending ${metric.period_end}`, formula: metric.formula,
                    source: metric.source_refs.join(', '), inputs: metric.fact_ids,
                    dataQuality: preparation.historical_metrics.quality_status, ...evidenceIdentity(identity),
                },
            };
        }),
    };
}

export function projectFundamentalReport({ artifact, reference, threadId = null, ticker }: {
    artifact: FundamentalServiceArtifact;
    reference: Pick<ArtifactReference, 'artifact_id' | 'download_url'> | null;
    threadId?: string | null;
    ticker: string;
}): FundamentalReportModel {
    const preparation = 'automatic_preparation' in artifact ? artifact.automatic_preparation : null;
    const identity: FundamentalReportIdentity = {
        threadId, runId: getArtifactRunId(reference), artifactId: reference?.artifact_id ?? null,
        artifactUrl: reference?.download_url ?? null, preparationDigest: preparation?.preparation_digest ?? null,
    };
    const companyIdentity = 'facts' in artifact ? artifact.facts.identity : 'identity' in artifact ? artifact.identity : null;
    const artifactFacts = 'facts' in artifact ? artifact.facts.facts
        : artifact.projection_type === 'conditional_enterprise_value' ? artifact.source_facts : [];
    const snapshotId = 'snapshot_id' in artifact ? artifact.snapshot_id : '';
    const snapshotDigest = 'snapshot_manifest_digest' in artifact ? artifact.snapshot_manifest_digest : '';
    const facts = [...artifactFacts].sort((a, b) => b.period_end.localeCompare(a.period_end) || a.fact_id.localeCompare(b.fact_id)).map(
        (fact) => factModel(fact, snapshotId, snapshotDigest, identity),
    );
    const common = {
        identity, ticker: companyIdentity?.security_id ?? ticker, issuerId: companyIdentity?.issuer_id ?? null, company: companyIdentity?.issuer_name ?? ticker, shareClass: companyIdentity?.share_class ?? null,
        currency: companyIdentity?.currency ?? null, quality: artifact.projection_type === 'facts_only' ? artifact.quality.facts_status : artifact.quality_status,
        issueCodes: artifact.projection_type === 'valuation' ? artifact.quality.issue_codes : artifact.issue_codes, facts,
    };
    switch (artifact.projection_type) {
        case 'degraded': return { ...common, kind: 'service-error', ...artifact.service_failure };
        case 'conditional_enterprise_value': {
            const serviceResult = artifact.service_result;
            const report = serviceResult.report;
            if (!isRecord(report)) throw new TypeError('conditional EV report is not an object.');
            const rows = report.results;
            if (!Array.isArray(rows) || rows.length === 0) throw new TypeError('conditional EV results are empty or invalid.');
            const scenarioValues = rows.map((value) => {
                if (!isRecord(value)) throw new TypeError('conditional EV scenario is not an object.');
                const scenario = value.scenario;
                if (!isRecord(scenario) || typeof scenario.scenario_id !== 'string') throw new TypeError('conditional EV scenario identity is invalid.');
                const marketPolicy = scenario.market_policy;
                if (!isRecord(marketPolicy)) throw new TypeError('conditional EV market policy is invalid.');
                const raw = typeof value.enterprise_value === 'string' ? value.enterprise_value : null;
                const nodes = value.nodes;
                if (!Array.isArray(nodes)) throw new TypeError('conditional EV nodes are invalid.');
                const evidenceMap = isRecord(marketPolicy.evidence) ? marketPolicy.evidence : {};
                const methods = isRecord(marketPolicy.evidence_methods) ? marketPolicy.evidence_methods : {};
                const policyFields = ['risk_free_rate', 'beta', 'equity_risk_premium', 'pre_tax_cost_of_debt', 'debt_weight', 'equity_weight', 'terminal_growth'];
                return {
                    scenarioId: scenario.scenario_id,
                    status: typeof value.status === 'string' ? value.status : 'abstained',
                    enterpriseValue: raw == null ? null : exactNumber(raw),
                    issueCodes: Array.isArray(value.issue_codes) ? value.issue_codes.filter((code): code is string => typeof code === 'string') : [],
                    rationale: typeof scenario.rationale === 'string' ? scenario.rationale : '',
                    evidenceDigests: Array.isArray(scenario.evidence_digests) ? scenario.evidence_digests.filter((digest): digest is string => typeof digest === 'string') : [],
                    marketPolicy: {
                        version: typeof marketPolicy.policy_version === 'string' ? marketPolicy.policy_version : 'Unavailable',
                        capitalWeightBasis: typeof marketPolicy.capital_weight_basis === 'string' ? marketPolicy.capital_weight_basis : 'Unavailable',
                        inputs: policyFields.flatMap((field) => typeof marketPolicy[field] === 'string' ? [{ field, value: marketPolicy[field] as string }] : []),
                        evidence: Object.entries(evidenceMap).map(([field, rawEvidence]) => {
                            if (!isRecord(rawEvidence)) throw new TypeError(`conditional EV evidence for ${field} is invalid.`);
                            return {
                                field,
                                method: typeof methods[field] === 'string' ? methods[field] as string : 'approved_policy',
                                sourceRefs: Array.isArray(rawEvidence.source_refs) ? rawEvidence.source_refs.filter((item): item is string => typeof item === 'string') : [],
                                sourceIds: Array.isArray(rawEvidence.source_ids) ? rawEvidence.source_ids.filter((item): item is string => typeof item === 'string') : [],
                                sourceUris: Array.isArray(rawEvidence.source_uris) ? rawEvidence.source_uris.filter((item): item is string => typeof item === 'string') : [],
                                sourceVersions: Array.isArray(rawEvidence.source_versions) ? rawEvidence.source_versions.filter((item): item is string => typeof item === 'string') : [],
                                termsReferences: Array.isArray(rawEvidence.terms_references) ? rawEvidence.terms_references.filter((item): item is string => typeof item === 'string') : [],
                                asOf: typeof rawEvidence.as_of === 'string' ? rawEvidence.as_of : null,
                                availableAt: typeof rawEvidence.available_at === 'string' ? rawEvidence.available_at : null,
                                capturedAt: typeof rawEvidence.captured_at === 'string' ? rawEvidence.captured_at : null,
                                expression: typeof rawEvidence.expression === 'string' ? rawEvidence.expression : null,
                                description: typeof rawEvidence.description === 'string' ? rawEvidence.description : null,
                            };
                        }),
                    },
                    nodes: nodes.map((node) => {
                        if (!isRecord(node) || !isRecord(node.trace)) throw new TypeError('conditional EV calculation node is invalid.');
                        return {
                            id: typeof node.node_id === 'string' ? node.node_id : 'unknown',
                            value: typeof node.value === 'string' ? exactNumber(node.value) : null,
                            unit: typeof node.unit === 'string' ? node.unit : 'unknown',
                            formula: typeof node.formula === 'string' ? node.formula : 'Unavailable',
                            inputs: Array.isArray(node.inputs) ? node.inputs.filter((item): item is string => typeof item === 'string') : [],
                            sourceRefs: Array.isArray(node.trace.source_refs) ? node.trace.source_refs.filter((item): item is string => typeof item === 'string') : [],
                        };
                    }),
                };
            });
            return {
                ...common,
                kind: 'conditional-enterprise-value',
                modelId: artifact.model_id,
                modelVersion: artifact.model_version,
                identityBindingSnapshotId: artifact.identity_binding_snapshot_id,
                identityBindingSnapshotDigest: artifact.identity_binding_snapshot_manifest_digest,
                snapshotId: artifact.snapshot_id,
                snapshotDigest: artifact.snapshot_manifest_digest,
                releaseDigest: artifact.data_release_manifest_digest ?? null,
                valuationTimestamp: artifact.valuation_timestamp,
                outputDigest: artifact.output_digest,
                scenarioValues,
                enterpriseSensitivity: report.sensitivity === undefined ? undefined
                    : parseEnterpriseSensitivityGrid(report.sensitivity, 'enterprise sensitivity'),
                capitalScenario: report.capital_scenario == null ? undefined
                    : parseConditionalShareScenario(report.capital_scenario, 'conditional share scenario'),
                capitalScenarioAbstention: report.capital_scenario_abstention == null ? undefined
                    : parseConditionalShareScenarioAbstention(report.capital_scenario_abstention, 'conditional share scenario abstention'),
                limitations: Array.isArray(report.unestablished_claims) ? report.unestablished_claims.filter((claim): claim is string => typeof claim === 'string') : [],
            };
        }
        case 'facts_only': return { ...common, kind: 'facts-only', snapshotId: artifact.snapshot_id, valuationDate: artifact.facts.valuation_timestamp };
        case 'preparation_outcome': return {
            ...common, kind: 'preparation-outcome', outcome: artifact.valuation_status,
            reason: artifact.reason ?? null, missingEvidence: artifact.missing_evidence,
            preparationSummary: preparationSummary(artifact.automatic_preparation, identity, common.currency ?? ''),
        };
        case 'valuation': {
            const result = artifact.service_result;
            const baseResult = 'base' in result ? result.base : result;
            const bridgeBindingInputDigest = 'base' in result ? result.input_digest : baseResult.input_digest;
            const currency = artifact.facts.identity.currency;
            const expectedBridgeIdentity = {
                issuerId: artifact.facts.identity.issuer_id,
                securityId: artifact.facts.identity.security_id,
                modelId: artifact.valuation_trace.model_id,
                modelVersion: artifact.valuation_trace.model_version,
                snapshotId: artifact.snapshot_id,
                snapshotDigest: artifact.snapshot_manifest_digest,
                releaseDigest: artifact.facts.data_release_manifest_digest ?? null,
            };
            const projectedPreparation = artifact.automatic_preparation == null ? null : preparationSummary(
                artifact.automatic_preparation, identity, currency, baseResult, expectedBridgeIdentity, bridgeBindingInputDigest,
            );
            const showEquity = projectedPreparation?.capitalBridge?.displayEquity ?? false;
            const showPerShare = projectedPreparation?.capitalBridge?.displayPerShare ?? false;
            const showConditionalShareScenario =
                projectedPreparation?.shareClaimsScenarioPolicy !== null
                && projectedPreparation?.shareClaimsScenarioPolicy !== undefined;
            return {
                ...common, kind: 'valuation', modelId: artifact.valuation_trace.model_id,
                modelVersion: artifact.valuation_trace.model_version, calculationVersion: artifact.calculation_version,
                snapshotId: artifact.snapshot_id, snapshotDigest: artifact.snapshot_manifest_digest,
                releaseDigest: artifact.facts.data_release_manifest_digest ?? null,
                reportBinding: binding(result), base: calculationModel(baseResult, currency, identity, 'base', showEquity, showPerShare, projectedPreparation?.capitalBridge ?? null, facts, projectedPreparation?.assumptions ?? [], bridgeBindingInputDigest),
                preparationSummary: projectedPreparation,
                uncertainty: 'base' in result ? {
                    kind: 'provided', mode: result.requested_samples > 0 ? 'sampled' : 'scenarios', binding: binding(result), quality: result.status,
                    quantiles: showPerShare ? Object.entries(result.quantiles ?? {}).map(([label, raw]) => {
                        const aliases = new Map([['lower', 'p05'], ['median', 'p50'], ['upper', 'p95']]);
                        const target = aliases.get(label);
                        const aliasOf = result.quantile_basis != null && result.quantile_contract?.bear === 'p05' && result.quantile_contract?.base === 'p50' && result.quantile_contract?.bull === 'p95'
                            && target && result.quantiles?.[target] === raw ? target : null;
                        const evidence: EvidenceSelection = {
                            category: 'other',
                            id: evidenceKey(identity, 'quantile', label), title: `Model quantile · ${label}`,
                            value: raw, displayValue: formatReportNumber(raw, { kind: 'per-share', currency }), unit: `${currency} / share`, dataQuality: result.status, period: result.base.valuation_timestamp,
                            source: result.artifact_references.map((item) => `${item.artifact_type} · ${item.artifact_id}`).join(', '),
                            inputDigest: result.input_digest, resultHash: result.result_hash, ...evidenceIdentity(identity),
                        };
                        return { label, aliasOf, value: { ...exactNumber(raw), currency, basis: 'per-share', evidence } satisfies ExactAmount, evidence };
                    }) : [],
                    quantileContract: Object.entries(result.quantile_contract ?? {}).map(([label, quantile]) => ({ label, quantile })),
                    quantileBasis: result.quantile_basis ?? null,
                    requestedSamples: result.requested_samples, validSamples: result.valid_samples, invalidSamples: result.invalid_samples,
                    invalidReasons: Object.entries(result.invalid_reasons ?? {}).map(([code, count]) => ({ code, count })),
                    seed: result.seed ?? null, samplerVersion: result.sampler_version ?? null, invalidDrawPolicy: result.invalid_draw_policy ?? null,
                    convergence: {
                        minimumValidSamples: result.convergence_diagnostics?.minimum_valid_samples ?? null,
                        invalidRatio: result.convergence_diagnostics?.invalid_ratio == null ? null : exactNumber(result.convergence_diagnostics.invalid_ratio),
                        converged: result.convergence_diagnostics?.converged ?? null,
                    },
                    sensitivity: showPerShare || showConditionalShareScenario
                        ? Object.entries(result.sensitivity ?? {}).map(([path, values]) => ({ path, values: values.map(exactNumber) }))
                        : [],
                    dominantDrivers: result.dominant_drivers,
                    scenarios: result.scenario_results.map((scenario, index) => calculationModel(scenario, currency, identity, `scenario:${index + 1}`, showEquity, showPerShare, projectedPreparation?.capitalBridge ?? null, facts, projectedPreparation?.assumptions ?? [], bridgeBindingInputDigest)),
                    evidenceReferences: result.artifact_references,
                } : { kind: 'not-requested' },
            };
        }
        default: { const exhaustive: never = artifact; return exhaustive; }
    }
}
