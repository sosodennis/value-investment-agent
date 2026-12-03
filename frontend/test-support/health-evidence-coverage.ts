import type { HealthPublication } from '../src/types/agents/health-metrics';
import type { HealthOverviewModel } from '../src/features/workspace/outputs/fundamental-analysis/health-overview-model';

type HealthInput = HealthPublication['inputs'][number];
type SourceReview = Extract<NonNullable<HealthInput['evidence']>, { kind: 'health_source_review' }>;
export type ReviewChain = {
    sample: string;
    publicationId: HealthPublication['result_id'];
    metric: HealthPublication['metrics'][number];
    input: HealthInput;
    review: SourceReview;
    original: SourceReview['originals'][number];
};

export function reviewChainIdentity(chain: ReviewChain): string {
    return JSON.stringify([chain.sample, chain.publicationId, chain.metric.metric_id,
        chain.metric.period_id, chain.input.input_id, chain.original.original_ref.artifact_id,
        chain.original.original_ref.content_hash]);
}

// This population comes from the pinned publication, never from the projection or DOM.
export function expectedReviewChains(sample: string, publication: HealthPublication): ReviewChain[] {
    return publication.metrics.flatMap((metric) => metric.input_ids.flatMap((inputId) => {
        const inputs = publication.inputs.filter((input) => input.input_id === inputId);
        if (inputs.length !== 1) throw new Error(`Unresolved published input: ${sample}/${publication.result_id}/${metric.metric_id}/${metric.period_id}/${inputId}`);
        const [input] = inputs;
        const review = input.evidence;
        if (review?.kind !== 'health_source_review') return [];
        return review.originals.map((original) => ({ sample, publicationId: publication.result_id, metric, input, review, original }));
    }));
}

export function reviewCoverage(expected: readonly ReviewChain[], completed: readonly string[]) {
    const expectedIds = expected.map(reviewChainIdentity).sort();
    const completedIds = [...completed].sort();
    const expectedSet = new Set(expectedIds);
    const completedSet = new Set(completedIds);
    return {
        expected: expectedIds,
        completed: completedIds,
        missing: expectedIds.filter((id) => !completedSet.has(id)),
        unexpected: completedIds.filter((id) => !expectedSet.has(id)),
        duplicates: completedIds.filter((id, index) => index > 0 && completedIds[index - 1] === id),
    };
}

export function assertReviewCoverage(expected: readonly ReviewChain[], completed: readonly string[]) {
    const coverage = reviewCoverage(expected, completed);
    if (coverage.missing.length || coverage.unexpected.length || coverage.duplicates.length) {
        throw new Error(`Review chain coverage mismatch: ${JSON.stringify(coverage)}`);
    }
    return coverage;
}

export function resolveReviewChain({ chain, model, artifactId }: {
    chain: ReviewChain; model: HealthOverviewModel; artifactId: string;
}) {
    const identity = reviewChainIdentity(chain);
    function missing(target: string): never {
        throw new Error(`Required review chain unresolved: ${JSON.stringify({ missing: [identity], target })}`);
    }
    function one<T>(items: T[], target: string): T {
        if (items.length !== 1) missing(`${target} (found ${items.length})`);
        return items[0];
    }
    const id = (key: string) => `${artifactId}:health:${chain.publicationId}:${key}`;
    if (model.result.result_id !== chain.publicationId) missing('publication');
    one(model.periods.filter((period) => period.period_id === chain.metric.period_id), 'metric period');
    one(model.periods.filter((period) => period.period_id === chain.input.period_id), 'input period');
    const parent = one(model.rows.filter((row) => row.id === chain.metric.metric_id).flatMap((row) => row.cells)
        .filter((cell) => cell.metric.period_id === chain.metric.period_id && cell.metric.metric_id === chain.metric.metric_id
            && cell.evidence.id === id(`${chain.metric.period_id}:${chain.metric.metric_id}`)), 'parent metric');
    const operand = one(model.evidence.filter((item) => item.id === id(chain.input.input_id)), 'projected operand');
    const original = one(model.evidence.filter((item) => item.id === id(`${chain.input.input_id}:review:${chain.original.original_ref.artifact_id}`)), 'reviewed original');
    if (!operand.period) missing('operand target dates');
    if (!parent.evidence.evidenceLinks?.some((link) => link.relationship === 'metric input' && link.id === operand.id)) missing('metric → input link');
    if (!operand.evidenceLinks?.some((link) => link.relationship === 'reviewed original' && link.id === original.id)) missing('input → original link');
    if (!original.evidenceLinks?.some((link) => link.relationship === 'reviewed for missing input' && link.id === operand.id)) missing('original → input link');
    return { parent, operand, original };
}
