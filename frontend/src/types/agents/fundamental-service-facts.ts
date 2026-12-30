import type { components } from '@/types/generated/api-contract';
import { isRecord } from '../preview';
import { record, object, text, nonEmpty, boolean, integer, nullValue, optional, literal, union, array, dictionary, json, decimal, integerText, digest, date, timestamp, type Parser } from './fundamental-parser-primitives';
export { isFundamentalDecimalText } from './fundamental-parser-primitives';

type Contracts = components['schemas'];

export type FundamentalAutomaticPreparation = Contracts['FundamentalValuationPreparationResultV1'];
export type FundamentalAssumptionEvidence = Contracts['FundamentalAssumptionEvidenceV1'];
export type FundamentalServiceArtifact =
    | Contracts['FundamentalValuationReportV1']
    | Contracts['FundamentalFactsOnlyReportV1']
    | Contracts['FundamentalPreparationOutcomeV1']
    | Contracts['FundamentalDegradedReportV1']
    | Contracts['FundamentalConditionalEnterpriseValueReportV1'];

export function isRevisedFundamentalPreparation(preparation: FundamentalAutomaticPreparation): boolean {
    const provenance = preparation.input?.provenance;
    const hasConditionalRevision = isRecord(provenance) && !Array.isArray(provenance) && provenance.conditional_revision_ref != null;
    return hasConditionalRevision || preparation.issue_codes.includes('MANUAL_OVERRIDE_APPLIED') || preparation.assumptions_evidence.some((item) => item.method === 'manual' || item.manual_provenance != null);
}


const parseFundamentalForwardReferenceProvenance = object<Contracts['FundamentalForwardReferenceProvenanceV1']>({
    citation: text,
    claim_id: text,
    license_reference: text,
    source_content_hash: digest,
    source_url: text,
});

const parseFundamentalManualProvenance = object<Contracts['FundamentalManualProvenanceV1']>({
    author: text,
    automatic_preparation_digest: digest,
    forward_reference: optional(union(parseFundamentalForwardReferenceProvenance, nullValue)),
    modified_at: timestamp,
    reason: text,
});

const parseFundamentalAssumptionEvidence = object<Contracts['FundamentalAssumptionEvidenceV1']>({
    as_of: timestamp,
    editable: boolean,
    fact_ids: array(text),
    formula: text,
    manual_provenance: optional(union(parseFundamentalManualProvenance, nullValue)),
    method: literal("derived", "approved_source", "approved_policy", "manual"),
    path: text,
    policy_version: text,
    source_refs: array(text),
    value: decimal,
});

const parseFundamentalHistoricalMetric = object<Contracts['FundamentalHistoricalMetricV1']>({
    fact_ids: array(text),
    fiscal_year: integer,
    formula: text,
    metric_id: text,
    period_end: date,
    source_refs: array(text),
    unit: text,
    value: decimal,
});

const parseFundamentalHistoricalMetrics = object<Contracts['FundamentalHistoricalMetricsV1']>({
    issue_codes: array(text),
    metrics: array(parseFundamentalHistoricalMetric),
    missing_evidence: array(text),
    profile_digest: digest,
    profile_id: text,
    quality_status: literal("verified", "provisional", "degraded", "unsupported", "abstain", "error"),
    working_capital_assessments: optional(array(dictionary(json))),
    working_capital_inputs: optional(array(dictionary(json))),
});

function optionalNullable<T>(parse: Parser<T>): Parser<T | null> {
    return (value, context) => value === undefined ? null : union(parse, nullValue)(value, context);
}

const parseCompanyFactsCapture = object<Contracts['FundamentalCompanyFactsCaptureV1']>({
    byte_count: integer,
    captured_at: timestamp,
    http_status: integer,
    media_type: nonEmpty,
    response_available_at: timestamp,
    source_hash: digest,
    source_id: literal('sec-companyfacts'),
    source_uri: nonEmpty,
    terms_reference: nonEmpty,
});

const parseCompanyFactsFilingWitness = object<Contracts['FundamentalCompanyFactsFilingWitnessV1']>({
    accession_number: nonEmpty,
    available_at: timestamp,
    filed_at: timestamp,
    filing_date: optionalNullable(date),
    form: nonEmpty,
    periods: array((value, context) => {
        if (!Array.isArray(value) || value.length !== 2) throw new TypeError(`${context} must be a period pair.`);
        const start = value[0] === null ? null : date(value[0], `${context}[0]`);
        const end = date(value[1], `${context}[1]`);
        const period: [string | null, string] = [start, end];
        return period;
    }),
    source_hash: digest,
    source_uri: nonEmpty,
});

const parseCompanyFactsObservation = object<Contracts['FundamentalCompanyFactsObservationV1']>({
    accession_number: nonEmpty,
    available_at: union(timestamp, nullValue),
    captured_at: timestamp,
    concept: nonEmpty,
    content_hash: digest,
    context_status: literal('not_provided_by_companyfacts'),
    currency: optionalNullable(text),
    cutoff_at: timestamp,
    dimensions_status: literal('not_provided_by_companyfacts'),
    filed_at: union(timestamp, nullValue),
    filing_date: date,
    filing_source_hash: digest,
    fiscal_period: optional(union(text, nullValue)),
    fiscal_year: optional(union(integer, nullValue)),
    form: nonEmpty,
    frame: optional(union(text, nullValue)),
    instant: optional(union(nullValue, date)),
    issue_codes: array(text),
    label: optional(union(text, nullValue)),
    mapping_identity: nonEmpty,
    observation_id: digest,
    observation_status: literal('candidate', 'nil', 'rejected'),
    period_end: date,
    period_start: optional(union(nullValue, date)),
    role: nonEmpty,
    source_occurrence_index: integer,
    unit: nonEmpty,
    value: union(decimal, nullValue),
});

const parseCompanyFactsRole = object<Contracts['FundamentalCompanyFactsRoleV1']>({
    issue_codes: array(text),
    observation_ids: array(digest),
    role: nonEmpty,
    status: literal('candidate', 'partial', 'missing', 'conflict', 'unsupported'),
});

const parseCompanyFactsRoleEvidence = object<Contracts['FundamentalCompanyFactsRoleEvidenceV1']>({
    artifact_digest: digest,
    capture: union(parseCompanyFactsCapture, nullValue),
    data_release_manifest_digest: digest,
    eligibility: literal('not_evaluated'),
    filing_witnesses: array(parseCompanyFactsFilingWitness),
    identity: object<Contracts['FundamentalIdentityV1']>({
        currency: nonEmpty,
        domicile: nonEmpty,
        issuer_id: nonEmpty,
        issuer_name: nonEmpty,
        reporting_basis: literal('us-gaap', 'ifrs'),
        security_id: nonEmpty,
        share_class: nonEmpty,
    }),
    issue_codes: array(text),
    model_id: literal('fcff_dcf', 'transition_fcff_dcf'),
    observations: array(parseCompanyFactsObservation),
    profile_digest: digest,
    profile_id: nonEmpty,
    protocol: literal('fundamental.sec-companyfacts-role-evidence.v1'),
    role_map_digest: digest,
    role_map_version: nonEmpty,
    roles: array(parseCompanyFactsRole),
    snapshot_id: nonEmpty,
    snapshot_manifest_digest: digest,
    status: literal('partial', 'refused'),
    valuation_timestamp: timestamp,
});

const parseFundamentalBridgeDimension = object<Contracts['FundamentalBridgeDimensionV1']>({
    member: nonEmpty,
    name: nonEmpty,
});

const parseFundamentalBridgeSourceWitnessFields = object<Contracts['FundamentalBridgeSourceWitnessV1']>({
    accession_number: optional(union(text, nullValue)),
    available_at: timestamp,
    candidate_status: literal('selected', 'rejected', 'conflicting'),
    captured_at: timestamp,
    concept: optional(union(text, nullValue)),
    content_hash: digest,
    currency: optional(union(text, nullValue)),
    dimensions: array(parseFundamentalBridgeDimension),
    fact_id: optional(union(text, nullValue)),
    filed_at: optional(union(timestamp, nullValue)),
    instant: optional(union(nullValue, date)),
    issuer_id: nonEmpty,
    mapping_confidence: optional(union(literal('high', 'medium', 'low', 'unresolved'), nullValue)),
    mapping_decision_id: optional(union(text, nullValue)),
    normalized_field: optional(union(text, nullValue)),
    parser_version: optional(union(text, nullValue)),
    period_end: optional(union(nullValue, date)),
    period_start: optional(union(nullValue, date)),
    period_type: literal('instant', 'duration', 'observation', 'assumption'),
    point_in_time_policy: optional(union(text, nullValue)),
    rejection_reason: optional(union(text, nullValue)),
    scale: optional(union(integer, nullValue)),
    security_id: optional(union(text, nullValue)),
    selection_reason: optional(union(text, nullValue)),
    source_id: nonEmpty,
    source_kind: literal('filing', 'market', 'policy', 'manual'),
    source_uri: nonEmpty,
    source_version: optional(union(text, nullValue)),
    taxonomy_version: optional(union(text, nullValue)),
    terms_reference: optional(union(text, nullValue)),
    unit: nonEmpty,
    value: optional(union(decimal, nullValue)),
});
const parseFundamentalBridgeSourceWitness: Parser<Contracts['FundamentalBridgeSourceWitnessV1']> = (value, context) => {
    const witness = parseFundamentalBridgeSourceWitnessFields(value, context);
    if (witness.candidate_status === 'rejected' && !witness.rejection_reason) {
        throw new TypeError(`${context}.rejection_reason is required for a rejected candidate.`);
    }
    return witness;
};

const parseFundamentalBridgeAssumptionFields = object<Contracts['FundamentalBridgeAssumptionV1']>({
    as_of: timestamp,
    assumption_path: nonEmpty,
    expression: nonEmpty,
    fact_ids: array(text),
    manual_author: optional(union(text, nullValue)),
    manual_modified_at: optional(union(timestamp, nullValue)),
    manual_reason: optional(union(text, nullValue)),
    method: literal('derived', 'approved_source', 'approved_policy', 'manual'),
    policy_version: nonEmpty,
    source_refs: array(text),
    transform_id: nonEmpty,
});
const parseFundamentalBridgeAssumption: Parser<Contracts['FundamentalBridgeAssumptionV1']> = (value, context) => {
    const assumption = parseFundamentalBridgeAssumptionFields(value, context);
    if (assumption.method === 'manual'
        && (!assumption.manual_author || !assumption.manual_reason || assumption.manual_modified_at == null)) {
        throw new TypeError(`${context} manual provenance requires an author, reason, and modification time.`);
    }
    if (assumption.method !== 'manual'
        && (assumption.manual_author != null || assumption.manual_reason != null || assumption.manual_modified_at != null)) {
        throw new TypeError(`${context} automatic provenance cannot include manual fields.`);
    }
    return assumption;
};

const parseFundamentalCapitalBridgeRoleFields = object<Contracts['FundamentalCapitalBridgeRoleV1']>({
    assumption: optional(union(parseFundamentalBridgeAssumption, nullValue)),
    calculation_path: optional(union(text, nullValue)),
    currency: optional(union(text, nullValue)),
    fact_candidates: array(parseFundamentalBridgeSourceWitness),
    issue_codes: array(text),
    movement: literal('add', 'subtract', 'denominator', 'memo'),
    role: nonEmpty,
    status: literal('present', 'not_applicable', 'missing', 'conflict', 'unsupported', 'refused'),
    unit: optional(union(text, nullValue)),
    value: optional(union(decimal, nullValue)),
});
const parseFundamentalCapitalBridgeRole: Parser<Contracts['FundamentalCapitalBridgeRoleV1']> = (value, context) => {
    const role = parseFundamentalCapitalBridgeRoleFields(value, context);
    if (role.status === 'present' && role.value == null && role.movement !== 'memo') {
        throw new TypeError(`${context}.value is required for a present numeric role.`);
    }
    if (role.status !== 'present' && role.value != null) {
        throw new TypeError(`${context}.value must be absent for an unavailable role.`);
    }
    if (role.status === 'present' && role.fact_candidates.length === 0 && role.assumption == null) {
        throw new TypeError(`${context} present roles require source or assumption provenance.`);
    }
    if (role.status === 'not_applicable' && role.assumption == null) {
        throw new TypeError(`${context} not-applicable roles require policy provenance.`);
    }
    return role;
};

const parseFundamentalBridgeEligibilityReport = object<Contracts['FundamentalBridgeEligibilityReportV1']>({
    candidates: array(text),
    contract_version: literal('fundamental.v1'),
    forbidden_conditions: array(text),
    issue_codes: array(text),
    missing_fields: array(text),
    rationale: nonEmpty,
    selected_model: optional(union(text, nullValue)),
    status: literal('verified', 'provisional', 'degraded', 'unsupported', 'abstain', 'error'),
});

const parseFundamentalCapitalBridgeEvidenceFields = object<Contracts['FundamentalCapitalBridgeEvidenceV1']>({
    contract_version: literal('equity-bridge.v1'),
    currency: text,
    data_release_manifest_digest: digest,
    evidence_digest: digest,
    eligibility_policy_id: optional(union(nonEmpty, nullValue)),
    eligibility_report: optional(union(parseFundamentalBridgeEligibilityReport, nullValue)),
    input_digest: optional(union(digest, nullValue)),
    issue_codes: array(text),
    issuer_id: nonEmpty,
    missing_evidence: array(text),
    model_id: literal('fcff_dcf', 'transition_fcff_dcf'),
    model_version: nonEmpty,
    model_spec_digest: optional(union(digest, nullValue)),
    preparation_profile_digest: digest,
    preparation_profile_id: nonEmpty,
    profile_digest: digest,
    profile_id: nonEmpty,
    required_roles: array(nonEmpty),
    roles: array(parseFundamentalCapitalBridgeRole),
    security_id: nonEmpty,
    snapshot_id: nonEmpty,
    snapshot_manifest_digest: digest,
    status: literal('complete', 'partial', 'missing', 'conflict', 'unsupported', 'refused'),
    supporting_issue_codes: array(text),
    supporting_missing_evidence: array(text),
    supporting_roles: array(nonEmpty),
    supporting_status: literal('complete', 'partial', 'missing', 'conflict', 'unsupported', 'refused'),
    valuation_eligibility: literal('eligible', 'not_evaluated', 'not_eligible'),
    calculation_readiness: literal('verified', 'provisional', 'refused', 'not_evaluated'),
    calculation_limitations: array(text),
    valuation_timestamp: timestamp,
});

const shareClaimsRole = 'issuer_wide_share_claims_inventory';
const shareClaimsMissing = 'ISSUER_WIDE_SHARE_CLAIMS_COVERAGE_MISSING';

const parseFundamentalCapitalBridgeEvidence: Parser<Contracts['FundamentalCapitalBridgeEvidenceV1']> = (value, context) => {
    const raw = record(value, context);
    const legacy = raw.calculation_readiness === undefined && raw.calculation_limitations === undefined;
    const normalized = legacy
        ? {
            ...raw,
            calculation_readiness: raw.valuation_eligibility === 'not_evaluated' ? 'not_evaluated' : 'refused',
            calculation_limitations: raw.valuation_eligibility !== 'not_evaluated'
                ? ['CALCULATION_READINESS_UNAVAILABLE']
                : [],
        }
        : raw;
    const evidence = parseFundamentalCapitalBridgeEvidenceFields(normalized, context);
    const required = new Set(evidence.required_roles);
    const supporting = new Set(evidence.supporting_roles);
    const roles = new Set(evidence.roles.map((role) => role.role));
    if (required.size !== evidence.required_roles.length || supporting.size !== evidence.supporting_roles.length
        || roles.size !== evidence.roles.length || [...required].some((role) => supporting.has(role))
        || roles.size !== required.size + supporting.size
        || [...required, ...supporting].some((role) => !roles.has(role))) {
        throw new TypeError(`${context} roles must partition the required and supporting role sets.`);
    }
    const statusFor = (selected: Set<string>) => {
        const states = new Set(evidence.roles.filter((role) => selected.has(role.role)).map((role) => role.status));
        return states.has('conflict') ? 'conflict'
            : states.has('unsupported') ? 'unsupported'
                : states.has('refused') ? 'refused'
                    : states.size === 1 && states.has('missing') ? 'missing'
                        : [...states].every((status) => status === 'present' || status === 'not_applicable') ? 'complete'
                            : 'partial';
    };
    if (evidence.status !== statusFor(required)) throw new TypeError(`${context}.status does not match its required role evidence.`);
    if (evidence.supporting_status !== statusFor(supporting)) throw new TypeError(`${context}.supporting_status does not match its supporting role evidence.`);
    if (evidence.valuation_eligibility === 'not_evaluated') {
        if (evidence.eligibility_report || evidence.eligibility_policy_id || evidence.model_spec_digest) {
            throw new TypeError(`${context} unevaluated eligibility cannot carry an assessment.`);
        }
        if (evidence.calculation_readiness !== 'not_evaluated' || evidence.calculation_limitations.length > 0) {
            throw new TypeError(`${context} unevaluated bridge cannot carry calculation readiness.`);
        }
    } else {
        const report = evidence.eligibility_report;
        if (!report || !evidence.eligibility_policy_id || !evidence.model_spec_digest) {
            throw new TypeError(`${context} evaluated eligibility requires model and policy evidence.`);
        }
        if ((evidence.valuation_eligibility === 'eligible') !== (report.status === 'verified' && report.selected_model === evidence.model_id)) {
            throw new TypeError(`${context} eligibility does not match its formal assessment.`);
        }
        if (evidence.calculation_readiness === 'verified') {
            if (evidence.valuation_eligibility !== 'eligible' || evidence.calculation_limitations.length > 0
                || evidence.status !== 'complete' || evidence.supporting_status !== 'complete') {
                throw new TypeError(`${context} verified calculation readiness requires complete eligible evidence.`);
            }
        } else if (evidence.calculation_readiness === 'provisional') {
            const allowed = new Set(['HISTORY_THRESHOLD_UNVALIDATED', 'HISTORY_WINDOW_PARTIALLY_UNAVAILABLE', shareClaimsMissing]);
            const missingShareClaims = evidence.supporting_missing_evidence.length === 1
                && evidence.supporting_missing_evidence[0] === shareClaimsRole
                && supporting.has(shareClaimsRole)
                && evidence.roles.some((role) => role.role === shareClaimsRole && role.status === 'missing')
                && evidence.roles.every((role) => role.role === shareClaimsRole || !supporting.has(role.role)
                    || role.status === 'present' || role.status === 'not_applicable')
                && evidence.supporting_issue_codes.includes(shareClaimsMissing)
                && evidence.supporting_issue_codes.every((issue) => issue === shareClaimsMissing || issue === 'AWARD_ROLE_NOT_APPLICABLE');
            if (evidence.valuation_eligibility !== 'not_eligible' || report.status !== 'abstain'
                || report.selected_model !== null || report.missing_fields.length > 0
                || report.forbidden_conditions.length > 0
                || report.issue_codes.length !== 1 || report.issue_codes[0] !== 'INSUFFICIENT_QUALITY'
                || evidence.status !== 'complete' || (evidence.supporting_status !== 'complete' && !missingShareClaims)
                || evidence.calculation_limitations.includes(shareClaimsMissing) !== missingShareClaims
                || evidence.calculation_limitations.length === 0
                || evidence.calculation_limitations.some((issue) => !allowed.has(issue))
                || !evidence.calculation_limitations.includes('HISTORY_THRESHOLD_UNVALIDATED')) {
                throw new TypeError(`${context} provisional calculation readiness requires source roles to match the declared limitations.`);
            }
        } else if (evidence.calculation_readiness === 'refused') {
            if (evidence.calculation_limitations.length === 0) throw new TypeError(`${context} refused calculation readiness requires a reason.`);
        } else {
            throw new TypeError(`${context} evaluated bridge requires a calculation-readiness decision.`);
        }
    }
    return evidence;
};
const nullable = <T>(parse: Parser<T>): Parser<T | null> => (value, context) => value === null ? null : parse(value, context);

const parseFundamentalValuationPreparationResultFields = object<Contracts['FundamentalValuationPreparationResultV1']>({
    assumptions_evidence: array(parseFundamentalAssumptionEvidence),
    capital_bridge_evidence: optional(nullable(parseFundamentalCapitalBridgeEvidence)),
    conditional_capital: optional(union(dictionary(json), nullValue)),
    share_claims_scenario_policy: optional(union(dictionary(json), nullValue)),
    conditional_operating: optional(union(dictionary(json), nullValue)),
    conditional_quote: optional(union(dictionary(json), nullValue)),
    base_preparation_digest: optional(union(digest, nullValue)),
    companyfacts_role_evidence: optional(union(parseCompanyFactsRoleEvidence, nullValue)),
    contract_version: literal("fundamental.v1"),
    equity_dilution: optional(union(dictionary(json), nullValue)),
    historical_metrics: parseFundamentalHistoricalMetrics,
    input: optional(union(dictionary(json), nullValue)),
    issue_codes: array(text),
    missing_evidence: array(text),
    model_id: literal("fcff_dcf", "transition_fcff_dcf"),
    model_version: nonEmpty,
    policy_id: nonEmpty,
    policy_version: nonEmpty,
    preparation_digest: digest,
    profile_digest: digest,
    profile_id: nonEmpty,
    quality_status: literal("verified", "provisional", "degraded", "unsupported", "abstain", "error"),
    status: literal("prepared", "requires_input", "abstained", "unsupported"),
});

const parseFundamentalValuationPreparationResult: Parser<Contracts['FundamentalValuationPreparationResultV1']> = (value, context) => {
    const preparation = parseFundamentalValuationPreparationResultFields(value, context);
    const bridge = preparation.capital_bridge_evidence;
    if (bridge) {
        const input = preparation.input;
        if (input == null) {
            if (bridge.input_digest != null) throw new TypeError(`${context}.capital_bridge_evidence.input_digest requires a prepared input.`);
        } else {
            const assumptions = input.assumptions;
            const trace = isRecord(assumptions) && !Array.isArray(assumptions) ? assumptions.trace : undefined;
            const sourceRefs = isRecord(trace) && !Array.isArray(trace) ? trace.source_refs : undefined;
            if (input.input_digest !== bridge.input_digest || !Array.isArray(sourceRefs)
                || !sourceRefs.includes(`equity-bridge.v1:${bridge.evidence_digest}`)) {
                throw new TypeError(`${context}.capital_bridge_evidence is not bound to its prepared input.`);
            }
        }
    }
    return preparation;
};

const parseFundamentalDimension = object<Contracts['FundamentalDimensionV1']>({
    member: nonEmpty,
    name: nonEmpty,
});

const parseFundamentalXbrlContext = object<Contracts['FundamentalXbrlContextV1']>({
    concept_qname: nonEmpty,
    consolidation_scope: nonEmpty,
    context_id: nonEmpty,
    dimensions: array(parseFundamentalDimension),
    end_date: optional(union(nullValue, date)),
    entity_scope: nonEmpty,
    instant: optional(union(nullValue, date)),
    measure: nonEmpty,
    period_type: literal("instant", "duration"),
    start_date: optional(union(nullValue, date)),
    unit_qname: nonEmpty,
});

const parseFundamentalCandidateRejection = object<Contracts['FundamentalCandidateRejectionV1']>({
    candidate_id: nonEmpty,
    reason: nonEmpty,
});

const parseFundamentalSourceProvenance = object<Contracts['FundamentalSourceProvenanceV1']>({
    accession_number: optional(union(text, nullValue)),
    available_at: timestamp,
    captured_at: timestamp,
    content_hash: digest,
    filed_at: optional(union(timestamp, nullValue)),
    parser_version: nonEmpty,
    source_role: literal("filing", "company_facts", "taxonomy", "acquisition", "macro", "market", "reference"),
    source_url: nonEmpty,
    taxonomy_version: optional(union(text, nullValue)),
    terms_reference: optional(union(text, nullValue)),
});

const parseFundamentalMissingValue = object<Contracts['FundamentalMissingValueV1']>({
    reason: nonEmpty,
    status: literal("missing", "not_applicable", "unsupported", "unresolved"),
});

const parseFundamentalCanonicalFactFields = object<Contracts['FundamentalCanonicalFactV1']>({
    accession_number: optional(union(text, nullValue)),
    accounting_evidence: optional(union(dictionary(json), nullValue)),
    amendment_scope: optional(union(literal("valuation_relevant", "unrelated", "unknown"), nullValue)),
    amends_accession: optional(union(text, nullValue)),
    as_of: timestamp,
    available_at: timestamp,
    captured_at: timestamp,
    concept: nonEmpty,
    context: parseFundamentalXbrlContext,
    contract_version: literal("fundamental.v1"),
    currency: optional(union(text, nullValue)),
    decimals: optional(union(integer, nullValue)),
    fact_id: nonEmpty,
    filed_at: optional(union(timestamp, nullValue)),
    filing_version: optional(union(text, nullValue)),
    instant: optional(union(nullValue, date)),
    is_amendment: boolean,
    issue_codes: array(text),
    issuer_id: nonEmpty,
    mapping_confidence: optional(union(literal("high", "medium", "low", "unresolved"), nullValue)),
    mapping_decision_id: optional(union(text, nullValue)),
    normalized_field: nonEmpty,
    period_end: date,
    period_start: optional(union(nullValue, date)),
    point_in_time_policy: optional(union(text, nullValue)),
    quality: literal("verified", "provisional", "degraded", "unsupported", "abstain", "error"),
    rejected_candidate_reasons: array(parseFundamentalCandidateRejection),
    rejected_candidates: array(text),
    scale: integer,
    security_id: optional(union(text, nullValue)),
    security_scope: optional(union(text, nullValue)),
    selection_reason: optional(union(text, nullValue)),
    source: parseFundamentalSourceProvenance,
    supersedes_accession: optional(union(text, nullValue)),
    taxonomy_version: nonEmpty,
    unit: nonEmpty,
    value: union(text, union(boolean, parseFundamentalMissingValue)),
});

const NUMERIC_UNITS = new Set(['currency', 'currency/share', 'shares', 'xbrli:shares', 'ratio', 'rate', 'pure', 'xbrli:pure', 'count', 'year']);
export const parseFundamentalCanonicalFact: Parser<Contracts['FundamentalCanonicalFactV1']> = (value, context) => {
    const parsed = parseFundamentalCanonicalFactFields(value, context);
    const units = [parsed.unit, parsed.context.unit_qname, parsed.context.measure];
    const numericUnit = units.some((unit) => NUMERIC_UNITS.has(unit) || /^iso4217:[A-Z]{3}$/.test(unit) || (parsed.currency != null && unit === parsed.currency));
    if (numericUnit && typeof parsed.value === 'string') decimal(parsed.value, `${context}.value`);
    return parsed;
};

const parseFundamentalIdentity = object<Contracts['FundamentalIdentityV1']>({
    currency: nonEmpty,
    domicile: nonEmpty,
    issuer_id: nonEmpty,
    issuer_name: nonEmpty,
    reporting_basis: literal("us-gaap", "ifrs"),
    security_id: nonEmpty,
    share_class: nonEmpty,
});

const parseFundamentalBoundFacts = object<Contracts['FundamentalBoundFactsV1']>({
    contract_version: literal("fundamental.v1"),
    data_release_manifest_digest: optional(union(digest, nullValue)),
    fact_ids: array(text),
    facts: array(parseFundamentalCanonicalFact),
    identity: parseFundamentalIdentity,
    issue_codes: array(text),
    quality_status: literal("verified", "provisional", "degraded", "unsupported", "abstain", "error"),
    snapshot_id: nonEmpty,
    snapshot_manifest_digest: digest,
    valuation_timestamp: timestamp,
});

const parseFundamentalReportHashes = object<Contracts['FundamentalReportHashesV1']>({
    data_release_manifest_digest: optional(union(digest, nullValue)),
    input_digest: optional(union(digest, nullValue)),
    result_hash: optional(union(digest, nullValue)),
    snapshot_manifest_digest: digest,
    source_content_hashes: array(digest),
});

const parseFundamentalFactsQuality = object<Contracts['FundamentalFactsQualityV1']>({
    facts_status: literal("verified", "provisional", "degraded", "unsupported", "abstain", "error"),
    issue_codes: array(text),
    missing_fields: array(text),
    rejected_fact_ids: array(text),
});

const parseFundamentalValuationEvidence = object<Contracts['FundamentalValuationEvidenceV1']>({
    contract_version: literal("fundamental.v1"),
    data_release_manifest_digest: digest,
    fact_ids: array(text),
    facts: array(parseFundamentalCanonicalFact),
    hashes: parseFundamentalReportHashes,
    identity: parseFundamentalIdentity,
    issue_codes: array(text),
    missing_fields: array(text),
    mapping_version: optional(union(nonEmpty, nullValue)),
    model_id: literal("fcff_dcf", "transition_fcff_dcf"),
    profile_digest: digest,
    profile_id: nonEmpty,
    projection_type: literal("valuation_evidence"),
    provenance: dictionary(json),
    quality: parseFundamentalFactsQuality,
    quality_status: literal("verified", "provisional", "degraded", "unsupported", "abstain", "error"),
    rejected_fact_ids: array(text),
    snapshot_id: nonEmpty,
    snapshot_manifest_digest: digest,
    snapshot_timestamp: timestamp,
    valuation_timestamp: timestamp,
});

const parseFundamentalValuationQuality = object<Contracts['FundamentalValuationQualityV1']>({
    calculation_status: literal("verified", "provisional", "degraded", "unsupported", "abstain", "error"),
    facts_status: literal("verified", "provisional", "degraded", "unsupported", "abstain", "error"),
    input: dictionary(json),
    issue_codes: array(text),
    validation_status: literal("verified", "provisional", "degraded", "unsupported", "abstain", "error"),
});

const parseFundamentalServiceEvidenceReference = object<Contracts['FundamentalServiceEvidenceReferenceV1']>({
    artifact_id: text,
    artifact_type: literal("calculation_evidence", "uncertainty_evidence"),
    content_hash: digest,
    media_type: literal("application/json"),
});

const parseFundamentalTrace = object<Contracts['FundamentalTraceV1']>({
    as_of: optional(union(timestamp, nullValue)),
    available_at: optional(union(timestamp, nullValue)),
    captured_at: optional(union(timestamp, nullValue)),
    description: optional(union(text, nullValue)),
    expression: optional(union(text, nullValue)),
    inputs: array(text),
    source_ids: array(text),
    source_refs: array(text),
    source_uris: array(text),
    source_versions: array(text),
    terms_references: array(text),
});

const parseFundamentalCalculationNode = object<Contracts['FundamentalCalculationNodeV1']>({
    formula: text,
    inputs: array(text),
    node_id: text,
    trace: parseFundamentalTrace,
    unit: text,
    value: optional(union(decimal, nullValue)),
});

const parseFundamentalPolicyResolution = object<Contracts['FundamentalPolicyResolutionV1']>({
    contract_version: literal("fundamental.v1"),
    input_digest: digest,
    policy_digest: digest,
    policy_id: text,
    policy_version: text,
    precedence: dictionary(literal("caller", "policy")),
    resolved_fields: dictionary(json),
    selection_mode: literal("pinned", "exploratory_active"),
});

const parseFundamentalFiscalPeriod = object<Contracts['FundamentalFiscalPeriodV1']>({
    fiscal_year: integer,
});

const parseFundamentalFiscalPeriodSelector = object<Contracts['FundamentalFiscalPeriodSelectorV1']>({
    count: optional(union(integer, nullValue)),
    mode: literal("latest_complete", "explicit_periods"),
    periods: array(parseFundamentalFiscalPeriod),
    version: literal("fundamental.fiscal-period-selector.v1"),
});

const parseFundamentalResolvedFiscalPeriod = object<Contracts['FundamentalResolvedFiscalPeriodV1']>({
    available_at: timestamp,
    fiscal_year: integer,
    period_end: date,
    period_start: date,
});

const parseFundamentalCalculationTrace = object<Contracts['FundamentalCalculationTraceV1']>({
    assumptions_digest: digest,
    calculation_version: text,
    data_release_manifest_digest: optional(union(digest, nullValue)),
    fact_ids: array(text),
    fiscal_period_selector: parseFundamentalFiscalPeriodSelector,
    model_id: text,
    model_version: text,
    policy_digest: digest,
    policy_id: text,
    policy_version: text,
    resolved_fiscal_periods: array(parseFundamentalResolvedFiscalPeriod),
    snapshot_id: text,
    snapshot_manifest_digest: digest,
    source_content_hashes: array(digest),
    source_selection_policy: text,
    source_selection_policy_version: text,
    valuation_timestamp: timestamp,
});

const parseFundamentalForecastPeriod = object<Contracts['FundamentalForecastPeriodV1']>({
    ordinal: integer, period_start: date, period_end: date, included_start: date, cash_flow_date: date,
    full_period_days: integer, included_days: integer, discount_days: integer,
});
const parseFundamentalForecastTimeline = object<Contracts['FundamentalForecastTimelineV1']>({
    policy_version: literal('fcff-uniform-accrual-period-end-act365f-v1'),
    calendar_basis: literal('source-fixed-month-day', 'source-month-end'),
    label_basis: literal('period-end-year'), valuation_date: date,
    source_period_start: date, source_period_end: date, source_revenue_fact_id: nonEmpty,
    calendar_fact_ids: array(nonEmpty), periods: array(parseFundamentalForecastPeriod),
});
const parseForecastAssumptions: Parser<Contracts['FundamentalForecastAssumptionsProjectionV1']> = (value, context) => {
    const fields = dictionary(json)(value, context);
    return { ...fields, ...(fields.timeline === undefined ? {} : { timeline: union(parseFundamentalForecastTimeline, nullValue)(fields.timeline, `${context}.timeline`) }) };
};
const parseCalculationAssumptions: Parser<Contracts['FundamentalCalculationAssumptionsV1']> = (value, context) => {
    const fields = dictionary(json)(value, context);
    return { ...fields, ...(fields.forecast === undefined ? {} : { forecast: union(parseForecastAssumptions, nullValue)(fields.forecast, `${context}.forecast`) }) };
};

const parseFundamentalCalculationResultShape = object<Contracts['FundamentalCalculationResultV1']>({
    artifact_references: array(parseFundamentalServiceEvidenceReference),
    assumptions: parseCalculationAssumptions,
    calculation_status: literal("completed", "abstained", "rejected", "unavailable", "error"),
    calculation_version: text,
    contract_version: literal("fundamental.v1"),
    correlation_id: text,
    evaluated_at: timestamp,
    input_digest: digest,
    intrinsic_value: optional(union(decimal, nullValue)),
    issue_codes: array(text),
    missing_evidence: array(text),
    model_version: text,
    nodes: array(parseFundamentalCalculationNode),
    per_share_value: optional(union(decimal, nullValue)),
    policy_id: optional(union(text, nullValue)),
    policy_resolution: optional(union(parseFundamentalPolicyResolution, nullValue)),
    policy_version: optional(union(text, nullValue)),
    quality_status: literal("verified", "provisional", "degraded", "unsupported", "abstain", "error"),
    result_hash: digest,
    snapshot_id: text,
    trace: optional(union(parseFundamentalCalculationTrace, nullValue)),
    valuation_timestamp: timestamp,
});

const parseFundamentalCalculationResult: Parser<Contracts['FundamentalCalculationResultV1']> = (value, context) => {
    const result = parseFundamentalCalculationResultShape(value, context);
    const timeline = result.assumptions.forecast?.timeline;
    const dated = result.model_version === 'fcff_dcf-v3' || result.model_version === 'transition_fcff_dcf-v3';
    if (dated !== (timeline != null)) throw new TypeError(`${context} model and forecast timing policy disagree.`);
    if (timeline) {
        if (timeline.valuation_date !== new Date(result.valuation_timestamp).toISOString().slice(0, 10)
            || timeline.calendar_fact_ids.length !== 3 || new Set(timeline.calendar_fact_ids).size !== 3
            || timeline.calendar_fact_ids[2] !== timeline.source_revenue_fact_id
            || timeline.periods.length < 1 || timeline.periods.length > 10) throw new TypeError(`${context} has inconsistent timeline metadata.`);
        for (const [index, period] of timeline.periods.entries()) {
            if (period.ordinal !== index + 1 || period.period_start > period.included_start || period.included_start > period.period_end
                || period.cash_flow_date !== period.period_end || period.full_period_days < 365 || period.full_period_days > 366
                || period.included_days < 1 || period.included_days > period.full_period_days || period.discount_days < 1)
                throw new TypeError(`${context} has invalid forecast period metadata.`);
        }
    }
    return result;
};

const parseFundamentalConvergenceDiagnostics = object<Contracts['FundamentalConvergenceDiagnosticsV1']>({
    converged: optional(union(boolean, nullValue)),
    invalid_ratio: optional(union(decimal, nullValue)),
    minimum_valid_samples: optional(union(integer, nullValue)),
});

const sampledPaths: Parser<Contracts['FundamentalConditionalQuantileBasisV1']['sampled_paths']> = (value, context) => {
    if (!Array.isArray(value) || value.length !== 3) throw new TypeError(`${context} must contain the three ordered sampled paths.`);
    return [
        literal('assumptions.forecast.revenue_growth[0]')(value[0], `${context}[0]`),
        literal('assumptions.forecast.operating_margin[0]')(value[1], `${context}[1]`),
        literal('assumptions.terminal_growth')(value[2], `${context}[2]`),
    ];
};
const parseFundamentalConditionalQuantileBasis = object<Contracts['FundamentalConditionalQuantileBasisV1']>({
    conditioning: literal('retained_base_joint_hypotheses'),
    joint_scenarios_digest: digest,
    conditioning_assumptions_digest: digest,
    policy_version: literal('conditional-fcff-monte-carlo-policy-v1'),
    sampled_paths: sampledPaths,
    hypothesis_probabilities: literal('not_assigned'),
});

const parseFundamentalUncertaintyResult = object<Contracts['FundamentalUncertaintyResultV1']>({
    artifact_references: array(parseFundamentalServiceEvidenceReference),
    base: parseFundamentalCalculationResult,
    convergence_diagnostics: optional(parseFundamentalConvergenceDiagnostics),
    dominant_drivers: array(text),
    input_digest: digest,
    invalid_draw_policy: optional(union(text, nullValue)),
    invalid_reasons: optional(dictionary(integer)),
    invalid_samples: integer,
    quantile_contract: optional(dictionary(text)),
    quantiles: optional(dictionary(decimal)),
    quantile_basis: optional(union(parseFundamentalConditionalQuantileBasis, nullValue)),
    requested_samples: integer,
    result_hash: digest,
    sampler_version: optional(union(text, nullValue)),
    scenario_results: array(parseFundamentalCalculationResult),
    seed: optional(union(integerText, nullValue)),
    sensitivity: optional(dictionary(array(decimal))),
    status: literal("verified", "provisional", "degraded", "unsupported", "abstain", "error"),
    valid_samples: integer,
});

export function parseFundamentalServiceResult(value: unknown, context = 'fundamental.service_result'): Contracts['FundamentalCalculationResultV1'] | Contracts['FundamentalUncertaintyResultV1'] {
    return 'base' in record(value, context)
        ? parseFundamentalUncertaintyResult(value, context)
        : parseFundamentalCalculationResult(value, context);
}

const parseFundamentalValuationReport = object<Contracts['FundamentalValuationReportV1']>({
    automatic_preparation: optional(union(parseFundamentalValuationPreparationResult, nullValue)),
    calculation_status: literal("completed", "abstained", "rejected", "unavailable", "error"),
    calculation_version: text,
    contract_version: literal("fundamental.v1"),
    correlation_id: text,
    fact_ids: array(text),
    facts: union(parseFundamentalBoundFacts, parseFundamentalValuationEvidence),
    hashes: parseFundamentalReportHashes,
    input_digest: digest,
    projection_type: literal("valuation"),
    provenance: dictionary(json),
    quality: parseFundamentalValuationQuality,
    quality_status: literal("verified", "provisional", "degraded", "unsupported", "abstain", "error"),
    result_hash: digest,
    service_result: parseFundamentalServiceResult,
    snapshot_id: text,
    snapshot_manifest_digest: digest,
    valuation_input: dictionary(json),
    valuation_trace: parseFundamentalCalculationTrace,
});

const parseFundamentalFactsOnlyReport = object<Contracts['FundamentalFactsOnlyReportV1']>({
    contract_version: literal("fundamental.v1"),
    fact_ids: array(text),
    facts: parseFundamentalBoundFacts,
    hashes: parseFundamentalReportHashes,
    issue_codes: array(text),
    projection_type: literal("facts_only"),
    provenance: dictionary(json),
    quality: parseFundamentalFactsQuality,
    snapshot_id: text,
    snapshot_manifest_digest: digest,
    snapshot_selector: dictionary(json),
    snapshot_timestamp: timestamp,
    valuation_status: literal("not_requested"),
});

const parseFundamentalPreparationOutcome = object<Contracts['FundamentalPreparationOutcomeV1']>({
    automatic_preparation: parseFundamentalValuationPreparationResult,
    contract_version: literal("fundamental.v1"),
    identity: parseFundamentalIdentity,
    issue_codes: array(text),
    missing_evidence: array(text),
    projection_type: literal("preparation_outcome"),
    quality_status: literal("verified", "provisional", "degraded", "unsupported", "abstain", "error"),
    reason: optional(union(text, nullValue)),
    snapshot_selector: dictionary(json),
    valuation_status: literal("requires_input", "abstained", "unsupported"),
});

const parseFundamentalServiceFailure = object<Contracts['FundamentalServiceFailureV1']>({
    code: text,
    message: text,
    retryable: boolean,
});

const parseFundamentalDegradedReport = object<Contracts['FundamentalDegradedReportV1']>({
    contract_version: literal("fundamental.v1"),
    issue_codes: array(text),
    projection_type: literal("degraded"),
    quality_status: literal("degraded"),
    service_failure: parseFundamentalServiceFailure,
    valuation_status: literal("service_unavailable"),
});

const parseFundamentalConditionalEnterpriseValueReport = object<Contracts['FundamentalConditionalEnterpriseValueReportV1']>({
    contract_version: literal('fundamental.v1'),
    data_release_manifest_digest: optional(union(digest, nullValue)),
    identity: parseFundamentalIdentity,
    identity_binding_snapshot_id: text,
    identity_binding_snapshot_manifest_digest: digest,
    issue_codes: array(text),
    mapping_version: text,
    model_id: literal('fcff_dcf', 'transition_fcff_dcf'),
    model_version: text,
    output_digest: digest,
    policy_id: text,
    policy_version: text,
    projection_type: literal('conditional_enterprise_value'),
    quality_status: literal('provisional', 'abstain'),
    service_result: dictionary(json),
    snapshot_id: text,
    snapshot_manifest_digest: digest,
    source_facts: array(parseFundamentalCanonicalFact),
    valuation_timestamp: timestamp,
});

const parseConditionalShareAssumptions = object<{
    enterprise_scenario_id: string;
    capital_fact_set_digest: string;
    measurement_date: string;
    net_equity_adjustment: string;
    incremental_share_counts: string[];
    rationale: string;
}>({
    enterprise_scenario_id: nonEmpty,
    capital_fact_set_digest: digest,
    measurement_date: date,
    net_equity_adjustment: decimal,
    incremental_share_counts: array(decimal),
    rationale: nonEmpty,
});

export const parseConditionalShareScenarioAbstention = object<{
    assumptions: ReturnType<typeof parseConditionalShareAssumptions>;
    issue_code: 'CAPITAL_SCENARIO_EVIDENCE_UNAVAILABLE';
}>({
    assumptions: parseConditionalShareAssumptions,
    issue_code: literal('CAPITAL_SCENARIO_EVIDENCE_UNAVAILABLE'),
});

export const parseConditionalShareScenario = object<{
    protocol: 'conditional-share-scenario-v1';
    status: 'refused_complete_valuation';
    assumption_source: 'explicit_caller_input';
    assumptions: ReturnType<typeof parseConditionalShareAssumptions>;
    input_digest: string;
    accession_number: string;
    source_sha256: string;
    source_uri: string;
    common_share_candidate_id: string;
    common_share_candidate_digest: string;
    common_shares: string;
    enterprise_value: string;
    scenario_equity_value: string;
    basic_per_share?: string;
    sensitivity: { incremental_shares: string; scenario_shares: string; per_share: string }[];
    unresolved_roles: string[];
}>({
    protocol: literal('conditional-share-scenario-v1'),
    status: literal('refused_complete_valuation'),
    assumption_source: literal('explicit_caller_input'),
    assumptions: parseConditionalShareAssumptions,
    input_digest: digest,
    accession_number: nonEmpty,
    source_sha256: digest,
    source_uri: nonEmpty,
    common_share_candidate_id: nonEmpty,
    common_share_candidate_digest: digest,
    common_shares: decimal,
    enterprise_value: decimal,
    scenario_equity_value: decimal,
    basic_per_share: optional(decimal),
    sensitivity: array(object({ incremental_shares: decimal, scenario_shares: decimal, per_share: decimal })),
    unresolved_roles: array(nonEmpty),
});

const parseEnterpriseSensitivityCoordinate = object({
    wacc_shock_bp: integer,
    terminal_growth_shock_bp: integer,
    wacc: decimal,
    terminal_growth: decimal,
});

const parseEnterpriseSensitivityCell = union(
    object({
        status: literal('computed'),
        coordinate: parseEnterpriseSensitivityCoordinate,
        enterprise_value: decimal,
        discounted_terminal_value: decimal,
        terminal_dependence: union(
            object({ status: literal('computed'), ratio: decimal }),
            object({
                status: literal('unavailable'),
                reason: literal('nonpositive_enterprise_value', 'negative_discounted_terminal_value'),
            }),
        ),
    }),
    object({
        status: literal('refused'),
        coordinate: parseEnterpriseSensitivityCoordinate,
        reason: nonEmpty,
    }),
);

const parseEnterpriseSensitivityGridShape = object({
    policy: literal('conditional-ev-wacc-growth-grid-v1'),
    numerical_policy: nonEmpty,
    scenario_id: nonEmpty,
    input_digest: digest,
    model_version: nonEmpty,
    valuation_timestamp: timestamp,
    currency: nonEmpty,
    rate_unit: literal('fraction'),
    shock_unit: literal('basis_points'),
    terminal_dependence_policy: literal('signed-terminal-pv-over-positive-ev-v1'),
    status: literal('computed', 'abstained'),
    issue_codes: array(nonEmpty),
    period_ordinals: array(integer),
    forecast_timeline: optional(parseFundamentalForecastTimeline),
    cells: array(parseEnterpriseSensitivityCell),
});

export function parseEnterpriseSensitivityGrid(value: unknown, context: string) {
    const grid = parseEnterpriseSensitivityGridShape(value, context);
    if (grid.status === 'abstained') {
        if (grid.cells.length || grid.period_ordinals.length || grid.forecast_timeline || !grid.issue_codes.length) {
            throw new TypeError(`${context} abstention must carry reasons and no cells or forecast periods.`);
        }
        return grid;
    }
    const coordinates = new Set(grid.cells.map(({ coordinate }) =>
        `${coordinate.wacc_shock_bp}:${coordinate.terminal_growth_shock_bp}`));
    if (grid.cells.length !== 9 || coordinates.size !== 9
        || grid.cells.some(({ coordinate }) => ![-100, 0, 100].includes(coordinate.wacc_shock_bp)
            || ![-50, 0, 50].includes(coordinate.terminal_growth_shock_bp))
        || !grid.period_ordinals.length
        || grid.period_ordinals.some((period, index) => period !== index + 1)) {
        throw new TypeError(`${context} has invalid policy coordinates or forecast periods.`);
    }
    if (grid.forecast_timeline) {
        assertSame(`${context}.forecast_timeline.periods`, grid.period_ordinals, grid.forecast_timeline.periods.map(({ ordinal }) => ordinal));
    }
    return grid;
}

function isConditionalEnterpriseNodeId(nodeId: string): boolean {
    if (['after_tax_debt', 'base_revenue', 'cost_of_equity', 'discounted_terminal_value', 'enterprise_value', 'terminal_value', 'wacc'].includes(nodeId)) return true;
    const match = /^(discounted_fcff|fcff|included_fcff|revenue)_([1-9][0-9]*)$/.exec(nodeId);
    return match !== null;
}

const conditionalEnterpriseRequiredUnestablishedClaims = [
    'market_policy_authority',
    'mapping_or_release_authentication',
    'model_suitability',
    'capital_claim_completeness',
    'complete_award_inventory',
    'quote_entitlement',
    'common_equity_value',
    'per_share_value',
    'validated_history_threshold',
];

function assertConditionalEnterpriseValueScope(artifact: Contracts['FundamentalConditionalEnterpriseValueReportV1'], context: string) {
    const serviceResult = record(artifact.service_result, `${context}.service_result`);
    assertSame(`${context}.output_digest`, artifact.output_digest, serviceResult.output_digest);
    const report = record(artifact.service_result.report, `${context}.service_result.report`);
    const hasShareScenarioScope = report.scope === 'conditional_enterprise_value_with_share_scenario';
    if ((report.scope !== 'conditional_enterprise_value_only' && !hasShareScenarioScope)
        || report.protocol !== 'conditional-enterprise-research-report-v1') {
        throw new TypeError(`${context}.service_result.report has an invalid conditional research scope.`);
    }
    const unestablishedClaims = array(text)(report.unestablished_claims, `${context}.report.unestablished_claims`);
    if (new Set(unestablishedClaims).size !== unestablishedClaims.length || conditionalEnterpriseRequiredUnestablishedClaims.some((claim) => !unestablishedClaims.includes(claim))) {
        throw new TypeError(`${context}.report must retain all unestablished claims.`);
    }
    assertSame(`${context}.identity`, artifact.identity, parseFundamentalIdentity(report.identity, `${context}.report.identity`));
    assertSame(`${context}.identity_binding_snapshot_id`, artifact.identity_binding_snapshot_id, report.identity_binding_snapshot_id);
    assertSame(`${context}.identity_binding_snapshot_manifest_digest`, artifact.identity_binding_snapshot_manifest_digest, report.identity_binding_snapshot_manifest_digest);
    assertSame(`${context}.valuation_timestamp`, Date.parse(artifact.valuation_timestamp), Date.parse(timestamp(report.valuation_timestamp, `${context}.report.valuation_timestamp`)));
    const operating = record(report.operating_forecast, `${context}.report.operating_forecast`);
    assertSame(`${context}.snapshot_id`, artifact.snapshot_id, operating.snapshot_id);
    assertSame(`${context}.snapshot_manifest_digest`, artifact.snapshot_manifest_digest, report.snapshot_manifest_digest);
    assertSame(`${context}.data_release_manifest_digest`, artifact.data_release_manifest_digest ?? null, operating.data_release_manifest_digest ?? null);
    assertSame(`${context}.model_id`, artifact.model_id, operating.model_id);
    assertSame(`${context}.model_version`, artifact.model_version, operating.model_version);
    assertSame(`${context}.policy_id`, artifact.policy_id, operating.policy_id);
    assertSame(`${context}.policy_version`, artifact.policy_version, operating.policy_version);
    assertSame(`${context}.mapping_version`, artifact.mapping_version, operating.mapping_version);
    const reportFacts = report.source_facts;
    if (!Array.isArray(reportFacts)) throw new TypeError(`${context}.report.source_facts must be an array.`);
    assertSame(`${context}.source_facts`, artifact.source_facts, reportFacts);
    const factIds = artifact.source_facts.map((fact) => fact.fact_id);
    if (new Set(factIds).size !== factIds.length) throw new TypeError(`${context}.source_facts contains duplicate fact_id.`);
    for (const fact of artifact.source_facts) {
        assertSame(`${context}.source_facts.issuer_id`, fact.issuer_id, artifact.identity.issuer_id);
        if (fact.security_id != null) assertSame(`${context}.source_facts.security_id`, fact.security_id, artifact.identity.security_id);
        if (Date.parse(fact.available_at) > Date.parse(artifact.valuation_timestamp)) throw new TypeError(`${context}.source_facts contains evidence after the valuation cutoff.`);
    }
    const selectedFactIds = array(text)(operating.selected_fact_ids, `${context}.selected_fact_ids`);
    if (selectedFactIds.some((factId) => !factIds.includes(factId))) throw new TypeError(`${context}.forecast references a fact outside retained source_facts.`);
    const rows = report.results;
    if (!Array.isArray(rows) || rows.length === 0) throw new TypeError(`${context}.service_result.report.results must be a non-empty array.`);
    const scenarioIds = new Set<string>();
    const computedScenarioIds = new Set<string>();
    for (const row of rows) {
        const scenario = record(row, `${context}.service_result.report.results[]`);
        const scenarioInput = record(scenario.scenario, `${context}.scenario.scenario`);
        const scenarioId = text(scenarioInput.scenario_id, `${context}.scenario.scenario_id`);
        if (scenarioIds.has(scenarioId)) throw new TypeError(`${context}.scenario IDs must be unique.`);
        scenarioIds.add(scenarioId);
        if (!Array.isArray(scenario.nodes)) throw new TypeError(`${context}.scenario.nodes must be an array.`);
        const nodeIds = new Set<string>();
        for (const node of scenario.nodes) {
            const calculationNode = record(node, `${context}.scenario.nodes[]`);
            const nodeId = text(calculationNode.node_id, `${context}.scenario.node_id`);
            if (!isConditionalEnterpriseNodeId(nodeId) || nodeIds.has(nodeId)) throw new TypeError(`${context} contains an unsupported or duplicate calculation node.`);
            nodeIds.add(nodeId);
        }
        const enterpriseNodes = scenario.nodes.filter((node) => record(node, `${context}.scenario.nodes[]`).node_id === 'enterprise_value');
        if (scenario.status === 'provisional_conditional_enterprise_value') {
            const value = text(scenario.enterprise_value, `${context}.scenario.enterprise_value`);
            if (enterpriseNodes.length !== 1 || record(enterpriseNodes[0], `${context}.enterprise_value_node`).value !== value || selectedFactIds.length === 0) throw new TypeError(`${context}.enterprise_value must match its source-bound calculation node.`);
            computedScenarioIds.add(scenarioId);
        } else if (scenario.status === 'abstained') {
            if (scenario.enterprise_value != null || scenario.nodes.length > 0) throw new TypeError(`${context}.abstained scenario cannot carry values.`);
        } else {
            throw new TypeError(`${context}.scenario status is unsupported.`);
        }
    }
    if (report.sensitivity !== undefined) {
        const grid = parseEnterpriseSensitivityGrid(report.sensitivity, `${context}.report.sensitivity`);
        assertSame(`${context}.sensitivity.input_digest`, grid.input_digest, report.input_digest);
        assertSame(`${context}.sensitivity.model_version`, grid.model_version, artifact.model_version);
        assertSame(`${context}.sensitivity.currency`, grid.currency, artifact.identity.currency);
        assertSame(`${context}.sensitivity.valuation_timestamp`, grid.valuation_timestamp, report.valuation_timestamp);
        if (!scenarioIds.has(grid.scenario_id)
            || (grid.status === 'computed') !== computedScenarioIds.has(grid.scenario_id)) {
            throw new TypeError(`${context} sensitivity status does not match its scenario.`);
        }
    }
    if (report.capital_scenario != null) {
        const capital = parseConditionalShareScenario(report.capital_scenario, `${context}.capital_scenario`);
        if (hasShareScenarioScope && capital.basic_per_share === undefined) {
            throw new TypeError(`${context}.capital_scenario must include the basic-share value.`);
        }
        const enterprise = rows.find((row) => {
            const scenario = record(record(row, context).scenario, context);
            return scenario.scenario_id === capital.assumptions.enterprise_scenario_id;
        });
        if (enterprise === undefined || record(enterprise, context).enterprise_value !== capital.enterprise_value
            || capital.sensitivity.length < 2
            || !capital.unresolved_roles.includes('issuer_wide_share_claims_inventory')) {
            throw new TypeError(`${context} has an unbound conditional share scenario.`);
        }
        assertSame(`${context}.capital_scenario.incremental_shares`, capital.sensitivity.map((row) => row.incremental_shares),
            capital.assumptions.incremental_share_counts);
    } else if (hasShareScenarioScope) {
        throw new TypeError(`${context}.service_result.report omitted its capital scenario.`);
    }
    if (report.capital_scenario_abstention != null) {
        const abstention = parseConditionalShareScenarioAbstention(report.capital_scenario_abstention, `${context}.capital_scenario_abstention`);
        if (report.capital_scenario != null || !computedScenarioIds.has(abstention.assumptions.enterprise_scenario_id)) {
            throw new TypeError(`${context} has an unbound capital scenario abstention.`);
        }
    }
    assertSame(`${context}.quality_status`, artifact.quality_status, computedScenarioIds.size > 0 ? 'provisional' : 'abstain');
}

function assertSame(label: string, actual: unknown, expected: unknown) {
    const sortObjectKeys = (_key: string, value: unknown) => isRecord(value) && !Array.isArray(value)
        ? Object.fromEntries(Object.keys(value).sort().map((key) => [key, value[key]]))
        : value;
    if (JSON.stringify(actual, sortObjectKeys) !== JSON.stringify(expected, sortObjectKeys)) {
        throw new TypeError(`${label} identity mismatch.`);
    }
}
function assertFactBinding(artifact: Extract<FundamentalServiceArtifact, { projection_type: 'valuation' | 'facts_only' }>, context: string) {
    const facts = artifact.facts;
    assertSame(`${context}.snapshot_id`, artifact.snapshot_id, facts.snapshot_id);
    assertSame(`${context}.snapshot_manifest_digest`, artifact.snapshot_manifest_digest, facts.snapshot_manifest_digest);
    const factIds = facts.facts.map((fact) => fact.fact_id).sort();
    if (new Set(factIds).size !== factIds.length) throw new TypeError(`${context}.facts contains duplicate fact_id.`);
    assertSame(`${context}.fact_ids`, [...artifact.fact_ids].sort(), factIds);
    assertSame(`${context}.facts.fact_ids`, [...facts.fact_ids].sort(), factIds);
    assertSame(`${context}.hashes.snapshot_manifest_digest`, artifact.hashes.snapshot_manifest_digest, facts.snapshot_manifest_digest);
    assertSame(`${context}.hashes.data_release_manifest_digest`, artifact.hashes.data_release_manifest_digest ?? null, facts.data_release_manifest_digest ?? null);
    const factSourceHashes = [...new Set(facts.facts.map((fact) => fact.source.content_hash))].sort();
    if (artifact.projection_type === 'facts_only') {
        assertSame(`${context}.hashes.source_content_hashes`, [...artifact.hashes.source_content_hashes].sort(), factSourceHashes);
    } else {
        assertSame(`${context}.hashes.source_content_hashes`, artifact.hashes.source_content_hashes, artifact.valuation_trace.source_content_hashes);
        if (factSourceHashes.some((hash) => !artifact.hashes.source_content_hashes.includes(hash))) {
            throw new TypeError(`${context}.valuation_trace is missing a selected fact source hash.`);
        }
    }
}

export function parseFundamentalAutomaticPreparation(value: unknown, context = 'fundamental.automatic_preparation'): FundamentalAutomaticPreparation {
    const preparation = parseFundamentalValuationPreparationResult(value, context);
    if ((preparation.status === 'prepared') !== (preparation.input != null)) throw new TypeError(`${context}.status must match input presence.`);
    for (const evidence of preparation.assumptions_evidence) {
        if ((evidence.method === 'manual') !== (evidence.manual_provenance != null)) throw new TypeError(`${context}.manual_provenance must match method.`);
    }
    return preparation;
}

export function parseFundamentalServiceArtifact(value: unknown, context = 'fundamental_service'): FundamentalServiceArtifact {
    const input = record(value, context);
    switch (input.projection_type) {
        case 'degraded': return parseFundamentalDegradedReport(value, context);
        case 'conditional_enterprise_value': {
            const report = parseFundamentalConditionalEnterpriseValueReport(value, context);
            assertConditionalEnterpriseValueScope(report, context);
            return report;
        }
        case 'preparation_outcome': {
            const outcome = parseFundamentalPreparationOutcome(value, context);
            const preparation = parseFundamentalAutomaticPreparation(outcome.automatic_preparation, `${context}.automatic_preparation`);
            const bridge = preparation.capital_bridge_evidence;
            const publicationRestricted = outcome.valuation_status === 'abstained'
                && outcome.quality_status === 'abstain'
                && preparation.status === 'prepared'
                && bridge?.calculation_readiness === 'provisional'
                && bridge.calculation_limitations.includes(shareClaimsMissing)
                && outcome.issue_codes.includes(shareClaimsMissing)
                && outcome.missing_evidence.includes(shareClaimsRole);
            if (!publicationRestricted) assertSame(`${context}.valuation_status`, outcome.valuation_status, preparation.status);
            return outcome;
        }
        case 'facts_only': {
            const factsOnly = parseFundamentalFactsOnlyReport(value, context);
            assertFactBinding(factsOnly, context);
            return factsOnly;
        }
        case 'valuation': {
            const valuation = parseFundamentalValuationReport(value, context);
            assertFactBinding(valuation, context);
            const result = valuation.service_result;
            const base = 'base' in result ? result.base : result;
            assertSame(`${context}.input_digest`, valuation.input_digest, result.input_digest);
            assertSame(`${context}.result_hash`, valuation.result_hash, result.result_hash);
            assertSame(`${context}.hashes.input_digest`, valuation.hashes.input_digest, result.input_digest);
            assertSame(`${context}.hashes.result_hash`, valuation.hashes.result_hash, result.result_hash);
            assertSame(`${context}.quality_status`, valuation.quality_status, 'base' in result ? result.status : result.quality_status);
            assertSame(`${context}.calculation_status`, valuation.calculation_status, base.calculation_status);
            assertSame(`${context}.valuation_trace.snapshot_id`, valuation.valuation_trace.snapshot_id, valuation.snapshot_id);
            assertSame(`${context}.valuation_trace.snapshot_manifest_digest`, valuation.valuation_trace.snapshot_manifest_digest, valuation.snapshot_manifest_digest);
            assertSame(`${context}.valuation_trace.fact_ids`, [...valuation.valuation_trace.fact_ids].sort(), [...valuation.fact_ids].sort());
            assertSame(`${context}.service_result.snapshot_id`, base.snapshot_id, valuation.snapshot_id);
            if (valuation.automatic_preparation != null) parseFundamentalAutomaticPreparation(valuation.automatic_preparation, `${context}.automatic_preparation`);
            return valuation;
        }
        default: throw new TypeError(`${context}.projection_type must be valuation | conditional_enterprise_value | facts_only | preparation_outcome | degraded.`);
    }
}
