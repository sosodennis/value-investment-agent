import { useState } from 'react';
import type { parseEnterpriseSensitivityGrid } from '@/types/agents/fundamental-service-facts';
import { formatReportNumber } from './fundamental-number-format';

type Grid = ReturnType<typeof parseEnterpriseSensitivityGrid>;
type Cell = Grid['cells'][number];

const rate = (value: string) => formatReportNumber(value, { kind: 'ratio' });
const shock = (value: number) => `${value > 0 ? '+' : ''}${value} bp`;
const cellKey = ({ coordinate }: Cell) =>
    `${coordinate.wacc_shock_bp}:${coordinate.terminal_growth_shock_bp}`;

function dependence(cell: Extract<Cell, { status: 'computed' }>) {
    const value = cell.terminal_dependence;
    if (value.status === 'computed') return rate(value.ratio);
    return value.reason === 'nonpositive_enterprise_value'
        ? 'Unavailable · EV is zero or negative'
        : 'Unavailable · terminal present value is negative';
}

function refusal(cell: Extract<Cell, { status: 'refused' }>) {
    if (cell.reason === 'DISCOUNT_RATE_INVALID') return 'WACC must exceed growth and zero';
    if (cell.reason === 'TERMINAL_GROWTH_NOT_BELOW_DISCOUNT_RATE') return 'Growth must be below the scenario cost of equity';
    if (cell.reason === 'TERMINAL_GROWTH_OUT_OF_BOUNDS') return 'Growth is outside the model range';
    return cell.reason;
}

export function EnterpriseSensitivity({ grid }: { grid: Grid }) {
    const [hovered, setHovered] = useState<string>();
    const [focused, setFocused] = useState<string>();
    const [selected, setSelected] = useState('0:0');
    if (grid.status === 'abstained') return (
        <section aria-label="Enterprise value sensitivity" className="space-y-1 rounded-md border p-3 text-sm">
            <h3 className="font-medium">Enterprise value sensitivity</h3>
            <p className="text-muted-foreground">{grid.scenario_id} · Withheld · {grid.issue_codes.join(', ')}</p>
        </section>
    );
    const byCoordinate = new Map(grid.cells.map((cell) => [cellKey(cell), cell]));
    const waccShocks = [...new Set(grid.cells.map(({ coordinate }) => coordinate.wacc_shock_bp))].sort((a, b) => a - b);
    const growthShocks = [...new Set(grid.cells.map(({ coordinate }) => coordinate.terminal_growth_shock_bp))].sort((a, b) => a - b);
    const current = byCoordinate.get(hovered ?? focused ?? selected);
    const money = (value: string) => formatReportNumber(value, { kind: 'money', currency: grid.currency }, { moneyScale: 0 });

    return (
        <section aria-label="Enterprise value sensitivity" className="space-y-3 rounded-md border p-3 text-sm">
            <h3 className="font-medium">Enterprise value sensitivity</h3>
            <p className="text-xs text-muted-foreground">
                {grid.scenario_id} · {grid.model_version} · Forecast periods {grid.period_ordinals.join(', ')}
            </p>
            <div className="overflow-x-auto">
                <table className="w-full text-left tabular-nums">
                    <caption className="sr-only">Conditional enterprise value by WACC and terminal growth</caption>
                    <thead>
                        <tr>
                            <th scope="col" className="p-2">WACC / Growth</th>
                            {growthShocks.map((growth) => <th scope="col" className="p-2" key={growth}>{shock(growth)}</th>)}
                        </tr>
                    </thead>
                    <tbody>
                        {waccShocks.map((wacc) => (
                            <tr key={wacc} className="border-t">
                                <th scope="row" className="p-2 font-medium">{shock(wacc)}</th>
                                {growthShocks.map((growth) => {
                                    const key = `${wacc}:${growth}`;
                                    const cell = byCoordinate.get(key);
                                    if (!cell) throw new TypeError('Sensitivity coordinate is missing.');
                                    const amount = cell.status === 'computed' ? money(cell.enterprise_value) : 'Withheld';
                                    return (
                                        <td key={key} className="p-1">
                                            <button type="button" aria-pressed={selected === key}
                                                aria-label={`WACC ${shock(wacc)}, growth ${shock(growth)}. ${amount}`}
                                                className="w-full whitespace-nowrap rounded-md px-2 py-1 text-left hover:bg-muted focus-visible:outline-2 focus-visible:outline-ring aria-pressed:bg-muted"
                                                onMouseEnter={() => setHovered(key)} onMouseLeave={() => setHovered(undefined)}
                                                onFocus={() => setFocused(key)} onBlur={() => setFocused(undefined)}
                                                onClick={() => setSelected(key)}>
                                                {amount}
                                            </button>
                                        </td>
                                    );
                                })}
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
            {current && (
                <dl aria-label="Sensitivity cell details" className="grid gap-x-3 gap-y-1 break-words border-t pt-3 sm:grid-cols-2">
                    <dt>WACC</dt><dd title={current.coordinate.wacc}>{rate(current.coordinate.wacc)}</dd>
                    <dt>Terminal growth</dt><dd title={current.coordinate.terminal_growth}>{rate(current.coordinate.terminal_growth)}</dd>
                    {current.status === 'computed' ? <>
                        <dt>Enterprise value</dt><dd title={current.enterprise_value}>{money(current.enterprise_value)}</dd>
                        <dt>Discounted terminal value</dt><dd title={current.discounted_terminal_value}>{money(current.discounted_terminal_value)}</dd>
                        <dt>Terminal dependence</dt><dd>{dependence(current)}</dd>
                    </> : <><dt>Result</dt><dd>{refusal(current)}</dd></>}
                </dl>
            )}
            <p className="text-xs text-muted-foreground">Terminal dependence uses discounted terminal value divided by positive enterprise value.</p>
        </section>
    );
}
