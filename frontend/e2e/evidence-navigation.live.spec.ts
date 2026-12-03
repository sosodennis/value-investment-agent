import { readFile, writeFile } from 'node:fs/promises';
import { expect, test, type Locator, type Page } from '@playwright/test';
import { parseArtifactEnvelope } from '../src/types/agents/artifact-envelope-parser';
import { parseFundamentalArtifact } from '../src/types/agents/artifact-parsers';
import { baseResult, captureReport, historyUrl, requiredEnv } from './fundamental-report-live.helpers';
import { fiscalPeriodText } from '../src/features/workspace/outputs/fundamental-analysis/fiscal-statements-model';

const valuation = { threadId: 'thread_a7ae7b38-780e-4ca2-9aa9-07710782be7e', runId: '65221f25-554e-4ddf-b825-5a4ba13e437e' };
const msftAnnual = { artifact: 'f2376db5-01c6-463a-8f7d-96f78b1410dc', thread: 'thread_b66290c7-7141-5601-986b-b595f46d038c' };
const appleQuarter = { artifact: 'f8115d3c-a75e-483d-8a57-efa3a3f55192', thread: 'thread_8eaeecd2-dd5f-59a7-8a28-520f12b42770' };
const inspectorName = { name: 'Evidence inspector', exact: true };
test.setTimeout(120_000);
test.use({ actionTimeout: 15_000 });
test.afterEach(async ({ page }, info) => {
    if (info.status !== info.expectedStatus) await page.screenshot({ path: info.outputPath('failure.png'), fullPage: true });
});

async function authenticate(page: Page, credentialVariable: string) {
    const value: unknown = JSON.parse(await readFile(requiredEnv(credentialVariable), 'utf8'));
    if (typeof value !== 'object' || value === null || !('email' in value) || typeof value.email !== 'string' || !('password' in value) || typeof value.password !== 'string') throw new Error('A private test login file is required.');
    expect((await page.request.post('/api/v1/auth/login', { data: value })).status()).toBe(200);
}

async function browse(inspector: Locator) {
    const summary = inspector.getByText(/^Browse all evidence/);
    const inventory = inspector.locator('details:has(> summary:text-matches("^Browse all evidence"))');
    if (!(await inventory.evaluate((element) => element instanceof HTMLDetailsElement && element.open))) await summary.click();
    return inventory;
}

function watchReads(page: Page) {
    const mutations: string[] = [];
    const reads: string[] = [];
    page.on('request', (request) => {
        const path = new URL(request.url()).pathname;
        if (!path.startsWith('/api/v1/')) return;
        if (request.method() === 'GET') reads.push(path);
        else if (!(request.method() === 'POST' && path === '/api/v1/fundamental/statements/read')) mutations.push(`${request.method()} ${path}`);
    });
    return { mutations, reads };
}

async function savedStatement(page: Page) {
    const params = new URL(page.url()).searchParams;
    const id = params.get('statement_artifact');
    const thread = params.get('statement_thread');
    if (!id || !thread) throw new Error('A saved statement URL is required.');
    const response = await page.request.get(`/api/v1/artifacts/${id}?thread_id=${thread}`);
    expect(response.status()).toBe(200);
    const payload: unknown = await response.json();
    return { id, thread, data: parseFundamentalArtifact(parseArtifactEnvelope(payload, 'live saved statement', 'financial_reports').data) };
}

test.describe('Saved valuation evidence navigation', () => {
    test.skip(process.env.EVIDENCE_NAVIGATION_LIVE !== '1', 'Requires the frozen real #487 and #495 artifacts in isolated authenticated runtimes.');
    test.use({ baseURL: process.env.EVIDENCE_VALUATION_BASE_URL });

    test('reads chart coverage, exact evidence, search and categories across responsive layouts and touch', async ({ page, browser }, info) => {
        await authenticate(page, 'EVIDENCE_VALUATION_LOGIN_FILE');
        const requests = watchReads(page);
        await page.goto(historyUrl(valuation));
        await page.getByRole('tab', { name: 'Fundamental', exact: true }).click();
        const captured = await captureReport(page, valuation);
        expect(captured.artifactId).toBe('bf61ebee-dde6-41ce-ae19-7ceb9e176862');
        const base = baseResult(captured);
        const timeline = base.assumptions.forecast?.timeline;
        if (!timeline) throw new Error('The frozen v3 artifact must provide its timeline.');
        expect(timeline.periods[0]).toMatchObject({ included_days: 219, full_period_days: 365 });
        const first = base.nodes.find((node) => node.node_id === 'revenue_1');
        const included = base.nodes.find((node) => node.node_id === 'included_fcff_1');
        if (!first?.value || !included?.value) throw new Error('Frozen forecast nodes are required.');
        await page.getByRole('link', { name: 'Forecast', exact: true }).click();
        const chart = page.getByRole('figure', { name: 'Revenue trend', exact: true }).first();
        await expect(chart.getByLabel('First forecast point coverage')).toContainText('219/365 days');
        await expect(chart.getByLabel('First forecast point coverage')).toContainText('Full annual value (365 days)');
        const trigger = chart.getByRole('button', { name: /^Inspect Revenue · 2027E/ });
        await trigger.focus();
        await trigger.press('Enter');
        const inspector = page.getByRole('complementary', inspectorName);
        await expect(inspector.getByLabel('Original value · full precision', { exact: true })).toHaveValue(first.value);
        const inventory = await browse(inspector);
        await inventory.getByRole('searchbox').fill('included_days');
        await inventory.getByRole('button', { name: /^Nodes/ }).click();
        await inventory.getByRole('button', { name: /^Calculation · included_fcff_1 / }).click();
        await expect(inspector.getByLabel('Original value · full precision', { exact: true })).toHaveValue(included.value);
        await expect(inventory.getByRole('searchbox')).toHaveValue('included_days');
        await inventory.getByRole('searchbox').fill('issue498-no-match');
        await expect(inventory.getByText(/No evidence matches these filters/)).toBeVisible();
        await expect(inventory.getByRole('status')).toContainText('Selected evidence is outside these filters');
        await expect(inspector.getByLabel('Original value · full precision', { exact: true })).toHaveValue(included.value);
        await inventory.getByRole('button', { name: 'Clear filters' }).click();
        await expect(inventory.getByRole('searchbox')).toBeFocused();
        await inventory.getByRole('button', { name: /^Scenarios/ }).click();
        await expect(inventory.getByRole('button', { name: /^Service scenario 1 per share/ })).toBeVisible();

        const geometry = [];
        for (const width of [320, 390, 768, 1440]) {
            await page.setViewportSize({ width, height: 1000 });
            if (await page.getByRole('dialog').isVisible()) await page.keyboard.press('Escape');
            await trigger.click();
            await expect(inspector.getByLabel('Original value · full precision', { exact: true })).toHaveValue(first.value);
            expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), `${width}px inspector fits`).toBe(true);
            if (width < 1440) {
                const close = page.getByRole('button', { name: 'Close evidence inspector', exact: true });
                const [closeBox, titleBox] = await Promise.all([close.boundingBox(), inspector.getByRole('heading', { name: 'Evidence inspector' }).boundingBox()]);
                if (!closeBox || !titleBox) throw new Error('Close control and heading must be visible.');
                expect(closeBox.x).toBeGreaterThanOrEqual(titleBox.x + titleBox.width);
                await page.keyboard.press('Escape');
                await expect(trigger).toBeFocused();
            }
            expect(await chart.locator('[role="status"] .font-mono').evaluate((element) => {
                const range = document.createRange(); range.selectNodeContents(element);
                return new Set([...range.getClientRects()].map((rect) => Math.round(rect.top))).size;
            })).toBe(1);
            geometry.push({ width, document: await page.evaluate(() => document.documentElement.scrollWidth) });
            await page.screenshot({ path: info.outputPath(`valuation-${width}.png`) });
        }
        await chart.getByRole('button', { name: /^Inspect Revenue · 2028E/ }).focus();
        await expect(chart.getByRole('status')).toContainText('366/366 days');
        const separator = page.getByRole('separator', { name: 'Resize workspace panel' }).last();
        const separatorBox = await separator.boundingBox();
        if (!separatorBox) throw new Error('The report splitter must be available.');
        await page.mouse.move(separatorBox.x + separatorBox.width / 2, separatorBox.y + 40);
        await page.mouse.down();
        await page.mouse.move(separatorBox.x - 160, separatorBox.y + 40);
        await page.mouse.up();
        await expect(chart.getByLabel('First forecast point coverage')).toBeVisible();
        expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
        await page.screenshot({ path: info.outputPath('valuation-narrow-pane.png') });
        await page.reload();
        await page.getByRole('tab', { name: 'Fundamental', exact: true }).click();
        await page.getByRole('link', { name: 'Forecast', exact: true }).click();
        await expect(chart.getByLabel('First forecast point coverage')).toContainText('219/365 days');
        const touch = await browser.newContext({ baseURL: requiredEnv('EVIDENCE_VALUATION_BASE_URL'), storageState: await page.context().storageState(), hasTouch: true, isMobile: true, viewport: { width: 390, height: 844 } });
        try {
            const touchPage = await touch.newPage();
            await touchPage.goto(historyUrl(valuation));
            await touchPage.getByRole('tab', { name: 'Fundamental', exact: true }).tap();
            await touchPage.getByRole('link', { name: 'Forecast', exact: true }).tap();
            const point = touchPage.getByRole('figure', { name: 'Revenue trend', exact: true }).first().getByRole('button', { name: /^Inspect Revenue · 2027E/ });
            await point.tap();
            const sheet = touchPage.getByRole('dialog');
            await expect(sheet.getByLabel('Original value · full precision', { exact: true })).toHaveValue(first.value);
            await sheet.getByRole('button', { name: 'Close evidence inspector', exact: true }).tap();
            await expect(point).toBeFocused();
        } finally { await touch.close(); }
        const legacy = { threadId: 'thread_7a3a4b05-00cb-4d0c-9525-4124a2f46a79', runId: 'cb0bd42e-4580-4671-8513-d7cdfa4c2aaf' };
        await page.goto(historyUrl(legacy));
        await page.getByRole('tab', { name: 'Fundamental', exact: true }).click();
        expect((await captureReport(page, legacy)).artifactId).toBe('bb6147b4-341c-4cae-a904-c69b18b5207f');
        await page.getByRole('link', { name: 'Forecast', exact: true }).click();
        await expect(chart.getByLabel('First forecast point coverage')).toContainText('Coverage unavailable: the service did not supply forecast periods.');
        await expect(chart.getByLabel('First forecast point coverage')).not.toContainText('219/365');
        expect(requests.mutations).toEqual([]);
        await writeFile(info.outputPath('valuation-navigation.json'), JSON.stringify({ artifact: captured.artifactId, timeline, geometry, requests }, null, 2));
    });
});

test.describe('Saved statement evidence navigation', () => {
    test.skip(process.env.EVIDENCE_NAVIGATION_LIVE !== '1', 'Requires real published statement artifacts.');
    test.use({ baseURL: process.env.EVIDENCE_STATEMENTS_BASE_URL });

    test('keeps annual, quarterly, TTM and edition scopes separate through selection, filters and reload', async ({ page }, info) => {
        await authenticate(page, 'EVIDENCE_STATEMENTS_LOGIN_FILE');
        const requests = watchReads(page);
        await page.goto(`/workspace?statement_artifact=${msftAnnual.artifact}&statement_thread=${msftAnnual.thread}&statement_frequency=annual`);
        await page.getByRole('tab', { name: 'Fundamental', exact: true }).click();
        const observed = [];
        for (const [radio, title] of [['Annual', 'Annual'], ['Quarterly', 'Quarterly'], ['TTM', 'TTM']]) {
            await page.getByRole('radio', { name: radio, exact: true }).click();
            const report = page.getByRole('article', { name: `${title} financial statements`, exact: true });
            await expect(report).toBeVisible();
            const saved = await savedStatement(page);
            const read = saved.data.statement_read?.read;
            if (!read) throw new Error('A canonical saved statement read is required.');
            const raw = read.kind === 'annual'
                ? read.response.statements.tables[0].rows.find((row) => row.definition.row_id === 'revenue')?.cells[0]
                : read.result.evidence.nodes.find((node) => node.node_id === read.result.rows.find((row) => row.row.row_id === 'revenue')?.cells[0].node_id);
            const value = raw && 'status' in raw && raw.status === 'reported' ? raw.fact.value : raw && 'value' in raw ? raw.value : null;
            if (typeof value !== 'string') throw new Error('Reported or derived revenue is required.');
            const metrics = ['revenue', 'operating_income', 'net_income', 'operating_cash_flow'];
            const series = read.kind === 'annual'
                ? read.response.statements.tables.flatMap((table) => table.rows.filter((row) => metrics.includes(row.definition.row_id)).map((row) => ({
                    label: row.definition.label, points: row.cells.map((cell) => ({
                        label: table.columns.find((column) => column.period_id === cell.period_id)?.fiscal_label,
                        value: cell.status === 'reported' ? cell.fact.value : null,
                        period: cell.status === 'reported' ? `${cell.fact.context.start_date} to ${cell.fact.context.end_date}` : '',
                    })),
                })))
                : read.result.rows.filter((row) => metrics.includes(row.row.row_id)).map((row) => ({
                    label: row.row.label, points: row.cells.map((cell) => {
                        const node = read.result.evidence.nodes.find((item) => item.node_id === cell.node_id);
                        if (!node) throw new Error('Published chart cell node required.');
                        return { label: node.period.kind === 'instant' ? node.period.instant : node.period.end, value: node.value, period: fiscalPeriodText(node.period) };
                    }),
                }));
            expect(series).toHaveLength(4);
            const trends = report.getByRole('region', { name: 'Key financial trends' });
            for (const metric of series) {
                const figure = trends.getByRole('figure', { name: `${metric.label} trend`, exact: true });
                await expect(figure.getByRole('button')).toHaveCount(metric.points.filter((point) => point.value !== null).length);
                for (const point of metric.points) {
                    if (point.value === null) continue;
                    await figure.getByRole('button', { name: new RegExp(`^Inspect ${metric.label} · ${point.label} ·`) }).click();
                    const detail = page.getByRole('complementary', inspectorName);
                    await expect(detail.getByLabel('Original value · full precision', { exact: true })).toHaveValue(point.value);
                    await expect(detail).toContainText(point.period);
                }
            }
            for (const rowId of ['financing_cash_flow', 'total_assets']) {
                const annualRow = read.kind === 'annual' ? read.response.statements.tables.flatMap((table) => table.rows).find((row) => row.definition.row_id === rowId) : null;
                const fiscalRow = read.kind === 'fiscal' ? read.result.rows.find((row) => row.row.row_id === rowId) : null;
                const annualCell = annualRow?.cells[0];
                const fiscalNode = read.kind === 'fiscal' ? read.result.evidence.nodes.find((node) => node.node_id === fiscalRow?.cells[0].node_id) : null;
                const label = annualRow?.definition.label ?? fiscalRow?.row.label;
                const rawValue = annualCell?.status === 'reported' ? annualCell.fact.value : fiscalNode?.value;
                if (!label || !rawValue) throw new Error('Pinned on-demand chart values required.');
                await report.getByRole('button', { name: `View trend for ${label}`, exact: true }).click();
                const figure = report.getByRole('figure', { name: `${label} trend`, exact: true });
                await figure.getByRole('button').first().click();
                await expect(page.getByRole('complementary', inspectorName).getByLabel('Original value · full precision', { exact: true })).toHaveValue(rawValue);
                if (rowId === 'financing_cash_flow') expect(Number(rawValue)).toBeLessThan(0);
                if (fiscalNode && rowId === 'total_assets') {
                    expect(fiscalNode.period.kind).toBe('instant');
                    await expect(figure.getByRole('status')).toContainText('As of');
                }
            }
            const trigger = report.getByRole('button', { name: /^Inspect Revenue ·/ }).first();
            await trigger.click();
            const inspector = page.getByRole('complementary', inspectorName);
            await expect(inspector.getByLabel('Original value · full precision', { exact: true })).toHaveValue(value);
            const inventory = await browse(inspector);
            await expect(inventory.getByRole('searchbox')).toHaveValue('');
            await inventory.getByRole('searchbox').fill('revenue');
            await inventory.getByRole('button', { name: read.kind === 'annual' ? /^Facts/ : /^Nodes/ }).click();
            await expect(inventory.getByRole('status')).not.toHaveText(/^0 of/);
            const savedUrl = page.url();
            await page.reload();
            await page.getByRole('tab', { name: 'Fundamental', exact: true }).click();
            await expect(report).toBeVisible();
            expect(page.url()).toBe(savedUrl);
            await expect((await browse(page.getByRole('complementary', inspectorName))).getByRole('searchbox')).toHaveValue('');
            observed.push({ frequency: radio, artifact: saved.id, thread: saved.thread, value });
        }
        await page.goto(`/workspace?statement_artifact=${appleQuarter.artifact}&statement_thread=${appleQuarter.thread}&statement_frequency=quarter`);
        await page.getByRole('tab', { name: 'Fundamental', exact: true }).click();
        const apple = page.getByRole('article', { name: 'Quarterly financial statements' });
        await expect(apple).toBeVisible();
        await apple.getByRole('button', { name: /Inspect Effect of exchange rates ·/i }).first().click();
        const inspector = page.getByRole('complementary', inspectorName);
        await expect(inspector.getByLabel('Original value · full precision', { exact: true })).not.toHaveValue('0');
        await expect(inspector.getByLabel('Original value · full precision', { exact: true })).toHaveValue(/unavailable|missing|not_disclosed/);
        const fx = apple.getByRole('button', { name: /View trend for Effect of exchange rates$/i });
        await fx.click();
        await expect(apple.getByText('Trend unavailable: no published values for this line item.')).toBeVisible();
        expect(requests.mutations).toEqual([]);
        await writeFile(info.outputPath('statement-navigation.json'), JSON.stringify({ observed, requests }, null, 2));
    });

    test('keeps statement trend controls, exact values and focus usable at all widths, in a narrow pane and by touch', async ({ page, browser }, info) => {
        await authenticate(page, 'EVIDENCE_STATEMENTS_LOGIN_FILE');
        const requests = watchReads(page);
        const url = `/workspace?statement_artifact=${msftAnnual.artifact}&statement_thread=${msftAnnual.thread}&statement_frequency=annual`;
        await page.goto(url);
        await page.getByRole('tab', { name: 'Fundamental', exact: true }).click();
        const report = page.getByRole('article', { name: 'Annual financial statements' });
        const trends = report.getByRole('region', { name: 'Key financial trends' });
        const trigger = trends.getByRole('figure', { name: 'Revenue trend' }).getByRole('button').first();
        for (const width of [320, 390, 768, 1440]) {
            await page.setViewportSize({ width, height: 1000 });
            await trigger.scrollIntoViewIfNeeded();
            await trigger.focus();
            await trigger.press('Enter');
            const inspector = page.getByRole('complementary', inspectorName);
            await expect(inspector.getByLabel('Original value · full precision', { exact: true })).toHaveValue('198270000000');
            if (width < 1440) {
                const close = page.getByRole('button', { name: 'Close evidence inspector', exact: true });
                const [closeBox, titleBox] = await Promise.all([close.boundingBox(), inspector.getByRole('heading', { name: 'Evidence inspector' }).boundingBox()]);
                if (!closeBox || !titleBox) throw new Error('Sheet controls required.');
                expect(closeBox.x).toBeGreaterThanOrEqual(titleBox.x + titleBox.width);
                await close.click();
                await expect(trigger).toBeFocused();
            }
            const plot = await trends.getByRole('figure', { name: 'Revenue trend' }).boundingBox();
            const pane = await report.boundingBox();
            if (!plot || !pane) throw new Error('Trend and report geometry required.');
            expect(plot.x + plot.width).toBeLessThanOrEqual(pane.x + pane.width + 1);
            expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
            await page.screenshot({ path: info.outputPath(`statement-trends-${width}.png`) });
        }
        const view = report.getByRole('button', { name: 'View trend for Total assets' });
        await view.focus();
        await view.press('Enter');
        await expect(view).toHaveAttribute('aria-expanded', 'true');
        const assets = report.getByRole('region', { name: 'Balance sheet table' }).getByRole('figure', { name: 'Total assets trend' });
        await assets.getByRole('button').first().click();
        await expect(page.getByRole('complementary', inspectorName).getByLabel('Original value · full precision', { exact: true })).toHaveValue('364840000000');
        const separator = page.getByRole('separator', { name: 'Resize workspace panel' }).last();
        const box = await separator.boundingBox();
        const beforeResize = await report.boundingBox();
        if (!box) throw new Error('Workspace splitter required.');
        await page.mouse.move(box.x + box.width / 2, box.y + 40);
        await page.mouse.down();
        await page.mouse.move(box.x - 160, box.y + 40);
        await page.mouse.up();
        const [plotBox, paneBox] = await Promise.all([assets.boundingBox(), report.boundingBox()]);
        if (!plotBox || !paneBox) throw new Error('On-demand plot geometry required.');
        if (!beforeResize) throw new Error('Initial report geometry required.');
        expect(paneBox.width).toBeLessThan(beforeResize.width);
        expect(plotBox.width).toBeLessThan(paneBox.width);
        await page.screenshot({ path: info.outputPath('statement-trends-narrow-pane.png') });
        await page.evaluate(() => localStorage.setItem('theme', 'dark'));
        await page.reload();
        await page.getByRole('tab', { name: 'Fundamental', exact: true }).click();
        await expect(page.locator('html')).toHaveClass(/dark/);
        await trends.scrollIntoViewIfNeeded();
        await page.screenshot({ path: info.outputPath('statement-trends-dark.png') });
        const touch = await browser.newContext({ baseURL: requiredEnv('EVIDENCE_STATEMENTS_BASE_URL'), storageState: await page.context().storageState(), hasTouch: true, isMobile: true, viewport: { width: 390, height: 844 } });
        try {
            const touchPage = await touch.newPage();
            await touchPage.goto(url);
            await touchPage.getByRole('tab', { name: 'Fundamental', exact: true }).tap();
            const touchReport = touchPage.getByRole('article', { name: 'Annual financial statements' });
            await touchReport.getByRole('button', { name: 'View trend for Total assets' }).tap();
            const point = touchReport.getByRole('figure', { name: 'Total assets trend' }).getByRole('button').first();
            await point.tap();
            const sheet = touchPage.getByRole('dialog');
            await expect(sheet.getByLabel('Original value · full precision', { exact: true })).toHaveValue('364840000000');
            const inventory = await browse(sheet.getByRole('complementary', inspectorName));
            await inventory.getByRole('searchbox').fill('revenue');
            await inventory.getByRole('button', { name: /^Facts/ }).tap();
            await expect(inventory.getByRole('status')).not.toHaveText(/^0 of/);
            await sheet.getByRole('button', { name: 'Close evidence inspector', exact: true }).tap();
            await expect(point).toBeFocused();
        } finally { await touch.close(); }
        expect(requests.mutations).toEqual([]);
    });

    test('shows saved-load failure without old evidence and preserves actual access refusal', async ({ page, request }) => {
        await authenticate(page, 'EVIDENCE_STATEMENTS_LOGIN_FILE');
        const path = `/api/v1/artifacts/${msftAnnual.artifact}?thread_id=${msftAnnual.thread}`;
        expect((await request.get(path)).status()).toBe(401);
        expect((await page.request.get(`/api/v1/artifacts/${msftAnnual.artifact}?thread_id=thread-incorrect-scope`)).ok()).toBe(false);
        await page.route(`**/api/v1/artifacts/${msftAnnual.artifact}?*`, (route) => route.fulfill({ status: 503, contentType: 'application/json', body: JSON.stringify({ detail: 'Injected saved artifact load failure for acceptance' }) }));
        await page.goto(`/workspace?statement_artifact=${msftAnnual.artifact}&statement_thread=${msftAnnual.thread}&statement_frequency=annual`);
        await page.getByRole('tab', { name: 'Fundamental', exact: true }).click();
        await expect(page.getByText('Saved statements unavailable', { exact: true })).toBeVisible();
        await expect(page.getByRole('button', { name: 'Retry saved report' })).toBeVisible();
        await expect(page.getByLabel('Original value · full precision', { exact: true })).toHaveCount(0);
        await expect(page.getByRole('article', { name: 'Annual financial statements' })).toHaveCount(0);
    });
});
