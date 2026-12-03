import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { gunzipSync } from 'node:zlib';
import { record } from '@/types/agents/fundamental-parser-primitives';
import { parseStatementRead } from '@/types/agents/statement-read';

export function segmentWire(caseName = 'aapl-historical'): unknown {
    const fixture = record(JSON.parse(gunzipSync(readFileSync(resolve(process.cwd(), '../contracts/fixtures/segment-analysis', `${caseName}.json.gz`))).toString('utf8')), 'segment fixture');
    if (typeof fixture.statement_fixture !== 'string') throw new Error('Statement fixture path required');
    const prior = record(JSON.parse(gunzipSync(readFileSync(resolve(process.cwd(), '../contracts/fixtures', fixture.statement_fixture))).toString('utf8')), 'statement fixture');
    const result = record(fixture.segments, 'segment result');
    const binding = record(result.binding, 'segment binding');
    const scope = record(binding.scope, 'scope');
    return { contract_version: 'workspace.statement-read.v3',
        edition: { edition_id: caseName, label: 'Historical reviewed segments', company_name: caseName, ticker: scope.security_id,
            scope, cutoff_at: binding.cutoff_at, annual_manifest_digest: binding.manifest_digest, fiscal_manifest_digest: 'f'.repeat(64), frequencies: ['annual', 'quarter', 'ttm'] },
        read: { kind: 'annual', response: prior.statements },
        segments: { kind: 'published', result },
        segment_publication: { contract_version: 'fundamental.segment-analysis.v1', result_id: result.result_id, binding },
    };
}

export function loadSegmentFixture(caseName = 'aapl-historical') {
    return parseStatementRead(segmentWire(caseName));
}
