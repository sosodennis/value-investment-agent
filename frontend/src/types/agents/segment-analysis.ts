import type { components } from '@/types/generated/api-contract';
import { decimal } from './fundamental-parser-primitives';

type Contracts = components['schemas'];
export type SegmentAnalysis = Contracts['SegmentAnalysisV1'];
export type SegmentFact = SegmentAnalysis['facts'][number];
export type SegmentMetric = SegmentAnalysis['metrics'][number];

function scopeKey(scope: Contracts['StatementScopeV1']) {
    return JSON.stringify([scope.issuer_id, scope.security_id, scope.security_scope, scope.entity_scope,
        scope.consolidation_scope, scope.currency, scope.unit]);
}

function bindingKey(binding: Contracts['SegmentBindingV1']) {
    return JSON.stringify([binding.manifest_digest, binding.source_result_digest, scopeKey(binding.scope), Date.parse(binding.cutoff_at)]);
}

export function validateStatementSegments(saved: Contracts['StatementReadArtifactV3'], context: string): void {
    const { edition, read, segment_publication: publication } = saved;
    if (publication && (publication.binding.manifest_digest !== edition.annual_manifest_digest
        || scopeKey(publication.binding.scope) !== scopeKey(edition.scope)
        || Date.parse(publication.binding.cutoff_at) !== Date.parse(edition.cutoff_at))) throw new TypeError(`${context} segment publication belongs to another edition.`);
    if (saved.segments?.kind !== 'published') return;
    const result = saved.segments.result;
    const binding = result.binding;
    if (read.kind !== 'annual' || !publication || result.result_id !== publication.result_id
        || bindingKey(binding) !== bindingKey(publication.binding)
        || binding.source_result_digest !== read.response.statements.statement_id) throw new TypeError(`${context} segment result differs from the pinned annual statements.`);
    const periods = new Map(result.periods.map((period) => [period.period_id, period]));
    const sources = new Map(result.sources.map((source) => [source.source_id, source]));
    const definitions = new Map(result.definitions.map((definition) => [definition.definition_id, definition]));
    const facts = new Map(result.facts.map((fact) => [fact.witness_id, fact]));
    const citations = new Map(result.citations.map((citation) => [citation.citation_id, citation]));
    if (periods.size !== result.periods.length || sources.size !== result.sources.length
        || definitions.size !== result.definitions.length || facts.size !== result.facts.length
        || citations.size !== result.citations.length) throw new TypeError(`${context} repeats segment evidence identities.`);
    for (const source of sources.values()) {
        if (source.issuer_id !== binding.scope.issuer_id || Date.parse(source.available_at) > Date.parse(binding.cutoff_at)
            || new URL(source.source_url).protocol !== 'https:') throw new TypeError(`${context} has an invalid segment source or cutoff.`);
    }
    for (const definition of definitions.values()) {
        if (!sources.has(definition.source_id) || definition.citation_ids.some((id) => !citations.has(id))) throw new TypeError(`${context} has an unresolved segment definition.`);
    }
    for (const fact of facts.values()) {
        const definition = definitions.get(fact.definition_id);
        const period = periods.get(fact.period_id);
        if (!definition || !period || fact.source_id !== definition.source_id) throw new TypeError(`${context} has an unresolved segment fact.`);
        if (fact.status === 'available') {
            decimal(fact.value, `${context}.segments.fact.value`);
            if (fact.fact.period_start !== period.start || fact.fact.period_end !== period.end || fact.fact.instant !== null
                || fact.fact.value !== fact.value || fact.fact.unit !== fact.unit || fact.unit !== binding.scope.unit
                || fact.fact.entity_identifier !== binding.scope.issuer_id
                || JSON.stringify(fact.fact.dimensions) !== JSON.stringify(definition.kind === 'consolidated' ? [] : definition.dimensions)) throw new TypeError(`${context} segment fact differs from its source, scope or period.`);
        }
    }
    for (const metric of result.metrics) {
        if (!periods.has(metric.period_id) || !definitions.has(metric.definition_id)
            || metric.input_ids.some((id) => !facts.has(id))) throw new TypeError(`${context} has unresolved segment calculation operands.`);
        if (metric.status === 'available') decimal(metric.value, `${context}.segments.metric.value`);
    }
    const evidenceIds = new Set([...facts.keys(), ...citations.keys()]);
    for (const claim of result.claims) {
        if (claim.evidence_ids.some((id) => !evidenceIds.has(id)) || claim.period_ids.some((id) => !periods.has(id))
            || Date.parse(claim.evidence_cutoff_at) !== Date.parse(binding.cutoff_at)) throw new TypeError(`${context} has an unsupported segment judgment or evidence time.`);
    }
    for (const comparison of [...result.comparisons, ...result.disclosure_changes]) {
        if (!periods.has(comparison.earlier_period_id) || !periods.has(comparison.later_period_id)
            || comparison.citation_ids.some((id) => !citations.has(id))) throw new TypeError(`${context} has an unresolved segment comparison.`);
    }
    for (const kpi of result.missing_kpis) {
        if (kpi.source_ids.some((id) => !sources.has(id)) || kpi.period_ids.some((id) => !periods.has(id))) throw new TypeError(`${context} has an unresolved KPI absence review.`);
    }
}
