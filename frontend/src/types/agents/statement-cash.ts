import Ajv2020 from 'ajv/dist/2020';
import { customizeValidator } from '@rjsf/validator-ajv8';
import schema from '@/types/generated/statement-read-artifact.schema.v3.json';
import type { components } from '@/types/generated/api-contract';
import type { Parser } from './fundamental-parser-primitives';
import { sha256 } from '@noble/hashes/sha2.js';
import { bytesToHex } from '@noble/hashes/utils.js';
import type { JsonValue } from './fundamental-parser-primitives';

type Contracts = components['schemas'];
type CashEvidence =
    | Contracts['StatementCashProvedV1']
    | Contracts['StatementCashRefusedV1']
    | Contracts['StatementCashProvedV2']
    | Contracts['StatementCashRefusedV2'];

function canonicalCashValue(value: JsonValue): JsonValue {
    if (Array.isArray(value)) return value.map(canonicalCashValue);
    if (value !== null && typeof value === 'object') {
        return Object.fromEntries(Object.keys(value).sort().map((key) => {
            const item = value[key];
            if (item === undefined) throw new TypeError('Cash evidence contains an undefined field.');
            if (typeof item === 'string' && (key === 'cutoff_at' || key === 'available_at')) {
                const fraction = item.match(/(\.[0-9]+)(?:Z|[+-][0-9]{2}:[0-9]{2})$/)?.[1];
                const suffix = fraction && /[1-9]/.test(fraction) ? fraction : '';
                return [key, new Date(item).toISOString().replace(/\.[0-9]{3}Z$/, `${suffix}Z`)];
            }
            return [key, canonicalCashValue(item)];
        }));
    }
    return value;
}

export function statementCashProofDigest(proof: CashEvidence): string {
    return bytesToHex(sha256(new TextEncoder().encode(JSON.stringify(canonicalCashValue(proof)))));
}
const validator = customizeValidator<unknown>({
    AjvClass: Ajv2020,
    ajvOptionsOverrides: { allErrors: false, strict: false, useDefaults: false, coerceTypes: false },
});

function cashParser<T>(...models: string[]): Parser<T> {
    const validate = validator.ajv.compile<T>({
        $defs: schema.$defs,
        anyOf: models.map((model) => ({ $ref: `#/$defs/${model}` })),
    });
    return (value, context) => {
        if (!validate(value)) throw new TypeError(`${context} violates the cash evidence contract.`);
        return value;
    };
}

export const parseStatementCashScope = cashParser<
    Contracts['StatementCashMeasureScopeV1'] | Contracts['StatementCashActivityScopeV1'] | Contracts['StatementCashComponentScopeV1']
>('StatementCashMeasureScopeV1', 'StatementCashActivityScopeV1', 'StatementCashComponentScopeV1');
export const parseStatementCashProofRef = cashParser<Contracts['StatementCashProofRefV1']>('StatementCashProofRefV1');
export const parseStatementCashEvidence = cashParser<CashEvidence>(
    'StatementCashProvedV1', 'StatementCashRefusedV1', 'StatementCashProvedV2', 'StatementCashRefusedV2',
);

type CashScope = NonNullable<Contracts['ReportedStatementCellV1']['cash_scope']>;
function scopeKey(scope: CashScope | null | undefined): string {
    if (!scope) return '';
    switch (scope.kind) {
        case 'cash_measure': return JSON.stringify([scope.kind, scope.measure, scope.restricted_cash, scope.disposal_group, scope.discontinued_operations]);
        case 'activity': return JSON.stringify([scope.kind, scope.activity, scope.discontinued_operations]);
        case 'component': return JSON.stringify([scope.kind, scope.component]);
    }
}

export function validateStatementCashMembership(statement: Contracts['AnnualStatementsV1'], context: string): void {
    if (statement.profile.profile_id !== 'us-gaap-nonfinancial-annual-v4'
        && (statement.cash_evidence ?? []).some((proof) => proof.policy_version === 'source-primary-cash-relations-v2')) {
        throw new TypeError(`${context} cannot use v2 cash evidence under an older profile.`);
    }
    if (statement.profile.profile_id !== 'us-gaap-nonfinancial-annual-v3'
        && statement.profile.profile_id !== 'us-gaap-nonfinancial-annual-v4') return;
    const roles = new Set(['operating_cash_flow', 'investing_cash_flow', 'financing_cash_flow', 'effect_of_exchange_rates_on_cash', 'net_change_in_cash', 'cash_flow_beginning_balance', 'cash_flow_ending_balance']);
    const checks = new Set(['cash_categories_to_reported_change', 'reported_cash_change', 'cash_rollforward_with_fx', 'opening_cash_composition', 'closing_cash_composition']);
    const proofs = new Map((statement.cash_evidence ?? []).map((proof) => [statementCashProofDigest(proof), proof]));
    if (proofs.size !== (statement.cash_evidence ?? []).length) throw new TypeError(`${context} repeats cash proof identity.`);
    for (const proof of statement.cash_evidence ?? []) {
        const source = statement.source_outcomes.find((item) => item.accession_number === proof.source.accession_number);
        if (!source || source.kind !== 'available' || proof.source.issuer_id !== statement.scope.issuer_id
            || Date.parse(proof.source.cutoff_at) !== Date.parse(statement.cutoff_at)
            || Date.parse(proof.source.available_at) !== Date.parse(source.available_at)) throw new TypeError(`${context} has inconsistent cash source identity.`);
        if (statement.profile.profile_id === 'us-gaap-nonfinancial-annual-v3'
            && proof.policy_version !== 'source-primary-cash-relations-v1') {
            throw new TypeError(`${context} v3 profile requires v1 cash evidence.`);
        }
        if (proof.status === 'proved' && (proof.rows.length !== roles.size || new Set(proof.rows.map((row) => row.row_id)).size !== roles.size
            || proof.rows.some((row) => !roles.has(row.row_id)) || proof.relations.length !== checks.size
            || new Set(proof.relations.map((check) => check.check_id)).size !== checks.size
            || proof.relations.some((check) => !checks.has(check.check_id)))) throw new TypeError(`${context} lacks the complete cash decision inventory.`);
    }
    for (const evidence of statement.candidate_evidence) {
        const fact = evidence.fact;
        if (!roles.has(fact.normalized_field)) continue;
        const reference = evidence.cash_proof_ref;
        const proof = reference ? proofs.get(reference.proof_digest) : undefined;
        const matches = proof ? [proof].flatMap((proof) => {
            if (proof.status !== 'proved' || proof.source.accession_number !== fact.accession_number || proof.source.raw_content_hash !== fact.source.content_hash) return [];
            const row = proof.rows.find((row) => row.row_id === fact.normalized_field);
            if (!reference || reference.row_id !== fact.normalized_field || row?.category !== 'selected'
                || !row.selected_observation_digests.includes(reference.observation_digest)) return [];
            return proof.observations.filter((item) => item.observation_digest === reference.observation_digest);
        }) : [];
        const observation = matches[0];
        if (!reference || !evidence.cash_scope || matches.length !== 1 || !observation || observation.concept !== fact.concept
            || observation.context_id !== fact.context.context_id || observation.unit !== fact.unit || observation.value !== fact.value
            || observation.period_start !== fact.period_start || observation.instant !== fact.instant
            || observation.period_end !== (fact.instant === null ? fact.period_end : null)
            || scopeKey(observation.scope) !== scopeKey(evidence.cash_scope)) throw new TypeError(`${context} has an inconsistent cash input proof.`);
    }
    const candidates = new Map(statement.candidate_evidence.map((item) => [item.fact.fact_id, item]));
    for (const table of statement.tables) for (const row of table.rows) for (const cell of row.cells) {
        if (cell.status !== 'reported' || !roles.has(cell.row_id)) continue;
        const evidence = candidates.get(cell.fact.fact_id);
        if (!evidence || scopeKey(cell.cash_scope) !== scopeKey(evidence.cash_scope)
            || cell.cash_proof_ref?.proof_digest !== evidence.cash_proof_ref?.proof_digest
            || cell.cash_proof_ref?.observation_digest !== evidence.cash_proof_ref?.observation_digest
            || cell.cash_proof_ref?.row_id !== evidence.cash_proof_ref?.row_id) throw new TypeError(`${context} has an inconsistent cash cell proof.`);
    }
    for (const check of statement.reconciliations) {
        if (check.cash_evidence_digest && !proofs.has(check.cash_evidence_digest)) throw new TypeError(`${context} has an unknown cash check proof.`);
    }
}
