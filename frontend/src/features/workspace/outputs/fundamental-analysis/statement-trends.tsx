import type { EvidenceActionProps } from './report-value';
import { KEY_STATEMENT_TRENDS, type StatementTrend } from './statement-trend-model';
import { SeriesChart } from './valuation-series';

export function StatementTrendChart({ trend, onSelectEvidence }: EvidenceActionProps & { trend: StatementTrend }) {
    return <div className="min-w-0 space-y-2" aria-label={`${trend.label} published trend`}>
        <p className="text-xs text-muted-foreground">{trend.frequency === 'quarter' ? 'Quarterly' : trend.frequency === 'ttm' ? 'TTM' : 'Annual'} · {trend.periodBasis}</p>
        <SeriesChart series={trend} connectPoints={false} onSelectEvidence={onSelectEvidence} />
        <p className="text-xs text-muted-foreground">Published points use separate scales and remain unconnected. Review actual dates and source basis when comparing periods.</p>
        {trend.points.every((point) => point.value === null) && <p className="text-sm">Trend unavailable: no published values for this line item.</p>}
        {trend.limitations.length > 0 && <ul aria-label="Comparability limitations" className="space-y-1 text-xs text-muted-foreground [overflow-wrap:anywhere]">{trend.limitations.map((reason) => <li key={reason}>{reason}</li>)}</ul>}
        {trend.missing.length > 0 && <ul aria-label="Missing trend periods" className="space-y-1 text-xs text-muted-foreground [overflow-wrap:anywhere]">{trend.missing.map((item) => <li key={item.period}>{item.period} · {item.reason}</li>)}</ul>}
    </div>;
}

export function StatementKeyTrends({ trends, onSelectEvidence }: EvidenceActionProps & { trends: StatementTrend[] }) {
    return <section aria-label="Key financial trends" className="min-w-0 space-y-3">
        <h3 className="font-semibold">Key financial trends</h3>
        <p className="text-xs text-muted-foreground">Read published history at a glance. Activate a point to inspect the same value and period as the statements below. Use View trend beside any line item for more history.</p>
        <div className="grid min-w-0 gap-3 @min-[44rem]:grid-cols-2">{KEY_STATEMENT_TRENDS.map((metric) => {
            const trend = trends.find((item) => item.id === metric.id);
            return trend ? <StatementTrendChart key={trend.points[0]?.evidence?.id ?? trend.id} trend={trend} onSelectEvidence={onSelectEvidence} />
                : <p key={metric.id} className="rounded-md border border-dashed p-3 text-sm">{metric.label} · trend unavailable: this line item was not supplied.</p>;
        })}</div>
    </section>;
}
