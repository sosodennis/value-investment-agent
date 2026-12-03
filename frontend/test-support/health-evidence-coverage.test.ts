import { describe, expect, it } from 'vitest';
import { loadHealthOverviewFixture } from '../src/test-fixtures/health-overview';
import { assertReviewCoverage, expectedReviewChains, resolveReviewChain, reviewChainIdentity, reviewCoverage } from './health-evidence-coverage';

import { projectHealthOverview } from '../src/features/workspace/outputs/fundamental-analysis/health-overview-model';

const reference = { artifact_id: 'coverage-artifact', download_url: '/api/v1/artifacts/coverage-artifact', type: 'financial_reports' };
function fixture(sample = 'msft-historical') {
    const saved = loadHealthOverviewFixture(`reviewed-originals/${sample}-annual`);
    const model = projectHealthOverview({ saved, reference, threadId: 'coverage-thread' });
    if (!model) throw new Error('Published projection required');
    return { model, chains: expectedReviewChains(sample, publication(sample)) };
}

function publication(sample: string) {
    const saved = loadHealthOverviewFixture(`reviewed-originals/${sample}-annual`);
    if (saved.health?.kind !== 'published') throw new Error('Fixed published health required');
    return saved.health.result;
}

describe('fixed publication evidence traversal', () => {
    it('requires every metric relation, including both uses of Microsoft FY2022 commercial paper', () => {
        const actual = ['aapl-historical', 'aapl-current', 'msft-historical', 'msft-current'].flatMap((sample) =>
            expectedReviewChains(sample, publication(sample)).map((chain) =>
                [sample, chain.metric.metric_id, chain.input.role, chain.review.period_end].join(' / '))).sort();
        const expected = ['historical', 'current'].flatMap((cutoff) => [
            `aapl-${cutoff} / ebit_to_gross_interest_expense / gross_interest_expense / 2024-09-28`,
            `msft-${cutoff} / roic_reported_tax_ex_leases / commercial_paper / 2022-06-30`,
            `msft-${cutoff} / net_debt_ex_leases / commercial_paper / 2022-06-30`,
            `msft-${cutoff} / roic_reported_tax_ex_leases / opening_commercial_paper / 2022-06-30`,
        ]).sort();
        expect(actual).toEqual(expected);
    });
    it('resolves and completes the full fixed population, without merging shared inputs', () => {
        for (const sample of ['aapl-historical', 'aapl-current', 'msft-historical', 'msft-current']) {
            const { model, chains } = fixture(sample);
            for (const chain of chains) {
                const resolved = resolveReviewChain({ chain, model, artifactId: reference.artifact_id });
                expect(resolved.parent.metric).toEqual(chain.metric);
                expect(resolved.operand.concept).toBe(chain.review.concept);
                expect(resolved.original.sourceUrl).toBe(chain.original.source_url);
            }
            expect(assertReviewCoverage(chains, chains.map(reviewChainIdentity)).missing).toEqual([]);
        }
    });

    it('reports the exact missing chain when one completed relation is removed', () => {
        const { chains } = fixture();
        const [removed, ...retained] = chains;
        const completed = retained.map(reviewChainIdentity);
        expect(reviewCoverage(chains, completed).missing).toEqual([reviewChainIdentity(removed)]);
        expect(() => assertReviewCoverage(chains, completed)).toThrow(JSON.stringify(reviewChainIdentity(removed)));
    });

    it('rejects a substituted identity even when completed and expected counts agree', () => {
        const { chains } = fixture();
        const completed = chains.map(reviewChainIdentity);
        completed[0] = 'another-publication-or-original';
        const report = reviewCoverage(chains, completed);
        expect(report.missing).toEqual([reviewChainIdentity(chains[0])]);
        expect(report.unexpected).toEqual(['another-publication-or-original']);
        expect(() => assertReviewCoverage(chains, completed)).toThrow('coverage mismatch');
    });

    it('accepts all eight fixed empty quarter/TTM populations but rejects clearing a nonempty completion', () => {
        for (const issuer of ['aapl', 'msft']) for (const cutoff of ['historical', 'current']) for (const frequency of ['quarter', 'ttm']) {
            const sample = `${issuer}-${cutoff}-${frequency}`;
            const saved = loadHealthOverviewFixture(sample);
            if (saved.health?.kind !== 'published') throw new Error('Fixed health required');
            const expected = expectedReviewChains(sample, saved.health.result);
            expect(expected).toEqual([]);
            expect(assertReviewCoverage(expected, []).completed).toEqual([]);
        }
        const { chains } = fixture();
        expect(reviewCoverage(chains, []).missing).toEqual(chains.map(reviewChainIdentity).sort());
        expect(() => assertReviewCoverage(chains, [])).toThrow('coverage mismatch');
        expect(() => assertReviewCoverage([], chains.map(reviewChainIdentity))).toThrow('coverage mismatch');
    });

    it.each(['projected operand', 'parent metric', 'metric period', 'operand target dates', 'input → original link', 'reviewed original'])(
        'fails by required identity when %s disappears while the raw expectation remains', (target) => {
            const { chains, model } = fixture();
            const chain = chains[0];
            const resolved = resolveReviewChain({ chain, model, artifactId: reference.artifact_id });
            if (target === 'projected operand') model.evidence = model.evidence.filter((item) => item.id !== resolved.operand.id);
            if (target === 'reviewed original') model.evidence = model.evidence.filter((item) => item.id !== resolved.original.id);
            if (target === 'parent metric') model.rows = model.rows.filter((row) => row.id !== chain.metric.metric_id);
            if (target === 'metric period') model.periods = model.periods.filter((period) => period.period_id !== chain.metric.period_id);
            if (target === 'operand target dates') resolved.operand.period = undefined;
            if (target === 'input → original link') resolved.operand.evidenceLinks = [];
            expect(expectedReviewChains(chain.sample, publication(chain.sample)).map(reviewChainIdentity)).toEqual(chains.map(reviewChainIdentity));
            expect(() => resolveReviewChain({ chain, model, artifactId: reference.artifact_id })).toThrow(JSON.stringify(reviewChainIdentity(chain)));
            expect(() => resolveReviewChain({ chain, model, artifactId: reference.artifact_id })).toThrow(target);
        });

    it('distinguishes every original reference and every publication in chain identity', () => {
        const { chains } = fixture();
        const chain = chains[0];
        const otherOriginal = structuredClone(chain.original);
        otherOriginal.original_ref.artifact_id = 'another-reviewed-original';
        const raw = structuredClone(publication(chain.sample));
        const input = raw.inputs.find((item) => item.input_id === chain.input.input_id);
        if (input?.evidence?.kind !== 'health_source_review') throw new Error('Review required');
        input.evidence.originals.push(otherOriginal);
        const expanded = expectedReviewChains(chain.sample, raw);
        expect(expanded).toHaveLength(chains.length + 2); // The input is shared by two metrics.
        expect(new Set(expanded.map(reviewChainIdentity)).size).toBe(expanded.length);
        expect(reviewChainIdentity({ ...chain, publicationId: 'another-publication' })).not.toBe(reviewChainIdentity(chain));
        expect(reviewChainIdentity({ ...chain, sample: 'another-sample' })).not.toBe(reviewChainIdentity(chain));
        expect(() => assertReviewCoverage(expanded, chains.map(reviewChainIdentity))).toThrow('another-reviewed-original');
        expect(() => assertReviewCoverage(chains, [...chains.map(reviewChainIdentity), reviewChainIdentity(chain)])).toThrow('duplicates');
    });
});
