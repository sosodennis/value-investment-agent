# Automatic annual admission acceptance

The delivered path is `fundamental-prepare-statements`: company CIK and cutoff,
plus existing deployment authority, discover and retain original annual SEC
filings, select the installed validation runtime, extract source structure,
admit annual rows, and publish through existing mapping and release owners.
No company-specific mapping, accession whitelist, context ID, table locator or
per-filing human approval was added to the normal path.

Implementation package: `0493e9a6cd25b5f88e38f253b36d92bcc70f2f9f`.
Final code/test/tooling revision: `44744580c2abbab37d2e1171ac881c71ddec2320`.
The Fundamental package bytes are identical between these revisions. Image:
`sha256:86c33c48484dee733dc28bf18925c81968eeb159697e369bcd4ab4fe731fe211`.
The [runtime tuple](issue-602-runtime.json) records the installed-source digest,
Compose files, loopback ports, versions and general deployment resources.

## Fixed source and numerical results

Samples, literal original values and independent Decimal margins were frozen
before production-rule changes in the
[oracle](../../fundamental-service/tests/fixtures/automatic-admission/issue602-oracle.json).
Production never loads this oracle. The comparator checks the exact issuer,
accession, original and parser-input hashes, period, concept, context, unit,
dimensions, scope, required values, existing metric binding and all 25 row
identities in their correct three tables. Mixed errors and equal-count identity
substitutions refuse.

| Case | Original accession | Revenue USD | Operating income USD | Operating margin |
| --- | --- | ---: | ---: | ---: |
| Development: Tesla FY2023 | 0001628280-24-002390 | 96,773,000,000 | 8,891,000,000 | 0.09187479978919740010126791564 |
| New-year semantic holdout: Tesla FY2024 | 0001628280-25-003063 | 97,690,000,000 | 7,076,000,000 | 0.07243320708363189681646023134 |
| Unseen-issuer holdout: Texas Instruments FY2024 | 0000097476-25-000007 | 15,641,000,000 | 5,465,000,000 | 0.3494022121347739914327728406 |

Each final case starts in a separate empty database/content root. The extra
`development_emptyproof` run retains explicit pre-run schema count 0 and its
creation command, then repeats the same development oracle. It adds no sample
to the denominator. No successful fact, mapping or publication was imported.

All three required core publications match. All 7 income rows, 11 balance rows
and 7 cash-flow row decisions remain visible. Each cash-flow table has 3 reported
rows and 4 explicit unsupported boundaries. Overall annual quality is ABSTAIN
for both Tesla years because the existing balance reconciliation exposes equity
components beyond its three-term equation; TI is PROVISIONAL. None is claimed as
complete VERIFIED three-statement coverage. Core facts and operating margin are
independently checked; the broader errors and missing cash definitions are kept.

The first Tesla FY2024 attempt failed strict validation because the deployment
cache lacked SEC's official CYD2024 schemas. It is retained as a failed attempt,
not a successful first pass. The repair adds two official taxonomy resources
through the existing pinned cache-delta/rebuild owner. The reproduced cache hash
is `ad77a4354c9583657e18f6349c48d76e13da435c439edce7abf224bf332d8b82`.
No financial rule, source byte or oracle value changed. Independent review
accepted continued semantic holdout status; the successful run is explicitly a
repaired-runtime retest.

## Validation, refusal and recovery evidence

All three original-validation results are matched, with passing integrity,
strict SEC EFM, applicable DQC, exact runtime and independent release content,
canary and signed decisions. The independent original/Decimal comparison is a
financial challenger; technical conformance is not presented as financial proof.
Source narrative remains internal; this change adds no raw-text display or
redistribution rights and uses no paid source or Twelve Data.

The owning-layer refusal/metamorphic/retry set passes 62 tests. It covers partial
revenue including zero competitors, conflicting amounts, namespace collisions,
hidden facts, segment scope, period/unit errors, missing observations, amendments,
cutoff, unsupported namespaces and preserved retry attempts. A later disclosed-
occurrence/parser-omission regression passes within 14 primary-scope tests.
Context names/table order change provenance while preserving equivalent semantics.
A real installed incompatible-cutoff attempt refuses with zero facts, mapping
or releases. Synthetic semantic counterexamples are reported as tests, not extra
real-company publication trials.

Under the complete immutable parser runtime, a repeat with real parser entry
points and SEC network connections forbidden returns identical canonical bytes.
Every table-row and saved-file digest is unchanged. Ordinary saved reads pass the
same prohibition. Earlier equal-output repeats in a writable runtime are retained
but do not prove the zero-parser-call gate.

The source service was stopped before genuine offline export. A 26-table,
424-row, 129-object development bundle was restored to a new database/content
root using an independently provisioned authorization pin and original commit
visibility proof. Repeat restore returns `wrote=false` with the same activation.
The deployed target authenticates as `issue602_recovered_runtime`, with no
superuser/create-role/create-database/replication/bypass-RLS attributes. Runtime
UID 10001 cannot read the maintenance UID 0 authorization. Saved response bytes
match after restore and after a real service restart, with source/parser denied.
All three case backups are retained outside Docker and their manifest, table and
content hashes verify.

Historical availability is separately preserved: the original certificate is
unchanged; a separately pinned execution qualification reproduces all 500
canonical decisions (490 approved, 10 abstained) over exactly four qualified
manifests. All four ordinary saved publications remain readable while network,
parser and current policy entry points are forbidden. This capability does not
authorize new filings under the old policy.

## Costs, uncertainty and checks

The final bounded denominator is 3 issuer-years, 1 development case and 2 semantic
holdouts in only 2 issuer clusters. Required core publication is 3/3 in the complete
runtime, with one additional failed new-year deployment attempt preserved. Full
three-statement VERIFIED publication is 0/3. These are different outcomes.

Observed per-run human accounting approvals, company mapping registrations and
human actions during the automated CLI runs are 0. Necessary human intervention
in those three runs is 0/3; observed human run minutes are 0 per issuer-year.
Deployment setup/diagnosis and historical manual-registration minutes were not
timed, so no labor saving or historical cost ratio is claimed. Agent execution
and repeated verification are not represented as human labor measurements.
New company-specific rules: 0. The general taxonomy repair is visible deployment
maintenance. No population success rate, zero-error guarantee or performance
speedup is inferred from this sample. Shared resource noise affects elapsed
single-run observations.

The complete Service suite reports 6,826 passed, 871 skipped and 5 warnings on
issue-owned PostgreSQL with commit timestamps enabled. The additional omission
regression passes separately on unchanged production bytes. All 27 acceptance-
tooling tests pass, including actual required-CI routing, ready/closing rejection,
legacy-schema bypass rejection and mandatory SEC capabilities. Changed production
and tooling types, pinned Ruff/format, architecture guard, diff and offline docs
checks pass. Skips do not substitute for installed acceptance.

Independent reviewer: `gpt-6.1-sol`. Implementation and historical replay review
cover `0493e9a6`; acceptance-policy review covers `e111c99b`; final evidence review
covers the final revision above and the original task. The reviewer's earlier
accidental exposure to one oracle margin is disclosed in the retained reports;
no holdout financial result was used to tune production admission.

Durable local evidence: `/Users/denniswong/.codex/issue-evidence/602/` contains
raw outputs, first failures, independent review reports, preflight reports,
source captures, resource pins and verified recovery bundles. The final evidence
inventory binds each file by SHA-256. PR #610 remains subject to normal checks,
merge and main verification; #602 closes only after those delivery steps.
#339, #350 and #376 remain deferred; `supported_history_threshold=null`.
