import type { ReportSeries } from './fundamental-report-series';

export type StatementTrend = ReportSeries & {
    frequency: 'annual' | 'quarter' | 'ttm';
    periodBasis: string;
    limitations: string[];
    missing: { period: string; reason: string }[];
};

export const KEY_STATEMENT_TRENDS = [
    { id: 'revenue', label: 'Revenue' },
    { id: 'operating_income', label: 'Operating income' },
    { id: 'net_income', label: 'Net income' },
    { id: 'operating_cash_flow', label: 'Operating cash flow' },
];
