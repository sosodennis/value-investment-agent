import { readFile, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { expect, test, type Page } from '@playwright/test';
import { record } from '../src/types/agents/fundamental-parser-primitives';
import { parseFundamentalArtifact } from '../src/types/agents/artifact-parsers';
import { parseArtifactEnvelope } from '../src/types/agents/artifact-envelope-parser';
import { projectSegmentAnalysis } from '../src/features/workspace/outputs/fundamental-analysis/segment-analysis-model';

test.describe('Published segments and business drivers', () => {
    test.skip(process.env.SEGMENT_ANALYSIS_LIVE !== '1', 'Requires isolated runtime, real publications and private login.');
    test.use({ baseURL: process.env.SEGMENT_ANALYSIS_BASE_URL, actionTimeout: 15_000 });
    test.setTimeout(360_000);

    async function login(page: Page) {
        const path = process.env.SEGMENT_ANALYSIS_LOGIN_FILE;
        if (!path) throw new Error('Private login file required');
        const credentials = record(JSON.parse(await readFile(path, 'utf8')), 'credentials');
        expect((await page.request.post('/api/v1/auth/login', { data: credentials })).status()).toBe(200);
    }

    async function samples() {
        const path = process.env.SEGMENT_ANALYSIS_SAMPLES_FILE;
        if (!path) throw new Error('Formal API sample manifest required');
        const input = record(JSON.parse(await readFile(path, 'utf8')), 'samples');
        if (!Array.isArray(input.cases)) throw new Error('Fixed cases required');
        const cases = input.cases.map((value) => {
            const item = record(value, 'case');
            if (typeof item.case !== 'string' || typeof item.url !== 'string' || typeof item.result_id !== 'string') throw new Error('Complete saved sample required');
            return { case: item.case, url: item.url, resultId: item.result_id };
        });
        expect(cases.map((item) => item.case).sort()).toEqual(['aapl-historical', 'msft-historical']);
        return { path, cases };
    }

    async function open(page: Page, url: string) {
        await page.goto(url);
        await page.getByRole('tab', { name: 'Fundamental', exact: true }).click();
        await expect(page.getByRole('region', { name: 'Segments and business drivers', exact: true })).toBeVisible();
    }

    test('traverses every frozen numeric witness and the judgment, missing and comparison chains', async ({ page }) => {
        await login(page);
        const { path, cases } = await samples();
        const completed: string[] = [];
        const observations: object[] = [];
        const preparations: string[] = [];
        page.on('request', (request) => {
            if (/segment-analysis\/(prepare|replay)|\/runs$/.test(new URL(request.url()).pathname)) preparations.push(request.url());
        });
        for (const sample of cases) {
            await open(page, sample.url);
            const url = new URL(page.url());
            const artifact = url.searchParams.get('statement_artifact');
            const thread = url.searchParams.get('statement_thread');
            if (!artifact || !thread) throw new Error('Saved artifact identity required');
            const reference = { artifact_id: artifact, download_url: `/api/v1/artifacts/${artifact}?thread_id=${thread}`, type: 'financial_reports' };
            const response = await page.request.get(reference.download_url);
            expect(response.status()).toBe(200);
            const envelope = parseArtifactEnvelope(await response.json(), 'saved segments', 'financial_reports');
            const payload = parseFundamentalArtifact(envelope.data);
            if (!payload.statement_read || payload.statement_read.segments?.kind !== 'published') throw new Error('Actual published segments required');
            const saved = payload.statement_read;
            const model = projectSegmentAnalysis({ saved, reference, threadId: thread });
            if (!model) throw new Error('Projected report required');
            expect(model.result.result_id).toBe(sample.resultId);
            const region = page.getByRole('region', { name: 'Segments and business drivers', exact: true });
            await region.getByText('Comparison definitions and original versions', { exact: true }).click();
            for (const fact of model.result.facts) {
                const item = model.evidence.find((evidence) => evidence.id.endsWith(`:${fact.witness_id}`));
                if (!item || fact.status !== 'available') throw new Error(`Required real numeric witness unavailable: ${fact.witness_id}`);
                await region.getByRole('button', { name: `Inspect ${item.title}`, exact: true }).click();
                const inspector = page.getByRole('complementary', { name: 'Evidence inspector' });
                await expect(inspector).toBeVisible();
                await expect(inspector.getByLabel('Original value · full precision')).toHaveValue(fact.value);
                await expect(inspector).toContainText(fact.fact.context_id);
                await expect(inspector).toContainText(model.sources.get(fact.source_id)?.accession_number ?? 'required source');
                const sourceLink = inspector.getByRole('link', { name: /source/i }).first();
                await expect(sourceLink).toHaveAttribute('href', item.sourceUrl ?? 'missing source');
                completed.push(fact.witness_id);
                await page.keyboard.press('Escape');
            }
            for (const item of [...model.claimItems, ...model.missingItems]) {
                await region.getByRole('button', { name: `Inspect ${item.title}`, exact: true }).click();
                const inspector = page.getByRole('complementary', { name: 'Evidence inspector' });
                await expect(inspector.getByLabel('Original value · full precision')).toHaveValue(item.value);
                const link = item.evidenceLinks?.[0];
                if (!link) throw new Error('Terminal evidence chain required');
                const target = model.evidence.find((candidate) => candidate.id === link.id);
                if (!target) throw new Error('Evidence link target missing');
                await inspector.getByRole('button', { name: `${link.relationship} ${target.title}`, exact: true }).click();
                await expect(inspector.getByLabel('Original value · full precision')).toHaveValue(target.value);
                await page.keyboard.press('Escape');
            }
            const comparison = model.comparisonItems.find((item) => item.issueCodes?.includes(sample.case.startsWith('aapl') ? 'fiscal_week_count_differs' : 'definition_changed'));
            if (!comparison) throw new Error('Required comparison refusal missing');
            await region.getByRole('button', { name: `Inspect ${comparison.title}`, exact: true }).first().click();
            await expect(page.getByRole('complementary', { name: 'Evidence inspector' }).getByLabel('Original value · full precision')).toHaveValue(/incomparable/);
            await page.keyboard.press('Escape');
            await page.reload();
            await expect(page.getByRole('region', { name: 'Segments and business drivers', exact: true })).toBeVisible();
            expect((await page.request.get(reference.download_url)).status()).toBe(200);
            for (const width of [320, 390, 768, 1440]) {
                await page.setViewportSize({ width, height: 1000 });
                expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
            }
            observations.push({ case: sample.case, result_id: sample.resultId, facts: model.result.facts.length, comparisons: model.comparisonItems.length, saved_url: sample.url });
        }
        const freeze = record(JSON.parse(await readFile(resolve(process.cwd(), '../fundamental-service/tests/fixtures/segment-analysis/issue502-source-freeze.json'), 'utf8')), 'source freeze');
        if (!Array.isArray(freeze.required_witness_ids)) throw new Error('Fixed witness identities required');
        expect([...completed].sort()).toEqual([...freeze.required_witness_ids].sort());
        expect(preparations).toEqual([]);
        await writeFile(resolve(dirname(path), 'browser-observations.json'), JSON.stringify({ status: 'PASS', completed_witnesses: completed, observations, preparation_requests: preparations }, null, 2));
    });

    test('maps real annual duration and instant selections and preserves saved frequency bindings', async ({ page }) => {
        await login(page);
        const { path, cases } = await samples();
        const observations: object[] = [];
        const preparations: string[] = [];
        page.on('request', (request) => {
            if (/segment-analysis\/(prepare|replay)|\/runs$/.test(new URL(request.url()).pathname)) preparations.push(request.url());
        });
        for (const sample of cases) {
            await open(page, sample.url);
            async function savedSelection() {
                const url = new URL(page.url());
                const response = await page.request.get(`/api/v1/artifacts/${url.searchParams.get('statement_artifact')}?thread_id=${url.searchParams.get('statement_thread')}`);
                expect(response.status()).toBe(200);
                const artifact = parseFundamentalArtifact(parseArtifactEnvelope(await response.json(), 'period selection', 'financial_reports').data);
                if (!artifact.statement_read) throw new Error('Saved statement required');
                return artifact.statement_read;
            }
            const saved = await savedSelection();
            if (saved.read.kind !== 'annual' || saved.segments?.kind !== 'published') throw new Error('Published annual segments required');
            const columns = saved.read.response.statements.tables.flatMap((table) => table.columns);
            const region = page.getByRole('region', { name: 'Segments and business drivers', exact: true });
            const selected: string[] = [];
            for (const year of [2023, 2024]) {
                for (const kind of ['duration', 'instant']) {
                    const column = columns.find((candidate) => candidate.fiscal_label === `FY${year}` && candidate.period.kind === kind);
                    if (!column) throw new Error(`Fixed ${kind} FY${year} column required`);
                    await page.getByLabel('Statement period', { exact: true }).selectOption(column.period_id);
                    const calculations = region.getByRole('region', { name: 'Segment calculations', exact: true });
                    await expect(calculations).toBeVisible();
                    await expect(calculations.getByRole('columnheader', { name: new RegExp(`FY${year}`) })).toBeVisible();
                    await expect(calculations.getByRole('columnheader', { name: new RegExp(`FY${year === 2023 ? 2024 : 2023}`) })).toHaveCount(0);
                    selected.push(column.period_id);
                }
            }
            const outside = columns.find((column) => column.fiscal_label === 'FY2020' && column.period.kind === 'duration');
            if (!outside) throw new Error('Actual outside-coverage annual period required');
            await page.getByLabel('Statement period', { exact: true }).selectOption(outside.period_id);
            await expect(region.getByText('This statement period is outside the reviewed FY2023/FY2024 annual segment coverage. The other statements remain available.', { exact: true }).first()).toBeVisible();
            await page.getByLabel('Statement period', { exact: true }).selectOption('');
            const frequencies = [];
            for (const { label, frequency } of [{ label: 'Quarterly', frequency: 'quarter' }, { label: 'TTM', frequency: 'ttm' }, { label: 'Annual', frequency: 'annual' }]) {
                await page.getByRole('radio', { name: label, exact: true }).check();
                await page.waitForURL((url) => url.searchParams.get('statement_frequency') === frequency);
                const next = await savedSelection();
                expect(next.edition).toEqual(saved.edition);
                expect(next.segment_publication).toEqual(saved.segment_publication);
                expect(next.health?.kind).toBe('published');
                expect(next.segments?.kind).toBe(frequency === 'annual' ? 'published' : 'not_published');
                if (frequency === 'annual' && next.segments?.kind === 'published') expect(next.segments.result.result_id).toBe(sample.resultId);
                frequencies.push({ frequency, segments: next.segments?.kind, health: next.health?.kind });
            }
            observations.push({ case: sample.case, selected_period_ids: selected, outside_period_id: outside.period_id, frequencies });
        }
        expect(preparations).toEqual([]);
        await writeFile(resolve(dirname(path), 'browser-period-navigation.json'), JSON.stringify({ status: 'PASS', observations, preparation_requests: preparations }, null, 2));
    });

});
