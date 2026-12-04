import type { components } from '@/types/generated/api-contract';
import { object, text, integer, nullValue, optional, literal, union, array, decimal, digest, date, timestamp, type Parser } from './fundamental-parser-primitives';

type Contracts = components['schemas'];
const scope = literal('liabilities', 'parent_permanent', 'nci_permanent', 'parent_temporary', 'nci_temporary');
const source = object<Contracts['StatementEquitySourceV1']>({
    issuer_id: text,
    accession_number: text,
    source_url: text,
    raw_content_hash: digest,
    parser_input_hash: digest,
    parser_report_digest: digest,
    instant: date,
    cutoff_at: timestamp,
    available_at: timestamp,
    structure_digest: union(digest, nullValue),
    surface_digest: union(digest, nullValue),
});
const observation = object<Contracts['StatementEquityObservationV1']>({
    observation_digest: digest,
    concept: text,
    namespace: text,
    context_id: text,
    instant: date,
    unit: literal('iso4217:USD'),
    value: decimal,
    decimals: text,
    element_paths: array(text),
    document_hashes: array(digest),
});
const term = object<Contracts['StatementEquityTermV1']>({
    observation_digest: digest,
    scopes: array(scope),
});
const equationTerm: Parser<[string, number]> = (value, context) => {
    if (!Array.isArray(value) || value.length !== 2) throw new TypeError(`${context} must be a digest and coefficient pair.`);
    return [digest(value[0], context), integer(value[1], context)];
};
const equation = object<Contracts['StatementEquityEquationV1']>({
    check_id: text,
    terms: array(equationTerm),
});
const proved = object<Contracts['StatementEquityProvedV1']>({
    status: literal('proved'),
    policy_version: literal('source-equity-partition-v1'),
    source,
    parent_equity_definition: literal('parent-excluding-nci-and-temporary-equity'),
    role_uri: text,
    document_name: text,
    table_path: text,
    amount_column: integer,
    observations: array(observation),
    components: array(term),
    corroborations: array(equation),
    covered_row_digests: array(digest),
    relationship_digests: array(digest),
    excluded_nil_disclosures: array(digest),
    reported_zero_disclosures: optional(array(digest)),
    absent_reported_scopes: array(scope),
    component_census_digest: digest,
});
const refused = object<Contracts['StatementEquityRefusedV1']>({
    status: literal('refused'),
    policy_version: literal('source-equity-partition-v1'),
    source,
    issue_codes: array(text),
    witness_digests: array(digest),
});

export const parseStatementEquityEvidence = union(proved, refused);
