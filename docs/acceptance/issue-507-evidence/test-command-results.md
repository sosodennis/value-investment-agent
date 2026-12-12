# Issue #507 final validation

Implementation: `6c24471276b46e633dde4c932c791ae26de3c0cf`.

- Combined evidence/parser/fiscal focus/annual mapping/architecture tests: exit 0, 152 passed, 10 skipped, 21.67 seconds.
- Ruff 0.14.10, format, mypy 1.19.1, compileall, architecture guard and diff checks passed. Exact commands and results are in `test-command-results.json`.
- Formal offline parser: exit 0, 99.19 seconds, fixed two-original cohort, strict profile and pinned image with network `none`.
- Retained replay: exit 0, 29.01 seconds, zero HTTP, parser calls and evidence rewrite.
- Self-test: exit 0, 67.24 seconds; excluded-parent full replay control: exit 0, rejected in 3.22 seconds.
- Previous complete #507 suite passed 7,247 tests before the #662 parser change. It is historical evidence only.
- Final #662 local complete suite: exit 1, 7,245 passed, 876 skipped, one authority deadline/retry failure. Same-source authority module rerun passed 49 tests. These runs are not combined into a complete pass.
- Final head CI, including `fundamental-service-contract-gate`, is pending separately.

No product identity admission, accounting mapping, calculation or new publication ran. Runtime/source and successful/refused outcomes remain separate in the acceptance record.
