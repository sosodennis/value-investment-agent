import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterAll, afterEach, beforeAll, describe, expect, it, vi } from 'vitest';
import { loadAnnualStatementFixture } from '@/test-fixtures/annual-statements';
import { loadStatementReadFixture } from '@/test-fixtures/statement-read';
import { projectAnnualStatements } from './annual-statements-model';
import { AnnualStatementsTable } from './annual-statements-table';
import { projectFiscalStatements } from './fiscal-statements-model';
import { FiscalStatementsTable } from './fiscal-statements-table';
import { exactNumber } from './fundamental-report-model';
import { StatementTrendChart } from './statement-trends';

beforeAll(() => {
    vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} });
    vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockReturnValue(new DOMRect(0, 0, 400, 208));
});
afterAll(() => { vi.unstubAllGlobals(); vi.restoreAllMocks(); });

afterEach(cleanup);
const reference = { artifact_id: 'trend-control', download_url: '/api/v1/artifacts/trend-control', type: 'financial_reports' };
const annual = () => projectAnnualStatements({ response: loadAnnualStatementFixture(), reference, threadId: 'thread-control', companyName: 'Contract control', ticker: 'TEST' });
const fiscal = (frequency: 'quarter' | 'ttm') => projectFiscalStatements({ saved: loadStatementReadFixture(frequency), reference, threadId: 'thread-control' });

describe('published statement trends', () => {
    it('uses the exact table value, period and evidence for every annual, quarterly and TTM point', () => {
        for (const report of [annual(), fiscal('quarter'), fiscal('ttm')]) {
            for (const table of report.tables) for (const row of table.rows) {
                expect(row.trend.points).toHaveLength(row.cells.length);
                row.cells.forEach((cell, index) => {
                    const point = row.trend.points[index];
                    expect(point.evidence).toBe(cell.evidence);
                    expect(point.period).toBe(cell.evidence.period);
                    const available = cell.kind === 'reported' || cell.kind === 'derived';
                    expect(point.value?.raw ?? null).toBe(available ? cell.evidence.value : null);
                });
            }
        }
    });

    it('retains annual comparability limitations and clearly identifies a missing key metric', () => {
        const report = annual();
        render(<AnnualStatementsTable report={report} />);
        const trends = within(screen.getByRole('region', { name: 'Key financial trends' }));
        expect(trends.getByText(/Operating income · trend unavailable: this line item was not supplied/)).toBeTruthy();
        expect(trends.getAllByText(/ANNUAL_DURATION_DIFFERENT/).length).toBeGreaterThan(0);
        expect(trends.getAllByText(/Published points use separate scales and remain unconnected/).length).toBeGreaterThan(0);
    });

    it('keeps view-trend and inspect-value actions distinct and resets the disclosure for a new artifact', () => {
        const report = annual();
        const inspect = vi.fn();
        const { rerender } = render(<AnnualStatementsTable report={report} onSelectEvidence={inspect} />);
        const trigger = screen.getByRole('button', { name: 'View trend for Revenue' });
        expect(trigger.getAttribute('aria-expanded')).toBe('false');
        fireEvent.click(trigger);
        expect(inspect).not.toHaveBeenCalled();
        expect(trigger.getAttribute('aria-expanded')).toBe('true');
        const row = report.tables.flatMap((table) => table.rows).find((item) => item.id === 'revenue');
        if (!row) throw new Error('Revenue control required');
        const table = within(screen.getByRole('region', { name: 'Income statement table' }));
        const chart = within(table.getByRole('figure', { name: 'Revenue trend' }));
        fireEvent.click(chart.getByRole('button', { name: /Inspect Revenue · FY2023 ·/ }));
        expect(inspect).toHaveBeenLastCalledWith(row.cells[0].evidence);
        const next = projectAnnualStatements({ response: loadAnnualStatementFixture(), reference: { ...reference, artifact_id: 'next-artifact' }, threadId: 'next-thread', companyName: 'Next company', ticker: 'NEXT' });
        rerender(<AnnualStatementsTable report={next} onSelectEvidence={inspect} />);
        expect(screen.getByRole('button', { name: 'View trend for Revenue' }).getAttribute('aria-expanded')).toBe('false');
    });

    it('plots TTM assets as the supplied period-end instants and offers the same evidence as the cells', () => {
        const report = fiscal('ttm');
        const row = report.tables.flatMap((table) => table.rows).find((item) => item.id === 'total_assets');
        if (!row) throw new Error('Assets control required');
        expect(row.trend.points[0]).toMatchObject({ period: 'As of 2023-09-30', value: { raw: '352583000000' } });
        expect(row.trend.periodBasis).toContain('Period-end balances');
        const inspect = vi.fn();
        render(<FiscalStatementsTable report={report} selectedPeriod={null} onSelectEvidence={inspect} />);
        fireEvent.click(screen.getByRole('button', { name: `View trend for ${row.label}` }));
        const chart = within(screen.getByRole('figure', { name: `${row.label} trend` }));
        fireEvent.click(chart.getByRole('button', { name: /2023-09-30/ }));
        expect(inspect).toHaveBeenLastCalledWith(row.cells[0].evidence);
    });

    it('keeps all-missing FX unplotted with its recorded reasons', () => {
        const report = fiscal('ttm');
        const row = report.tables.flatMap((table) => table.rows).find((item) => item.id === 'effect_of_exchange_rates_on_cash');
        if (!row) throw new Error('FX control required');
        render(<StatementTrendChart trend={row.trend} onSelectEvidence={vi.fn()} />);
        expect(screen.getByText('Trend unavailable: no published values for this line item.')).toBeTruthy();
        expect(screen.queryByRole('button')).toBeNull();
        expect(screen.getByRole('list', { name: 'Missing trend periods' }).textContent).toContain('required quarter unavailable');
    });

    it('keeps zero and negative points operable while a missing middle period stays empty', () => {
        const source = annual().tables[0].rows[0].trend;
        const trend = { ...source, points: [
            { label: 'Zero control', period: '2020 control', value: exactNumber('0'), evidence: source.points[0].evidence },
            { label: 'Missing control', period: '2021 control', value: null, evidence: source.points[0].evidence },
            { label: 'Negative control', period: '2022 control', value: exactNumber('-450.25'), evidence: source.points[0].evidence },
        ] };
        render(<StatementTrendChart trend={trend} onSelectEvidence={vi.fn()} />);
        const chart = within(screen.getByRole('figure', { name: 'Revenue trend' }));
        expect(chart.getByRole('button', { name: /Inspect Revenue · Zero control · USD 0.00/ })).toBeTruthy();
        expect(chart.getByRole('button', { name: /Inspect Revenue · Negative control · USD −450.25/ })).toBeTruthy();
        expect(chart.queryByRole('button', { name: /Missing control/ })).toBeNull();
        expect(chart.getAllByRole('button')).toHaveLength(2);
    });
});
