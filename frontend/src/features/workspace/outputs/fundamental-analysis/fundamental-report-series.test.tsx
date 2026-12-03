import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterAll, afterEach, beforeAll, describe, expect, it, vi } from 'vitest';
import { parseFundamentalServiceArtifact } from '@/types/agents/fundamental-service-facts';
import { projectFundamentalReport } from './fundamental-report-model';
import { projectForecastSeries, projectHistoricalSeries } from './fundamental-report-series';
import { calculation, canonicalFact, datedCalculation, factsOnlyReport, reference, valuationReport } from './fundamental-report.test-fixtures';
import { ValuationForecast, ValuationHistory } from './valuation-series';
import { FinancialFactsTable } from './financial-facts-table';

function project(artifact: unknown) {
    return projectFundamentalReport({ artifact: parseFundamentalServiceArtifact(artifact), reference, threadId: 'thread-1', ticker: 'EXAMPLE' });
}
function annualFact(year: number, overrides: Parameters<typeof canonicalFact>[0] = {}) {
    const fact = canonicalFact();
    return canonicalFact({
        fact_id: `revenue-${year}`, value: `${year}000000000`, accession_number: `filing-${year}`, filing_version: 'original',
        period_start: `${year}-01-01`, period_end: `${year}-12-31`,
        context: { ...fact.context, start_date: `${year}-01-01`, end_date: `${year}-12-31`, dimensions: [] }, ...overrides,
    });
}
function historicalReport(facts: ReturnType<typeof canonicalFact>[]) {
    const source = factsOnlyReport();
    source.facts.facts = facts;
    source.facts.fact_ids = facts.map((fact) => fact.fact_id);
    source.fact_ids = source.facts.fact_ids;
    return project(source);
}

describe('Fundamental series reading', () => {
    beforeAll(() => {
        vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} });
        vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockReturnValue(new DOMRect(0, 0, 400, 208));
    });
    afterAll(() => { vi.unstubAllGlobals(); vi.restoreAllMocks(); });
    afterEach(cleanup);
    it('uses saved period-ending years across charts, values and evidence while distinguishing included FCFF', () => {
        const source = valuationReport({ service_result: datedCalculation() });
        const report = project(source);
        if (report.kind !== 'valuation') throw new Error('Expected valuation.');
        const series = projectForecastSeries(report);
        expect(series[0].points.map((point) => point.label)).toEqual(['2027E', '2028E', '2029E', '2030E', '2031E']);
        expect(series.find((item) => item.id === 'included_fcff')?.points[0].value?.raw).toBe('60000000000');
        const onSelectEvidence = vi.fn();
        render(<ValuationForecast report={report} onSelectEvidence={onSelectEvidence} />);
        expect(screen.queryByText('Year 1')).toBeNull();
        expect(screen.queryByText('FY2027')).toBeNull();
        screen.getByText(/This assumption does not use observed year-to-date cash flows/);
        screen.getByText(/annual Gordon growth approximation/);
        const chart = within(screen.getByRole('figure', { name: 'Revenue trend' }));
        expect(chart.getByLabelText('First forecast point coverage').textContent).toContain('Full annual value (365 days). Future FCFF included: partial year, 219/365 days.');
        const discounted = within(screen.getByRole('figure', { name: 'Discounted future FCFF trend' }));
        expect(discounted.getByLabelText('First forecast point coverage').textContent).toContain('Partial year, 219/365 days of future FCFF included.');
        expect(screen.getByText('Forecast periods and included coverage').closest('details')?.open).toBe(false);
        fireEvent.focus(chart.getByRole('button', { name: /^Inspect Revenue · 2027E/ }));
        expect(chart.getByRole('status').textContent).toContain('Year ending 2027-06-30');
        const table = within(screen.getByRole('region', { name: 'Forecast annual values' }));
        table.getByRole('columnheader', { name: 'Future FCFF included' });
        table.getByRole('columnheader', { name: 'Discounted future FCFF' });
        fireEvent.click(table.getByRole('button', { name: 'Inspect Calculation · included_fcff_1' }));
        expect(onSelectEvidence).toHaveBeenCalledWith(expect.objectContaining({
            value: '60000000000', resultHash: report.base.binding.resultHash,
            period: '2026-07-01 → 2027-06-30; included 2026-11-24 → 2027-06-30; settlement 2027-06-30',
            assumptionMethod: 'fcff-uniform-accrual-period-end-act365f-v1',
        }));
        fireEvent.click(screen.getByText('Forecast periods and included coverage'));
        screen.getByText('2026-07-01 → 2027-06-30 · included 2026-11-24 → 2027-06-30 (219/365 days)');
    });

    it('displays supplied coverage changes and leap-year days without using the browser date', () => {
        const report = project(valuationReport({ service_result: datedCalculation() }));
        if (report.kind !== 'valuation' || report.base.forecastTimeline.kind !== 'dated') throw new Error('Expected dated valuation.');
        report.base.forecastTimeline.timeline.periods[0].included_days = 137;
        const secondNode = report.base.nodes.find((node) => node.id === 'revenue_1');
        if (!secondNode) throw new Error('Expected revenue node.');
        report.base.nodes.push({ ...secondNode, id: 'revenue_2' });
        render(<ValuationForecast report={report} />);
        const chart = within(screen.getByRole('figure', { name: 'Revenue trend' }));
        expect(chart.getByLabelText('First forecast point coverage').textContent).toContain('137/365 days');
        fireEvent.focus(chart.getByRole('button', { name: /^Read Revenue · 2028E/ }));
        expect(chart.getByRole('status').textContent).toContain('Full annual value (366 days). Future FCFF included: full year, 366/366 days.');
    });

    it.each(['missing', 'old-model', 'invalid-date', 'invalid-ordinal', 'wrong-valuation'])('rejects incompatible or malformed timeline %s', (mutation) => {
        const result = datedCalculation();
        const timeline = result.assumptions.forecast?.timeline;
        if (!timeline) throw new Error('Expected dated fixture.');
        if (mutation === 'missing') delete result.assumptions.forecast?.timeline;
        if (mutation === 'old-model') result.model_version = 'fcff_dcf-v2';
        if (mutation === 'invalid-date') timeline.periods[0].period_end = '2027-02-30';
        if (mutation === 'invalid-ordinal') timeline.periods[0].ordinal = 2;
        if (mutation === 'wrong-valuation') timeline.valuation_date = '2026-11-24';
        expect(() => project(valuationReport({ service_result: result }))).toThrow(TypeError);
    });

    it('preserves opaque assumptions and legacy ordinal labels on a later system date', () => {
        const result = calculation({ assumptions: { forecast: { base_revenue: '1000000.0000000000001' }, retained: null } });
        const source = valuationReport({ service_result: result });
        const original = JSON.stringify(source);
        vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2045-01-01T00:00:00Z'));
        const report = project(source);
        if (report.kind !== 'valuation') throw new Error('Expected valuation.');
        expect(report.base.forecastTimeline).toEqual({ kind: 'ordinal' });
        expect(projectForecastSeries(report)[0].points.map((point) => point.label)).toEqual(['Year 1', 'Year 2', 'Year 3', 'Year 4', 'Year 5']);
        expect(JSON.stringify(source)).toBe(original);
        expect(JSON.parse(report.base.assumptionsJson)).toEqual(result.assumptions);
        vi.mocked(Date.now).mockRestore();
    });
    it('uses supplied forecast nodes and leaves a missing middle year as a gap with exact evidence', () => {
        const source = valuationReport();
        const node = calculation().nodes[0];
        if (!node) throw new Error('Expected node fixture.');
        source.service_result = calculation({ nodes: [
            { ...node, node_id: 'revenue_1', value: '331839000000', unit: 'currency' },
            { ...node, node_id: 'revenue_3', value: '30000', unit: 'currency' },
            { ...node, node_id: 'fcff_1', value: '-1000000000', unit: 'currency' },
        ] });
        const report = project(source);
        if (report.kind !== 'valuation') throw new Error('Expected valuation.');
        const series = projectForecastSeries(report);
        expect(series[0]?.points.map((point) => point.value?.raw ?? null)).toEqual(['331839000000', null, '30000', null, null]);
        const onSelectEvidence = vi.fn();
        render(<ValuationForecast report={report} onSelectEvidence={onSelectEvidence} />);
        const chart = screen.getByRole('figure', { name: 'Revenue trend' });
        expect(within(chart).getByLabelText('First forecast point coverage').textContent).toContain('Coverage unavailable: the service did not supply forecast periods.');
        const curves = [...chart.querySelectorAll('path.recharts-line-curve')].map((path) => path.getAttribute('d'));
        expect(curves.length).toBeGreaterThan(0);
        expect(curves.join(''), 'Isolated Year 1 and Year 3 points have no connecting line').not.toMatch(/[LC]/);
        const chartControls = within(chart);
        expect(chartControls.getAllByRole('button')).toHaveLength(2);
        expect(chartControls.queryByRole('button', { name: /Year 2/ })).toBeNull();
        const firstPoint = chartControls.getByRole('button', { name: /^Inspect Revenue · Year 1 · USD 331.84B$/ });
        fireEvent.mouseEnter(firstPoint);
        expect(chartControls.getByRole('status', { name: 'Revenue selected point' }).textContent).toContain('Year 1');
        const thirdPoint = chartControls.getByRole('button', { name: /^Inspect Revenue · Year 3 · USD 30,000.00$/ });
        fireEvent.focus(thirdPoint);
        expect(chartControls.getByRole('status', { name: 'Revenue selected point' }).textContent).toContain('Year 3');
        fireEvent.click(thirdPoint);
        expect(onSelectEvidence).toHaveBeenLastCalledWith(series[0]?.points[2].evidence);
        screen.getByText('331.839000');
        screen.getByText('0.000030');
        const table = within(screen.getByRole('region', { name: 'Forecast annual values' }));
        expect(table.getAllByRole('row')).toHaveLength(6);
        fireEvent.click(table.getByRole('button', { name: 'Inspect Calculation · revenue_3' }));
        expect(onSelectEvidence).toHaveBeenCalledWith(expect.objectContaining({ value: '30000', unit: 'currency', displayValue: '0.000030 USD B', inputDigest: report.base.binding.inputDigest, resultHash: report.base.binding.resultHash }));
        expect(screen.queryByText('FY2027')).toBeNull();
    });

    it('permits comparable annual history across distinct filing accessions and retains source periods', () => {
        const report = historicalReport([annualFact(2024), annualFact(2025)]);
        const history = projectHistoricalSeries(report)[0];
        expect(history?.kind).toBe('comparable');
        render(<ValuationHistory report={report} />);
        screen.getByRole('figure', { name: 'Revenue trend' });
        screen.getByText('2024-01-01 → 2024-12-31; 2025-01-01 → 2025-12-31', { exact: false });
    });

    it.each(['shares', 'ratio', 'unsupported-unit', 'iso4217:EUR'])('withholds uniformly unsupported monetary unit %s and keeps raw facts inspectable', (unit) => {
        const facts = [2024, 2025].map((year) => {
            const fact = annualFact(year, { value: '123456789', unit });
            return { ...fact, context: { ...fact.context, unit_qname: unit, measure: unit } };
        });
        const report = historicalReport(facts);
        const history = projectHistoricalSeries(report)[0];
        expect(history).toMatchObject({ kind: 'unavailable', reasons: expect.arrayContaining(['A numeric monetary value is missing or has unsupported units.']) });
        const onSelectEvidence = vi.fn();
        render(<><ValuationHistory report={report} /><FinancialFactsTable facts={report.facts} onSelectEvidence={onSelectEvidence} /></>);
        expect(screen.queryByRole('figure', { name: 'Revenue trend' })).toBeNull();
        expect(screen.queryByText('USD 123.46M')).toBeNull();
        expect(screen.getAllByText(`123456789 ${unit} · Format not defined`)).toHaveLength(2);
        fireEvent.click(screen.getAllByRole('button', { name: 'Inspect Service fact · revenue' })[0]);
        expect(onSelectEvidence).toHaveBeenCalledWith(expect.objectContaining({ value: '123456789', unit, displayValue: `123456789 ${unit} · Format not defined` }));
        expect(report.facts).toHaveLength(2);
    });

    it.each(['unit_qname', 'measure'] satisfies ('unit_qname' | 'measure')[])('withholds a trend when both annual contexts have the same conflicting %s', (key) => {
        const facts = [2024, 2025].map((year) => {
            const fact = annualFact(year, { value: '123456789' });
            return { ...fact, context: { ...fact.context, [key]: 'iso4217:EUR' } };
        });
        const report = historicalReport(facts);
        expect(report.facts.every((fact) => fact.evidence.displayValue === '123456789 USD · Format not defined')).toBe(true);
        expect(projectHistoricalSeries(report)[0]).toMatchObject({ kind: 'unavailable', reasons: expect.arrayContaining(['A numeric monetary value is missing or has unsupported units.']) });
        render(<ValuationHistory report={report} />);
        expect(screen.queryByRole('figure', { name: 'Revenue trend' })).toBeNull();
        screen.getByText('Revenue · trend unavailable');
    });

    it('withholds internally consistent foreign-currency facts from a report in another currency', () => {
        const facts = [2024, 2025].map((year) => {
            const fact = annualFact(year, { currency: 'EUR', unit: 'iso4217:EUR' });
            return { ...fact, context: { ...fact.context, unit_qname: 'iso4217:EUR', measure: 'iso4217:EUR' } };
        });
        expect(projectHistoricalSeries(historicalReport(facts))[0]).toMatchObject({ kind: 'unavailable', reasons: expect.arrayContaining(['Fact and report currencies must agree.']) });
    });

    it('rejects consistently instant revenue facts rather than treating snapshots as income periods', () => {
        const facts = [2024, 2025].map((year) => {
            const fact = annualFact(year);
            return { ...fact, instant: `${year}-12-31`, context: { ...fact.context, period_type: 'instant', instant: `${year}-12-31`, start_date: null, end_date: null } } satisfies ReturnType<typeof canonicalFact>;
        });
        const history = projectHistoricalSeries(historicalReport(facts))[0];
        expect(history).toMatchObject({ kind: 'unavailable', reasons: expect.arrayContaining(['Revenue and income trends require annual duration periods.']) });
    });
    it.each([
        ['currency', annualFact(2025, { currency: 'EUR' })],
        ['unit', annualFact(2025, { unit: 'shares' })],
        ['dimensions', annualFact(2025, { context: { ...annualFact(2025).context, dimensions: [{ name: 'SegmentAxis', member: 'CloudMember' }] } })],
        ['consolidation', annualFact(2025, { context: { ...annualFact(2025).context, consolidation_scope: 'parent' } })],
        ['issuer', annualFact(2025, { issuer_id: 'other-issuer' })],
        ['filing version', annualFact(2025, { filing_version: null })],
        ['instant', annualFact(2025, { instant: '2025-12-31', context: { ...annualFact(2025).context, period_type: 'instant', instant: '2025-12-31', start_date: null, end_date: null } })],
        ['duration', annualFact(2025, { period_start: '2025-10-01', context: { ...annualFact(2025).context, start_date: '2025-10-01' } })],
        ['amendment', annualFact(2025, { is_amendment: true, amendment_scope: 'unknown' })],
        ['gap', annualFact(2026)],
        ['duplicate period', annualFact(2024, { fact_id: 'alternative-version', filing_version: 'restated' })],
    ] as const)('withholds a trend for incompatible %s and explains why', (_reason, fact) => {
        const report = historicalReport([annualFact(2024), fact]);
        const history = projectHistoricalSeries(report)[0];
        expect(history?.kind).toBe('unavailable');
        render(<ValuationHistory report={report} />);
        expect(screen.queryByRole('figure', { name: 'Revenue trend' })).toBeNull();
        screen.getByText('Revenue · trend unavailable');
        expect(screen.getAllByText(/Full facts remain available below/).length).toBeGreaterThan(0);
        expect(report.facts).toHaveLength(2);
    });
});
