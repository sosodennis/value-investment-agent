import type { components } from '@/types/generated/api-contract';
import type { HealthMetric, HealthMetricId, HealthPublication } from '@/types/agents/health-metrics';
import type { ArtifactReference } from '@/types/agents';
import type { EvidenceSelection } from '../../workspace-evidence-inspector';
import { formatReportNumber } from './fundamental-number-format';
import { exactNumber } from './fundamental-report-model';

type Contracts = components['schemas'];
type HealthInput = HealthPublication['inputs'][number];
type MetricPresentation = { label: string; group: string; kind: 'ratio' | 'multiple' | 'money' };
export const HEALTH_PRESENTATION = {
    revenue_yoy_growth: { label: 'Revenue YoY growth', group: 'Growth', kind: 'ratio' },
    operating_margin: { label: 'Operating margin', group: 'Operations', kind: 'ratio' },
    cfo_to_net_income: { label: 'Operating cash flow / net income', group: 'Cash quality', kind: 'multiple' },
    cfo_minus_cash_capex: { label: 'FCF · CFO minus cash PP&E CapEx', group: 'Cash quality', kind: 'money' },
    roic_reported_tax_ex_leases: { label: 'ROIC · reported tax, excluding leases', group: 'Capital efficiency', kind: 'ratio' },
    sbc_cash_flow_addback_to_revenue: { label: 'Cash-flow SBC addback / revenue', group: 'SBC and shares', kind: 'ratio' },
    period_end_common_shares_yoy: { label: 'Fiscal-end common shares YoY', group: 'SBC and shares', kind: 'ratio' },
    diluted_weighted_average_shares_yoy: { label: 'Diluted weighted-average shares YoY', group: 'SBC and shares', kind: 'ratio' },
    net_debt_ex_leases: { label: 'Net debt · excluding leases', group: 'Debt, liquidity and coverage', kind: 'money' },
    ebit_to_gross_interest_expense: { label: 'EBIT / gross interest expense', group: 'Debt, liquidity and coverage', kind: 'multiple' },
    current_ratio: { label: 'Current ratio', group: 'Debt, liquidity and coverage', kind: 'multiple' },
} satisfies Record<HealthMetricId, MetricPresentation>;

export function healthSemantic(metricId: HealthMetricId, currency: string) {
    const kind = HEALTH_PRESENTATION[metricId].kind;
    return kind === 'money' ? { kind, currency } : { kind };
}

export function healthStatus(metric: HealthMetric): string {
    if (metric.status === 'available') return metric.quality.replaceAll('_', ' ');
    if (metric.reason_codes.includes('HEALTH_SUPPLEMENT_FREQUENCY_UNSUPPORTED_V1')) return 'Annual policy only';
    if (metric.reason_codes.includes('HEALTH_INPUT_NOT_SEPARATELY_DISCLOSED')) return 'Required disclosure missing';
    if (metric.reason_codes.includes('HEALTH_COMPARABLE_PRIOR_PERIOD_REQUIRED')) return 'Comparable prior period unavailable';
    return metric.status.replaceAll('_', ' ');
}

export function healthPeriodForStatement(saved: Contracts['StatementReadArtifactV3'], selected: string | null): string | null {
    if (selected === null || saved.health?.kind !== 'published' || saved.read.kind !== 'annual') return selected;
    if (saved.health.result.periods.some((period) => period.period_id === selected)) return selected;
    const column = saved.read.response.statements.tables.flatMap((table) => table.columns).find((column) => column.period_id === selected);
    if (column?.period.kind !== 'instant') return selected;
    const endpoint = column.period.instant;
    const matches = saved.health.result.periods.filter((period) => period.end === endpoint);
    // Both dates are supplied by this exact published statement/health binding.
    return matches.length === 1 ? matches[0].period_id : selected;
}

function periodText(period: HealthPublication['periods'][number]) {
    return period.start ? `${period.start} to ${period.end}` : `As of ${period.end}`;
}

export function projectHealthOverview({ saved, reference, threadId, fiscalEvidence = [] }: {
    saved: Contracts['StatementReadArtifactV3']; reference: ArtifactReference; threadId: string;
    fiscalEvidence?: EvidenceSelection[];
}) {
    if (saved.health?.kind !== 'published') return null;
    return projectHealthPublication({ health: saved.health.result, reference, threadId, editionId: saved.edition.edition_id, fiscalEvidence });
}

export function projectHealthPublication({ health, reference, threadId, editionId, fiscalEvidence = [] }: {
    health: HealthPublication; reference: ArtifactReference; threadId: string; editionId: string;
    fiscalEvidence?: EvidenceSelection[];
}) {
    const currency = health.binding.scope.currency;
    const id = (key: string) => `${reference.artifact_id}:health:${health.result_id}:${key}`;
    const identity = {
        artifactId: reference.artifact_id, artifactUrl: reference.download_url, threadId,
        editionId, frequency: health.binding.frequency,
        statementRelease: health.binding.manifest_digest, statementCutoff: health.binding.cutoff_at,
        resultHash: health.result_id, inputDigest: health.input_digest,
        healthPolicy: health.policy.policy_id, healthExecutableDigest: health.policy.executable_digest,
    };
    const periods = new Map(health.periods.map((period) => [period.period_id, period]));
    const ledger = new Map(health.inputs.map((input) => [input.input_id, input]));
    const metricItems: EvidenceSelection[] = health.metrics.map((metric) => {
        const period = periods.get(metric.period_id);
        const definition = health.policy.definitions.find((item) => item.metric_id === metric.metric_id);
        const comparison = metric.comparison_period_id ? periods.get(metric.comparison_period_id) : undefined;
        return {
            ...identity, id: id(`${metric.period_id}:${metric.metric_id}`), category: 'node',
            title: `${HEALTH_PRESENTATION[metric.metric_id].label} · ${period?.fiscal_label ?? metric.period_id}`,
            value: metric.status === 'available' ? metric.value : `${metric.status} · ${metric.reason_codes.join(' · ')}`,
            displayValue: metric.status === 'available' ? formatReportNumber(metric.value, healthSemantic(metric.metric_id, currency)) : healthStatus(metric),
            period: period ? periodText(period) : metric.period_id, periodId: metric.period_id,
            formula: metric.expression, formulaVersion: metric.formula_version,
            dataQuality: metric.quality, selectionKind: metric.status,
            unit: metric.status === 'available' ? metric.unit : undefined,
            inputs: metric.input_ids.map((key) => ledger.get(key)?.role ?? key),
            issueCodes: metric.status === 'available' ? [] : metric.reason_codes,
            rationale: [definition?.accounting_policy, definition?.denominator_policy,
                comparison ? `Published comparison: ${comparison.fiscal_label} · ${periodText(comparison)}` : 'No comparison period supplied for this metric.'].filter(Boolean).join(' · '),
            evidenceLinks: metric.input_ids.map((key) => ({ id: id(key), label: ledger.get(key)?.role ?? key, relationship: 'metric input' })),
            statementEvidence: JSON.stringify({ metric, definition, binding: health.binding, policy: health.policy, source_refs: health.source_refs }, null, 2),
        };
    });
    function inputEvidence(input: HealthInput): EvidenceSelection {
        const period = periods.get(input.period_id);
        const evidence = input.evidence;
        const item: EvidenceSelection = {
            ...identity, id: id(input.input_id), category: 'fact',
            title: `${input.role.replaceAll('_', ' ')} · ${period?.fiscal_label ?? input.period_id}`,
            value: input.status === 'available' ? input.value : `${input.status} · ${input.reason_code}`,
            period: input.status === 'available' ? input.period_start ? `${input.period_start} to ${input.period_end}` : `As of ${input.period_end}` : period ? periodText(period) : input.period_id,
            periodId: input.period_id, unit: input.status === 'available' ? input.unit : undefined,
            dataQuality: input.quality, selectionKind: input.status,
            issueCodes: input.status === 'available' ? [] : [input.reason_code],
            evidenceLinks: metricItems.filter((metric) => metric.evidenceLinks?.some((link) => link.id === id(input.input_id)))
                .map((metric) => ({ id: metric.id, label: metric.title, relationship: 'used by metric' })),
            statementEvidence: JSON.stringify(input, null, 2),
        };
        if (!evidence) return item;
        if (evidence.kind === 'health_source_review') return {
            ...item,
            concept: evidence.concept,
            period: evidence.period_start ? `${evidence.period_start} to ${evidence.period_end}` : `As of ${evidence.period_end}`,
            unit: evidence.unit,
            mappingDigest: evidence.mapping_policy_digest,
            rationale: 'Not separately disclosed in these reviewed originals under the published mapping policy. This does not establish absence from all possible disclosures.',
            evidenceLinks: [...item.evidenceLinks ?? [], ...evidence.originals.map((original) => ({
                id: id(`${input.input_id}:review:${original.original_ref.artifact_id}`),
                label: `Reviewed original · ${original.accession_number}`, relationship: 'reviewed original',
            }))],
        };
        if (evidence.kind === 'fiscal_node') {
            const target = fiscalEvidence.find((candidate) => candidate.id === `${reference.artifact_id}:fiscal:${evidence.node.node_id}`);
            return { ...item, formula: evidence.node.formula ?? undefined,
                evidenceLinks: [...item.evidenceLinks ?? [], ...target ? [{ id: target.id, label: target.title, relationship: 'published statement input' }] : []] };
        }
        if (evidence.kind === 'canonical_fact') {
            const fact = evidence.fact;
            return { ...item, sourceUrl: fact.source.source_url, source: fact.source.source_role,
                sourceHash: fact.source.content_hash, accessionNumber: fact.accession_number ?? undefined,
                concept: fact.concept, contextId: fact.context.context_id, factId: fact.fact_id,
                scale: fact.scale, decimals: fact.decimals === null ? 'Unspecified' : String(fact.decimals),
                dimensions: fact.context.dimensions.map((dimension) => `${dimension.name}: ${dimension.member}`),
                snapshotId: evidence.snapshot_id, snapshotManifestDigest: evidence.snapshot_manifest_digest,
                mappingDigest: evidence.mapping_digest, availableAt: fact.available_at,
                filedAt: fact.filed_at ?? undefined, capturedAt: fact.captured_at,
                parserVersion: fact.source.parser_version, taxonomyVersion: fact.taxonomy_version };
        }
        return { ...item, sourceUrl: evidence.source_url, source: evidence.selection_reason,
            sourceHash: evidence.source_content_hash, accessionNumber: evidence.accession_number,
            availableAt: evidence.available_at, concept: evidence.fact.concept, contextId: evidence.fact.context_id,
            scale: evidence.fact.scale, decimals: evidence.fact.decimals ?? 'Unspecified',
            parserVersion: evidence.parser_version, taxonomyVersion: evidence.taxonomy_version,
            mappingDigest: evidence.mapping_policy_digest,
            dimensions: evidence.fact.dimensions.map(([axis, member]) => `${axis}: ${member}`) };
    }
    const reviewedOriginals: EvidenceSelection[] = health.inputs.flatMap((input) => {
        const review = input.evidence;
        if (review?.kind !== 'health_source_review') return [];
        return review.originals.map((original) => ({
            ...identity, id: id(`${input.input_id}:review:${original.original_ref.artifact_id}`), category: 'fact',
            title: `Reviewed original · ${original.accession_number}`,
            value: 'Not separately disclosed in this reviewed mapping. No numeric fact is asserted.',
            concept: review.concept, unit: review.unit,
            period: review.period_start ? `${review.period_start} to ${review.period_end}` : `As of ${review.period_end}`,
            periodId: input.period_id, sourceUrl: original.source_url, sourceHash: original.source_content_hash,
            accessionNumber: original.accession_number, availableAt: original.available_at,
            parserVersion: original.parser_version, taxonomyVersion: original.taxonomy_version,
            mappingDigest: review.mapping_policy_digest, dataQuality: input.quality,
            evidenceLinks: [{ id: id(input.input_id), label: input.role.replaceAll('_', ' '), relationship: 'reviewed for missing input' }],
            statementEvidence: JSON.stringify({ review, original }, null, 2),
        }));
    });
    const evidence = [...metricItems, ...health.inputs.map(inputEvidence), ...reviewedOriginals];
    const rows = health.policy.definitions.map((definition) => {
        const presentation = HEALTH_PRESENTATION[definition.metric_id];
        const cells = health.periods.flatMap((period) => {
            const metric = health.metrics.find((item) => item.period_id === period.period_id && item.metric_id === definition.metric_id);
            const selected = evidence.find((item) => item.id === id(`${period.period_id}:${definition.metric_id}`));
            return metric && selected ? [{ period, metric, evidence: selected }] : [];
        });
        return { id: definition.metric_id, ...presentation, cells,
            series: { id: definition.metric_id, label: presentation.label, currency,
                points: cells.map((cell) => ({ label: cell.period.fiscal_label, period: periodText(cell.period),
                    value: cell.metric.status === 'available' ? exactNumber(cell.metric.value) : null, evidence: cell.evidence })) } };
    });
    return { result: health, evidence, rows, periods: health.periods, currency,
        groups: [...new Set(rows.map((row) => row.group))] };
}

export type HealthOverviewModel = NonNullable<ReturnType<typeof projectHealthOverview>>;
