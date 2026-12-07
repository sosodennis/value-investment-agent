import { describe, expect, it } from 'vitest';
import { loadAnnualStatementFixture, loadCashStatementFixture } from '@/test-fixtures/annual-statements';
import { parseAnnualStatements } from './annual-statements';

const fixture = loadAnnualStatementFixture;

describe('annual statement artifact boundary', () => {
    it('preserves the approved issuer mapping target and rejects unknown scope', () => {
        const raw = fixture();
        const candidate = raw.statements.candidate_evidence[0];
        if (!candidate) throw new Error('Expected candidate fixture');
        Reflect.set(candidate.mapping, 'security_scope', 'issuer');
        expect(parseAnnualStatements(raw).statements.candidate_evidence[0]?.mapping.security_scope).toBe('issuer');
        Reflect.set(candidate.mapping, 'security_scope', 'class-a');
        expect(() => parseAnnualStatements(raw)).toThrow(TypeError);
    });

    it('retains exact Decimal, actual periods, source context and missing reasons', () => {
        const parsed = parseAnnualStatements(fixture());
        const first = parsed.statements.tables[0]?.rows[0]?.cells[0];
        expect(first?.status).toBe('reported');
        if (first?.status !== 'reported') throw new Error('Expected reported fixture');
        expect(first.fact.value).toBe('9007199254740993.125');
        expect(first.fact.context.context_id).toBe('context-revenueFY2023');
        expect(parsed.statements.tables[0]?.columns[0]).toMatchObject({ duration_days: 371, calendar: '53_week' });
        expect(parsed.statements.tables[1]?.rows[1]?.cells[0]).toMatchObject({ status: 'unavailable', missing: { status: 'unresolved', reason: 'Original filing could not be parsed with the retained taxonomy.' } });
        expect(parsed.statements.profile.history_coverage_target).toBe(5);
    });

    it.each(['numeric-coercion', 'lookahead', 'wrong-issuer', 'wrong-period', 'missing-evidence', 'unknown-status', 'unknown-version'])('rejects %s', (change) => {
        const raw = fixture();
        const cell = raw.statements.tables[0]?.rows[0]?.cells[0];
        if (!cell || !('fact' in cell) || !cell.fact) throw new Error('Expected fixture cell');
        const mutations: Record<string, () => unknown> = {
            'numeric-coercion': () => Reflect.set(cell.fact, 'value', 42),
            lookahead: () => Reflect.set(cell.fact, 'available_at', '2025-01-01T00:00:00Z'),
            'wrong-issuer': () => Reflect.set(cell.fact, 'issuer_id', '0000000002'),
            'wrong-period': () => Reflect.set(cell, 'period_id', 'a'.repeat(64)),
            'missing-evidence': () => Reflect.set(raw.statements, 'candidate_evidence', []),
            'unknown-status': () => Reflect.set(cell, 'status', 'estimated'),
            'unknown-version': () => Reflect.set(raw, 'contract_version', 'fundamental.annual-statements.v2'),
        };
        mutations[change]?.();
        expect(() => parseAnnualStatements(raw)).toThrow(TypeError);
    });
});

it('accepts v2 source policy and preserves explicit refusal evidence', () => {
    const raw = fixture();
    Reflect.set(raw.statements.profile, 'profile_id', 'us-gaap-nonfinancial-annual-v2');
    Reflect.set(raw.statements.profile, 'reconciliation_policy', 'source-equity-partition-reported-decimals-v2');
    const check = raw.statements.reconciliations[0];
    if (!check) throw new Error('Expected reconciliation fixture');
    const evidence = {
        status: 'refused',
        policy_version: 'source-equity-partition-v1',
        source: {
            issuer_id: raw.statements.scope.issuer_id,
            accession_number: '0000000001-24-000001',
            source_url: 'https://www.sec.gov/Archives/example',
            raw_content_hash: 'a'.repeat(64), parser_input_hash: 'b'.repeat(64),
            parser_report_digest: 'c'.repeat(64), instant: '2023-09-30',
            cutoff_at: raw.statements.cutoff_at, available_at: raw.statements.cutoff_at,
            structure_digest: null, surface_digest: null,
        },
        issue_codes: ['STATEMENT_EQUITY_COMPONENT_MISSING'],
        witness_digests: [],
    };
    Reflect.set(check, 'equity_evidence', evidence);
    Reflect.set(check, 'policy_version', 'source-equity-partition-reported-decimals-v2');
    expect(parseAnnualStatements(raw).statements.reconciliations[0]?.equity_evidence).toEqual(evidence);
    Reflect.set(raw.statements.profile, 'reconciliation_policy', 'reported-decimals-half-unit-sum-v1');
    expect(() => parseAnnualStatements(raw)).toThrow(/mismatched statement profile policy/);
});

it('preserves the v3 source scope, exact Decimal and fixed check inventory', () => {
    const result = loadCashStatementFixture();
    const proof = result.statements.cash_evidence?.[0];
    expect(proof?.status).toBe('proved');
    if (proof?.status !== 'proved') throw new Error('Expected cash proof');
    expect(proof.rows).toHaveLength(7);
    expect(proof.relations).toHaveLength(5);
    expect(result.statements.candidate_evidence[0]?.cash_proof_ref).toBeDefined();
    expect(result.statements.tables.flatMap((table) => table.rows)).toHaveLength(25);
    expect(result.statements.valuation_eligibility).toBe('not_evaluated');
});

it.each([1, 2, 3, 4])('checks v2 cash policy against annual profile v%s', (version) => {
    const result = loadCashStatementFixture();
    const source = result.statements.cash_evidence?.[0]?.source;
    if (!source) throw new Error('Expected cash source');
    const policies = [
        'reported-decimals-half-unit-sum-v1',
        'source-equity-partition-reported-decimals-v2',
        'source-cash-relations-reported-decimals-v3',
        'source-cash-relations-reported-decimals-v4',
    ];
    Reflect.set(result.statements.profile, 'profile_id', `us-gaap-nonfinancial-annual-v${version}`);
    Reflect.set(result.statements.profile, 'reconciliation_policy', policies[version - 1]);
    Reflect.set(result.statements, 'cash_evidence', [{
        status: 'refused',
        policy_version: 'source-primary-cash-relations-v2',
        source,
        issue_codes: ['TEST_REFUSAL'],
        witnesses: [],
        candidate_diagnostics: [],
    }]);
    Reflect.set(result.statements, 'candidate_evidence', []);
    Reflect.set(result.statements, 'tables', []);
    Reflect.set(result.statements, 'reconciliations', []);
    Reflect.set(result.statements, 'coverage', []);
    Reflect.set(result.statements, 'comparability', []);
    if (version === 4) expect(() => parseAnnualStatements(result)).not.toThrow();
    else expect(() => parseAnnualStatements(result)).toThrow(/cannot use v2 cash evidence/);
});

it.each(['missing-scope', 'missing-proof', 'numeric-amount', 'unknown-scope', 'missing-decision', 'mismatched-policy', 'wrong-reference', 'wrong-proof-digest', 'wrong-check-digest'])(
    'rejects malformed v3 cash evidence: %s', (mutation) => {
        const result = loadCashStatementFixture();
        const candidate = result.statements.candidate_evidence[0];
        const proof = result.statements.cash_evidence?.[0];
        if (!candidate || proof?.status !== 'proved') throw new Error('Expected cash fixture');
        if (mutation === 'missing-scope') Reflect.deleteProperty(candidate, 'cash_scope');
        else if (mutation === 'missing-proof') Reflect.deleteProperty(result.statements, 'cash_evidence');
        else if (mutation === 'numeric-amount') Reflect.set(proof.observations[0] ?? {}, 'value', 42);
        else if (mutation === 'unknown-scope') Reflect.set(candidate, 'cash_scope', { kind: 'inferred_zero' });
        else if (mutation === 'missing-decision') proof.rows.pop();
        else if (mutation === 'mismatched-policy') Reflect.set(result.statements.profile, 'reconciliation_policy', 'reported-decimals-half-unit-sum-v1');
        else if (mutation === 'wrong-proof-digest') {
            Reflect.set(candidate.cash_proof_ref ?? {}, 'proof_digest', 'e'.repeat(64));
            const cell = result.statements.tables.flatMap((table) => table.rows).flatMap((row) => row.cells)
                .find((cell) => cell.status === 'reported' && cell.fact.fact_id === candidate.fact.fact_id);
            if (cell?.status === 'reported') Reflect.set(cell.cash_proof_ref ?? {}, 'proof_digest', 'e'.repeat(64));
        }
        else if (mutation === 'wrong-check-digest') {
            const check = result.statements.reconciliations.find((check) => check.cash_evidence_digest);
            if (!check) throw new Error('Expected cash check');
            Reflect.set(check, 'cash_evidence_digest', 'f'.repeat(64));
        }
        else Reflect.set(candidate.cash_proof_ref ?? {}, 'observation_digest', 'f'.repeat(64));
        expect(() => parseAnnualStatements(result)).toThrow(TypeError);
    },
);
