import type { components } from '@/types/generated/api-contract';
import { decimal } from './fundamental-parser-primitives';

type Contracts = components['schemas'];
export type PeerComparison = Contracts['PeerComparisonV1'];

function scopeKey(scope: Contracts['StatementScopeV1']) {
    return JSON.stringify([scope.issuer_id, scope.security_id, scope.security_scope, scope.entity_scope, scope.consolidation_scope, scope.currency, scope.unit]);
}

export function validateStatementPeers(saved: Contracts['StatementReadArtifactV3'], context: string) {
    const publication = saved.peer_publication;
    if (publication && (publication.binding.manifest_digest !== saved.edition.annual_manifest_digest
        || publication.binding.frequency !== 'annual' || scopeKey(publication.binding.scope) !== scopeKey(saved.edition.scope)
        || Date.parse(publication.binding.cutoff_at) !== Date.parse(saved.edition.cutoff_at))) throw new TypeError(`${context} peer publication belongs to another edition.`);
    if (saved.peers?.kind !== 'published') return;
    const result = saved.peers.result;
    if (!publication || saved.read.kind !== 'annual' || result.result_id !== publication.result_id
        || result.cohort.cohort_id !== publication.cohort_id || result.binding.source_result_digest !== saved.read.response.statements.statement_id
        || JSON.stringify(result.binding) !== JSON.stringify(publication.binding)) throw new TypeError(`${context} peer result differs from its pinned annual statements.`);
    const members = result.cohort.members.filter((member) => member.kind === 'included');
    const companies = new Map(result.companies.map((company) => [company.binding.scope.issuer_id, company]));
    if (companies.size !== result.companies.length || companies.size !== members.length
        || members.some((member) => !companies.has(member.issuer_id)) || result.cohort.target_issuer_id !== saved.edition.scope.issuer_id) throw new TypeError(`${context} peer company identities differ.`);
    const keys = new Set<string>();
    const originalIds = new Map(result.original_inputs.map((item) => [item.operand.input_id, item]));
    const bridgeKeys = new Set<string>();
    for (const bridge of result.disclosure_bridges) {
        const company = companies.get(bridge.issuer_id);
        const key = JSON.stringify([bridge.issuer_id, bridge.period.start, bridge.period.end, bridge.role]);
        if (bridgeKeys.has(key) || !company) throw new TypeError(`${context} repeats a peer disclosure bridge identity.`);
        bridgeKeys.add(key);
        if (bridge.status !== 'same_disclosure' && bridge.status !== 'equivalent_comparative') continue;
        const original = bridge.original_input_id ? originalIds.get(bridge.original_input_id) : undefined;
        const selected = company.inputs.find((input) => input.input_id === bridge.selected_input_id);
        if (!original || original.issuer_id !== bridge.issuer_id || original.operand.status !== 'available' || selected?.status !== 'available'
            || original.operand.role !== bridge.role || selected.role !== bridge.role
            || original.operand.value !== selected.value || original.operand.unit !== selected.unit
            || original.operand.period_start !== bridge.period.start || original.operand.period_end !== bridge.period.end
            || selected.period_start !== bridge.period.start || selected.period_end !== bridge.period.end) throw new TypeError(`${context} original and selected peer disclosures differ.`);
    }
    if (bridgeKeys.size !== members.length * result.cohort.periods.length * 3) throw new TypeError(`${context} peer disclosure evidence is incomplete.`);
    for (const cell of result.cells) {
        const company = companies.get(cell.issuer_id);
        const period = company?.periods.find((candidate) => candidate.period_id === cell.health_period_id);
        const key = JSON.stringify([cell.issuer_id, cell.period.start, cell.period.end, cell.metric_id]);
        if (keys.has(key) || !company || company.result_id !== cell.health_result_id
            || !result.cohort.periods.some((candidate) => candidate.start === cell.period.start && candidate.end === cell.period.end)) throw new TypeError(`${context} peer cell identities differ.`);
        keys.add(key);
        if (cell.status !== 'available') continue;
        decimal(cell.value, `${context}.peer.value`);
        if (!period || period.start !== cell.period.start || period.end !== cell.period.end) throw new TypeError(`${context} peer duration differs from its health source.`);
        const measure = cell.metric_id === 'operating_margin'
            ? company.metrics.find((metric) => metric.metric_id === 'operating_margin' && metric.period_id === cell.health_period_id)
            : company.inputs.find((input) => input.role === cell.metric_id && input.period_id === cell.health_period_id);
        if (!measure || measure.status !== 'available' || measure.value !== cell.value || measure.unit !== cell.unit
            || cell.input_ids.some((id) => !company.inputs.some((input) => input.input_id === id))) throw new TypeError(`${context} peer amount differs from its published measure.`);
        const roles = cell.metric_id === 'operating_margin' ? ['revenue', 'operating_income'] : [cell.metric_id];
        if (roles.some((role) => !result.disclosure_bridges.some((bridge) => bridge.issuer_id === cell.issuer_id && bridge.period.start === cell.period.start && bridge.period.end === cell.period.end && bridge.role === role && (bridge.status === 'same_disclosure' || bridge.status === 'equivalent_comparative')))) throw new TypeError(`${context} peer value lacks its original disclosure bridge.`);
    }
    if (keys.size !== members.length * result.cohort.periods.length * 3) throw new TypeError(`${context} peer comparison is incomplete.`);
    for (const member of result.cohort.members) {
        for (const citation of member.citations) {
            if (citation.issuer_id !== member.issuer_id || Date.parse(citation.available_at) > Date.parse(result.cohort.cutoff_at)
                || new URL(citation.source_url).protocol !== 'https:') throw new TypeError(`${context} peer selection evidence is invalid.`);
        }
    }
}
