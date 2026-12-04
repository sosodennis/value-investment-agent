import type { components } from '@/types/generated/api-contract';
import type { ArtifactReference } from '@/types/agents';
import type { EvidenceSelection } from '../../workspace-evidence-inspector';
import { projectHealthPublication } from './health-overview-model';
import { formatReportNumber } from './fundamental-number-format';

type Contracts = components['schemas'];
type PeerResult = Contracts['PeerComparisonV1'];
export const PEER_LABELS = { revenue: 'Revenue', operating_income: 'Operating income', operating_margin: 'Operating margin' };

export function peerPeriodsForStatement(saved: Contracts['StatementReadArtifactV3'], selected: string | null) {
    if (saved.peers?.kind !== 'published') return [];
    const periods = saved.peers.result.cohort.periods;
    if (selected === null) return periods;
    if (saved.read.kind !== 'annual') return [];
    const column = saved.read.response.statements.tables.flatMap((table) => table.columns).find((item) => item.period_id === selected);
    if (!column || column.period.kind === 'unresolved') return [];
    const actual = column.period;
    const matches = periods.filter((period) => actual.kind === 'duration'
        ? period.start === actual.period_start && period.end === actual.period_end
        : period.end === actual.instant);
    return matches.length === 1 ? matches : [];
}

export function projectPeerComparison({ saved, reference, threadId }: {
    saved: Contracts['StatementReadArtifactV3']; reference: ArtifactReference; threadId: string;
}) {
    if (saved.peers?.kind !== 'published') return null;
    const result = saved.peers.result;
    const identity = { artifactId: reference.artifact_id, artifactUrl: reference.download_url, threadId,
        editionId: saved.edition.edition_id, statementCutoff: result.binding.cutoff_at,
        statementRelease: result.binding.manifest_digest, statementId: result.binding.source_result_digest,
        resultHash: result.result_id, inputDigest: result.input_digest };
    const healthEvidence = result.companies.flatMap((health) => {
        const originals = result.original_inputs.filter((item) => item.issuer_id === health.binding.scope.issuer_id).map((item) => item.operand);
        return projectHealthPublication({ health: { ...health, inputs: [...new Map([...health.inputs, ...originals].map((input) => [input.input_id, input])).values()] }, reference, threadId, editionId: saved.edition.edition_id }).evidence;
    });
    const bridgeItems: EvidenceSelection[] = result.disclosure_bridges.map((bridge) => {
        const company = result.companies.find((item) => item.binding.scope.issuer_id === bridge.issuer_id);
        const healthId = (inputId: string) => `${reference.artifact_id}:health:${company?.result_id}:${inputId}`;
        return { ...identity, id: `${reference.artifact_id}:peers:bridge:${bridge.issuer_id}:${bridge.period.start}:${bridge.role}`,
            category: 'node', title: `${bridge.issuer_id} · ${bridge.role.replaceAll('_', ' ')} · original and selected disclosure`,
            value: bridge.status.replaceAll('_', ' '), rationale: bridge.reason_codes.join(' · '),
            period: `${bridge.period.start} to ${bridge.period.end}`, formulaVersion: bridge.policy_version,
            evidenceLinks: [...bridge.original_input_id ? [{ id: healthId(bridge.original_input_id), label: 'Originally disclosed period witness', relationship: 'original-period evidence' }] : [],
                ...bridge.selected_input_id ? [{ id: healthId(bridge.selected_input_id), label: 'Selected published health operand', relationship: 'selected disclosure' }] : []],
            statementEvidence: JSON.stringify(bridge, null, 2) };
    });
    const sourceItems: EvidenceSelection[] = result.cohort.members.flatMap((member) => member.citations.map((citation, index) => ({
        ...identity, id: `${reference.artifact_id}:peers:${member.issuer_id}:selection:${index}`,
        category: 'fact', title: `${member.ticker} · ${member.kind} · selection evidence`,
        value: member.reason, displayValue: 'Read selection evidence', rationale: citation.research_summary, sourceUrl: citation.source_url,
        sourceHash: citation.primary_sha256, accessionNumber: citation.accession_number,
        availableAt: citation.available_at, source: citation.locator,
        statementEvidence: JSON.stringify({ member, citation, cohort: result.cohort.cohort_id, authored_at: result.cohort.authored_at }, null, 2),
    })));
    const cells = result.cells.map((cell) => {
        const company = result.companies.find((item) => item.binding.scope.issuer_id === cell.issuer_id);
        const member = result.cohort.members.find((item) => item.issuer_id === cell.issuer_id);
        const item: EvidenceSelection = {
            ...identity, id: `${reference.artifact_id}:peers:${cell.issuer_id}:${cell.period.start}:${cell.metric_id}`,
            category: cell.metric_id === 'operating_margin' ? 'node' : 'fact',
            title: `${member?.ticker ?? cell.issuer_id} · ${PEER_LABELS[cell.metric_id]} · ${cell.period.end}`,
            value: cell.status === 'available' ? cell.value : `${cell.status} · ${cell.reason_codes.join(' · ')}`,
            displayValue: cell.status === 'available' ? formatReportNumber(cell.value, cell.metric_id === 'operating_margin' ? { kind: 'ratio' } : { kind: 'money', currency: company?.binding.scope.currency ?? result.binding.scope.currency }) : cell.status.replaceAll('_', ' '),
            period: `${cell.period.start} to ${cell.period.end}`, periodId: cell.health_period_id ?? undefined,
            formula: cell.status === 'available' ? cell.expression : undefined,
            formulaVersion: cell.definition_version, selectionKind: cell.status,
            unit: cell.status === 'available' ? cell.unit : undefined,
            rationale: result.cohort.accounting_definition,
            evidenceLinks: [...cell.input_ids.map((id) => ({ id: `${reference.artifact_id}:health:${cell.health_result_id}:${id}`, label: company?.inputs.find((input) => input.input_id === id)?.role ?? id, relationship: 'published health operand' })),
                ...result.disclosure_bridges.filter((bridge) => bridge.issuer_id === cell.issuer_id && bridge.period.start === cell.period.start && bridge.period.end === cell.period.end && (cell.metric_id === 'operating_margin' ? ['revenue', 'operating_income'].includes(bridge.role) : bridge.role === cell.metric_id)).map((bridge) => ({ id: `${reference.artifact_id}:peers:bridge:${bridge.issuer_id}:${bridge.period.start}:${bridge.role}`, label: 'Original and selected disclosure', relationship: 'reviewed disclosure bridge' }))],
            statementEvidence: JSON.stringify({ cell, company_binding: company?.binding, cohort: result.cohort.cohort_id, policy_version: result.policy_version }, null, 2),
        };
        return { cell, evidence: item };
    });
    const marketItems: EvidenceSelection[] = result.market_metrics.map((metric) => ({
        ...identity, id: `${reference.artifact_id}:peers:market:${metric.issuer_id}:${metric.period.start}:${metric.metric_id}`,
        category: 'node', title: `${metric.issuer_id} · ${metric.metric_id.replaceAll('_', ' ')} · ${metric.period.end}`,
        value: `${metric.status} · ${metric.reason_codes.join(' · ')}`, selectionKind: metric.status,
        period: `${metric.period.start} to ${metric.period.end}`,
        evidenceLinks: metric.input_ids.flatMap((inputId) => {
            const company = result.companies.find((item) => item.binding.scope.issuer_id === metric.issuer_id);
            return company ? [{ id: `${reference.artifact_id}:health:${company.result_id}:${inputId}`, label: 'Reported earnings', relationship: 'applicability evidence' }] : [];
        }), statementEvidence: JSON.stringify(metric, null, 2),
    }));
    return { result, cells, sourceItems, marketItems, bridgeItems, evidence: [...healthEvidence, ...sourceItems, ...cells.map((cell) => cell.evidence), ...marketItems, ...bridgeItems] };
}

export type PeerComparisonModel = NonNullable<ReturnType<typeof projectPeerComparison>>;
export type PeerPeriod = PeerResult['cohort']['periods'][number];
