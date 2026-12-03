import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import type { components } from '@/types/generated/api-contract';
import type { EvidenceActionProps } from './report-value';
import { SeriesChart } from './valuation-series';
import { healthSemantic, healthStatus, type HealthOverviewModel } from './health-overview-model';

export function HealthOverview({ health, model, selectedPeriod, onSelectEvidence }: EvidenceActionProps & {
    health: components['schemas']['StatementReadArtifactV3']['health']; model: HealthOverviewModel | null; selectedPeriod: string | null;
}) {
    const [historiesOpen, setHistoriesOpen] = useState(false);
    if (!model) return <section aria-label="Financial health overview" className="min-w-0 border-b pb-4">
        <h3 className="font-semibold">Financial health overview</h3>
        {health?.kind === 'failed' ? <Alert variant="warning"><AlertTitle>Health metrics unavailable</AlertTitle>
            <AlertDescription>{health.message} Code: {health.code}. The saved statements remain available. Select the edition again to explicitly retry this published read.</AlertDescription></Alert>
            : <p className="mt-2 text-sm text-muted-foreground">{health ? 'No published health result is configured for this organization and exact statement selection.' : 'This saved report has no health publication attached. Choose a prepared edition to read any configured published health result.'} No calculation starts while reading.</p>}
    </section>;
    const periods = selectedPeriod ? model.periods.filter((period) => period.period_id === selectedPeriod) : model.periods;
    const unavailable = model.result.metrics.filter((metric) => metric.status !== 'available' && periods.some((period) => period.period_id === metric.period_id));
    const limitations = [...new Set(unavailable.map((metric) => healthStatus(metric)))];
    return <section aria-label="Financial health overview" className="min-w-0 space-y-3 border-b pb-5">
        <h3 className="font-semibold">Financial health overview</h3>
        <p className="text-sm text-muted-foreground">Published diagnostic metrics · {model.result.binding.frequency} · {model.currency}. Values are rounded for reading; activate any value or unavailable result for its exact formula, inputs and sources.</p>
        <div className="space-y-2 rounded-md border bg-muted/10 p-3 text-xs text-muted-foreground">
            <p>FCF means operating cash flow minus gross cash PP&amp;E purchases. It is not free cash flow to firm (FCFF). CFO retains its reported SBC reconciliation.</p>
            <p>ROIC uses reported tax and average book invested capital, with leases excluded and R&amp;D expensed. Net debt excludes leases and securities. Interest coverage requires gross expense. Fiscal-end outstanding shares and diluted weighted-average shares measure different bases.</p>
            <p>No overall score, investment rating or valuation qualification is supplied. Missing information does not imply poor financial health. Growth retains actual 52/53-week fiscal years without normalization.</p>
            {limitations.length > 0 && <p role="status">Data limitations · {limitations.join(' · ')}. Supplemental annual coverage is limited to reviewed Apple/Microsoft FY2023/FY2024; quarterly/TTM policy supports growth, operating margin, CFO/net income and endpoint current ratio.</p>}
        </div>
        {periods.length === 0 ? <p role="status">The selected statement period is not present in this health publication.</p> : <>
            <p className="text-xs text-muted-foreground">Published values appear side by side. No change is calculated here. Each YoY metric uses its own service-supplied comparison period. Scroll the table horizontally to read every returned period.</p>
            <div role="region" aria-label="Health metrics by actual period" tabIndex={0} className="max-w-full overflow-x-auto rounded-md border">
                <Table><TableHeader><TableRow><TableHead scope="col" className="min-w-48">Metric</TableHead>{periods.map((period) => <TableHead scope="col" key={period.period_id} className="min-w-36 font-mono text-xs tabular-nums">
                    {period.fiscal_label}<span className="block font-sans font-normal">{period.start ?? 'As of'}<br />{period.end}</span>
                </TableHead>)}</TableRow></TableHeader>
                    <TableBody>{model.groups.flatMap((group) => [
                        <TableRow key={group}><TableHead scope="rowgroup" colSpan={periods.length + 1} className="h-9 bg-muted/40 text-xs font-semibold">{group}</TableHead></TableRow>,
                        ...model.rows.filter((row) => row.group === group).map((row) => <TableRow key={row.id}>
                            <TableHead scope="row" className="max-w-56 whitespace-normal text-xs">{row.label}</TableHead>
                            {periods.map((period) => {
                                const cell = row.cells.find((item) => item.period.period_id === period.period_id);
                                return <TableCell key={period.period_id} className="align-top">{cell && <Button type="button" variant="ghost" className="h-auto min-h-11 w-full max-w-52 justify-start whitespace-normal px-1 text-left text-xs" aria-label={`Inspect ${cell.evidence.title}`} onClick={() => onSelectEvidence?.(cell.evidence)}>
                                    <span><span className={cell.metric.status === 'available' ? 'whitespace-nowrap font-mono tabular-nums' : 'text-muted-foreground'}>{cell.evidence.displayValue}</span>
                                        <span className="mt-1 block font-sans text-[11px] text-muted-foreground">{cell.metric.status === 'available' ? healthStatus(cell.metric) : cell.metric.status.replaceAll('_', ' ')}</span></span>
                                </Button>}</TableCell>;
                            })}
                        </TableRow>),
                    ])}</TableBody>
                </Table>
            </div>
            <details open={historiesOpen} onToggle={(event) => setHistoriesOpen(event.currentTarget.open)} className="min-w-0"><summary className="cursor-pointer rounded-sm py-2 text-sm font-medium focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">Published metric histories</summary>
                <p className="my-2 text-xs text-muted-foreground">Histories include all returned periods, even when the main table is filtered. Separate published points preserve unavailable periods without asserting continuous or normalized comparability. Each chart has its complete values below.</p>
                {historiesOpen && <div className="grid min-w-0 gap-3 @min-[40rem]:grid-cols-2">{model.rows.map((row) => <div key={row.id} className="min-w-0">
                    <SeriesChart series={row.series} semantic={healthSemantic(row.id, model.currency)} connectPoints={false} onSelectEvidence={onSelectEvidence} />
                    <div role="region" aria-label={`${row.label} history values`} tabIndex={0} className="mt-2 max-w-full overflow-x-auto rounded-md border">
                        <Table><TableHeader><TableRow><TableHead scope="col">Actual period</TableHead><TableHead scope="col">Published value or state</TableHead></TableRow></TableHeader>
                            <TableBody>{row.cells.map((cell) => <TableRow key={cell.period.period_id}>
                                <TableHead scope="row" className="whitespace-normal text-xs">{cell.period.fiscal_label}<span className="block font-normal">{cell.period.start ?? 'As of'} to {cell.period.end}</span></TableHead>
                                <TableCell><Button type="button" variant="ghost" className="h-auto min-h-11 whitespace-normal px-1 text-left text-xs" aria-label={`Inspect history ${cell.evidence.title}`} onClick={() => onSelectEvidence?.(cell.evidence)}>{cell.evidence.displayValue}</Button></TableCell>
                            </TableRow>)}</TableBody>
                        </Table>
                    </div>
                    {row.cells.some((cell) => cell.metric.status !== 'available') && <p className="mt-1 text-xs text-muted-foreground">Unavailable: {row.cells.filter((cell) => cell.metric.status !== 'available').map((cell) => `${cell.period.fiscal_label} · ${healthStatus(cell.metric)}`).join('; ')}</p>}
                </div>)}</div>}
            </details>
        </>}
    </section>;
}
