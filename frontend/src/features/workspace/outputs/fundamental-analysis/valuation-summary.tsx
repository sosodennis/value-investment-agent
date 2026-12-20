import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import type { CapitalBridgeModel, FundamentalValuationModel } from './fundamental-report-model';
import type { EvidenceSelection } from '../../workspace-evidence-inspector';
import { ExactValue, InspectionValue, type EvidenceActionProps } from './report-value';

export function ValuationSummary({ report, onSelectEvidence }: EvidenceActionProps & { report: FundamentalValuationModel }) {
    const bridge = report.preparationSummary?.capitalBridge ?? null;
    const complete = bridge?.displayAsComplete === true;
    const verified = bridge?.displayVerified === true;
    const enterpriseValue = report.base.nodes.find((node) => node.id === 'enterprise_value');
    const equityValue = report.base.nodes.find((node) => node.id === 'equity_value');
    const dilutedShares = report.base.nodes.find((node) => node.id === 'diluted_shares');
    const perShareValue = report.base.nodes.find((node) => node.id === 'per_share_value');
    return (
        <section aria-label="Valuation result" className="space-y-4 border-b pb-5">
            <div className="grid gap-4 @min-[36rem]:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
                <div className="min-w-0 rounded-md border bg-card p-4">
                    <h3 className="text-sm text-muted-foreground">{verified ? 'Verified per-share value' : complete ? 'Provisional per-share estimate' : 'Per-share value · withheld'}</h3>
                    <p className="mt-2 text-xl font-semibold @min-[36rem]:text-2xl">
                        <ExactValue amount={report.base.perShare} onSelectEvidence={onSelectEvidence} />
                    </p>
                    <p className="mt-3 text-xs text-muted-foreground">As of {report.base.valuationDate}</p>
                </div>
                <div className="min-w-0 space-y-3 py-1">
                    <div>
                        <h3 className="text-sm text-muted-foreground">Total equity value</h3>
                        <p className="mt-1 text-base font-semibold">
                            <ExactValue amount={report.base.equity} onSelectEvidence={onSelectEvidence} />
                        </p>
                    </div>
                    <dl className="grid gap-2 text-xs">
                        <div className="flex flex-wrap items-center gap-2">
                            <dt className="text-muted-foreground">Calculation</dt>
                            <dd>
                                <Badge variant="outline">{report.base.status}</Badge>
                            </dd>
                        </div>
                        <div className="flex flex-wrap items-center gap-2">
                            <dt className="text-muted-foreground">Base quality</dt>
                            <dd>
                                <Badge variant={report.base.quality === 'verified' ? 'success' : 'warning'}>
                                    {report.base.quality}
                                </Badge>
                            </dd>
                        </div>
                        <div>
                            <dt className="text-muted-foreground">Model</dt>
                            <dd className="mt-0.5 break-words">
                                {report.modelId} · {report.modelVersion}
                            </dd>
                        </div>
                    </dl>
                </div>
            </div>
            <section aria-label="Enterprise to equity bridge" className="space-y-3">
                <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-sm font-semibold">Enterprise-to-equity bridge</h3>
                    {bridge && <>
                        <Badge variant={bridge.status === 'complete' ? 'success' : 'warning'}>Required bridge roles · {bridge.status}</Badge>
                        <Badge variant={bridge.supportingStatus === 'complete' ? 'outline' : 'warning'}>Supporting evidence · {bridge.supportingStatus}</Badge>
                        <Badge variant={bridge.valuationEligibility === 'eligible' ? 'success' : 'warning'}>Eligibility · {bridge.valuationEligibility.replaceAll('_', ' ')}</Badge>
                        <Badge variant={bridge.calculationReadiness === 'verified' ? 'success' : bridge.calculationReadiness === 'provisional' ? 'warning' : 'outline'}>Calculation readiness · {bridge.calculationReadiness.replaceAll('_', ' ')}</Badge>
                    </>}
                </div>
                {!bridge ? (
                    <Alert variant="warning">
                        <AlertTitle>Capital bridge evidence unavailable</AlertTitle>
                        <AlertDescription>Equity value, diluted shares, and per-share value are withheld because this artifact has no issuer and model bound capital-role evidence.</AlertDescription>
                    </Alert>
                ) : (
                    <>
                        {complete && !verified && <Alert variant="warning">
                            <AlertTitle>Provisional estimate</AlertTitle>
                            <AlertDescription>
                                The Service completed every required and supporting bridge role. The annual history rule remains unvalidated, so this estimate is not verified or calibrated.
                                {bridge.calculationLimitations.length > 0 && <span className="mt-1 block">Limitations · {bridge.calculationLimitations.join(', ')}</span>}
                            </AlertDescription>
                        </Alert>}
                        {!complete && <Alert variant="warning">
                            <AlertTitle>Partial valuation output</AlertTitle>
                            <AlertDescription>
                                {bridge.displayEquity ? 'Diluted shares and per-share value are withheld until the Service supplies a bound, calculation-ready share result.' : 'Equity value, diluted shares, and per-share value are withheld until required and supporting role evidence is complete and bound to this calculation.'}
                                {bridge.missingEvidence.length > 0 && <span className="mt-1 block">Missing evidence · {bridge.missingEvidence.join(', ')}</span>}
                                {bridge.issueCodes.length > 0 && <span className="mt-1 block">Issues · {bridge.issueCodes.join(', ')}</span>}
                                {bridge.supportingMissingEvidence.length > 0 && <span className="mt-1 block">Supporting evidence not established · {bridge.supportingMissingEvidence.join(', ')}</span>}
                                {bridge.supportingIssueCodes.length > 0 && <span className="mt-1 block">Supporting evidence issues · {bridge.supportingIssueCodes.join(', ')}</span>}
                                {!bridge.boundToCalculation && <span className="mt-1 block">The bridge evidence does not match this calculation artifact.</span>}
                            </AlertDescription>
                        </Alert>}
                        <dl className="divide-y rounded-md border text-sm">
                            <BridgeValueRow label="Enterprise value" movement="calculated" evidence={enterpriseValue?.evidence} onSelectEvidence={onSelectEvidence} />
                            <CapitalBridgeRows bridge={bridge} onSelectEvidence={onSelectEvidence} />
                            <BridgeValueRow label="Equity value" movement="calculated" status={bridge.displayVerified ? 'verified' : bridge.displayEquity ? 'provisional' : 'withheld'} evidence={bridge.displayEquity ? equityValue?.evidence : undefined} onSelectEvidence={onSelectEvidence} />
                            <BridgeValueRow label="Diluted shares" movement="denominator" status={bridge.displayVerified ? 'verified' : bridge.displayPerShare ? 'provisional' : 'withheld'} evidence={bridge.displayPerShare ? dilutedShares?.evidence : undefined} onSelectEvidence={onSelectEvidence} />
                            <BridgeValueRow label="Per-share value" movement="calculated" status={bridge.displayVerified ? 'verified' : bridge.displayPerShare ? 'provisional' : 'withheld'} evidence={bridge.displayPerShare ? perShareValue?.evidence : undefined} onSelectEvidence={onSelectEvidence} />
                        </dl>
                        <p className="text-xs text-muted-foreground">Model · {bridge.modelId} · {bridge.modelVersion} · Valuation cutoff · {bridge.valuationTimestamp}</p>
                    </>
                )}
            </section>
            {report.uncertainty.kind === 'provided' && report.uncertainty.quantiles.length > 0 && <dl aria-label="Model quantile summary" className="grid gap-3 @min-[26rem]:grid-cols-3">
                {report.uncertainty.quantiles.filter((item) => item.aliasOf === null).map((quantile) => <div key={quantile.label} className="min-w-0 border-l pl-3">
                    <dt className="text-xs text-muted-foreground">{quantile.label === 'p50' && report.uncertainty.kind === 'provided' && report.uncertainty.mode === 'sampled' ? 'Monte Carlo median · P50' : `Model quantile ${quantile.label.toUpperCase()}`}</dt>
                    <dd className="mt-1 text-sm"><InspectionValue evidence={quantile.evidence} onSelectEvidence={onSelectEvidence} /></dd>
                </div>)}
            </dl>}
            {(report.base.issueCodes.length > 0 || report.base.missingEvidence.length > 0) && (
                <Alert variant="warning">
                    <AlertTitle>Base calculation limitations</AlertTitle>
                    <AlertDescription>
                        {report.base.issueCodes.length > 0 && (
                            <span className="block break-words">{report.base.issueCodes.join(', ')}</span>
                        )}
                        {report.base.missingEvidence.length > 0 && (
                            <span className="block break-words">
                                Missing evidence · {report.base.missingEvidence.join(', ')}
                            </span>
                        )}
                    </AlertDescription>
                </Alert>
            )}
        </section>
    );
}

export function CapitalBridgeRows({ bridge, onSelectEvidence }: EvidenceActionProps & { bridge: CapitalBridgeModel }) {
    return <>
        {bridge.rows.map((row) => <BridgeValueRow
            key={row.role}
            label={row.role.replaceAll('_', ' ')}
            movement={`${row.movement === 'add' ? 'add' : row.movement === 'subtract' ? 'subtract' : row.movement === 'denominator' ? 'share denominator' : 'memo'} · ${row.requiredForOutput ? 'required role' : 'supporting evidence'}`}
            status={row.status}
            evidence={row.evidence}
            onSelectEvidence={onSelectEvidence}
        />)}
    </>;
}

function BridgeValueRow({ label, movement, status, evidence, emptyLabel, onSelectEvidence }: EvidenceActionProps & {
    label: string;
    movement: string;
    status?: string;
    evidence?: EvidenceSelection;
    emptyLabel?: string;
}) {
    return <div className="grid min-w-0 gap-2 px-3 py-2 @min-[36rem]:grid-cols-[minmax(0,2fr)_minmax(0,1fr)_minmax(0,2fr)] @min-[36rem]:items-center">
        <dt className="min-w-0 break-words capitalize">{label}</dt>
        <dd className="text-xs text-muted-foreground">{movement}{status ? ` · ${status.replaceAll('_', ' ')}` : ''}</dd>
        <dd className="min-w-0 text-sm font-medium">{evidence ? <InspectionValue evidence={evidence} onSelectEvidence={onSelectEvidence} /> : <span className="text-muted-foreground">{emptyLabel ?? 'Unavailable'}</span>}</dd>
    </div>;
}
