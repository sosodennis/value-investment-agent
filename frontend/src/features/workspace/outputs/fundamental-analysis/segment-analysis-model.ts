import type { components } from '@/types/generated/api-contract';
import type { ArtifactReference } from '@/types/agents';
import type { SegmentFact, SegmentMetric } from '@/types/agents/segment-analysis';
import type { EvidenceSelection } from '../../workspace-evidence-inspector';
import { formatReportNumber } from './fundamental-number-format';

type Contracts = components['schemas'];
export const SEGMENT_METRIC_LABELS: Record<SegmentMetric['metric_id'], string> = {
    segment_operating_margin: 'Segment operating margin',
    segment_revenue_share: 'Share of consolidated revenue',
    segment_revenue_yoy_growth: 'Revenue YoY growth',
    product_service_revenue_share: 'Share of consolidated revenue',
    revenue_reconciliation: 'Revenue reconciliation residual',
    operating_income_reconciliation: 'Operating income reconciliation residual',
};
export const SEGMENT_FACT_LABELS: Record<SegmentFact['metric'], string> = {
    revenue: 'Revenue', operating_income: 'Operating income',
    research_and_development: 'Research and development expense', corporate_expense: 'Corporate expense',
};

export function segmentPeriodForStatement(saved: Contracts['StatementReadArtifactV3'], selected: string | null): string | null {
    if (selected === null || saved.segments?.kind !== 'published' || saved.read.kind !== 'annual') return selected;
    const column = saved.read.response.statements.tables.flatMap((table) => table.columns).find((column) => column.period_id === selected);
    if (!column) return selected;
    const statementPeriod = column.period;
    if (statementPeriod.kind === 'unresolved') return selected;
    const matches = saved.segments.result.periods.filter((period) => statementPeriod.kind === 'duration'
        ? period.start === statementPeriod.period_start && period.end === statementPeriod.period_end
        : period.end === statementPeriod.instant);
    return matches.length === 1 ? matches[0].period_id : selected;
}

export function projectSegmentAnalysis({ saved, reference, threadId }: {
    saved: Contracts['StatementReadArtifactV3']; reference: ArtifactReference; threadId: string;
}) {
    if (saved.segments?.kind !== 'published') return null;
    const result = saved.segments.result;
    const definitions = new Map(result.definitions.map((definition) => [definition.definition_id, definition]));
    const sources = new Map(result.sources.map((source) => [source.source_id, source]));
    const periods = new Map(result.periods.map((period) => [period.period_id, period]));
    const id = (key: string) => `${reference.artifact_id}:segment:${key}`;
    const identity = { artifactId: reference.artifact_id, artifactUrl: reference.download_url,
        threadId, editionId: saved.edition.edition_id, statementCutoff: result.binding.cutoff_at,
        statementRelease: result.binding.manifest_digest, statementId: result.binding.source_result_digest,
        inputDigest: result.input_digest, resultHash: result.result_id, mappingDigest: result.policy.mapping_digest };
    const periodText = (key: string) => {
        const period = periods.get(key);
        return period ? `${period.fiscal_label} · ${period.start} to ${period.end}` : key;
    };
    const sourceItems: EvidenceSelection[] = result.sources.map((source) => ({ ...identity,
        id: id(source.source_id), category: 'fact', title: `Reviewed SEC original · ${source.accession_number}`,
        value: source.disclosure_role === 'selected_disclosure' ? 'Selected FY2024 disclosure and its company-provided comparatives' : 'Separate original disclosure; no definition bridge assumed',
        sourceUrl: source.source_url, sourceHash: source.primary_sha256, archiveMemberHash: source.parser_input_sha256,
        accessionNumber: source.accession_number, availableAt: source.available_at, filedAt: source.filed_at,
        capturedAt: source.captured_at, parserVersion: source.parser_version, taxonomyVersion: source.taxonomy_version,
        statementEvidence: JSON.stringify(source, null, 2),
    }));
    const citationItems: EvidenceSelection[] = result.citations.map((citation) => {
        const source = sources.get(citation.source_id);
        return { ...identity, id: id(citation.citation_id), category: 'fact', title: `Disclosure evidence · ${citation.summary}`,
            value: citation.summary, sourceUrl: source ? `${source.source_url}#${encodeURIComponent(citation.locator_id)}` : undefined,
            sourceHash: source?.primary_sha256, accessionNumber: source?.accession_number, availableAt: source?.available_at,
            citation: citation.locator, rationale: `Original locator ${citation.locator_id}. Selected text SHA-256 ${citation.source_text_sha256}.`,
            evidenceLinks: [{ id: id(citation.source_id), label: 'Reviewed original', relationship: 'source disclosure' }],
            statementEvidence: JSON.stringify(citation, null, 2) };
    });
    const factItems: EvidenceSelection[] = result.facts.map((fact) => {
        const definition = definitions.get(fact.definition_id);
        const source = sources.get(fact.source_id);
        const title = `${definition?.label} · ${SEGMENT_FACT_LABELS[fact.metric]} · ${periods.get(fact.period_id)?.fiscal_label}${source?.disclosure_role === 'separate_original' ? ` · original ${source.accession_number}` : ''}`;
        return { ...identity, id: id(fact.witness_id), category: 'fact', title,
            value: fact.status === 'available' ? fact.value : `${fact.status} · ${fact.reason_code}`,
            displayValue: fact.status === 'available' ? formatReportNumber(fact.value, { kind: 'money', currency: result.binding.scope.currency }) : fact.status.replaceAll('_', ' '),
            period: periodText(fact.period_id), periodId: fact.period_id, selectedVersionId: definition?.version,
            dataQuality: result.quality, selectionKind: fact.disclosure_basis,
            rationale: `${definition?.kind.replaceAll('_', ' ')} · definition version ${definition?.version}. ${source?.disclosure_role === 'separate_original' ? 'This original remains separate from the selected later comparative.' : 'Company-provided observation in the selected disclosure.'}`,
            sourceUrl: source ? `${source.source_url}#${encodeURIComponent(fact.locator_id)}` : undefined,
            sourceHash: source?.primary_sha256, accessionNumber: source?.accession_number, availableAt: source?.available_at,
            filedAt: source?.filed_at, capturedAt: source?.captured_at, parserVersion: source?.parser_version,
            taxonomyVersion: source?.taxonomy_version, citation: fact.locator,
            concept: fact.status === 'available' ? fact.fact.concept : undefined,
            contextId: fact.status === 'available' ? fact.fact.context_id : undefined,
            unit: fact.status === 'available' ? fact.unit : undefined,
            scale: fact.status === 'available' ? fact.fact.scale : undefined,
            decimals: fact.status === 'available' ? fact.fact.decimals ?? 'Unspecified' : undefined,
            dimensions: definition?.kind === 'consolidated' ? [] : definition?.dimensions.map(([axis, member]) => `${axis}: ${member}`),
            evidenceLinks: [{ id: id(fact.source_id), label: 'Reviewed original', relationship: 'source' },
                ...(definition?.citation_ids ?? []).map((key) => ({ id: id(key), label: 'Definition evidence', relationship: 'reviewed definition' }))],
            statementEvidence: JSON.stringify({ fact, definition, source }, null, 2) };
    });
    const metricKey = (metric: SegmentMetric) => `${metric.definition_id}:${metric.period_id}:${metric.metric_id}`;
    const metricItems: EvidenceSelection[] = result.metrics.map((metric) => {
        const definition = definitions.get(metric.definition_id);
        return { ...identity, id: id(metricKey(metric)), category: 'node',
            title: `${definition?.label} · ${SEGMENT_METRIC_LABELS[metric.metric_id]} · ${periods.get(metric.period_id)?.fiscal_label}`,
            value: metric.status === 'available' ? metric.value : `${metric.status} · ${metric.reason_codes.join(' · ')}`,
            displayValue: metric.status === 'available' ? formatReportNumber(metric.value, metric.representation === 'decimal_ratio' ? { kind: 'ratio' } : { kind: 'money', currency: result.binding.scope.currency }) : metric.status.replaceAll('_', ' '),
            period: periodText(metric.period_id), periodId: metric.period_id, formula: metric.formula,
            formulaVersion: metric.policy_version, inputs: metric.input_ids,
            issueCodes: metric.status === 'available' ? [] : metric.reason_codes,
            selectedVersionId: definition?.version,
            rationale: metric.status === 'available' ? `Service calculation from the saved exact operands. ${metric.interpretation.replaceAll('_', ' ')}. Segment performance does not establish valuation eligibility.` : metric.reason_codes.join(' · '),
            evidenceLinks: metric.input_ids.map((key) => ({ id: id(key), label: factItems.find((item) => item.id === id(key))?.title ?? key, relationship: 'calculation operand' })),
            statementEvidence: JSON.stringify(metric, null, 2) };
    });
    const claimItems: EvidenceSelection[] = result.claims.map((claim) => ({ ...identity,
        id: id(claim.claim_id), category: claim.kind === 'research_judgment' ? 'other' : 'fact',
        title: claim.title, value: claim.text, source: claim.kind.replaceAll('_', ' '),
        period: claim.period_ids.map(periodText).join(' · '), availableAt: claim.evidence_cutoff_at,
        author: claim.author, modifiedAt: claim.authored_at, rationale: claim.limitation,
        evidenceLinks: claim.evidence_ids.map((key) => ({ id: id(key), label: factItems.find((item) => item.id === id(key))?.title ?? citationItems.find((item) => item.id === id(key))?.title ?? key, relationship: 'supporting evidence' })),
        statementEvidence: JSON.stringify(claim, null, 2),
    }));
    const comparisonItems: EvidenceSelection[] = result.comparisons.map((comparison) => ({ ...identity,
        id: id(comparison.comparison_id), category: 'other', title: `Comparison · ${comparison.reason_code.replaceAll('_', ' ')}`,
        value: `${comparison.status} · ${comparison.explanation}`, period: `${periodText(comparison.earlier_period_id)} / ${periodText(comparison.later_period_id)}`,
        selectedVersionId: `${comparison.earlier_definition_version} / ${comparison.later_definition_version}`,
        issueCodes: comparison.status === 'incomparable' ? [comparison.reason_code] : [],
        evidenceLinks: comparison.citation_ids.map((key) => ({ id: id(key), label: 'Comparison definition evidence', relationship: 'definition' })),
    }));
    const missingItems: EvidenceSelection[] = result.missing_kpis.map((kpi) => ({ ...identity,
        id: id(`missing:${kpi.metric_id}`), category: 'fact', title: `KPI availability · ${kpi.metric_id.replaceAll('_', ' ')}`,
        value: `${kpi.status} · ${kpi.reason_code}`, period: kpi.period_ids.map(periodText).join(' · '),
        rationale: kpi.explanation, inputs: kpi.reviewed_terms, issueCodes: [kpi.reason_code],
        evidenceLinks: kpi.source_ids.map((key) => ({ id: id(key), label: `Reviewed original · ${sources.get(key)?.accession_number}`, relationship: 'bounded absence review' })),
        statementEvidence: JSON.stringify(kpi, null, 2),
    }));
    const industryItem: EvidenceSelection = { ...identity, id: id('sic'), category: 'fact', title: 'SEC industry classification',
        value: `SIC ${result.industry.code} · ${result.industry.source_value}`, sourceUrl: result.industry.source_url,
        sourceHash: result.industry.source_sha256, citation: result.industry.locator, availableAt: result.industry.available_at,
        capturedAt: result.industry.captured_at, source: 'Existing SEC complete-submission classification adapter',
    };
    const evidence = [...sourceItems, ...citationItems, ...factItems, ...metricItems, ...claimItems, ...comparisonItems, ...missingItems, industryItem];
    const evidenceById = new Map(evidence.map((item) => [item.id, item]));
    const selectedDefinitions = result.definitions.filter((definition) => sources.get(definition.source_id)?.disclosure_role === 'selected_disclosure');
    const rows = selectedDefinitions.flatMap((definition) => {
        const factsForDefinition = result.facts.filter((fact) => fact.definition_id === definition.definition_id);
        const metricTypes = [...new Set(factsForDefinition.map((fact) => fact.metric))];
        return metricTypes.map((metric) => ({ key: `${definition.definition_id}:${metric}`, label: `${definition.label} · ${SEGMENT_FACT_LABELS[metric]}`,
            kind: definition.kind, definition,
            cells: result.periods.map((period) => {
                const fact = factsForDefinition.find((item) => item.metric === metric && item.period_id === period.period_id);
                return { period, evidence: fact ? evidenceById.get(id(fact.witness_id)) : undefined };
            }),
        }));
    });
    const calculationRows = selectedDefinitions.flatMap((definition) => [...new Set(result.metrics.filter((metric) => metric.definition_id === definition.definition_id).map((metric) => metric.metric_id))].map((metricId) => ({
        key: `${definition.definition_id}:${metricId}`, label: `${definition.label} · ${SEGMENT_METRIC_LABELS[metricId]}`,
        cells: result.periods.map((period) => {
            const metric = result.metrics.find((item) => item.definition_id === definition.definition_id && item.metric_id === metricId && item.period_id === period.period_id);
            return { period, evidence: metric ? evidenceById.get(id(metricKey(metric))) : undefined };
        }),
    })));
    return { result, evidence, rows, calculationRows, sources, claimItems, comparisonItems, missingItems, industryItem,
        originalItems: result.facts.filter((fact) => sources.get(fact.source_id)?.disclosure_role === 'separate_original').flatMap((fact) => {
            const item = evidenceById.get(id(fact.witness_id)); return item ? [item] : [];
        }),
    };
}

export type SegmentAnalysisModel = NonNullable<ReturnType<typeof projectSegmentAnalysis>>;
