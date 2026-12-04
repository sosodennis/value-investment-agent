import { useState } from 'react';
import { ChevronsUpDown } from 'lucide-react';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { Command, CommandItem, CommandList } from '@/components/ui/command';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import type { components } from '@/types/generated/api-contract';
import type { EvidenceSelection } from '../../workspace-evidence-inspector';
import { PEER_LABELS, type PeerComparisonModel, type PeerPeriod } from './peer-comparison-model';

export function PeerComparisonPanel({ attachment, model, periods, selectedCompany, onCompanyChange, onSelectEvidence }: {
    attachment: components['schemas']['StatementReadArtifactV3']['peers'];
    model: PeerComparisonModel | null; periods: PeerPeriod[]; selectedCompany: string | null;
    onCompanyChange: (company: string | null) => void; onSelectEvidence?: (item: EvidenceSelection) => void;
}) {
    const [pickerOpen, setPickerOpen] = useState(false);
    if (!attachment) return null;
    if (attachment.kind === 'failed') return <Alert variant="warning"><AlertTitle>Peer comparison unavailable</AlertTitle><AlertDescription>{attachment.message} The other financial statements remain available.</AlertDescription></Alert>;
    if (attachment.kind !== 'published' || !model) return <p className="text-xs text-muted-foreground">No reviewed operating peer comparison is published for this edition and frequency.</p>;
    const result = model.result;
    const included = result.cohort.members.filter((member) => member.kind === 'included');
    const companies = included.filter((member) => !selectedCompany || member.issuer_id === selectedCompany);
    const inspect = (item: EvidenceSelection) => <Button type="button" variant="ghost" className="h-auto min-h-10 max-w-full whitespace-normal px-1 text-left text-xs" aria-label={`Inspect ${item.title}`} onClick={() => onSelectEvidence?.(item)}>{item.displayValue ?? item.value}</Button>;
    return <section aria-label="Operating peer comparison" className="min-w-0 space-y-3">
        <div><h2 className="font-semibold">Operating peer comparison</h2><p className="text-xs text-muted-foreground">Reviewed electric vehicle manufacturers · reported consolidated GAAP · as of {result.cohort.cutoff_at}</p></div>
        <Popover open={pickerOpen} onOpenChange={setPickerOpen}>
            <PopoverTrigger asChild><Button type="button" role="combobox" aria-label="Peer comparison companies" aria-expanded={pickerOpen} variant="outline">{included.find((member) => member.issuer_id === selectedCompany)?.ticker ?? 'Target and reviewed peer'}<ChevronsUpDown aria-hidden="true" /></Button></PopoverTrigger>
            <PopoverContent align="start" className="p-0"><Command><CommandList>
                <CommandItem onSelect={() => { onCompanyChange(null); setPickerOpen(false); }}>Target and reviewed peer</CommandItem>
                {included.map((member) => <CommandItem key={member.issuer_id} onSelect={() => { onCompanyChange(member.issuer_id); setPickerOpen(false); }}>{member.ticker} · {member.company_name}</CommandItem>)}
            </CommandList></Command></PopoverContent>
        </Popover>
        {selectedCompany && !included.some((member) => member.issuer_id === selectedCompany) && <p role="alert" className="text-sm text-warning-foreground">The selected company is outside this saved peer set. Choose a reviewed company.</p>}
        {periods.length === 0 ? <p role="status" className="text-sm text-muted-foreground">This period is outside the reviewed annual peer coverage. The other statements remain available.</p> : <div role="region" aria-label="Peer operating metrics" tabIndex={0} className="max-w-full overflow-x-auto rounded-md border">
            <Table><TableHeader><TableRow><TableHead>Reported measure</TableHead>{periods.flatMap((period) => companies.map((member) => <TableHead key={`${member.issuer_id}:${period.start}`} className="min-w-40 text-right">{member.ticker}<span className="block text-xs font-normal">{period.start} to {period.end}</span><span className="block text-xs font-normal">{result.companies.find((company) => company.binding.scope.issuer_id === member.issuer_id)?.binding.scope.currency} · annual</span></TableHead>))}</TableRow></TableHeader>
                <TableBody>{Object.entries(PEER_LABELS).map(([metricId, label]) => <TableRow key={metricId}><TableCell>{label}</TableCell>{periods.flatMap((period) => companies.map((member) => {
                    const item = model.cells.find(({ cell }) => cell.issuer_id === member.issuer_id && cell.metric_id === metricId && cell.period.start === period.start && cell.period.end === period.end);
                    return <TableCell key={`${member.issuer_id}:${period.start}`} className="text-right font-mono tabular-nums">{item ? inspect(item.evidence) : 'Missing published measure'}</TableCell>;
                }))}</TableRow>)}</TableBody>
            </Table>
        </div>}
        <div className="space-y-2 text-xs">{result.cohort.members.map((member) => <div key={member.issuer_id}><span className="font-medium">{member.ticker} · {member.kind === 'included' ? member.issuer_id === result.cohort.target_issuer_id ? 'Target' : 'Included peer' : 'Excluded'}</span><p>{member.reason}</p>{model.sourceItems.filter((item) => item.title.startsWith(`${member.ticker} ·`)).map((item) => <span key={item.id}>{inspect(item)}</span>)}</div>)}</div>
        <div className="space-y-1 text-xs text-muted-foreground"><p>Reported lease and SBC accounting retained. No adjusted earnings, annualization or investment ranking.</p>{result.cohort.limitations.map((limitation) => <p key={limitation}>{limitation}</p>)}</div>
        <details className="text-xs"><summary className="min-h-10 cursor-pointer py-2 font-medium">Market multiples · unavailable or not applicable</summary><p className="text-muted-foreground">A quote and the required security or capital evidence must be available before a market multiple can be shown. Non-positive earnings make P/E not applicable.</p>{model.marketItems.filter((item) => companies.some((member) => item.title.startsWith(member.issuer_id)) && periods.some((period) => item.period === `${period.start} to ${period.end}`)).map((item) => <div key={item.id}><span>{item.title}</span>{inspect(item)}</div>)}</details>
    </section>;
}
