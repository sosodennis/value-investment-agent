# Fundamental Service architecture review

Status: research report. This report records a read-only review of `main` at `30b5161620f57d5a8403896a52cb6fb903b45d9f`. It proposes a bounded review and migration plan. It does not change the normative service target state or authorize deleting retained evidence.

## Finding

The Fundamental Service already has a separate package, a service-specific project file, versioned API contracts, source provenance, immutable release evidence, and its own deployment path. Those are substantial architecture boundaries. The current source layout gives maintainers weak internal boundaries for a service of this size.

The package contains 297 Python modules. Only `application/` and `interface/` are nested Python packages. Most modules sit directly in `fundamental_service/`. The initial in-memory AST scan found 2,197 internal import edges and seven strongly connected components that include 60 modules. The two largest components include 30 and 20 modules. This scan is a discovery signal. It is not the final dependency contract because the initial scan did not retain its generator.

Several central files have large responsibilities and import fan-out. `application/service.py` imports 64 internal modules. `preparation_runner.py` imports 52. `app.py` imports 47. `release_runner.py` imports 44. `source_acquisition.py` imports 43. The file sizes reinforce the need to inspect ownership and call paths: `source_acquisition.py` has 4,542 lines, `metadata.py` 3,969, `application/service.py` 3,906, `valuation_preparation.py` 3,889, `preparation_runner.py` 3,364, and `equity_coverage.py` 3,357.

The existing Service architecture guard blocks imports from agent and shared Core namespaces, checks a few source-plan-to-runner edges, checks legacy authentication markers, and checks that the Docker image includes `internal-contracts`. It does not define or enforce Service-internal layer direction, capability independence, or cycle rules. The project has 210 test fixture files, 119 packaged resource files, and 25 Service documents. Counts alone cannot identify obsolete files.

One concrete retention case requires special handling. The production `retained_annual_mapping.py` loader explicitly verifies a long, append-only qualification sequence from v2 through v69. Tests also name many successors directly. Those files carry source, parser, and closure evidence. Removing them by age or issue number would break runtime qualification or replay. The code that repeatedly loads and validates each successor can be reviewed for a data-driven verifier while preserving each resource byte, digest, predecessor relationship, and refusal outcome.

## Architecture direction

Keep one independently deployable Fundamental Service. Organize its internal package as a modular monolith with capability boundaries and one-way dependencies. Do not add new deployable services for internal code organization.

Use the existing target-state responsibilities to define the dependency rule. HTTP and command-line entrypoints compose application use cases. Application code coordinates typed contracts and ports. Deterministic accounting and valuation policies avoid network, persistence, and framework dependencies. SEC, Arelle, PostgreSQL, and market adapters stay at infrastructure boundaries. Release and replay code consumes evidence contracts from source and accounting owners.

Group modules by stable ownership and change together behavior. Candidate areas for a dependency study include source capture and parsing, accounting facts and statement admission, valuation requirements and calculation, and release persistence and replay. Confirm each boundary with import and call graphs before moving code. Keep a small shared contract surface. Review broad fan-in modules such as `contracts.py`, `serialization.py`, `snapshots.py`, and `data_releases.py` for actual shared ownership before splitting them.

Keep the HTTP application and command entrypoints as composition roots. Move orchestration out of large runners only along a verified use-case boundary. Preserve the service API, artifact digests, source-admission decisions, release identities, and command behavior during structural changes.

The repository's agent architecture rules offer useful ownership and dependency-direction principles. Their exact `workflow/` and `capabilities/` layout applies to agent packages. The Service needs a separately justified package topology grounded in its target-state contract.

## Methods and tools

Start with the actual import graph, runtime entrypoints, call sites, test ownership, package resources, and Git co-change history. Rank findings by dependency cycles, fan-in and fan-out, repeated policy ownership, changes that require coordinated edits, and user-visible failure paths. Lines of code and class counts are review cues, not success measures.

Use Import Linter for enforceable layer, forbidden-import, independence, and acyclic-sibling contracts after the target package boundaries are agreed. Establish a baseline first. Make the first gate reject new prohibited edges and new cycles. Track legacy edges by exact source, target, owner, and removal condition. Reduce the baseline in small slices. A graph visualizer can help review the map, while CI should enforce explicit contracts.

Use characterization tests before moving a behavior. Preserve golden source cases, refusal cases, immutable release replay, and independent numerical checks. For each moved slice, run tests at the owning boundary and one normal workflow through its public Service path. Keep output digests and dispositions stable unless the issue intentionally changes the product contract.

Use complexity and coverage reports to find review targets, not to define a single quality score. Run mutation testing selectively on pure financial policies if ordinary tests do not distinguish the important decisions. Do not add these tools to the production dependency set.

Inventory docs, fixtures, resources, generated files, and acceptance receipts with a reference manifest. A file can be live through production loading, tests, a release bundle, or an offline replay command. Archive a document only after its current owner and replacement are clear. Remove a fixture only after exact references are migrated and the required historical behavior remains testable.

## Proposed action items

1. Freeze a machine-readable import and file-reference baseline for the exact main commit. Check the map against Python imports, `project.scripts`, dynamic loaders, test discovery, package-data configuration, and CI selectors.
2. Agree on a small package topology and ownership matrix for source evidence, accounting admission, valuation, publication and replay, and HTTP or CLI composition. Keep a single package and deployment.
3. Add fast CI architecture contracts. Begin with no new cycles or prohibited inward imports. Record each legacy exception with a real code location and exit condition. Keep the current existing checks.
4. Refactor one high-value seam at a time. A first candidate is the retained qualification verifier because repeated version-specific code and resources are explicitly connected. Preserve all resource bytes and qualification decisions while testing a generic ordered verifier against the full current sequence.
5. Move subsequent orchestration slices only after their owners, ports, call sites, and representative workflow are mapped. Do not split a file only because it is long.
6. Classify documentation, fixtures, and resources. Archive confirmed superseded guidance with a link to its owner. Preserve historical evidence and runtime qualification inputs. Delete only after reference and replay checks show the asset is unused.
7. Resume #505 after the agreed architecture gates pass on `main`. Keep its existing model, source, and quote acceptance intact. A fixed test price can verify the solver; a formal market-implied result still requires an eligible quote source and applicable capital evidence.

## Objective verification

Compare the baseline and each slice using the same source and test input. Record the import graph, strongly connected components, forbidden edges, largest owner fan-out, affected test duration, and full workflow result. The expected direction is fewer prohibited dependencies and cycles, with no new architecture exception and no material slowdown in the focused gate.

Verify that installed package entrypoints work from a clean environment and that the service does not import agent-private implementations. Replay a retained release before and after structural changes and compare its identity and exact business decisions. Run source admission and refusal controls through public entrypoints. Run independent Decimal checks for calculations. Exercise the relevant Workspace path for UI-visible outputs.

Use the existing Service release and exact-head CI gates for delivery. These gates protect operational behavior. They do not replace the architecture contract checks or the evidence replay.

## Checks and limits of this review

The import counts came from a one-time AST scan over the tracked source tree at the baseline commit. The scan and its full JSON graph were kept in memory. The counts are provisional until a retained import-graph tool reproduces them.

### Follow-up scanner reconciliation

Run `python3 fundamental-service/scripts/architecture_guard.py` from the repository root. The retained scanner counted 297 modules, 2,199 resolved edges, and seven strongly connected components across 60 modules at `cfc1fcea411d104ab2cc6e1efdbeb0ac749f4f87`. The original discovery scan counted 2,197 edges. Both scans found seven components. The retained scanner includes dependencies under `TYPE_CHECKING` in its overall graph and reports runtime-only cycles separately.

An initial extraction of the empty-award command and snapshot error reduced the candidate graph from seven components to five. The installed mapping loader rejected that candidate because the edits changed source bytes covered by V69. The exact-head run reported 13 failures at that boundary. PR #697 preserves the failing commit and restores those modules to their qualified bytes. The PR adds the existing loader call before the full Service suite so the same failure surfaces early. Runtime cycle removal belongs in a slice that includes a qualified successor. [Failed full Service run](https://github.com/sosodennis/value-investment-agent/actions/runs/52727133914/job/163187307881)

An attempt to run `fundamental-service/tests/test_architecture_guard.py` in the existing #684 worktree at `638b99c0d794a37c80e641643ec0a755cab3014a` used Python 3.11.15 and exited 1 with 23 passed and one failure. The guard tried to parse a Python 3.12 `type` alias in `fundamental-service/scripts/build_fiscal_statement_registry.py`. The workflow installs Python 3.12 while `pyproject.toml` declares the installed service requirement as Python 3.11 or newer. This review did not establish whether repository scripts have a separate minimum version contract.

The follow-up command `uv run --no-project --python 3.12 --with 'pytest>=8' python -B -m pytest -q fundamental-service/tests/test_architecture_guard.py` also ran from that #684 worktree. It exited 4 during conftest loading because the isolated environment lacked `asyncpg`. No architecture test was completed on the report's `main` baseline. No Service suite, release gate, or CI run was performed for this report.

## References

- The [Fundamental Service target state](../../fundamental-service/docs/fundamental-enterprise-grade-target-state.md) remains the normative product and financial contract.
- The [Python Packaging Guide on `src` layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/) explains how package layout isolates importable code. A `src` layout does not define internal module ownership.
- [Import Linter layer contracts](https://github.com/import-linter/import-linter/blob/main/docs/contract_types/layers.md), [independence contracts](https://github.com/import-linter/import-linter/blob/main/docs/contract_types/independence.md), and [acyclic sibling contracts](https://github.com/import-linter/import-linter/blob/main/docs/contract_types/acyclic_siblings.md) describe enforceable import-graph rules.
- [Cosmic Python's Service Layer chapter](https://github.com/cosmicpython/book/blob/master/chapter_04_service_layer.asciidoc) separates interface code, use-case orchestration, and business logic, and emphasizes a workflow-level test.
- The [Cosmic Python discussion about persistence coupling](https://github.com/cosmicpython/book/issues/356) shows why an abstraction should have a real contract and end-to-end evidence before a team treats it as decoupled.
- Martin Fowler's [Monolith First](https://martinfowler.com/bliki/MonolithFirst.html) supports discovering useful boundaries inside one application before adding service boundaries.

## Follow-up after PR #695

PR #695 merged at `cfc1fcea411d104ab2cc6e1efdbeb0ac749f4f87`. The clean follow-up worktree re-ran the import analysis and added a maintained guard. Its seven SCCs and 60 modules describe the union of runtime and type-only import edges. A classified scan found seven runtime SCCs involving 40 modules and one type-only SCC involving two modules. The numbers are architecture-review signals, not quality scores.

The cleanup issue is [#696](https://github.com/sosodennis/value-investment-agent/issues/696). Its target remains one deployable modular monolith. The existing Fundamental target state owns service-specific contracts. The reusable review skill covers evidence collection and migration method. It does not prescribe one topology for every independent service.

The first two code slices removed two proven cycles. Moving the empty-award review command out of `equity_coverage.py` removed the 20-module application/composition SCC. Moving `SnapshotError` to `source_errors.py` removed the `content_publication` and `snapshots` cycle while preserving the `snapshots.SnapshotError` import. The current guard reports 299 modules, 2,204 static internal edges, five SCCs involving 38 modules, and 104 active cycle edges. Eighteen modules participate in five runtime SCCs. Two modules participate in one type-only SCC. The edge manifest records owners and source locations for current debt and 42 verified edge removals.

The asset scanner inventories 119 package resources, 210 fixtures, 1,557 retained annual files across 31 version directories, 25 Service documents, 897 repository documents, and 287 skill/agent-guidance files. Direct basename mentions occur for 117 resources, 204 fixtures, 1,451 retained files, 15 Service documents, 685 repository documents, and 114 skill/agent-guidance files. These mentions are search leads, not proof of use. The other 509 candidates have no direct basename mention. None is confirmed obsolete. Keep each until its runtime, test, CI, dynamic-load, archive, and replay consumers are verified. The scan covered 5,190 text files and 108 MB in about nine seconds on the local host.

Run the fast check from the repository root with `python3 fundamental-service/scripts/architecture_guard.py --self-test` and `python3 fundamental-service/scripts/architecture_guard.py`. Local wall-clock times were 0.044 and 1.911 seconds before the latest small documentation and path-selection checks. The guard rejects new or stale cycle edges and the resolved `equity_coverage → app` dependency. It keeps dynamic import sites in a separate inventory because a static graph cannot prove their full target set. CI runs the static guard on every PR.

The focused Service acceptance command covered the architecture guard, empty award coverage, automatic award coverage, issuer-wide share claims, award evidence, content publication, and snapshots. It passed 187 tests and retained four existing skips. Ruff passed on all changed Python. The full Service/PostgreSQL suite has not yet run on this cleanup branch.

PR #695's Fundamental Service contract job ran from 07:41:42 to 08:11:42 UTC. The pytest step took 29m21s and passed. The PR merged at 07:47:51 UTC while that job was still running. Branch protection at the audit snapshot required eight other checks. It did not require `fundamental-service-contract-gate`, `fundamental-service-release-gate`, or the new architecture gate. Cleanup issue #696 adds an under-three-minute graph/guidance gate and a tested path selector. The selector keeps full Service/PostgreSQL verification for Service, shared-Service-contract, Compose, and gate-workflow changes. It skips that suite for unrelated documentation-only PRs. The full suite remains delivery evidence when a change can affect the Service.

Complexity review found no C901/Radon/Xenon gate in the Service project. Ruff's default C901 scan reported 279 existing functions above its default threshold of 10. Core ignores C901 in its Ruff configuration. Do not apply that threshold to all Service modules. Track graph SCCs, owner fan-out, new exceptions, changed-owner fan-out, test sensitivity, and runtime as distinct signals. Consider a changed-owner C901 baseline only after legacy hot spots have owners.

The repository has three rule scopes. Repository-wide ownership and verification guidance lives in `AGENTS.md` and `docs/backend-guideline.md`. Independent-service architecture review method lives in `.agents/skills/service-architecture-review/SKILL.md`. The generic no-code planner remains at `finance-agent-core/.agent/architecture-modification-planner/SKILL.md`. Agent topology remains in `.agents/skills/architecture-standard-enforcer/`. Fundamental source, accounting, qualification, Decimal, and replay requirements remain in the existing target state. The audit did not add `fundamental-service/AGENTS.md` because the root route and canonical target contract already cover the service without another copy.

DORA 2025 describes AI as an amplifier of the existing engineering system. Anthropic, OpenAI Codex, and GitHub Copilot guidance support concise repository instructions and executable checks instead of longer prompts for hard rules. Google's code review guidance asks reviewers to inspect system-wide complexity and verify that tests detect broken behavior. Its coverage guidance treats coverage as an indirect metric and describes mutation testing as a sensitivity check. SEI ATAM provides quality-attribute scenarios for reviewing architectural tradeoffs. Import Linter and Ruff describe enforceable dependency and complexity contracts. The cleanup issue links the methods and keeps domain-specific evidence rules at their current owner.
