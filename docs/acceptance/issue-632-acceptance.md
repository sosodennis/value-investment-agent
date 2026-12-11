# Issue #632: primary statement source evidence

## Decision

Proceed with a bounded source-purpose rule in the existing Arelle parser and
primary-statement owner. The parser now retains each numeric fact's logical
Inline XBRL text-block owners and complete continuation chain. The selector can
exclude a duplicate occurrence from a segment note when the filed taxonomy and
presentation evidence positively identify that note. The remaining table must
still pass the existing primary-statement checks.

The rule selects Netflix FY2024 operations table 32 and excludes segment note
table 75. This is table-purpose selection only. It does not prove Netflix's
revenue total or authorize a release. The caller result and any later revenue
refusal are recorded separately below.

The full source inventory, candidate occurrences, relationship evidence, source
hashes, package-member hashes, official taxonomy definitions, and preregistered
Amazon control are in the [source oracle](issue-632-source-oracle.json). The
source-only inventory can be rerun with
[`inspect_primary_statement_source.py`](../../fundamental-service/scripts/inspect_primary_statement_source.py).
It uses Python's standard library and does not call the production selector or
accounting helpers. Its input flags include the exact HTML and archive hashes.

## Frozen premise and cases

Before inspecting Amazon's source answers, the investigation froze this
hypothesis: exact Inline XBRL text-block ownership, together with the official
text-block type and the filed presentation purpose, can distinguish a segment
continuation from a primary operations statement when both carry eligible annual
anchors. The falsifier was that the operations facts share the note owner, or
that ownership, taxonomy type, or presentation evidence is incomplete or
conflicting.

The preregistration SHA-256 is
`3efe68bfce55cecc38d9c0ca9e09501d02f869f99a2637b670c8109b19dec10`. Netflix
FY2024 remained the previously seen #625 refusal. It was not counted as a
holdout. Amazon FY2024 accession `0001018724-25-000004` was the one preregistered
independent issuer-year source control. A bounded repository history search
found no earlier reference to that accession or case alias before source
inspection. That search does not prove that no one saw the filing in private
history.

## Source evidence

The retained Netflix source is the exact #625 primary HTML, 2,034,967 bytes,
SHA-256 `caee09cdaff2ca031ef2f5a1b90d7e3de94ac9829decf9c0a88759902a7ae809`.
The accession-matched SEC XBRL package contains 14 members and has SHA-256
`63b58ab843321c755cfb3f07166d865138f32f3728c5d62cdcbbec0dd32b02e8`. The HTML
member differs bytewise from the retained primary HTML. An independent
source-identity comparison matched all 82 tables, 1,213 numeric facts, 197
nonnumeric text-block facts, 56 continuation elements, and 312 contexts. The
comparison also matched every numeric fact's ID, concept, context, unit, scale,
sign, precision, table, and normalized row, and every text-block fact's ID,
concept, context, continuation reference, and normalized content. The different
bytes retain their separate identities.

Netflix's source-only inventory contains 13 current-period occurrences of
`OperatingIncomeLoss` and `NetIncomeLoss` across seven tables. Tables 32 and 75
are the only tables with both anchors.

| Source table | Current-period anchors | Purpose evidence |
| --- | --- | --- |
| 32 | `f-135` `OperatingIncomeLoss`, USD 10,417,614 thousand; `f-150` `NetIncomeLoss`, USD 8,711,631 thousand. Both use context `c-1`, duration 2024-01-01 through 2024-12-31, no dimensions, `decimals=-3`, no sign, and visible facts. | Role `CONSOLIDATEDSTATEMENTSOFOPERATIONS`, defined as a consolidated operations statement. Its presentation starts at `IncomeStatementAbstract` and includes both anchors. Neither occurrence has a text-block owner. |
| 75 | `f-1378` `OperatingIncomeLoss` and `f-1396` `NetIncomeLoss`. Both use the same context, period, unit, precision, dimensions, and values as table 32, and both are visible. | Both occurrences belong to `SegmentReportingDisclosureTextBlock` fact `f-1357`, whose chain is `f-1357` → `f-1357-1` → `f-1357-2`. They also belong to `ScheduleOfSegmentReportingInformationBySegmentTextBlock` fact `f-1359`. The filing presents these standard concepts from `SegmentReportingAbstract` in segment `Disclosure` roles. |

The identical amounts do not establish source-purpose equivalence and do not
select table 32. The source owner relationship and filed taxonomy presentation
distinguish table 75 from table 32.

The official FY2024 US GAAP schema declares both segment concepts as
`dtr-types:textBlockItemType`. Its SHA-256 is
`6a5daf96dc96edf69876ac9a34a3cb076f23eec3e2899e88ae92c1cecae0d70f`. The
official documentation defines `SegmentReportingDisclosureTextBlock` as the
entire segment disclosure and `ScheduleOfSegmentReportingInformationBySegmentTextBlock`
as a tabular disclosure of reportable-segment profit or loss and assets. The
documentation SHA-256 is
`96b321b294493af54253a45e3694e85d501857cb4029ba2529089ad9d7880872`. The
official DTR 2022-03-31 schema defines the mixed text-block type. Its SHA-256 is
`e7eb1bef6a68845cc0dd5d370d18ceda92978dd54a6809a22286d4e6af87ca4b`. Type
alone does not identify a note. The filing's exact standard concept, its
presentation from `SegmentReportingAbstract`, its `Disclosure` role, and its
complete Inline XBRL ownership provide the purpose evidence.

The type check also covers the service's supported annual taxonomy editions.
Official FASB schemas for US GAAP 2020 through 2026 declare both segment concepts
as `textBlockItemType`. The 2020 schema imports DTR's
`http://www.xbrl.org/dtr/type/non-numeric`; the 2021 and 2022 schemas import
`http://www.xbrl.org/dtr/type/2020-01-21`; 2023 and 2024 import
`http://www.xbrl.org/dtr/type/2022-03-31`; 2025 and 2026 import
`http://www.xbrl.org/dtr/type/2024-01-31`. Each exact imported DTR schema also
declares `textBlockItemType`. The complete schema URLs, response hashes, imports,
and declarations are in the [annual taxonomy edition audit](issue-632-taxonomy-editions.json).
The selector accepts only those four standard DTR type namespaces. Other type
namespaces remain unclassified.

The source oracle records all 12 current annual Amazon anchor occurrences. Eleven
occur in five physical tables, and one occurs outside a table. Table 37 is the
consolidated operations statement. Table 68
contains the segment note and both consolidated anchors among its segment facts.
The exact segment text-block facts and continuation chains distinguish those
tables using the same source rule. The Amazon filing HTML and XBRL archive were
retrieved with HTTP 200 responses. The SEC `index.json` request returned HTTP
403 and was retained as a failed retrieval. The source-only pass made no
publication or accounting-coverage claim.

## Implementation and retained boundaries

The existing Arelle parser owner records each text-block owner's fact digest,
expanded namespace, context, document hash, exact source path, type namespace
and type name. It also records every continuation fragment's document hash,
source path, ID, and next link. The parser validates that each owner points to
the retained source occurrence and physically contains the numeric occurrence
in its fact content or a continuation fragment. It validates occurrence counts
as a multiset, so two identical facts at separate source locations cannot hide
a parser omission.

The existing `primary_statement_scope.py` owner excludes an occurrence only
when all its owners are supported standard segment text blocks with the
official type, complete chain, matching issuer/context/current annual period,
and a filed `Disclosure` presentation edge from `SegmentReportingAbstract`.
It retains a typed exclusion record with the exact owner and candidate source
locations. Unknown, custom, hidden, incomplete, conflicting, or unbound owners
remain candidates and preserve fail-closed ambiguity. The remaining table must
pass the existing role, presentation descendants, visible complete table,
current-period, namespace, issuer, USD, precision, and uniqueness checks.

New structural requests use `source-structural-primary-rows-v2` and automatic
mapping policy `source-bound-us-gaap-v53`. The previous v1 evidence remains
decodable for historical artifacts. New preparation requests use v2.

Revenue and expense rules did not change. The direct-revenue owner still
requires its supported gross-profit bridge or `CostsAndExpenses` representation
and complete source proof. The Netflix FY2024 operations table has no supported
`GrossProfit` calculation relationship, so a later revenue refusal remains
expected and must not be reported as a release. Issue #648's `OperatingExpenses`
decision and Netflix FY2023's five-child expense frontier remain outside this
change.

## Installed caller results

The installed `fundamental-prepare-statements` command ran against Netflix FY2024
and the preregistered Amazon FY2024 source control at implementation commit
`116a8e5a09fb610ab80ba480c8811a7ce765ad0e`. Both runs selected the operations
statement role for `OperatingIncomeLoss` and `NetIncomeLoss`, then stopped when
the existing revenue proof returned `MAPPING_PRIMARY_REVENUE_TOTAL_UNPROVEN` and
`MAPPING_PRIMARY_REVENUE_NETWORK_UNRESOLVED`.

Netflix selected parser table 32 from the
`CONSOLIDATEDSTATEMENTSOFOPERATIONS` role. It excluded the duplicate anchor
occurrences in Note 12 table 75 under the filed segment `Disclosure` roles.
Amazon selected parser table 37 from the
`ConsolidatedStatementsofOperations` role. It excluded the duplicate segment
note occurrences in table 68. Each exclusion retains both exact text-block
owners and their source paths. The installed caller created no statement
release. These runs prove table-purpose selection, not revenue support or
financial publication.

The first Netflix caller attempt forced `--share-class common`. The filing's
DEI `Security12bTitle` is `Common stock, par value $0.001 per share`, so original
preparation retained `HISTORICAL_IDENTITY_MISMATCH` and no canonical facts. The
resulting release error did not reach table selection. The preserved receipt
records that attempt. The successful selection run omitted `--share-class` and
resolved the filed title from the original DEI evidence.

The [runtime results](issue-632-results.json) record the exact source and
validation hashes, command outcomes, selected rows, excluded occurrences,
runtime identity, and the earlier failed attempt. The result record includes
each selected-row disposition and every excluded occurrence. The full filing
inventory remains in the [source oracle](issue-632-source-oracle.json). The
source-preparation-to-terminal snapshot intervals were 206 seconds for Netflix
and 203 seconds for Amazon. Those intervals do not measure full production
latency, source refusal rates, or broader operating cost.

No caller published a release. Repeat, saved read, source reproduction, tamper,
and historical replay checks were not run because they require a published
release.

## Retained release replay qualification

The first merged branch changed nine files in the retained annual mapping
execution closure. The existing deployment qualification did not include those
files, so the full Fundamental Service suite correctly refused the retained
annual mapping policy in nine tests. The CI job reported 7,237 passed, 872
skipped, and 9 failed. The failure did not come from the Netflix or Amazon
selector cases. PR #659 was merged before that long CI job completed, so I
reopened #632 and prepared this follow-up.

The follow-up adds a separate deployment qualification for the changed
66-file execution closure. It leaves the #639 qualification resource and all
prior annual qualification resources unchanged. The new qualification freezes
the exact changed source hashes and requires the previous execution closure as
a subset. The loader grants no authority to new filings.

The candidate replay reproduced 500 retained mapping decisions: 490 approved
and 10 abstained. All decision bytes matched the #639 qualified output. The
candidate also reproduced four saved annual publications and 20 issuer
classifications. The actual deployment loader then repeated both checks with
the same results. Each saved statement response and release envelope matched
the retained bytes. All four cases retained their existing qualification
scope, and the replay records `current_live_authorization=false`.

The new qualification uses 66 source files with closure digest
`bf5d615c...5f0c009f0`. Its resource SHA-256 is
`04a38576...de64c9db3`. The candidate and installed loader outputs, predecessor
identities, and full replay limits are in the [runtime results](issue-632-results.json).
The follow-up's 99 retained mapping, transfer, and API tests pass. Ruff,
formatting, mypy, and the architecture guard pass. The full Fundamental Service
CI suite passed with 7,247 tests, 872 skips, and 6 warnings. All other required
PR workflows passed. The conditional Fundamental release gate was skipped by
its workflow condition. PR #660 merged as
`bdc310de3558e3214fffcbe46227d5220fd32ff0`, and GitHub closed #632.

## Verification

The selector tests cover the supported segment note exclusion, the prior unique
primary table, multiple primary tables, hidden anchors, parser occurrence
omission, conflicting values, wrong text-block type, incomplete continuation,
non-disclosure roles, and an unowned or conflicting duplicate that keeps the
note candidate ambiguous. An Inline XBRL parser test confirms that two
same-digest facts retain different owners by source occurrence and that an
omitted duplicate location fails the parser report contract.

| Check | Result |
| --- | --- |
| Fundamental selector, inline parser, mapping batch/evidence, statement preparation, statement release, statement equity, automatic source mapping, and fixed source oracle tests | 273 passed, 2 skipped |
| Ruff, mypy, architecture guard, and diff checks | Passed |
| Installed `fundamental-prepare-statements` for Netflix FY2024 | Exit 2 after selecting operations table 32; existing revenue proof refused; no release |
| Installed `fundamental-prepare-statements` for preregistered Amazon FY2024 | Exit 2 after selecting operations table 37; existing revenue proof refused; no release |

The focused regression command completed with 273 passed and 2 skipped:

```sh
PYTHONPATH='fundamental-service/src:finance-agent-core:fundamental-service/tests' \
  pytest fundamental-service/tests/test_primary_statement_scope.py \
  fundamental-service/tests/test_inline_xbrl.py \
  fundamental-service/tests/test_automatic_mapping.py \
  fundamental-service/tests/test_automatic_mapping_batch.py \
  fundamental-service/tests/test_automatic_mapping_evidence.py \
  fundamental-service/tests/test_statement_preparation.py \
  fundamental-service/tests/test_statement_releases.py \
  fundamental-service/tests/test_statement_equity.py \
  fundamental-service/tests/test_automatic_source_mapping.py \
  fundamental-service/tests/test_issue_632_source_oracle.py -q
```

Ruff reported no issues for the changed Python files. Mypy reported no issues
in 12 source files. The architecture guard passed with no boundary violations.
`git diff --check` passed. These checks ran before the isolated installed-caller
acceptance.

The caller runs use the exact issue branch commit, original SEC source identity,
SEC validation resources, and task-owned runtime. The runtime results separate
the CLI exit, selected table, revenue refusal, release state, and checks that did
not run. A table selection counts as neither positive financial coverage nor
publication success.
