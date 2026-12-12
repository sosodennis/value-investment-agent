# Issue #507 final validation

Implementation: `af6e16492aca8326fc29d42bb85a8e0f74a3da1d`.

- Combined evidence/parser/fiscal focus/annual mapping/architecture tests: exit 0, 153 passed, 10 skipped, 25.18 seconds.
- Ruff 0.14.10, format, mypy 1.19.1, compileall, architecture guard and diff checks passed. Exact commands and results are in `test-command-results.json`.
- Formal offline parser: exit 0, 114.17 seconds, fixed two-original cohort, strict profile and pinned image with network `none`.
- Retained replay: exit 0, 39.46 seconds, zero HTTP, parser calls and evidence rewrite.
- Self-test: exit 0, 67.00 seconds; excluded-parent full replay control: exit 0, rejected in 3.19 seconds.
- Previous complete #507 suite passed 7,247 tests before the #662 parser change. It is historical evidence only.
- Final #662 local complete suite: exit 1, 7,245 passed, 876 skipped, one authority deadline/retry failure. Same-source authority module rerun passed 49 tests. These runs are not combined into a complete pass.
- Independent final evidence replay, self-test and excluded-parent controls passed in the exact pinned image; see `final-independent-review.json`.
- #662 reviewed-head CI passed all applicable gates, including 7,250 service tests and 19 caller tests; merge receipt is `prerequisite-662-delivery.json`.
- Final integration-head CI, including `fundamental-service-contract-gate`, and merge/cleanup results are recorded separately in the linked #507 GitHub delivery receipt. Earlier runs do not establish final-head CI.

No product identity admission, accounting mapping, calculation or new publication ran. Runtime/source and successful/refused outcomes remain separate in the acceptance record.
