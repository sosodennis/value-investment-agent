import type { components } from '@/types/generated/api-contract';
import { decimal } from './fundamental-parser-primitives';

type Contracts = components['schemas'];
export type HealthPublication = Contracts['HealthMetricsV1'];
export type HealthMetric = HealthPublication['metrics'][number];
export type HealthMetricId = HealthMetric['metric_id'];

export function validateStatementHealth(saved: Contracts['StatementReadArtifactV3'], context: string): void {
    const { edition, read } = saved;
    const scopeKey = (scope: Contracts['StatementScopeV1']) => JSON.stringify([
        scope.issuer_id, scope.security_id, scope.security_scope, scope.entity_scope,
        scope.consolidation_scope, scope.currency, scope.unit,
    ]);
    const bindingKey = (binding: Contracts['HealthBindingV1']) => JSON.stringify([
        binding.source_kind, binding.manifest_digest, binding.source_result_digest,
        scopeKey(binding.scope), Date.parse(binding.cutoff_at), binding.frequency,
    ]);
    const frequencies = new Set<string>();
    for (const publication of saved.health_publications ?? []) {
        const binding = publication.binding;
        if (frequencies.has(binding.frequency) || binding.manifest_digest !== (binding.frequency === 'annual' ? edition.annual_manifest_digest : edition.fiscal_manifest_digest)
            || Date.parse(binding.cutoff_at) !== Date.parse(edition.cutoff_at) || scopeKey(binding.scope) !== scopeKey(edition.scope)) throw new TypeError(`${context} has inconsistent pinned health publications.`);
        frequencies.add(binding.frequency);
    }
    if (saved.health?.kind !== 'published') return;
    const health = saved.health.result;
    const binding = health.binding;
    const annual = read.kind === 'annual';
    if (binding.source_kind !== (annual ? 'annual_statement' : 'fiscal_statement')
        || binding.manifest_digest !== (annual ? edition.annual_manifest_digest : edition.fiscal_manifest_digest)
        || binding.source_result_digest !== (read.kind === 'annual' ? read.response.statements.statement_id : read.result_digest)
        || binding.frequency !== (read.kind === 'annual' ? 'annual' : read.request.frequency)
        || Date.parse(binding.cutoff_at) !== Date.parse(edition.cutoff_at)
        || scopeKey(binding.scope) !== scopeKey(edition.scope)) throw new TypeError(`${context} health belongs to different statements.`);
    if (saved.health_publications?.length && !saved.health_publications.some((publication) => publication.result_id === health.result_id
        && bindingKey(publication.binding) === bindingKey(binding))) throw new TypeError(`${context} health differs from its pinned publication.`);
    const periods = new Set(health.periods.map((period) => period.period_id));
    const definitions = new Map(health.policy.definitions.map((definition) => [definition.metric_id, definition]));
    const inputs = new Map(health.inputs.map((input) => [input.input_id, input]));
    const metrics = new Set(health.metrics.map((metric) => `${metric.period_id}:${metric.metric_id}`));
    if (periods.size !== health.periods.length || inputs.size !== health.inputs.length
        || definitions.size !== health.policy.definitions.length || metrics.size !== health.metrics.length
        || health.periods.some((period) => period.frequency !== binding.frequency)
        || health.metrics.length !== periods.size * definitions.size) throw new TypeError(`${context} health has inconsistent catalogue identities.`);
    for (const metric of health.metrics) {
        if (!periods.has(metric.period_id) || !definitions.has(metric.metric_id)
            || metric.comparison_period_id !== null && !periods.has(metric.comparison_period_id)
            || metric.input_ids.some((id) => !inputs.has(id))) throw new TypeError(`${context} health has unresolved periods or inputs.`);
        if (metric.status === 'available') decimal(metric.value, `${context}.health.metric.value`);
    }
    for (const input of health.inputs) {
        if (!periods.has(input.period_id)) throw new TypeError(`${context} health operand belongs to an unknown period.`);
        if (input.status === 'available') decimal(input.value, `${context}.health.input.value`);
    }
}
