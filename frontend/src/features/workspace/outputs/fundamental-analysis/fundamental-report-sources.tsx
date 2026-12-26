import type { FundamentalReportModel } from './fundamental-report-model';
import { InspectionValue, type EvidenceActionProps } from './report-value';

export function FundamentalReportSources({
    report,
    onSelectEvidence,
}: EvidenceActionProps & { report: FundamentalReportModel }) {
    const preparation = report.kind === 'valuation' || report.kind === 'preparation-outcome' ? report.preparationSummary : null;
    return (
        <details className="rounded-md border p-3 text-sm">
            <summary className="cursor-pointer font-semibold">Sources &amp; method</summary>
            <div className="mt-4 space-y-4">
                <dl className="grid gap-3 @min-[36rem]:grid-cols-2">
                    <Metadata label="Thread" value={report.identity.threadId} />
                    <Metadata label="Run" value={report.identity.runId} />
                    <Metadata label="Artifact" value={report.identity.artifactId} />
                    <Metadata label="Preparation digest" value={report.identity.preparationDigest} />
                </dl>
                {preparation?.capitalCompleteness.kind === 'provided' && preparation.capitalCompleteness.limitations.length > 0 && <div className="space-y-2">
                    <h3 className="text-sm font-semibold">Retained capital policy limitations</h3>
                    {preparation.capitalCompleteness.limitations.map((limitation) => <p key={limitation} className="text-xs text-muted-foreground">{limitation}</p>)}
                </div>}
                {preparation && (
                    <div className="space-y-3 border-t pt-3">
                        <dl className="grid gap-3 @min-[36rem]:grid-cols-2">
                            <Metadata label="Prepared model" value={`${preparation.modelId} · ${preparation.modelVersion}`} />
                            <Metadata label="Preparation policy" value={`${preparation.policyId} · ${preparation.policyVersion}`} />
                            <Metadata label="Preparation status" value={preparation.status} />
                        </dl>
                        {preparation.companyFactsRoleEvidence && (
                            <div className="col-span-full space-y-3 border-t pt-3">
                                <h3 className="text-sm font-semibold">
                                    SEC CompanyFacts observations · {preparation.companyFactsRoleEvidence.status} · eligibility {preparation.companyFactsRoleEvidence.eligibility}
                                </h3>
                                <dl className="grid gap-3 @min-[36rem]:grid-cols-2">
                                    <Metadata label="Base preparation digest" value={preparation.basePreparationDigest} />
                                    <Metadata label="CompanyFacts response SHA-256" value={preparation.companyFactsRoleEvidence.capture?.source_hash ?? null} />
                                    <Metadata label="CompanyFacts source URI" value={preparation.companyFactsRoleEvidence.capture?.source_uri ?? null} />
                                    <Metadata label="SEC source terms" value={preparation.companyFactsRoleEvidence.capture?.terms_reference ?? null} />
                                    <Metadata label="Role map" value={`${preparation.companyFactsRoleEvidence.role_map_version} · ${preparation.companyFactsRoleEvidence.role_map_digest}`} />
                                    <Metadata label="Source capture time" value={preparation.companyFactsRoleEvidence.capture?.captured_at ?? null} />
                                    <Metadata label="Valuation cutoff" value={preparation.companyFactsRoleEvidence.valuation_timestamp} />
                                </dl>
                                <div className="space-y-2">
                                    <h4 className="text-xs font-semibold">Required role results</h4>
                                    <dl className="grid gap-2 @min-[36rem]:grid-cols-2">
                                        {preparation.companyFactsRoleEvidence.roles.map((item) => (
                                            <div key={item.role} className="rounded border p-2">
                                                <dt className="text-xs font-medium">{item.role} · {item.status}</dt>
                                                <dd className="mt-1 text-xs text-muted-foreground">{item.issue_codes.join(', ') || 'No role issues recorded'}</dd>
                                            </div>
                                        ))}
                                    </dl>
                                </div>
                                <div className="space-y-2">
                                    <h4 className="text-xs font-semibold">Original filing witnesses</h4>
                                    {preparation.companyFactsRoleEvidence.filing_witnesses.map((item) => (
                                        <div key={`${item.accession_number}:${item.source_hash}`} className="space-y-1 rounded border p-2 text-xs text-muted-foreground">
                                            <p className="break-all">{item.form} · {item.accession_number} · filed {item.filing_date ?? 'date unavailable in retained filing witness'}</p>
                                            <p className="break-all">{item.source_uri}</p>
                                            <p className="break-all">Filing SHA-256 · {item.source_hash}</p>
                                            <p>Retained availability {item.available_at} · retained filing timestamp {item.filed_at} · {item.filing_date ? 'date bound' : 'date unbound'}</p>
                                        </div>
                                    ))}
                                </div>
                                <div className="space-y-2">
                                    <h4 className="text-xs font-semibold">Source observations</h4>
                                    {preparation.companyFactsRoleEvidence.observations.length > 0 ? (
                                        <dl className="divide-y">
                                            {preparation.companyFactsRoleEvidence.observations.map((item) => (
                                                <div key={item.observation_id} className="grid gap-2 py-2 @min-[36rem]:grid-cols-[minmax(0,1fr)_minmax(0,2fr)]">
                                                    <dt className="break-words text-xs font-medium">{item.role} · {item.observation_status}</dt>
                                                    <dd className="space-y-1 text-xs text-muted-foreground">
                                                        <p>{item.value ?? 'Nil value'} {item.unit} · {item.period_start ?? 'Instant'} → {item.period_end}</p>
                                                        <p className="break-all">{item.label ?? item.concept} · {item.concept}</p>
                                                        <p>{item.accession_number} · filed {item.filing_date}</p>
                                                        <p>Mapping identity · {item.mapping_identity} · occurrence {item.source_occurrence_index}</p>
                                                        <p className="break-all">CompanyFacts SHA-256 · {item.content_hash}</p>
                                                        <p>Available {item.available_at ?? 'unbound'} · captured {item.captured_at} · cutoff {item.cutoff_at}</p>
                                                        <p>Context and dimensions · {item.context_status} · {item.dimensions_status}</p>
                                                        {item.issue_codes.length > 0 && <p>{item.issue_codes.join(', ')}</p>}
                                                    </dd>
                                                </div>
                                            ))}
                                        </dl>
                                    ) : (
                                        <p className="text-xs text-muted-foreground">No CompanyFacts observations were admitted to the candidate artifact.</p>
                                    )}
                                </div>
                                <p className="text-xs text-muted-foreground">{preparation.companyFactsRoleEvidence.issue_codes.join(', ') || 'No artifact issue codes recorded'}</p>
                            </div>
                        )}
                    </div>
                )}
                {report.kind === 'facts-only' && (
                    <dl className="grid gap-3 border-t pt-3 @min-[36rem]:grid-cols-2">
                        <Metadata label="Snapshot" value={report.snapshotId} />
                        <Metadata label="Valuation date" value={report.valuationDate} />
                    </dl>
                )}
                {report.kind === 'conditional-enterprise-value' && (
                    <>
                        <dl className="grid gap-3 border-t pt-3 @min-[36rem]:grid-cols-2">
                            <Metadata label="Operating source snapshot" value={report.snapshotId} />
                            <Metadata label="Operating source snapshot digest" value={report.snapshotDigest} />
                            <Metadata label="Ticker identity snapshot" value={report.identityBindingSnapshotId} />
                            <Metadata label="Ticker identity snapshot digest" value={report.identityBindingSnapshotDigest} />
                            <Metadata label="Data release digest" value={report.releaseDigest} />
                            <Metadata label="Valuation cutoff" value={report.valuationTimestamp} />
                            <Metadata label="Model" value={`${report.modelId} · ${report.modelVersion}`} />
                            <Metadata label="Output digest" value={report.outputDigest} />
                        </dl>
                        <div className="space-y-3 border-t pt-3">
                            <h3 className="text-sm font-semibold">Scenario assumptions and evidence</h3>
                            {report.scenarioValues.map((scenario) => (
                                <section key={scenario.scenarioId} className="space-y-3 rounded-md border p-3">
                                    <div>
                                        <h4 className="text-sm font-medium">{scenario.scenarioId}</h4>
                                        <p className="mt-1 text-xs text-muted-foreground">{scenario.rationale}</p>
                                        <p className="mt-1 break-all font-mono text-xs text-muted-foreground">Evidence digests · {scenario.evidenceDigests.join(', ') || 'Unavailable'}</p>
                                    </div>
                                    <dl className="grid gap-2 @min-[36rem]:grid-cols-2">
                                        {scenario.marketPolicy.inputs.map((input) => (
                                            <div key={input.field} className="rounded border p-2">
                                                <dt className="text-xs text-muted-foreground">{input.field.replaceAll('_', ' ')}</dt>
                                                <dd className="mt-1 font-mono text-xs">{input.value}</dd>
                                            </div>
                                        ))}
                                    </dl>
                                    <div className="space-y-2">
                                        <h5 className="text-xs font-semibold">Market policy evidence · {scenario.marketPolicy.version} · {scenario.marketPolicy.capitalWeightBasis}</h5>
                                        {scenario.marketPolicy.evidence.map((evidence) => (
                                            <div key={evidence.field} className="space-y-1 rounded border p-2 text-xs text-muted-foreground">
                                                <p className="font-medium text-foreground">{evidence.field.replaceAll('_', ' ')} · {evidence.method}</p>
                                                <p>As of {evidence.asOf ?? 'undated'} · available {evidence.availableAt ?? 'undated'} · captured {evidence.capturedAt ?? 'undated'}</p>
                                                <p className="break-all">Source IDs · {evidence.sourceIds.join(', ') || 'None supplied'}</p>
                                                <p className="break-all">Source references · {evidence.sourceRefs.join(', ') || 'None supplied'}</p>
                                                <p className="break-all">Source URIs · {evidence.sourceUris.join(', ') || 'None supplied'}</p>
                                                <p>Versions · {evidence.sourceVersions.join(', ') || 'None supplied'} · terms {evidence.termsReferences.join(', ') || 'None supplied'}</p>
                                                {evidence.expression && <p>Expression · {evidence.expression}</p>}
                                                {evidence.description && <p>{evidence.description}</p>}
                                            </div>
                                        ))}
                                    </div>
                                    <div className="space-y-2 border-t pt-3">
                                        <h5 className="text-xs font-semibold">Calculation nodes</h5>
                                        {scenario.nodes.map((node) => (
                                            <div key={node.id} className="grid gap-2 py-2 @min-[36rem]:grid-cols-[minmax(0,1fr)_minmax(0,2fr)]">
                                                <div>
                                                    <p className="text-xs font-medium">{node.id}</p>
                                                    <p className="mt-1 font-mono text-xs text-muted-foreground">{node.value?.raw ?? 'Withheld'} {node.unit}</p>
                                                </div>
                                                <div className="space-y-1 text-xs text-muted-foreground">
                                                    <p>Formula · {node.formula}</p>
                                                    <p>Inputs · {node.inputs.join(', ') || 'None supplied'}</p>
                                                    <p className="break-all">Source references · {node.sourceRefs.join(', ') || 'None supplied'}</p>
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                </section>
                            ))}
                        </div>
                    </>
                )}
                {report.kind === 'valuation' && (
                    <>
                        <dl className="grid gap-3 border-t pt-3 @min-[36rem]:grid-cols-2">
                            <Metadata label="Snapshot" value={report.snapshotId} />
                            <Metadata label="Snapshot digest" value={report.snapshotDigest} />
                            <Metadata label="Data release digest" value={report.releaseDigest} />
                            <Metadata label="Report input digest" value={report.reportBinding.inputDigest} />
                            <Metadata label="Report result hash" value={report.reportBinding.resultHash} />
                            <Metadata label="Base input digest" value={report.base.binding.inputDigest} />
                            <Metadata label="Base result hash" value={report.base.binding.resultHash} />
                            <Metadata label="Evaluated" value={report.base.evaluatedAt} />
                        </dl>
                        <div className="space-y-3 border-t pt-3">
                            <h3 className="text-sm font-semibold">
                                Calculation nodes · {report.calculationVersion}
                            </h3>
                            {report.base.nodes.length > 0 ? (
                                <dl className="divide-y">
                                    {report.base.nodes.map((node) => (
                                        <div
                                            key={node.evidence.id}
                                            className="grid gap-2 py-3 @min-[36rem]:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]"
                                        >
                                            <dt className="break-words text-xs font-medium">{node.id}</dt>
                                            <dd className="min-w-0 space-y-1 text-xs">
                                                <p>
                                                    <InspectionValue
                                                        evidence={node.evidence}
                                                        onSelectEvidence={onSelectEvidence}
                                                    />
                                                </p>
                                                <p className="break-words text-muted-foreground">
                                                    {node.formula}
                                                </p>
                                                <p className="break-words text-muted-foreground">
                                                    Inputs · {node.inputs.join(', ') || 'None supplied'}
                                                </p>
                                            </dd>
                                        </div>
                                    ))}
                                </dl>
                            ) : (
                                <p className="text-xs text-muted-foreground">
                                    No calculation nodes were supplied.
                                </p>
                            )}
                        </div>
                        <div className="space-y-2 border-t pt-3">
                            <h3 className="text-sm font-semibold">Service evidence references</h3>
                            {[
                                ...report.base.evidenceReferences,
                                ...(report.uncertainty.kind === 'provided'
                                    ? report.uncertainty.evidenceReferences
                                    : []),
                            ].map((item) => (
                                <p
                                    key={`${item.artifact_id}:${item.content_hash}`}
                                    className="[overflow-wrap:anywhere] font-mono text-xs text-muted-foreground"
                                >
                                    {item.artifact_type} · {item.artifact_id} · {item.content_hash}
                                </p>
                            ))}
                        </div>
                    </>
                )}
            </div>
        </details>
    );
}

function Metadata({ label, value }: { label: string; value: string | null }) {
    return (
        <div className="min-w-0">
            <dt className="text-xs text-muted-foreground">{label}</dt>
            <dd className="mt-1 [overflow-wrap:anywhere] font-mono text-xs">{value ?? 'Unavailable'}</dd>
        </div>
    );
}
