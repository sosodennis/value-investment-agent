import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { healthOverviewWire, loadHealthOverviewFixture } from '@/test-fixtures/health-overview';
import { parseStatementRead } from '@/types/agents/statement-read';
import { record } from '@/types/agents/fundamental-parser-primitives';
import { HEALTH_PRESENTATION, healthPeriodForStatement, projectHealthOverview } from './health-overview-model';
import { projectFiscalStatements } from './fiscal-statements-model';
import { HealthOverview } from './health-overview';
import { formatReportNumber } from './fundamental-number-format';

afterEach(cleanup);
const reference = { artifact_id: 'health-test', download_url: '/api/v1/artifacts/health-test?thread_id=health-thread', type: 'financial_reports' };
function project(caseName = 'aapl-historical-annual') {
    const saved = loadHealthOverviewFixture(caseName);
    const fiscal = saved.read.kind === 'fiscal' ? projectFiscalStatements({ saved, reference, threadId: 'health-thread' }) : null;
    const model = projectHealthOverview({ saved, reference, threadId: 'health-thread', fiscalEvidence: fiscal?.evidence });
    if (!model) throw new Error('Published health fixture required');
    return { saved, model, fiscal };
}

describe('published financial health overview', () => {
    it('follows the revised missing operands to their explicitly reviewed originals without inventing a fact', () => {
        for (const issuer of ['aapl', 'msft']) for (const cutoff of ['historical', 'current']) {
            const { model } = project(`reviewed-originals/${issuer}-${cutoff}-annual`);
            const role = issuer === 'aapl' ? 'gross_interest_expense' : 'opening_commercial_paper';
            const input = model.result.inputs.find((item) => item.role === role && item.evidence?.kind === 'health_source_review');
            if (input?.evidence?.kind !== 'health_source_review') throw new Error('Explicit reviewed source required');
            const operand = model.evidence.find((item) => item.id.endsWith(`:${input.input_id}`));
            expect(operand?.rationale).toContain('does not establish absence from all possible disclosures');
            expect(operand?.period).toBe(issuer === 'aapl' ? '2023-10-01 to 2024-09-28' : 'As of 2022-06-30');
            for (const original of input.evidence.originals) {
                const link = operand?.evidenceLinks?.find((link) => link.relationship === 'reviewed original');
                const source = model.evidence.find((item) => item.id === link?.id);
                expect(source?.sourceUrl).toBe(original.source_url);
                expect(source?.sourceHash).toBe(original.source_content_hash);
                expect(source?.accessionNumber).toBe(original.accession_number);
                expect(source?.value).toContain('No numeric fact is asserted');
                expect(source?.contextId).toBeUndefined();
            }
        }
    });
    it('retains the matching health fiscal year when the statement picker selects a balance-sheet instant', () => {
        const { saved, model } = project();
        if (saved.read.kind !== 'annual') throw new Error('Annual fixture required');
        const balance = saved.read.response.statements.tables.find((table) => table.statement === 'balance_sheet');
        if (!balance) throw new Error('Balance sheet required');
        for (const column of balance.columns) {
            if (column.period.kind !== 'instant') throw new Error('Instant required');
            const endpoint = column.period.instant;
            const period = model.periods.find((period) => period.end === endpoint);
            expect(healthPeriodForStatement(saved, column.period_id)).toBe(period?.period_id);
        }
        const column = balance.columns[0];
        render(<HealthOverview health={saved.health} model={model} selectedPeriod={healthPeriodForStatement(saved, column.period_id)} />);
        expect(screen.getByRole('region', { name: 'Health metrics by actual period' })).toBeTruthy();
        expect(screen.queryByText(/not present in this health publication/)).toBeNull();
    });
    it('preserves every exact metric, period, formula, operand and frequency across all twelve real publications', () => {
        for (const issuer of ['aapl', 'msft']) for (const cutoff of ['historical', 'current']) for (const frequency of ['annual', 'quarter', 'ttm']) {
            const { model, fiscal } = project(`${issuer}-${cutoff}-${frequency}`);
            expect(model.rows).toHaveLength(11);
            expect(model.groups).toHaveLength(6);
            for (const row of model.rows) for (const cell of row.cells) {
                expect(cell.evidence.value).toBe(cell.metric.status === 'available' ? cell.metric.value : `${cell.metric.status} · ${cell.metric.reason_codes.join(' · ')}`);
                expect(cell.evidence.periodId).toBe(cell.metric.period_id);
                expect(cell.evidence.formula).toBe(cell.metric.expression);
                expect(row.series.points.find((point) => point.evidence?.id === cell.evidence.id)?.value?.raw ?? null).toBe(cell.metric.status === 'available' ? cell.metric.value : null);
                for (const link of cell.evidence.evidenceLinks ?? []) expect(model.evidence.some((item) => item.id === link.id)).toBe(true);
            }
            for (const input of model.evidence.filter((item) => item.category === 'fact')) for (const link of input.evidenceLinks ?? []) {
                expect([...model.evidence, ...fiscal?.evidence ?? []].some((item) => item.id === link.id)).toBe(true);
            }
        }
    });

    it('shows all eleven metrics, actual dates and a real refusal, and selects the exact same metric evidence', () => {
        const { saved, model } = project();
        const inspect = vi.fn();
        render(<HealthOverview health={saved.health} model={model} selectedPeriod={null} onSelectEvidence={inspect} />);
        const table = within(screen.getByRole('region', { name: 'Health metrics by actual period' }));
        for (const presentation of Object.values(HEALTH_PRESENTATION)) expect(table.getByText(presentation.label)).toBeTruthy();
        expect(screen.getByText(/It is not free cash flow to firm/)).toBeTruthy();
        const cell = model.rows.find((row) => row.id === 'cfo_minus_cash_capex')?.cells.find((cell) => cell.period.fiscal_label === 'FY2024');
        if (!cell) throw new Error('FY2024 required');
        expect(cell.evidence.displayValue).toBe('USD 108.81B');
        fireEvent.click(table.getByRole('button', { name: `Inspect ${cell.evidence.title}` }));
        expect(inspect).toHaveBeenCalledWith(cell.evidence);
        expect(cell.evidence.formula).toBe('operating_cash_flow - cash_capex');
        expect(table.getAllByText('Required disclosure missing').length).toBeGreaterThan(0);
    });

    it('keeps seven quarterly families unsupported and distinguishes multiples from percentage rates', () => {
        const { model, saved } = project('msft-current-quarter');
        render(<HealthOverview health={saved.health} model={model} selectedPeriod={model.periods.at(-1)?.period_id ?? null} />);
        expect(screen.getAllByText('Annual policy only')).toHaveLength(7);
        expect(formatReportNumber('1.25', { kind: 'multiple' })).toBe('1.25×');
        expect(formatReportNumber('0.3151', { kind: 'ratio' })).toBe('31.51%');
        expect(formatReportNumber('-0.000000004', { kind: 'multiple' })).not.toBe('0.00×');
        expect(screen.queryByText(/USD billions/)).toBeNull();
    });

    it('rejects cross-scope binding, unresolved inputs, numeric decimals and incomplete catalogues at the boundary', () => {
        const binding = healthOverviewWire(); record(binding.health.result.binding, 'binding').source_result_digest = '0'.repeat(64);
        expect(() => parseStatementRead(binding)).toThrow(/health belongs/);
        const operand = healthOverviewWire(); const result = operand.health.result;
        if (!Array.isArray(result.inputs) || !Array.isArray(result.metrics)) throw new Error('Ledger required');
        record(result.inputs[0], 'input').value = 1;
        expect(() => parseStatementRead(operand)).toThrow();
        const missing = healthOverviewWire(); const health = missing.health.result;
        if (!Array.isArray(health.metrics)) throw new Error('Metrics required');
        health.metrics.pop();
        expect(() => parseStatementRead(missing)).toThrow(/catalogue/);
    });

    it('distinguishes saved absence from health failure without fabricating values', () => {
        const { rerender } = render(<HealthOverview health={{ kind: 'not_published', code: 'HEALTH_PUBLICATION_NOT_CONFIGURED' }} model={null} selectedPeriod={null} />);
        expect(screen.getByText(/No published health result is configured/)).toBeTruthy();
        rerender(<HealthOverview health={{ kind: 'failed', code: 'HEALTH_PUBLICATION_UNAVAILABLE', message: 'Publication withdrawn', retryable: false }} model={null} selectedPeriod={null} />);
        expect(screen.getByText(/Publication withdrawn/)).toBeTruthy();
        expect(screen.queryByRole('table')).toBeNull();
    });
});
