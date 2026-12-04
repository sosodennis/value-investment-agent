# #613 statement equity reconciliation acceptance

The final installed service proves a complete, disjoint balance-sheet partition from the retained original. `total_equity` still means parent stockholders’ equity. Permanent NCI, temporary claims, inclusive subtotals and the reported grand total have separate source evidence and checks. No company, accession, context or table whitelist, balancing plug, missing-to-zero conversion or tolerance increase was added.

## Final identities

| Identity | Value |
| --- | --- |
| Financial implementation / publication execution revision | `dfd8595b10fbe08fdb091586f98ca3c1b386e017` |
| Complete implementation, including acceptance-policy correction | `cfc60074822274af384273e920baf86f094fa795` |
| Installed Fundamental image | `sha256:cf274e0827fd50d605182782d70866f3d5c53e0d46137ff47ea0bd3698cd99e1` |
| Worktree | `/Users/denniswong/.codex/worktrees/issue-613-equity-reconciliation/value-investment-agent` |
| Canonical runtime | [issue-613-runtime.json](issue-613-runtime.json) |
| PR | [#620](https://github.com/sosodennis/value-investment-agent/pull/620) targeting `main` |
| Complete CI evidence before final acceptance metadata | [run47364443013](https://github.com/sosodennis/value-investment-agent/actions/runs/47364443013), head `77e61593afb435cb0534db28acfcd75dc33f4d0e`, tested PR merge ref `c083f8ec` |

The Service source tree is identical from the financial implementation through the complete implementation and the cited CI head. Later changes concern the comparator test fixture, the #613 acceptance gate’s accurate issuer-or-year label and acceptance metadata. Existing execution receipts retain their actual `dfd8595b` revision; they are not relabeled as executions of later commits. Installed-source equality and preflight passed again after restart. The app build uses the same final Core/frontend source; its private runtime tuple records its exact build, image IDs, env/Compose digests, edition and ports26200–26204.

## Accounting and installed coverage

All amounts below are USD millions, transcribed independently from original source facts and checked with Decimal arithmetic. A dash means an absent reported class in a complete source partition, not a zero observation.

| Original | Assets | Liabilities | Parent equity | Permanent NCI | Temporary NCI | Old three-term residual | Complete residual |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Tesla FY2023 |106618|43009|62634|733|242|975|0|
| Tesla FY2024 |122070|48390|72913|704|63|767|0|
| Apple FY2024 |364980|308030|56950|—|—|0|0|
| Microsoft FY2024 |512163|243686|268477|—|—|0|0|
| NVIDIA FY2025 |111601|32274|79327|—|—|0|0|
| NVIDIA FY2024 |65728|22750|42978|—|—|0|0|

Tesla’s inclusive permanent-equity subtotals63367 and73617 include parent equity plus permanent NCI and exclude temporary equity. Temporary-equity totals independently corroborate the redeemable NCI. Nil commitments captions remain null and non-additive. NVIDIA FY2025 explicitly reports a numeric-zero commitments caption; its original observation is retained in `reported_zero_disclosures`, separately from nil captions and equity summands. That witness adds no rounding allowance. Unknown, blank or conflicting values do not become zero.

All six publications were produced by the installed CLI in separate empty financial stores, with automatically acquired originals, parser execution evidence and signed automatic mapping decisions. No successful mapping, canonical fact or publication was injected. The strict comparator checked issuer/accession, cutoff, raw/parser hashes, instant, namespace, context, USD unit, reported precision, each required component and the exact set of reconciliation identities. Complete relations, corroborating subtotals and grand totals passed exactly. Parent display meaning and the25-row profile remain intact.

| Case | New manifest | New statement |
| --- | --- | --- |
| apple_fy2024_raw_control | `63e93da15054f3bc3606fdc54c32b5aa828824af702d5d545b38f40e24d2572e` | `d16c0faa2591146922be7a3630a694b22e69bf50da58d27a82da35ece0fd2042` |
| microsoft_fy2024_raw_control | `bc93c2ef5ffc5673a17d51295b97e9c68bb11d103f082c9616f8a4df23f858f7` | `2b498c3e2a0df913282fc759dfcbd86c464d94bca371a522d1ec69b0d25986f3` |
| nvidia_fy2024 | `67623411f15423bfaeb37162c1aa401a9bb87dd113fce98526ec83b6b952a06b` | `181655620187b3aa5672711c83d5bee5386ead9c6565ca4663570d22ba55fade` |
| nvidia_fy2025 | `03cd3ec8f9f68aecd3918213fe16d8d4b0756cd1995d04fbd967e9628c416f09` | `ec4031a313237a84d674d789da773ed050be8eec0807200cdfa9db35dfdcda1e` |
| tesla_fy2023 | `3a008053296b717b969474f96af4a6ab6b7a56fe2a1ac50de45d247985e6ac4c` | `6f776c7724faacb0fbfc185fbe4d183fda66636432738a1e4ba69873b8c7934a` |
| tesla_fy2024 | `758e999464ae5fe99d48b6a6b97af009997bf3f840c07739f38b26f49f6bd09c` | `476cdd230a5d42e90d03be118487e3df564b3f54f6248885853f1c266abf9afd` |

Overall statement quality remains **provisional** and `valuation_eligibility=not_evaluated`. The four cash-boundary gaps remain with [#612](https://github.com/sosodennis/value-investment-agent/issues/612). An equity pass does not mark the three statements VERIFIED or supply valuation capital-claims coverage owned by #499.

## Unseen-year evidence and retained attempts

NVIDIA FY2024 is a **seen issuer, unseen year** case. The identity and objective metadata/structural eligibility were preregistered under frozen `dfd8595b` rules before independent financial extraction. Its oracle was frozen before installed-result comparison, SHA256 `6b4c786a3f7fbac361a3819c7035745c756db9e3d7c1dacb475a6a40e2ce47b4`. Independent review reproduced the original HTML/ZIP, contexts, units, precision, consolidation note, relationships and Decimal answer. It passed the installed comparison without a rule adjustment.

This case exercises a nil disclosure caption and parent-only partition. It does **not** independently test numeric-zero captions, NCI or temporary equity. The numeric-zero branch is supported by NVIDIA FY2025 development evidence; the NCI/temporary stress cases are the seen Tesla originals. Selection was conditioned on the supported representation and admission boundaries, not random sampling. No general success rate or broad issuer-coverage claim follows.

Every earlier attempt remains recorded:

| Attempt | Preserved outcome and disposition |
| --- | --- |
| Uber FY2024 |Relabeled development before rule construction because the root agent had seen the answer. Installed revenue-scope refusal predates this change; source equity proof is not publication success. Follow-up [#622](https://github.com/sosodennis/value-investment-agent/issues/622). |
| GM FY2024 |Installed classification refused missing incorporation jurisdiction in the original SEC header, before equity. Financial oracle remains unread. Follow-up [#621](https://github.com/sosodennis/value-investment-agent/issues/621). |
| Cummins FY2024 |Initial parser-concurrency refusal retained; same-case retry refused active official DQC findings before equity. Financial oracle remains unread. No waiver. |
| Intel FY2024 |Metadata/structure screen found no separately reported total-liabilities fact/subtotal. No financial answer was extracted or oracle created. |
| NVIDIA FY2025 under57 |CLI publication succeeded but equity evidence was unresolved and overall quality abstain. Explicit numeric-zero disclosure exposed [#624](https://github.com/sosodennis/value-investment-agent/issues/624). The old publication/oracle remain unchanged; this case became development data before fixing the owner. The new `dfd8595b` publication passes. |
| Tesla FY2025 underdfd |Strict validation refused active DQC.US.0120.9578 before equity. Its frozen financial oracle remains unread. |

The #613 evidence gate is named `unseen_issuer_or_year_holdout` to match the original brief’s company-or-year criterion. Independent review approved this correction; the positive financial comparison remains mandatory. The distinct #602 issuer-holdout requirement is unchanged.

## Refusals, precision and release authority

Tests reject missing components, overlapping NCI scopes, double counting, conflicting candidates, ambiguous primary tables, untagged monetary rows, unknown external frontiers, wrong issuer/instant/unit/namespace, hidden or misplaced captions and real imbalance. Exact `INF` source precision has a zero bound; a10-dollar imbalance fails. Reported precision and the existing half-unit tolerance policy remain unchanged.

Microsoft’s initial installed failure is preserved. Its primary role titles omit the literal word“consolidated” and its otherwise conventional gross-profit calculation uses Calculation1.1. The source selector now combines statement classification, graph membership, unique visible tables and scoped facts for either standard calculation arcrole. Explicit parent, separate, standalone, company-only, registrant-only and unconsolidated roles still refuse. This resolves [#619](https://github.com/sosodennis/value-investment-agent/issues/619) without an issuer exception or generic valuation-mapping change.

The acceptance comparator rejects mixed success/error, missing required cases, equal-count identity swaps, absent or unresolved additional checks and a missing/wrong explicit-zero witness ([#616](https://github.com/sosodennis/value-investment-agent/issues/616)). The final installed release boundary rejected an internally consistent tamper: permanent NCI/inclusive permanent equity increased by1USD, while redeemable/total temporary equity decreased by1USD. Every equation still passed exactly after reprojection, but source reproduction rejected `STATEMENT_EQUITY_EVIDENCE_MISMATCH`. The retained envelope and manifest remained unchanged. Each real publication retains signed verification evidence for all eight manifest, mapping, offline replay, quality, canary, regulatory, membership and parser gates.

## Persistence and consumers

NVIDIA FY2025’s final same-input repeat reproduced the entire CLI result byte for byte, SHA256 `65c808dc794d0c1b5b29aab9a65cb44cb8ae5da3d3912cff3befd41e2ac004ce`, with unchanged parser-action bindings. All six final publications were read three times with source acquisition, parsing, mapping, projection and full release verification forbidden. The old NVIDIA57 abstention also round-tripped unchanged under the new code.

A fresh authenticated production `/workspace` session read the new NVIDIA FY2025 v2 publication through the real API and saved artifact. The existing live harness inspected all25cells (21reported,4unavailable), exact values/provenance, light/dark and touch, and reopened the saved URL after reload. It recorded zero analysis starts, one initial statement read, and zero additional reads on reload/touch. Its manifest `03cd3ec8...` and statement `ec4031a3...` match the final publication above. There were no API response substitutes or manually injected artifacts. The app reader mounted the task-owned financial content read-only.

A final publication database backup was restored to a new isolated database and reproduced the same saved response. After service restart, the unseen-year publication’s three saved reads again matched byte for byte and preflight passed. Service/Core serializers, generated OpenAPI/reader schemas, TypeScript decoder and saved v1 payloads were checked. No new agent topology or cross-agent responsibility was introduced.

## Historical execution qualification

The original31b certificate SHA256 `78c4c01d6839245905bc2b4fe4f344254b36712ac784e4408eb957f89d3802f8` and #602 qualification SHA256 `c75076e004cd44cc83df2cbdd8823886dd780f31d861968626b440a8b0605711` remain byte-identical. Separate #613 qualification pins the complete62-source union closure `c1bd0af642269c8d205f9d80234d2256264269ab006fe1c0d33ee2d35cff3b24`; resource SHA256 `f886119362844f0e5a9bcd6dad2c80fb8177f207484510f9687f50e8bfbb15e8`.

Actual deployment-loader execution reproduced500complete historical mapping decisions (490approved,10abstain) and four historical envelopes/saved responses byte for byte. Independent review reran them. Wrong context, source drift and altered certificate/resource bytes refuse. Historical signing policies decode only within qualified manifest/revision/profile context; new publication requires the installed profile. This resolves [#617](https://github.com/sosodennis/value-investment-agent/issues/617).

Sources, original failures, parser execution, mapping/admission, publication, image, PR/CI and main identities remain separate. The old Tesla FY2023 accepted-at metadata discrepancy is preserved; the original SEC submission establishes2024-01-27T02:00:20Z.

## Checks and review

The complete frozen CI Service job ran Python3.12.16, pytest9.2.0 and both PostgreSQL modes: **6893passed,867explicit skips,5warnings**. It also passed9boundary tests, pinned Ruff0.14.10, changed-file formatting and mypy1.19.1 (16source files). Skips identify optional retained-source/runtime fixtures and are not claimed as executed. All required/applicable PR jobs passed; the unrelated conditional `fundamental-release-gate` was skipped by its declared condition.

The local run that used pytest8.4.2 ended with34fixture-registration errors after documentation-tool installation changed the Service environment. That failure is retained. Restoring the full frozen Service environment to9.2.0 made all34exact affected targets pass. A redundant restored local full run was deliberately stopped after the complete frozen CI run passed; it is not reported as completed.

Local final checks also include48equity/comparator tests,37retained-policy/transfer tests, architecture guard,91runbook links,94Core contract tests, frontend lint/typecheck and642frontend tests. The comparator positive-fixture setup initially failed because secondary checks carried a different proof; the strict guard was retained and the fixture corrected in `2b830a6f`. The failed log and correction are preserved.

Independent nonauthor reviewer `gpt-6.1-sol` read the actual diff, original/Decimal oracles, qualified replay, six final installed results, workspace identity, immutable reads/repeat and balanced tamper evidence. Its source review covers financial `dfd8595b` and complete `cfc6007`; final acceptance review approved normal PR delivery with no outstanding source or acceptance finding. It independently audited all21 prior manifest descriptors and their evidence hashes. The final review record is preserved as `independent-review/final-acceptance-review.md` and linked on #613/PR#620. Main delivery remains subject to normal CI and merge.

Private evidence, original sources, scripts, every failure and verified backups remain at `/Users/denniswong/.codex/issue-evidence/613/`. No raw SEC document bodies or secrets are committed. Only task-owned resources will be retired after normal merge and main verification; other starting container identities were checked unchanged. Main merge, CI, issue closure and cleanup records follow on #613 and PR#620.
