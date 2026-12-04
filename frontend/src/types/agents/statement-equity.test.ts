import { describe, expect, it } from 'vitest';
import sourceProof from '@/test-fixtures/tesla2023-equity.json';
import { parseStatementEquityEvidence } from './statement-equity';

const parse = (value: unknown) => parseStatementEquityEvidence(value, 'equity evidence');

describe('source equity evidence boundary', () => {
    it('preserves the installed source partition and exact reported values', () => {
        const parsed = parse(sourceProof);
        expect(parsed).toEqual(sourceProof);
        expect(parsed.status).toBe('proved');
        if (parsed.status !== 'proved') throw new Error('Expected proved source fixture');
        expect(parsed.parent_equity_definition).toBe('parent-excluding-nci-and-temporary-equity');
        expect(parsed.observations.find((item) => item.concept === 'us-gaap:StockholdersEquity')?.value).toBe('62634000000');
    });

    it.each(['numeric-coercion', 'wrong-unit', 'unknown-scope', 'invalid-coefficient', 'unknown-status', 'unknown-property'])('rejects %s', (change) => {
        const raw = structuredClone(sourceProof);
        const observation = raw.observations[0];
        const component = raw.components[0];
        const equation = raw.corroborations[0];
        if (!observation || !component || !equation) throw new Error('Incomplete source fixture');
        const mutations: Record<string, () => unknown> = {
            'numeric-coercion': () => Reflect.set(observation, 'value', 42),
            'wrong-unit': () => Reflect.set(observation, 'unit', 'iso4217:EUR'),
            'unknown-scope': () => Reflect.set(component, 'scopes', ['all-equity']),
            'invalid-coefficient': () => Reflect.set(equation, 'terms', [['a'.repeat(64), '1']]),
            'unknown-status': () => Reflect.set(raw, 'status', 'assumed'),
            'unknown-property': () => Reflect.set(raw, 'balancing_plug', '975000000'),
        };
        mutations[change]?.();
        expect(() => parse(raw)).toThrow(TypeError);
    });
});


it('retains an explicitly reported zero witness separately from nil and equity terms', () => {
    const raw = structuredClone(sourceProof);
    const reported = { ...raw.observations[0], concept: 'us-gaap:CommitmentsAndContingencies', value: '0', observation_digest: 'e'.repeat(64) };
    raw.observations.push(reported);
    Reflect.set(raw, 'reported_zero_disclosures', [reported.observation_digest]);
    const parsed = parse(raw);
    expect(parsed.status).toBe('proved');
    if (parsed.status !== 'proved') throw new Error('Expected proved evidence');
    expect(parsed.reported_zero_disclosures).toEqual([reported.observation_digest]);
    expect(parsed.excluded_nil_disclosures).toEqual(sourceProof.excluded_nil_disclosures);
    expect(parsed.components).toEqual(sourceProof.components);
});
