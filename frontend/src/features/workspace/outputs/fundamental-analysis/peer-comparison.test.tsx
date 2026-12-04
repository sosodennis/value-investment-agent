import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { loadPeerSavedFixture } from '@/test-fixtures/peer-comparison';
import { parseStatementRead } from '@/types/agents/statement-read';
import { PeerComparisonPanel } from './peer-comparison';
import { peerPeriodsForStatement, projectPeerComparison } from './peer-comparison-model';

beforeEach(() => { vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} }); HTMLElement.prototype.scrollIntoView = vi.fn(); });
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
const reference = { artifact_id: 'saved-peer', download_url: '/api/v1/artifacts/saved-peer', type: 'financial_reports' };

describe('operating peer comparison', () => {
    it('shows reported measures, exclusion evidence and no market numbers', () => {
        const saved = loadPeerSavedFixture();
        const model = projectPeerComparison({ saved, reference, threadId: 'thread-peer' });
        render(<PeerComparisonPanel attachment={saved.peers} model={model} periods={peerPeriodsForStatement(saved, null)} selectedCompany={null} onCompanyChange={vi.fn()} />);
        expect(within(screen.getByRole('region', { name: 'Peer operating metrics' })).getAllByRole('button')).toHaveLength(12);
        expect(screen.getByText('AAPL · Excluded')).toBeTruthy();
        expect(screen.getByText(/Non-positive earnings make P\/E not applicable/)).toBeTruthy();
        expect(model?.marketItems.every((item) => item.value.includes('unavailable') || item.value.includes('not_applicable'))).toBe(true);
        const exact = model?.cells.find(({ cell }) => cell.issuer_id === '0001874178' && cell.metric_id === 'operating_margin' && cell.period.end === '2023-12-31');
        expect(exact?.evidence.value).toBe('-1.294316644113667117726657645');
        expect(exact?.evidence.evidenceLinks?.filter((link) => link.relationship === 'published health operand')).toHaveLength(2);
        expect(exact?.evidence.evidenceLinks?.filter((link) => link.relationship === 'reviewed disclosure bridge')).toHaveLength(2);
    });

    it('selects one company and preserves the bound source evidence', () => {
        const saved = loadPeerSavedFixture(); const model = projectPeerComparison({ saved, reference, threadId: 'thread-peer' });
        const changed = vi.fn(); const inspect = vi.fn();
        const view = render(<PeerComparisonPanel attachment={saved.peers} model={model} periods={peerPeriodsForStatement(saved, null)} selectedCompany={null} onCompanyChange={changed} onSelectEvidence={inspect} />);
        fireEvent.click(screen.getByRole('combobox', { name: 'Peer comparison companies' }));
        fireEvent.click(screen.getByRole('option', { name: /RIVN/ }));
        expect(changed).toHaveBeenCalledWith('0001874178');
        view.rerender(<PeerComparisonPanel attachment={saved.peers} model={model} periods={peerPeriodsForStatement(saved, null)} selectedCompany="0001874178" onCompanyChange={changed} onSelectEvidence={inspect} />);
        const table = within(screen.getByRole('region', { name: 'Peer operating metrics' }));
        expect(table.getAllByRole('button')).toHaveLength(6);
        fireEvent.click(table.getAllByRole('button')[0]);
        expect(inspect.mock.calls[0][0].artifactId).toBe('saved-peer');
        expect(inspect.mock.calls[0][0].title).toContain('RIVN');
    });

    it('rejects wrong values, cohort bindings and issuer assignments at the parser', () => {
        for (const mutation of ['value', 'cohort', 'issuer']) {
            const wire = loadPeerSavedFixture();
            if (wire.peers?.kind !== 'published' || !wire.peer_publication) throw new Error('Peer fixture required');
            if (mutation === 'value' && wire.peers.result.cells[0].status === 'available') wire.peers.result.cells[0].value = '0';
            if (mutation === 'cohort') wire.peer_publication.cohort_id = 'wrong-cohort';
            if (mutation === 'issuer') wire.peers.result.companies[0].binding.scope.issuer_id = '0000320193';
            expect(() => parseStatementRead(wire)).toThrow(/peer/);
        }
    });

    it('refuses an unrelated period without hiding statements', () => {
        const saved = loadPeerSavedFixture();
        expect(peerPeriodsForStatement(saved, 'health-or-statement-label-without-bound-dates')).toEqual([]);
    });
});
