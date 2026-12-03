import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { gunzipSync } from 'node:zlib';
import { record } from '@/types/agents/fundamental-parser-primitives';
import { parseStatementRead } from '@/types/agents/statement-read';

export function healthOverviewWire(caseName = 'aapl-historical-annual') {
    const fixture: unknown = JSON.parse(gunzipSync(readFileSync(resolve(process.cwd(), `../contracts/fixtures/health-overview/${caseName}.json.gz`))).toString('utf8'));
    const source = record(fixture, 'fixture');
    const health = record(source.health, 'health');
    const binding = record(health.binding, 'binding');
    const scope = record(binding.scope, 'scope');
    const annual = binding.frequency === 'annual';
    return {
        contract_version: 'workspace.statement-read.v3',
        edition: { edition_id: caseName.replaceAll('/', '-'), label: caseName, ticker: scope.security_id, company_name: caseName,
            scope, cutoff_at: binding.cutoff_at, annual_manifest_digest: annual ? binding.manifest_digest : 'a'.repeat(64),
            fiscal_manifest_digest: annual ? 'b'.repeat(64) : binding.manifest_digest, frequencies: ['annual', 'quarter', 'ttm'] },
        read: annual ? { kind: 'annual', response: source.statements }
            : { kind: 'fiscal', request: { contract_version: 'fundamental.fiscal-statements.v2', manifest_digest: binding.manifest_digest, scope, cutoff_at: binding.cutoff_at, frequency: binding.frequency }, result: source.statements, result_digest: binding.source_result_digest },
        health: { kind: 'published', result: health },
        health_publications: [{ contract_version: 'fundamental.health-metrics.v1', result_id: health.result_id, binding }],
    };
}

export function loadHealthOverviewFixture(caseName = 'aapl-historical-annual') {
    return parseStatementRead(healthOverviewWire(caseName));
}
