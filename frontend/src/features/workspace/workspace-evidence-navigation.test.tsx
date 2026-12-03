import { useState } from 'react';
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import { adaptAgentOutput } from '@/types/agents/output-adapter';
import { parseFundamentalServiceArtifact } from '@/types/agents/fundamental-service-facts';
import { buildFundamentalEvidenceInventory, projectFundamentalReport } from './outputs/fundamental-analysis/fundamental-report-model';
import { reference, valuationReport } from './outputs/fundamental-analysis/fundamental-report.test-fixtures';
import { buildEvidenceItems, EvidenceInspector, type EvidenceSelection } from './workspace-evidence-inspector';

const fact: EvidenceSelection = { id: 'fact', category: 'fact', title: 'Revenue', value: '331839000000.00001', artifactId: 'report-1', threadId: 'thread-1', runId: 'run-1', source: 'SEC filing', accessionNumber: '0000789019-26-000001', period: '2025-07-01 to 2026-06-30' };
const node: EvidenceSelection = { ...fact, id: 'node', category: 'node', title: 'Calculation · wacc', value: '0.1028', formula: 'risk_free_rate + beta * equity_risk_premium' };
const scenario: EvidenceSelection = { ...node, id: 'scenario', category: 'scenario', value: '0.12' };
const assumption: EvidenceSelection = { ...fact, id: 'assumption', category: 'assumption', title: 'Terminal growth', value: '0.025' };

function Harness({ items = [fact, node, scenario, assumption] }: { items?: EvidenceSelection[] }) {
    const [selected, setSelected] = useState<EvidenceSelection | null>(fact);
    return <EvidenceInspector items={items} selected={selected} onSelect={setSelected} />;
}
async function browse() {
    const summary = screen.getByText(/^Browse all evidence/);
    fireEvent.click(summary);
    await screen.findByRole('searchbox', { name: 'Search evidence' });
    return within(summary.closest('details') ?? screen.getByRole('complementary'));
}

describe('Evidence browsing', () => {
    afterEach(cleanup);

    it('searches source, exact raw value, period and formula while retaining the selected detail', async () => {
        render(<Harness />);
        const inventory = await browse();
        const search = screen.getByRole('searchbox', { name: 'Search evidence' });
        for (const query of ['revenue 2026-06-30', '0000789019-26-000001', '331839000000.00001']) {
            fireEvent.change(search, { target: { value: query } });
            expect(inventory.getByRole('button', { name: /Revenue/ })).toBeTruthy();
        }
        fireEvent.change(search, { target: { value: 'risk_free_rate' } });
        expect(inventory.queryByRole('button', { name: /Revenue/ })).toBeNull();
        expect(screen.getByLabelText('Original value · full precision')).toHaveProperty('value', fact.value);
        expect(inventory.getByRole('status').textContent).toContain('Selected evidence is outside these filters');
        fireEvent.click(inventory.getByRole('button', { name: /^Scenarios/ }));
        const result = inventory.getByRole('button', { name: /Calculation · wacc 0.12/ });
        expect(inventory.queryByRole('button', { name: /Calculation · wacc 0.1028/ })).toBeNull();
        fireEvent.click(result);
        expect(screen.getByLabelText('Original value · full precision')).toHaveProperty('value', '0.12');
        expect(search).toHaveProperty('value', 'risk_free_rate');
        expect(inventory.getByRole('button', { name: /^Scenarios/ }).getAttribute('aria-pressed')).toBe('true');
    });

    it('distinguishes an empty search from an empty artifact and returns focus when clearing', async () => {
        render(<Harness />);
        const inventory = await browse();
        const search = screen.getByRole('searchbox', { name: 'Search evidence' });
        fireEvent.change(search, { target: { value: 'issue498-no-match' } });
        expect(inventory.getByText(/No evidence matches these filters/)).toBeTruthy();
        expect(screen.queryByText(/Evidence becomes available/)).toBeNull();
        expect(screen.getByLabelText('Original value · full precision')).toHaveProperty('value', fact.value);
        fireEvent.click(inventory.getByRole('button', { name: 'Clear filters' }));
        expect(search).toHaveProperty('value', '');
        expect(document.activeElement).toBe(search);
        expect(inventory.getByRole('button', { name: /^Revenue/ })).toBeTruthy();
    });

    it.each(['threadId', 'runId', 'artifactId', 'editionId', 'frequency'] satisfies (keyof EvidenceSelection)[])('clears navigation on %s changes even when an evidence id is reused', async (field) => {
        const initial: EvidenceSelection = { ...fact, editionId: 'edition-1', frequency: 'annual' };
        const { rerender } = render(<EvidenceInspector items={[initial]} selected={initial} onSelect={() => undefined} />);
        await browse();
        fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'old query' } });
        const next: EvidenceSelection = field === 'frequency' ? { ...initial, frequency: 'ttm', value: '20' } : { ...initial, [field]: 'changed-scope', value: '20' };
        rerender(<EvidenceInspector items={[next]} selected={initial} onSelect={() => undefined} />);
        expect(screen.queryByLabelText('Original value · full precision')).toBeNull();
        await browse();
        expect(screen.getByRole('searchbox')).toHaveProperty('value', '');
        expect(screen.getByRole('button', { name: /Revenue 20/ })).toBeTruthy();
    });

    it('limits browsing and lineage to the selected artifact and keeps unclassified report evidence in Other', async () => {
        const other: EvidenceSelection = { ...fact, id: 'summary', category: undefined, title: 'Report summary' };
        render(<Harness items={[fact, other, { ...node, artifactId: 'old-report' }]} />);
        const inventory = await browse();
        expect(inventory.queryByRole('button', { name: /Calculation/ })).toBeNull();
        fireEvent.click(inventory.getByRole('button', { name: /^Other/ }));
        expect(inventory.getByRole('button', { name: /^Report summary/ })).toBeTruthy();
        expect(inventory.queryByRole('button', { name: /^Revenue/ })).toBeNull();
    });

    it('keeps canonical categories searchable after selecting a generic artifact or summary from the real adapters', async () => {
        const generic = buildEvidenceItems({ id: 'fundamental_analysis', name: 'Fundamental Analyst', description: '', avatar: 'FA', status: 'done' },
            adaptAgentOutput('fundamental_analysis', { kind: 'fundamental_analysis.output', version: 'v1', summary: 'Saved valuation', reference }));
        const report = projectFundamentalReport({ artifact: parseFundamentalServiceArtifact(valuationReport()), reference, threadId: 'thread-1', ticker: 'EXAMPLE' });
        const canonical = buildFundamentalEvidenceInventory(report).items;
        const items = [...generic, ...canonical];
        for (const selected of generic) {
            const mounted = render(<EvidenceInspector items={items} selected={selected} onSelect={() => undefined} />);
            const inventory = await browse();
            fireEvent.click(inventory.getByRole('button', { name: /^Facts/ }));
            expect(inventory.getAllByRole('button', { name: /^Service fact/ }).length).toBe(report.facts.length);
            expect(screen.getByLabelText('Original value · full precision')).toHaveProperty('value', selected.value);
            mounted.unmount();
        }
    });

    it('shows an empty inventory without retaining a stale selection or a search-empty message', () => {
        render(<EvidenceInspector items={[]} selected={fact} onSelect={() => undefined} />);
        expect(screen.getByText(/Evidence becomes available/)).toBeTruthy();
        expect(screen.queryByLabelText('Original value · full precision')).toBeNull();
        expect(screen.queryByText(/No evidence matches/)).toBeNull();
    });
});
