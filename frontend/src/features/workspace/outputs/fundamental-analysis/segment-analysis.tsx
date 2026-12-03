import { Button } from '@/components/ui/button';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import type { components } from '@/types/generated/api-contract';
import type { EvidenceSelection } from '../../workspace-evidence-inspector';
import type { SegmentAnalysisModel } from './segment-analysis-model';

type Row = SegmentAnalysisModel['rows'][number] | SegmentAnalysisModel['calculationRows'][number];

function EvidenceButton({ item, onSelectEvidence }: { item: EvidenceSelection; onSelectEvidence?: (item: EvidenceSelection) => void }) {
    return <Button type="button" variant="ghost" className="h-auto min-h-10 max-w-full justify-start whitespace-normal px-1 text-left text-xs" aria-label={`Inspect ${item.title}`} onClick={() => onSelectEvidence?.(item)}>
        <span className="[overflow-wrap:anywhere]">{item.displayValue ?? item.value}</span>
    </Button>;
}

function SegmentTable({ rows, model, selectedPeriod, label, onSelectEvidence }: {
    rows: Row[]; model: SegmentAnalysisModel; selectedPeriod: string | null; label: string;
    onSelectEvidence?: (item: EvidenceSelection) => void;
}) {
    const periods = model.result.periods.filter((period) => !selectedPeriod || period.period_id === selectedPeriod);
    if (periods.length === 0) return <p role="status" className="text-sm text-muted-foreground">This statement period is outside the reviewed FY2023/FY2024 annual segment coverage. The other statements remain available.</p>;
    return <div role="region" aria-label={label} tabIndex={0} className="max-w-full overflow-x-auto rounded-md border">
        <Table><TableHeader><TableRow><TableHead scope="col" className="min-w-52">Measure and definition</TableHead>{periods.map((period) => <TableHead scope="col" className="min-w-36 text-xs" key={period.period_id}>
            {period.fiscal_label}<span className="block font-mono font-normal tabular-nums">{period.start}<br />{period.end}</span>
        </TableHead>)}</TableRow></TableHeader><TableBody>{rows.map((row) => <TableRow key={row.key}>
            <TableHead scope="row" className="max-w-72 whitespace-normal text-xs">{row.label}</TableHead>
            {periods.map((period) => {
                const item = row.cells.find((cell) => cell.period.period_id === period.period_id)?.evidence;
                return <TableCell key={period.period_id} className="font-mono text-xs tabular-nums">{item ? <EvidenceButton item={item} onSelectEvidence={onSelectEvidence} /> : <span>Unavailable</span>}</TableCell>;
            })}
        </TableRow>)}</TableBody></Table>
    </div>;
}

export function SegmentAnalysisPanel({ attachment, model, selectedPeriod, onSelectEvidence }: {
    attachment: components['schemas']['StatementReadArtifactV3']['segments'];
    model: SegmentAnalysisModel | null; selectedPeriod: string | null;
    onSelectEvidence?: (item: EvidenceSelection) => void;
}) {
    if (!model) return <section aria-label="Segments and business drivers" className="min-w-0 border-b pb-4">
        <h3 className="font-semibold">Segments and business drivers</h3>
        {attachment?.kind === 'failed' ? <Alert variant="warning"><AlertTitle>Segment analysis unavailable</AlertTitle><AlertDescription>{attachment.message} Code: {attachment.code}. Published statements remain available.</AlertDescription></Alert>
            : <p className="mt-2 text-sm text-muted-foreground">No segment publication is attached to this exact annual edition. Initial coverage is reviewed Apple and Microsoft FY2023/FY2024 annual disclosures. Quarterly, TTM and other periods have no implied segment coverage.</p>}
    </section>;
    const groups = [
        { kind: 'geographic_reportable_segment', title: 'Geographically managed reportable segments' },
        { kind: 'business_reportable_segment', title: 'Business reportable segments' },
        { kind: 'product_service', title: 'Product and service measures' },
        { kind: 'reconciling_item', title: 'Reported reconciliation adjustments and subtotal' },
        { kind: 'consolidated', title: 'Consolidated observations' },
    ];
    return <section aria-label="Segments and business drivers" className="min-w-0 space-y-4 border-b pb-5">
        <h3 className="font-semibold">Segments and business drivers</h3>
        <p className="text-sm text-muted-foreground">Reviewed annual disclosure · FY2023/FY2024 · {model.result.binding.scope.currency}. Activate a value, comparison or judgment to inspect exact values, definitions and original-source evidence.</p>
        <div className="space-y-1 rounded-md border bg-muted/10 p-3 text-xs text-muted-foreground">
            <p>Reported facts, service calculations and retrospective research judgments appear separately. Segment income is an issuer-defined performance measure; corporate adjustments remain explicit. These results do not establish valuation eligibility.</p>
            <p>Source cutoff {model.result.binding.cutoff_at}. Definition versions follow each original disclosure. Apple retains its 52/53-week difference without a YoY growth value. Matching segment names across originals do not authorize a trend.</p>
            <EvidenceButton item={model.industryItem} onSelectEvidence={onSelectEvidence} />
        </div>
        <div className="space-y-3"><h4 className="text-sm font-semibold">Reported disclosure facts</h4>
            {groups.map((group) => {
                const rows = model.rows.filter((row) => row.kind === group.kind);
                return rows.length > 0 && <div key={group.kind} className="min-w-0 space-y-2"><h5 className="text-xs font-medium">{group.title}</h5>
                    <SegmentTable rows={rows} model={model} label={group.title} selectedPeriod={selectedPeriod} onSelectEvidence={onSelectEvidence} />
                    {group.kind === 'product_service' && <p className="text-xs text-muted-foreground">Product/service categories are distinct from reportable segments. Microsoft Server products and cloud services includes more than Azure.</p>}
                </div>;
            })}
        </div>
        <div className="min-w-0 space-y-2"><h4 className="text-sm font-semibold">Service calculations and complete-set reconciliation</h4>
            <p className="text-xs text-muted-foreground">Margins and shares use matching reported operands. A zero reconciliation residual means the declared complete set and reported adjustments match; it is not a quality score. Inspect unavailable growth for its comparison reason.</p>
            <SegmentTable rows={model.calculationRows} model={model} label="Segment calculations" selectedPeriod={selectedPeriod} onSelectEvidence={onSelectEvidence} />
        </div>
        <div className="space-y-2"><h4 className="text-sm font-semibold">Drivers, risks and research judgment</h4>
            {model.claimItems.map((item) => <div key={item.id} className="min-w-0 space-y-1 border-l-2 pl-3 text-sm">
                <p className="text-xs font-medium text-muted-foreground">{item.source} · retrospective analysis authored {item.modifiedAt}</p>
                <h5 className="font-medium">{item.title}</h5><EvidenceButton item={item} onSelectEvidence={onSelectEvidence} />
                <p className="text-xs text-muted-foreground">{item.rationale}</p>
            </div>)}
        </div>
        <div className="space-y-2"><h4 className="text-sm font-semibold">KPI availability</h4>
            <p className="text-xs text-muted-foreground">These measures have no supplied number. The absence review covers only the named retained originals; no proxy or zero is substituted.</p>
            {model.missingItems.map((item) => <div key={item.id}><p className="text-xs font-medium">{item.title}</p><EvidenceButton item={item} onSelectEvidence={onSelectEvidence} /></div>)}
        </div>
        <details className="min-w-0"><summary className="cursor-pointer rounded-sm py-2 text-sm font-medium focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">Comparison definitions and original versions</summary>
            <div className="space-y-2 text-xs">{model.comparisonItems.map((item) => <div key={item.id}><p className="font-medium">{item.title}</p><EvidenceButton item={item} onSelectEvidence={onSelectEvidence} /></div>)}</div>
            <h5 className="mt-3 text-xs font-semibold">Separately retained FY2023 original observations</h5>
            <p className="my-2 text-xs text-muted-foreground">These original figures are preserved for inspection and are not substituted for the selected later comparative columns.</p>
            <div className="grid min-w-0 gap-2 @min-[40rem]:grid-cols-2">{model.originalItems.map((item) => <div key={item.id} className="min-w-0 text-xs"><p>{item.title}</p><EvidenceButton item={item} onSelectEvidence={onSelectEvidence} /></div>)}</div>
        </details>
    </section>;
}
