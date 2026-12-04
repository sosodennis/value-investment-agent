import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import Ajv2020 from 'ajv/dist/2020';
import { customizeValidator } from '@rjsf/validator-ajv8';
import type { components } from '@/types/generated/api-contract';
import { parseStatementRead } from '@/types/agents/statement-read';
import { loadStatementReadFixture } from './statement-read';

const validator = customizeValidator<unknown>({ AjvClass: Ajv2020, ajvOptionsOverrides: { strict: false, useDefaults: false, coerceTypes: false } });
const validate = validator.ajv.compile<components['schemas']['PeerComparisonV1']>(JSON.parse(readFileSync(resolve(process.cwd(), '../contracts/fundamental-operating-peers.schema.v1.json'), 'utf8')));

export function loadPeerFixture() {
    const value: unknown = JSON.parse(readFileSync(resolve(process.cwd(), '../contracts/fixtures/operating-peers.v1.json'), 'utf8'));
    if (!validate(value)) throw new TypeError('Peer fixture violates its generated schema.');
    return value;
}

export function loadPeerSavedFixture() {
    // Test admission and statement bindings are synthetic; this is not product acceptance.
    const result = loadPeerFixture();
    const base = loadStatementReadFixture('annual');
    if (base.read.kind !== 'annual') throw new TypeError('Annual fixture required');
    const response = structuredClone(base.read.response);
    const originalIssuer = response.statements.scope.issuer_id;
    // Keep the synthetic statement's own fact, snapshot and source identities aligned.
    const rebound: unknown = JSON.parse(JSON.stringify(response).replaceAll(originalIssuer, result.binding.scope.issuer_id));
    if (typeof rebound !== 'object' || rebound === null || !('statements' in rebound) || typeof rebound.statements !== 'object' || rebound.statements === null) throw new TypeError('Annual fixture body required');
    return parseStatementRead({
        ...base,
        edition: { ...base.edition, ticker: 'TSLA', company_name: 'Tesla, Inc.', scope: result.binding.scope,
            cutoff_at: result.binding.cutoff_at, annual_manifest_digest: result.binding.manifest_digest,
            fiscal_manifest_digest: null, frequencies: ['annual'] },
        read: { kind: 'annual', response: { ...rebound, data_release_manifest_digest: result.binding.manifest_digest,
            statements: { ...rebound.statements, scope: result.binding.scope, cutoff_at: result.binding.cutoff_at,
                statement_id: result.binding.source_result_digest } } },
        peers: { kind: 'published', result },
        peer_publication: { contract_version: 'fundamental.operating-peers.v1', result_id: result.result_id,
            binding: result.binding, cohort_id: result.cohort.cohort_id },
    });
}
