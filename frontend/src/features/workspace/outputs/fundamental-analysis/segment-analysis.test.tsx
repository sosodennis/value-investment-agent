import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { loadSegmentFixture, segmentWire } from '@/test-fixtures/segment-analysis';
import { parseStatementRead } from '@/types/agents/statement-read';
import { record } from '@/types/agents/fundamental-parser-primitives';
import { projectSegmentAnalysis, segmentPeriodForStatement } from './segment-analysis-model';
import { SegmentAnalysisPanel } from './segment-analysis';

afterEach(cleanup);
const reference = { artifact_id: 'segment-test', download_url: '/api/v1/artifacts/segment-test?thread_id=segments', type: 'financial_reports' };
function project(caseName = 'aapl-historical') {
    const saved = loadSegmentFixture(caseName);
    const model = projectSegmentAnalysis({ saved, reference, threadId: 'segments' });
    if (!model) throw new Error('Published segments required');
    return { saved, model };
}

describe('source-bound segment report', () => {
    it.each(['aapl-historical', 'msft-historical'])('retains exact values and resolves every evidence link for %s', (caseName) => {
        const { model } = project(caseName);
        const ids = new Set(model.evidence.map((item) => item.id));
        expect(ids.size).toBe(model.evidence.length);
        for (const item of model.evidence) for (const link of item.evidenceLinks ?? []) expect(ids.has(link.id), link.id).toBe(true);
        expect(model.claimItems.filter((item) => item.source === 'research judgment')).toHaveLength(2);
        expect(model.missingItems).toHaveLength(3);
        expect(model.missingItems.every((item) => item.value.startsWith('missing'))).toBe(true);
    });

    it('shows Apple geographic segments separately and opens exact financial and refusal evidence', () => {
        const { saved, model } = project();
        const inspect = vi.fn();
        render(<SegmentAnalysisPanel attachment={saved.segments} model={model} selectedPeriod={null} onSelectEvidence={inspect} />);
        const segments = within(screen.getByRole('region', { name: 'Geographically managed reportable segments' }));
        const evidence = model.evidence.find((item) => item.title === 'Greater China · Revenue · FY2024');
        if (!evidence) throw new Error('Required Greater China witness missing');
        expect(evidence.value).toBe('66952000000');
        fireEvent.click(segments.getByRole('button', { name: `Inspect ${evidence.title}` }));
        expect(inspect).toHaveBeenCalledWith(evidence);
        expect(evidence.contextId).toBe('c-155');
        expect(evidence.sourceUrl).toContain('#f-1054');
        expect(evidence.dimensions).toEqual(['us-gaap:StatementBusinessSegmentsAxis: aapl:GreaterChinaSegmentMember']);
        const growth = model.evidence.find((item) => item.title === 'Greater China · Revenue YoY growth · FY2024');
        expect(growth?.value).toContain('incomparable');
        expect(growth?.issueCodes).toEqual(['fiscal_week_count_differs']);
        expect(screen.getByRole('region', { name: 'Product and service measures' })).toBeTruthy();
        expect(screen.getByText('KPI availability')).toBeTruthy();
    });

    it('preserves Microsoft definition refusal, original observations and attributed risk judgments', () => {
        const { saved, model } = project('msft-historical');
        render(<SegmentAnalysisPanel attachment={saved.segments} model={model} selectedPeriod={null} />);
        expect(model.comparisonItems.some((item) => item.issueCodes?.includes('definition_changed'))).toBe(true);
        expect(model.originalItems.some((item) => item.title.includes('Intelligent Cloud'))).toBe(true);
        expect(model.industryItem.value).toContain('7372');
        expect(screen.getByText('Drivers, risks and research judgment')).toBeTruthy();
        expect(model.claimItems.every((item) => item.modifiedAt && item.availableAt)).toBe(true);
    });

    it('rejects detached source/period/operand and non-string Decimal before components', () => {
        const source = loadSegmentFixture();
        if (source.segments?.kind !== 'published') throw new Error('Published result required');
        source.segments.result.facts[0].source_id = 'f'.repeat(64);
        expect(() => parseStatementRead(source)).toThrow(/unresolved segment fact/);
        const operand = loadSegmentFixture();
        if (operand.segments?.kind !== 'published') throw new Error('Published result required');
        operand.segments.result.metrics[0].input_ids.push('unknown');
        expect(() => parseStatementRead(operand)).toThrow(/unresolved segment calculation/);
        const wire = record(segmentWire(), 'fixture');
        const result = record(record(wire.segments, 'attachment').result, 'result');
        if (!Array.isArray(result.facts)) throw new Error('Facts required');
        record(result.facts[0], 'fact').value = 66952000000;
        expect(() => parseStatementRead(wire)).toThrow(/violates the statement contract/);
    });

    it.each(['aapl-historical', 'msft-historical'])('shows the exact selected statement duration and instant in %s without health configuration', (caseName) => {
        const { saved, model } = project(caseName);
        if (saved.read.kind !== 'annual' || saved.segments?.kind !== 'published') throw new Error('Annual segment fixture required');
        expect(saved.health).toBeUndefined();
        const columns = saved.read.response.statements.tables.flatMap((table) => table.columns);
        for (const year of [2023, 2024]) {
            const expected = saved.segments.result.periods.find((period) => period.fiscal_year === year);
            if (!expected) throw new Error(`Reviewed FY${year} period required`);
            for (const kind of ['duration', 'instant']) {
                const column = columns.find((candidate) => candidate.fiscal_label === `FY${year}` && candidate.period.kind === kind);
                if (!column) throw new Error(`Real selected FY${year} ${kind} required`);
                const selection = segmentPeriodForStatement(saved, column.period_id);
                expect(selection).toBe(expected.period_id);
                const { unmount } = render(<SegmentAnalysisPanel attachment={saved.segments} model={model} selectedPeriod={selection} />);
                expect(screen.getByRole('region', { name: 'Segment calculations' })).toBeTruthy();
                expect(screen.queryAllByText(/outside the reviewed FY2023/)).toHaveLength(0);
                expect(within(screen.getByRole('region', { name: 'Segment calculations' })).queryByRole('columnheader', { name: new RegExp(`FY${year === 2023 ? 2024 : 2023}`) })).toBeNull();
                unmount();
            }
        }
        const current = columns.find((column) => column.fiscal_label === 'FY2024' && column.period.kind === 'duration');
        const instant = columns.find((column) => column.fiscal_label === 'FY2024' && column.period.kind === 'instant');
        const expected = saved.segments.result.periods.find((period) => period.fiscal_year === 2024);
        if (!current || !instant || !expected) throw new Error('Current exact period required');
        const old = columns.find((column) => column.fiscal_label === 'FY2020');
        if (!old) throw new Error('Actual outside-coverage period required');
        expect(segmentPeriodForStatement(saved, old.period_id)).toBe(old.period_id);
        current.period = { kind: 'duration', period_start: '2024-01-01', period_end: expected.end };
        expect(segmentPeriodForStatement(saved, current.period_id)).toBe(current.period_id);
        expect(segmentPeriodForStatement(saved, 'unknown-period')).toBe('unknown-period');
        expect(segmentPeriodForStatement(saved, null)).toBeNull();
        saved.segments.result.periods.push({ ...expected, period_id: 'ambiguous-same-end', start: '2024-01-01' });
        expect(segmentPeriodForStatement(saved, instant.period_id)).toBe(instant.period_id);
    });

    it('shows outside-coverage and optional failure without hiding existing statements', () => {
        const { saved, model } = project();
        const { rerender } = render(<SegmentAnalysisPanel attachment={saved.segments} model={model} selectedPeriod="annual:2020-09-26" />);
        expect(screen.getAllByText(/outside the reviewed FY2023/).length).toBeGreaterThan(0);
        rerender(<SegmentAnalysisPanel attachment={{ kind: 'failed', code: 'SEGMENT_PUBLICATION_UNAVAILABLE', message: 'Segment read failed', retryable: true }} model={null} selectedPeriod={null} />);
        expect(screen.getByText(/Published statements remain available/)).toBeTruthy();
    });
});
