import { readFile, writeFile } from 'node:fs/promises';
import { expect, test, type Page } from '@playwright/test';
import { record } from '../src/types/agents/fundamental-parser-primitives';
import { parseArtifactEnvelope } from '../src/types/agents/artifact-envelope-parser';
import { parseFundamentalArtifact } from '../src/types/agents/artifact-parsers';
import { projectHealthOverview } from '../src/features/workspace/outputs/fundamental-analysis/health-overview-model';
import { projectFiscalStatements } from '../src/features/workspace/outputs/fundamental-analysis/fiscal-statements-model';

test.describe('Published financial health workspace', () => {
    test.skip(process.env.HEALTH_OVERVIEW_LIVE !== '1', 'Requires isolated app, real published health artifacts and private login.');
    test.use({ baseURL: process.env.HEALTH_OVERVIEW_BASE_URL, actionTimeout: 15_000 });
    test.setTimeout(240_000);

    async function login(page: Page) {
        const path = process.env.HEALTH_OVERVIEW_LOGIN_FILE;
        if (!path) throw new Error('Private login file required');
        const raw: unknown = JSON.parse(await readFile(path, 'utf8'));
        const credentials = record(raw, 'login');
        expect((await page.request.post('/api/v1/auth/login', { data: credentials })).status()).toBe(200);
    }

    async function samples() {
        const path = process.env.HEALTH_OVERVIEW_SAMPLES_FILE;
        if (!path) throw new Error('Frozen formal API sample summary required');
        const raw: unknown = JSON.parse(await readFile(path, 'utf8'));
        const summary = record(raw, 'summary');
        if (!Array.isArray(summary.cases)) throw new Error('Cases required');
        return summary.cases.map((value) => {
            const item = record(value, 'case');
            if (typeof item.url !== 'string' || typeof item.case !== 'string' || typeof item.frequency !== 'string') throw new Error('Bound saved URL required');
            return { url: item.url, case: item.case, frequency: item.frequency };
        });
    }

    async function open(page: Page, url: string) {
        await page.goto(url);
        await page.getByRole('tab', { name: 'Fundamental', exact: true }).click();
        await expect(page.getByRole('region', { name: 'Financial health overview', exact: true })).toBeVisible();
        await expect(page.getByRole('region', { name: 'Health metrics by actual period', exact: true })).toBeVisible();
    }

    async function saved(page: Page) {
        const url = new URL(page.url());
        const artifact = url.searchParams.get('statement_artifact');
        const thread = url.searchParams.get('statement_thread');
        if (!artifact || !thread) throw new Error('Saved artifact binding required');
        const reference = { artifact_id: artifact, download_url: `/api/v1/artifacts/${artifact}?thread_id=${thread}`, type: 'financial_reports' };
        const response = await page.request.get(reference.download_url);
        expect(response.status()).toBe(200);
        const wire: unknown = await response.json();
        const data = parseFundamentalArtifact(parseArtifactEnvelope(wire, 'saved health', 'financial_reports').data);
        if (!data.statement_read) throw new Error('Statement read required');
        const fiscal = data.statement_read.read.kind === 'fiscal' ? projectFiscalStatements({ saved: data.statement_read, reference, threadId: thread }) : null;
        const model = projectHealthOverview({ saved: data.statement_read, reference, threadId: thread, fiscalEvidence: fiscal?.evidence });
        if (!model) throw new Error('Published health required');
        return { data: data.statement_read, model, artifact, thread };
    }

    test('all twelve formal artifacts retain every metric, state and source selection', async ({ page }, info) => {
        await login(page);
        const observations = [];
        for (const sample of await samples()) {
            await open(page, sample.url);
            const result = await saved(page);
            const table = page.getByRole('region', { name: 'Health metrics by actual period', exact: true });
            for (const row of result.model.rows) for (const cell of row.cells) {
                const trigger = table.getByRole('button', { name: `Inspect ${cell.evidence.title}`, exact: true });
                await expect(trigger).toContainText(cell.evidence.displayValue ?? cell.evidence.value);
            }
            const metric = result.model.rows.find((row) => row.id === 'cfo_to_net_income')?.cells.at(-1);
            if (!metric) throw new Error('Cash conversion metric required');
            await table.getByRole('button', { name: `Inspect ${metric.evidence.title}`, exact: true }).click();
            const inspector = page.getByRole('complementary', { name: 'Evidence inspector', exact: true });
            await expect(inspector.getByRole('heading', { name: metric.evidence.title, exact: true })).toBeVisible();
            await expect(inspector.getByLabel('Original value · full precision')).toHaveValue(metric.evidence.value);
            await expect(inspector.getByText(metric.metric.expression, { exact: true })).toBeVisible();
            for (const input of result.model.result.inputs) {
                if (input.evidence?.kind !== 'health_source_review') continue;
                const operand = result.model.evidence.find((item) => item.id.endsWith(`:${input.input_id}`));
                const parent = result.model.rows.flatMap((row) => row.cells).find((cell) => cell.metric.input_ids.includes(input.input_id));
                if (!operand?.period || !parent) continue;
                await table.getByRole('button', { name: `Inspect ${parent.evidence.title}`, exact: true }).click();
                await inspector.getByRole('button', { name: `metric input ${operand.title}`, exact: true }).click();
                await expect(inspector.getByRole('heading', { name: operand.title, exact: true })).toBeVisible();
                await expect(inspector.getByText(/does not establish absence from all possible disclosures/)).toBeVisible();
                for (const original of input.evidence.originals) {
                    await inspector.getByRole('button', { name: `reviewed original Reviewed original · ${original.accession_number}`, exact: true }).click();
                    await expect(inspector.getByRole('link', { name: 'Open source document', exact: true })).toHaveAttribute('href', original.source_url);
                    await expect(inspector.getByText(operand.period, { exact: true })).toBeVisible();
                    await inspector.getByRole('button', { name: `reviewed for missing input ${operand.title}`, exact: true }).click();
                }
            }
            observations.push({ case: sample.case, frequency: sample.frequency, result: result.model.result.result_id, metrics: result.model.result.metrics.length, artifact: result.artifact });
        }
        await writeFile(info.outputPath('all-publications.json'), JSON.stringify(observations, null, 2));
    });

    test('actual period and frequency changes, saved reload, charts and scoped evidence work across widths and themes', async ({ page }, info) => {
        await login(page);
        const sample = (await samples()).find((item) => item.case === 'aapl-historical' && item.frequency === 'annual');
        if (!sample) throw new Error('Frozen Apple annual sample required');
        const observed: string[] = [];
        page.on('request', (request) => {
            const path = new URL(request.url()).pathname;
            if (path.startsWith('/api/v1/') && request.method() !== 'GET' && !(request.method() === 'POST' && path === '/api/v1/fundamental/statements/read')) observed.push(`${request.method()} ${path}`);
        });
        await open(page, sample.url);
        const initial = await saved(page);
        if (initial.data.read.kind !== 'annual') throw new Error('Annual required');
        const balance = initial.data.read.response.statements.tables.find((table) => table.statement === 'balance_sheet');
        if (!balance) throw new Error('Balance sheet required');
        for (const column of balance.columns) {
            await page.getByRole('combobox', { name: 'Statement period', exact: true }).selectOption(column.period_id);
            await expect(page.getByRole('region', { name: 'Health metrics by actual period', exact: true })).toBeVisible();
            await expect(page.getByText('The selected statement period is not present in this health publication.')).toHaveCount(0);
        }
        await page.getByRole('combobox', { name: 'Statement period', exact: true }).selectOption('');
        for (const frequency of ['Quarterly', 'TTM', 'Annual']) {
            await page.getByRole('radio', { name: frequency, exact: true }).check();
            await expect(page.getByRole('region', { name: 'Health metrics by actual period', exact: true })).toBeVisible();
            const current = await saved(page);
            expect(current.data.edition.edition_id).toBe(initial.data.edition.edition_id);
            expect(current.model.result.binding.cutoff_at).toBe(initial.model.result.binding.cutoff_at);
            expect(current.model.result.binding.frequency).toBe(frequency === 'Quarterly' ? 'quarter' : frequency === 'TTM' ? 'ttm' : 'annual');
        }
        for (const width of [320, 390, 768, 1440]) {
            await page.setViewportSize({ width, height: 1000 });
            for (const theme of ['light', 'dark']) {
                await page.emulateMedia({ colorScheme: theme === 'dark' ? 'dark' : 'light' });
                await page.evaluate(() => localStorage.setItem('theme', 'system'));
                await page.reload();
                await expect(page.locator('html')).toHaveClass(new RegExp(theme));
                await expect(page.getByRole('region', { name: 'Health metrics by actual period', exact: true })).toBeVisible();
                const trigger = page.getByRole('region', { name: 'Health metrics by actual period', exact: true }).getByRole('button', { name: 'Inspect FCF · CFO minus cash PP&E CapEx · FY2024', exact: true });
                await trigger.focus(); await trigger.press('Enter');
                const inspector = page.getByRole('complementary', { name: 'Evidence inspector', exact: true });
                await expect(inspector.getByRole('heading', { name: 'FCF · CFO minus cash PP&E CapEx · FY2024', exact: true })).toBeVisible();
                await expect(inspector.getByLabel('Original value · full precision')).toHaveValue('108807000000');
                if (width < 1440) {
                    if (theme === 'dark') await page.keyboard.press('Escape');
                    else await page.getByRole('dialog').getByRole('button', { name: 'Close evidence inspector', exact: true }).click();
                    await expect(trigger).toBeFocused();
                }
                expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
                await page.screenshot({ path: info.outputPath(`health-${width}-${theme}.png`), fullPage: true });
            }
        }
        const overview = page.getByRole('region', { name: 'Financial health overview', exact: true });
        const before = await overview.boundingBox();
        const separator = page.getByRole('separator', { name: 'Resize workspace panel' }).last();
        await separator.focus();
        for (let count = 0; count < 8; count++) await separator.press('ArrowLeft');
        const after = await overview.boundingBox();
        if (!before || !after) throw new Error('Actual report geometry required');
        expect(after.width).toBeLessThan(before.width);
        await overview.getByText('Published metric histories', { exact: true }).click();
        const margin = overview.getByRole('figure', { name: 'Operating margin trend', exact: true });
        await expect(margin.getByText('Percent (%) · separate scale')).toBeVisible();
        const historyValues = overview.getByRole('region', { name: 'Operating margin history values', exact: true });
        await expect(historyValues.getByRole('button')).toHaveCount(initial.model.periods.length);
        await margin.scrollIntoViewIfNeeded();
        await page.screenshot({ path: info.outputPath('health-actual-narrow-pane.png') });
        expect(observed).toEqual([]);
        await writeFile(info.outputPath('display-requests.json'), JSON.stringify({ unexpectedMutations: observed, paneBefore: before, paneAfter: after }, null, 2));
    });

    test('touch evidence, honest loading and failed saved reads recover without calculation', async ({ browser }, info) => {
        const context = await browser.newContext({ baseURL: process.env.HEALTH_OVERVIEW_BASE_URL, viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
        const page = await context.newPage();
        await login(page);
        const sample = (await samples()).find((item) => item.case === 'msft-historical' && item.frequency === 'annual');
        if (!sample) throw new Error('Microsoft sample required');
        const url = new URL(sample.url);
        const artifact = url.searchParams.get('statement_artifact');
        const artifactRoute = `**/api/v1/artifacts/${artifact}?*`;
        let release = () => {};
        const held = new Promise<void>((resolve) => { release = resolve; });
        await page.route(artifactRoute, async (route) => { await held; await route.continue(); });
        await page.goto(sample.url);
        await page.getByRole('tab', { name: 'Fundamental', exact: true }).click();
        await expect(page.getByText('Checking saved statement access…', { exact: true })).toBeVisible();
        expect(await page.getByRole('region', { name: 'Health metrics by actual period', exact: true }).count()).toBe(0);
        release();
        await expect(page.getByRole('region', { name: 'Health metrics by actual period', exact: true })).toBeVisible();
        await page.unroute(artifactRoute);
        const trigger = page.getByRole('region', { name: 'Health metrics by actual period', exact: true }).getByRole('button', { name: 'Inspect FCF · CFO minus cash PP&E CapEx · FY2024', exact: true });
        await trigger.tap();
        const sheet = page.getByRole('dialog');
        await expect(sheet.getByLabel('Original value · full precision')).toHaveValue('74071000000');
        const close = sheet.getByRole('button', { name: 'Close evidence inspector', exact: true });
        const closeBox = await close.boundingBox();
        if (!closeBox) throw new Error('Visible close geometry required');
        expect(closeBox.x + closeBox.width).toBeLessThanOrEqual(390);
        await close.tap();
        await expect(trigger).toBeFocused();
        await page.screenshot({ path: info.outputPath('health-touch.png') });
        const mutations: string[] = [];
        page.on('request', (request) => { if (new URL(request.url()).pathname.startsWith('/api/v1/') && request.method() !== 'GET') mutations.push(request.url()); });
        await page.route(artifactRoute, (route) => route.fulfill({ status: 503, contentType: 'application/json', body: JSON.stringify({ detail: { code: 'CONTROLLED_SAVED_READ_FAILURE', message: 'Controlled saved-read failure' } }) }));
        await page.reload();
        await expect(page.getByText('Saved statements unavailable', { exact: true })).toBeVisible();
        await expect(page.getByRole('region', { name: 'Health metrics by actual period', exact: true })).toHaveCount(0);
        await page.unroute(artifactRoute);
        await page.getByRole('button', { name: 'Retry saved report', exact: true }).click();
        await expect(page.getByRole('region', { name: 'Health metrics by actual period', exact: true })).toBeVisible();
        const result = await saved(page);
        expect((await page.request.get(`/api/v1/artifacts/${result.artifact}?thread_id=another-thread`)).status()).toBe(404);
        const anonymous = await browser.newContext({ baseURL: process.env.HEALTH_OVERVIEW_BASE_URL });
        expect((await anonymous.request.get(`/api/v1/artifacts/${result.artifact}?thread_id=${result.thread}`)).status()).toBe(401);
        await anonymous.close();
        expect(mutations).toEqual([]);
        await writeFile(info.outputPath('touch-and-controlled-states.json'), JSON.stringify({ artifact: result.artifact, healthResult: result.model.result.result_id, controlledFailure: 'HTTP503 saved-read only', retryReadsOnly: true, closeBox }, null, 2));
        await context.close();
    });
});
