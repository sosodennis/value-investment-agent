# Fundamental Service Operations Runbook

This runbook is subordinate to the [Fundamental enterprise-grade target
state](fundamental-enterprise-grade-target-state.md). It describes the runtime
controls for issue #280 and does not change the data, calculation, provenance,
or release policies defined there.

For the quarterly and TTM delivery in issue #495, the user-approved
[acceptance timing policy](../../docs/acceptance/issue-495-timing-policy.md)
records the doubled operation budgets and the later fiscal HTTP 30-second update.
The HTTP update requires request cap 30000 ms, direct transport 35 seconds and
Core caller 35 seconds, while the route stays 60 seconds and external driver
stays 70 seconds. The policy records adoption requirements;
it does not establish that a running deployment uses those values. Other workflows
keep their existing budgets.

For engineering decisions about source identity, period interpretation, and exact-evidence recovery, use the [Fundamental engineering runbook](engineering-runbook.md). Keep operator commands and current runtime budgets here or in their linked acceptance policy.

## Separate statement display from verification operations

The user-approved 2026-12-02 [published statement serving design](fundamental-enterprise-grade-target-state.md#serve-published-statements-without-rerunning-release-verification) replaces complete per-display revalidation. Annual, quarter and TTM UI reads, saved artifact GET, reload and focus consume published immutable results with ordinary access and payload-integrity checks. Full source/current-build/candidate/replay/release checks belong to preparation, publication or an explicit audit/revalidation operation. Later command descriptions of those checks apply to those operator operations, not to every UI read.

The prior HTTP timing budgets remain records of the old execution path and of applicable explicit operations. Increasing a timeout is not the display fix. Serving migration is not yet verified by this documentation change. Preserve previous timeout/503/500 results and verify the new saved GET without the full fiscal-read dependency, then exercise real workspace switching, evidence inspection and reload.

## Start and health

Run only the isolated verification service from the repository root:

```sh
docker compose -p value-investment-agent-270-integration \
  -f compose/verification/docker-compose.issue280-operations.yml up -d --build
docker compose -p value-investment-agent-270-integration \
  -f compose/verification/docker-compose.issue280-operations.yml ps
```

The default host ports are `18080` for the service and `15481` for the
Fundamental-owned PostgreSQL instance; set `FUNDAMENTAL_SERVICE_HOST_PORT` or
`FUNDAMENTAL_POSTGRES_HOST_PORT` when either port is occupied. PostgreSQL stores
the Fundamental metadata schema (`fundamental`) and the named volume stores only
content-addressed bytes. Set `FUNDAMENTAL_SERVICE_DATABASE_URL` and run with
`FUNDAMENTAL_SERVICE_AUTO_MIGRATE=1` for a clean local database. `/livez` is
process liveness and stays free of dependency details. `/readyz` is dependency
readiness and requires the compatible Fundamental schema, content volume, and
service token. It also requires a non-empty model-release trust-root inventory.
The response keeps the shared `internal.v1` status fields and adds a
non-secret Fundamental capability map. In particular,
`capabilities.identity_resolution_configured` means the deployment has a
configured SEC identity-resolution use case and can attempt issuer resolution;
it does not mean that a ticker has already resolved or that a valuation snapshot
is ready.

Set `FUNDAMENTAL_MODEL_TRUST_ROOTS_FILE` to a read-only deployment-owned JSON
file. Its `verifiers` map pins each verifier ID to a workflow identity, a
base64-encoded raw Ed25519 public key, an exact 40-character source revision,
and a SHA-256 verification-suite digest. The service never receives the
private signing key. Missing roots leave readiness `not_ready`; malformed
configuration fails startup. The verification Compose file mounts the
development-only fixture at this path by default. Set
`FUNDAMENTAL_MODEL_TRUST_ROOTS_HOST_FILE` to replace that host file for local
verification. Never use the development fixture as a production trust root.

To enable a validated dated FCFF release, mount its bundle read-only and set
`FUNDAMENTAL_MODEL_RELEASE_DEPLOYMENT_FILE` to the container path. Use protocol
`fundamental-model-release-deployment-v1`, with a `releases` array. Each entry
contains `evidence` as `ModelReleaseEvidenceV1` and `artifact_files` as a map
from every declared artifact ID to its relative path inside the bundle folder.
Absolute paths and resolved paths outside that folder refuse startup.

Configure the corresponding verifier in `FUNDAMENTAL_MODEL_TRUST_ROOTS_FILE`.
Pin the exact source revision and executed verification-suite digest. The
loader checks retained bytes, source registration, gate reports, signatures,
approval, and expiry before it advertises either v3 model. An active metadata
record alone cannot authorize a v3 calculation.

For an explicitly uncalibrated first release, supply the five engineering gates
declared by the v3 model. Supply no calibration report or calibration window.
Keep calibration inactive. Models that require calibration retain their OOS
gates. The trusted machine workflow enforces cohort counts, source, challenger,
and replay checks before it signs the release attestation. Its configured
independent validator identity supplies approval; routine human sign-off is not
required. Unit-test attestations are not release evidence. A local engineering
approval does not establish production approval or forecast accuracy.

Pin the source-plan configuration to the same exact v3 version. Rebuild and
sign a new data release with consistent capital, reinvestment, and working
capital bindings. Never edit a retained signed release or rename a v2 result
to v3. To withdraw the v3 deployment, remove the bundle setting and restart the
isolated service. Re-enable it only after the required checks pass again.

Every `/v1/` operation requires `Authorization: Bearer <FUNDAMENTAL_SERVICE_TOKEN>`
and a signed `internal.v1` context in the `{context, input}` body envelope. The
context binds the `fundamental-service` audience, `finance-agent-core` issuer,
principal organization and membership, correlation ID, and absolute deadline.
Error responses use the shared `InternalErrorResponse`; they never include
credentials, provider responses, filesystem paths, or raw filing content.

## Prepare and read operating peers

The [operating peer profile](fundamental-enterprise-grade-target-state.md#2543-published-operating-peers-v1)
owns the fixed cohort, definitions and source-use limits.

An organization in `FUNDAMENTAL_SERVICE_RELEASE_PUBLISH_ORGANIZATIONS` may call
signed `POST /v1/data/peer-comparisons/prepare` with `PeerPrepareRequestV1`.
Provide `cohort_id=reviewed-ev-annual-v1` and both existing health `publications`.
The operation returns the immutable result and its publication reference.
Install it in Core's `FUNDAMENTAL_STATEMENT_PEER_PUBLICATIONS_V1` as an array
of `StatementPeerPublicationV1`, each with `organization_id` and `publication`.

Signed `POST /v1/data/peer-comparisons` reads that saved `PeerReadRequestV1`.
The explicit publisher-only `/replay` operation checks the recorded executable
identity. A changed implementation requires new preparation. Preserve prior
publications and execution evidence under their original identities.

An annual-only `StatementEditionV2` has `frequencies=["annual"]` and no fiscal
manifest digest. Core refuses unavailable frequencies before upstream calls.
The workspace supports company and actual-period selection and saved URL reload.
Inspect a peer value for exact precision, formula and both disclosure identities.

Check a saved Service result against every frozen identity and amount:

```sh
uv run --frozen --project fundamental-service python \
  fundamental-service/scripts/verify_operating_peer_comparison.py \
  --result /path/to/peer-result.json \
  --freeze fundamental-service/tests/fixtures/peer-comparison/issue504-source-freeze.json \
  --output /path/to/new-oracle.json
```

The oracle rejects required errors, missing issuers and same-count identity or
amount mismatches. It does not establish admission, source-use permission,
authenticated workspace behavior or delivery.

## Prepare and read segment analysis

The [segment profile](fundamental-enterprise-grade-target-state.md#2542-published-segment-analysis-v1)
owns coverage, definitions and refusal behavior. Segment preparation is explicit;
ordinary workspace display does not invoke it.

An organization authorized by `FUNDAMENTAL_SERVICE_RELEASE_PUBLISH_ORGANIZATIONS`
may call signed `POST /v1/data/segment-analysis/prepare`. Its input is
`SegmentPrepareRequestV1`: the annual `manifest_digest`, exact `scope`,
`cutoff_at`, contract version and policy. The operation reads the published
annual result and its admitted retained originals. It returns the immutable
`result` and a `publication` containing its exact result ID and statement binding.
It does not capture SEC data or grant source rights.

For Core, install that publication under
`FUNDAMENTAL_STATEMENT_SEGMENT_PUBLICATIONS_V1` as an array of
`StatementSegmentPublicationV1` records, each with its authorized
`organization_id` and full `publication`. The statement reader attaches the
saved segment result only to matching annual statements. Quarterly and TTM
retain the annual publication reference for later selection but do not claim
segment coverage.

Signed `POST /v1/data/segment-analysis` accepts `SegmentReadRequestV1` and serves
the saved organization-scoped payload with binding and integrity checks. Missing,
corrupt or inaccessible payloads refuse without rebuilding. Publisher-authorized
`POST /v1/data/segment-analysis/replay` explicitly recalculates the saved inputs
under their recorded implementation digest. A different implementation requires
new preparation, not relabeling the old execution.

To check the fixed originals independently of production financial helpers,
run the offline oracle against a retained content-addressed store:

```sh
PYTHONPATH=finance-agent-core uv run --frozen --project fundamental-service python \
  fundamental-service/scripts/verify_segment_analysis_sources.py \
  --content-root /path/to/retained/content \
  --output /path/to/new-source-check.json
```

The tool requires every frozen witness identity and preserves earlier output
files. Exit zero establishes the original-value oracle only. It does not prove
new admission, publication, API authorization, workspace behavior or delivery.

## Add a market data provider

Source acquisition, source reproduction and financial selection have separate
contracts. Implement the appropriate provider port for a new publisher:

| Evidence | Port | Canonical result |
| --- | --- | --- |
| GDP, benchmark rates or other macro series | `MacroSeriesProviderPort` | `MacroSeriesVintageV1` |
| Published country or industry tables | `MarketReferenceProviderPort` | `MarketReferenceVintageV1` |
| Common-share quote | `QuoteSourceProviderPort` | `CommonShareQuoteV1` |
| Public HTTP request and capture timing | `PublicSourceCaptureProfilePort` | `SourceCaptureTimes` |

Providers reproduce retained bytes through pure methods. Preserve source
identity, original units/precision, period, publication/availability/capture
times, terms and content digests. The public HTTP adapter owns transport,
allowlists and retries; immutable storage owns artifact publication and reuse.

Register the capture profile in `public_source_catalog.py`, and inject the
provider into the release canary and serving composition. The default macro and
reference implementations are assembled in `free_source_policy.py`. Add a
versioned source-use rule with retained terms evidence for each intended use.
Registration and parsing do not approve an issuer's financial assumptions.

Shared selectors consume canonical evidence. For example,
`market_source_selection.py` selects the rate by series, currency, availability,
units and freshness, without branching on a publisher or endpoint. A second
provider for the same metric reuses that selector. A different economic metric
requires its own identity and an explicit selection policy: overnight SOFR,
Term SOFR and a Treasury auction yield are distinct inputs.

Exercise a second provider through the shared path, plus source/identity/time
mismatches, ambiguous registration, retained refusals and deterministic repeat
and restart. The #352 composer/calculator continues to own valuation formulas.

For issuer-specific country ERP selection, include one canonical
`issuer_market_reference_plan` artifact in the signed release. The effective
deployment policy must pin its content hash in `source_refs`; the plan's
`policy_id`, issuer and valuation timestamp must match preparation. Each request
names an exact metric, population, country/industry row and maximum source age.
The selector consumes reproduced admissions, chooses the latest available
vintage, and retains missing cells and conflicts. It never fills a missing
latest row from an older table. Country/industry classification is explicit
policy authority; source admission alone does not establish risk exposure.

Serving and the independent release canary verify the same selected ERP value
and original-source trace. The canary takes the same `PolicyRegistry` dependency;
its CLI accepts `--policies-root` for the deployment-owned immutable registry.
A plan without this authority refuses before activation. Canary evidence binds
the effective policy digest and reproduced selection digest. Unlevered industry
beta remains a reference, and country tax cannot replace the #352 composer's
historical normalized tax. Complete beta, debt-cost, capital-weight and terminal
policies still require their own evidence.

Policies may carry an immutable `issuer_id` scope. Preparation, calculation and
the independent canary pass the valuation issuer into `PolicyRegistry`; a
matching eligible issuer policy takes precedence, foreign policies are ignored,
and same-scope ambiguity refuses. A policy pinning an issuer market-reference
or terminal-growth plan must carry that same issuer scope. Unscoped legacy
policies omit the optional field from canonical serialization, preserving their
existing content digests. Keep generic policies only for assumptions genuinely
shared across issuers.

For source-derived stable terminal growth, release one canonical
`issuer_terminal_growth_plan` and pin its hash in the effective deployment
policy's `source_refs`. The plan binds issuer, USD currency, valuation timestamp,
GDP horizon, maximum annual-period age and the long-term rate-selection rule.
The `nominal-gdp-riskfree-ceiling-v1` rule chooses the lower of the admitted
nominal GDP CAGR and long-term risk-free rate. It uses the existing macro ports
and GDP derivation, independently of the provider. The same observed risk-free
value must be used by WACC; the #352 composer retains its growth/discount checks.

This terminal value is an explicit policy assumption. Its evidence uses
`approved_policy`, preserves original and selection/plan digests, and does not
claim observed issuer growth or a supported history threshold. Both serving and
the independent canary reproduce the plan and sources; changed values, traces,
unapproved/missing plans and unavailable/stale/conflicting GDP or rates refuse.
An incomplete latest GDP vintage cannot fall back to an older complete one.
Use `terminal_growth_evidence(selection)` when constructing the immutable
deployment policy; supplying a self-hashed value alone cannot satisfy this path.

## SEC ingestion contract

`POST /v1/data/ingestions` is the authenticated, synchronous `fundamental.v1`
SEC acquisition operation. Its strict `input` schema requires the canonical
issuer/security identity, CIK and matching ticker, valuation timestamp,
required field set, approved mapping decision/version references, bounded
filing selector, coverage and legal-use profiles, parser release, taxonomy
manifest/version, and policy version. It does not accept URLs, raw filing
payloads, caller idempotency keys as identity, or local filesystem paths. The
generated OpenAPI schema is the wire-level field contract.

Set `FUNDAMENTAL_SERVICE_INGESTION_ORGANIZATIONS` to a comma-separated list of
organization IDs allowed to acquire SEC evidence. This authority is separate
from normal valuation reads. Set `FUNDAMENTAL_SERVICE_INGESTION_RATE_LIMIT_PER_MINUTE`
for the per-organization request quota and `FUNDAMENTAL_SERVICE_MAX_INGESTION_MS`
for the bounded synchronous budget. The service also paces every EDGAR HTTP
request through a PostgreSQL-backed limiter shared by service processes. It
uses the registered `data.sec.gov` submissions endpoint and `www.sec.gov`
filing archive only, with an identifiable `FUNDAMENTAL_SEC_USER_AGENT`, SEC
Retry-After handling, bounded retries and response sizes, and the original
signed deadline. There is no background queue; callers own retry after a
retryable `INGESTION_IN_PROGRESS` or deadline response.

The pinned Arelle/EFM/DQC worker runs in a child process and shares the
Fundamental service cgroup with the API process. The parser applies a child
virtual-memory budget through `FUNDAMENTAL_SEC_PARSER_MAX_MEMORY_BYTES` and
limits concurrent workers through `FUNDAMENTAL_SEC_PARSER_MAX_CONCURRENCY`.
The defaults are 768 MiB and one worker per caller process. Set
`FUNDAMENTAL_SEC_PARSER_SLOT_DIRECTORY` to a private absolute directory shared
by all parser callers in the container to enforce the same concurrency limit
across the API and separate CLI processes. The SEC verification Compose overlay
sets `/tmp/fundamental-sec-parser-slots`; each container has its own namespace.
All callers sharing a directory must use the same concurrency policy. Change
the directory only when every old worker has stopped. The dedicated worker
claims a nonblocking OS file lock before loading Arelle and retains it until
process exit. A worker watchdog terminates orphaned workers and enforces the
original deadline through result serialization, releasing the slot even when
the CLI parent is killed. Do not unlink live slot files.
Results use an anonymous temporary file, read only after a normal worker exit;
interrupted/partial output is discarded. Large reports do not cross a queue
whose feeder or partial frame could block process teardown or parent deadlines.
The OS releases the anonymous output on process death; the worker disables
bytecode writes. A private worker directory contains temporary plugin roots.
The parent cleans that directory after worker exit, including forced worker
termination; the watchdog cleans it when the parent disappears or times out.
This protects one container, not multiple replicas with separate filesystems.
A resource or concurrency refusal
returns a retryable typed error and publishes no snapshot or facts. The
verification Compose stack still needs enough cgroup memory for the API,
PostgreSQL client, and the selected parser budget.

The deployment must mount a reviewed, immutable offline Arelle taxonomy cache
and set `FUNDAMENTAL_SEC_TAXONOMY_CACHE_DIR`,
`FUNDAMENTAL_SEC_TAXONOMY_MANIFEST_ID`, `FUNDAMENTAL_SEC_TAXONOMY_VERSION`,
and `FUNDAMENTAL_SEC_TAXONOMY_CACHE_SHA256`. It must also mount the pinned
EDGAR validation plugin, XULE plugin, and DQC ruleset and set their paths and
SHA-256 values through `FUNDAMENTAL_SEC_EDGAR_PLUGIN_*`,
`FUNDAMENTAL_SEC_XULE_PLUGIN_*`, and `FUNDAMENTAL_SEC_DQC_RULESET_*`. Startup
composition disables the ingestion route when any of these pins or the SEC
User-Agent are absent. The runtime recomputes every directory/file hash and
rejects a request whose taxonomy or validation pins do not match. Do not mount
the test taxonomy or validation fixtures as production evidence.

For mixed annual histories, mount both reviewed catalogs and all their ruleset
files read-only at the paths declared inside each catalog. Set
`FUNDAMENTAL_SEC_DQC_RULESET_CATALOG_PATH` for V31 and
`FUNDAMENTAL_SEC_DQC_V18_RULESET_CATALOG_PATH` for the official-source V18 build.
The SEC ingestion overlay passes both settings to the service; an additional
deployment overlay must provide the catalog and ruleset mounts. Each original
retains its own validation profile and exact DTS namespace binding.

The provider returns only a typed snapshot reference, manifest digest,
canonical fact IDs, source hashes, filing metadata, quality, missing evidence,
and version pins. Filing bytes stay in the Fundamental content-addressed
volume. PostgreSQL publishes the immutable snapshot, facts, snapshot/fact
links, and canonical acquisition result in one transaction. A PostgreSQL
advisory lock and acquisition-key uniqueness ensure identical work across
processes has one fetch leader; successful retries reuse the same manifest.
Failed parsing or fact selection can leave unreferenced content-addressed bytes,
but it cannot publish a snapshot or verified fact set. Authorized attempts
record principal, organization, correlation ID, hashes when known, and outcome
in the service-owned audit table.

An award inventory must explicitly supply `instruments`. An empty array means a
supported, source-backed policy proves that the complete inventory contains no
outstanding awards at that instant. The proof still requires dated original
coverage, snapshot/release bindings, a quote, and the quote policy. It cannot hide
any released award observations. Machine evaluation is the default when a policy
covers the source. If no policy proves completeness, keep the inventory missing;
neither an empty caller value nor human sign-off turns missing evidence into zero.

## Automatic mapping approval

For an empty-store source preparation, run `fundamental-prepare-source` with an
`AutomaticSourcePreparationPlanV1` (`automatic-source-preparation-v1`). It pins
one exact source revision, model and requirements profile, mapping policy and
evaluator across one to six original annual requests. No manual mapping refs
are accepted. Configure the normal PostgreSQL/content storage, authorized SEC
organization, taxonomy/validation assets and data-release trust roots, then pass
`--machine-private-key <Ed25519-PEM-path>` and
`--runtime-source-revision <installed-commit>` as deployment inputs. Keep the
private key outside source control and report artifacts.

The authority/key, policy and revision must match before provider I/O. Existing
acquisition locks and runtime keys own capture and reuse. Ingestion invokes the
mapping batch only after original byte integrity, EFM/DQC and historical issuer
identity validation, then publishes mappings through the current metadata store
and facts through the existing normalizer. The source report retains the full
batch decision reference and canonical plan. Missing/unsupported/conflicting
aggregate model requirements remain blocked; no release or calculation is attempted. A report-write
interruption can be retried against the completed acquisition without fetching
or parsing again. Repeated identical reports return `wrote=false`.
The source command requests read-only reuse of a completed acquisition, after
the same authority, organization, taxonomy and acquisition-lock checks. It adds
no duplicate source-audit row for that completed result. New acquisitions and
refusals remain audited. HTTP ingestion keeps its default per-request reuse
audit, independently of command artifact identity.

For a multi-original plan, source integrity and individual model completeness
are separate evidence. An acquisition may abstain for missing roles while its
original-source snapshot independently passes integrity. All requested sources
must have eligible integrity snapshots before composition; an invalid or missing
source is retained and blocks the plan. The runner selects only the plan's exact
accession/source/mapping facts, then uses the existing model requirements and
annual-history resolver on the combined evidence. A latest capital role may come
from a later eligible original without requiring it on every older filing. Future
facts, incomplete aggregate history and conflicts still refuse. Individual
acquisition quality, missing roles and diagnostics are never promoted or removed.
Single-original plans retain their existing completeness gate.

Canonical acquisition outcomes are stored under the pinned plan identity and
retained across release, preparation and calculation reports, including restarts.
Invalid or changed outcome evidence refuses before release resolution. Repeated
outcomes and reports reuse their artifacts without new writes. This source check
does not approve a release, establish award/market completeness or promote the
history threshold.

For supported combined evidence, the runner checks the retained batch input,
model, policy, evaluator, source and per-role decisions against the immutable
release. `--candidate` still requires the independent release canary and
authorization. The command never infers trusted release authority from a machine
mapping certificate. Existing `source-preparation-v2` manual plans remain valid.

The calculation, policy-calculation and uncertainty HTTP endpoints require internal
authentication and validate exact input digests. Source and issuer commands
calculate valid prepared inputs directly; `--prepare-only` persists `prepared`
evidence without calculating. Source-use, mapping and release checks still run.

Mapping approval uses Fundamental Service's `source-bound-us-gaap-v25` policy.
It handles a narrow table of direct role/QName combinations, including
consolidated current-assets/current-liabilities totals for the composite
working-capital profile, and the bounded
annual stock-compensation disclosure below. Missing balances, unsupported
computed partitions, awards, aggregate D&A conflicts and financial assumptions
retain abstentions until a supported policy and evidence cover them. AI
verification is future scope.
Human reviews remain readable historical records; they are no longer required
for new automatic mappings.

For a complete model mapping pass, use an `AutomaticMappingBatchRequestV1`
with protocol `fundamental.automatic-mapping-batch-input.v1`. Supply the retained
original/integrity/source references, exact source revision, evaluator ID,
mapping version, current model version, and the complete
`valuation_requirements_profile(model_id)` as `requirements`. The service rejects
a caller-modified profile, an old model version or a promoted history threshold.
Use the same command and storage configuration below. No per-role proposals
are needed: the service's existing rule table creates supported proposals.

The batch retains every required and supporting SEC role once in sorted order.
When one role uses different supported representations at different instants,
its `additional_decisions` retain the other proposal outcomes and certificates.
This tuple is omitted when empty. The SEC resolver publishes every approved
mapping, reports every abstained outcome, and the batch artifact depends on
all child decisions and certificates for invalidation and replay.
A known rule with no eligible observation keeps its decision and missing reason;
an unsupported classification keeps an explicit abstention without inventing a
concept, fact, zero or certificate. Market assumptions remain separately listed
in the pinned profile and receive no SEC mapping approval. The batch decision
references the exact child decisions and certificates. Its content digest excludes
write receipts, so complete repeats preserve the report bytes and return aggregate
`wrote=false`. Partial writes can be resumed through the existing immutable stores.
Mapping coverage alone does not establish complete periods, a trusted release or
valuation readiness.

Create an `AutomaticMappingRequestV1` from retained original issuer evidence,
its matching SEC integrity record, a provisional mapping proposal and ordered
source artifact references. Retain the raw filing, parser input, SEC index,
archive and taxonomy bytes in the evidence store. Binary artifacts use
`put_bytes_with_receipt`, which hashes exact bytes without JSON encoding.
Existing canonical JSON publication is unchanged. Original 10-K identity,
amendment status, available-at cutoff, strict offline validation and byte
integrity must pass before approval.

When the parser pins a taxonomy directory digest, retain a deterministic ZIP
with role `sec-taxonomy-cache-archive-v1`. `build_taxonomy_cache_archive` preserves
the parser's member order and exact bytes with fixed ZIP metadata. Verification
streams members through the same path + NUL + bytes digest without extraction
or network access. It rejects duplicate/unsafe paths, symlinks, noncanonical
ordering and excessive counts/size. The archive blob digest and original cache
tree digest remain distinct. The same verifier serves automatic mapping and
issuer release canaries; source/report pins are preserved.

Provision a separate Ed25519 machine key in PKCS8 PEM format and configure its
public key under `automatic_mapping_evaluators` in deployment trust roots. Each
entry pins `public_key_ed25519_base64` and `policy_digest`. Keep the private key
outside Git. Obtain the current digest with:

```sh
fundamental-approve-mapping --print-policy-digest
```

The digest covers the rules and executable policy dependencies. A policy/code
change requires an explicit deployment trust update. The machine identity must
not claim to be Dennis or an independent human reviewer.

```sh
fundamental-approve-mapping \
  --request /preparation/automatic-mapping-input.json \
  --trust-roots /run/config/data-release-trust-roots.json \
  --private-key /run/secrets/automatic-mapping.pem
```

The command uses configured service PostgreSQL/content storage without
migrating it. `--artifacts-root` selects an explicit offline evidence store.
It retains canonical inputs and decisions for both approvals and abstentions.

Mapping input v2 envelopes reference a shared immutable parser report. Within
one mapping or verifier operation, the owner also reuses that exact frozen
report's canonical bytes when computing the existing original and request
digests. Headers, proposals, source references, identities and policies still
participate in those digests; the wire and signature definitions do not change.
Current artifact metadata and domain checks remain mandatory. Each independent
verifier starts its own scope. Retention defaults to eight reports, 64 MiB of
canonical report bytes and 256 small identity entries per report; this is not a
bound on total process memory. Copies, eviction and new operations recompute.
`wrote=false` establishes storage reuse and does not establish reduced parser
or verification work; measure those separately from end-to-end completion.
Serving follows each retained v2 envelope's explicit report reference, including
releases published before this check was added. It verifies the current report
metadata, bytes and exact parser-input/taxonomy dependencies once per report in
the operation. Withdrawing only the shared report therefore blocks preparation
and calculation even when the envelope and canonical facts remain readable.
Dependency hashes are not interpreted as arbitrary artifact IDs. Independent
canary replay continues to verify the complete original and mapping semantics.
PostgreSQL batches artifact and content-registration metadata for one retained
release check. It streams and hashes each object's bytes, loads indirect report
records when discovered, then rereads the complete metadata set before the
check returns. Changed or missing records refuse; a closed reader cannot be
reused. Only metadata stays in that scope, so large report bytes do not collect
in another cache. Preparation and calculation each start their own check.
Persisted release verification reads also bind the requested manifest and SQL
verification digest, then authenticate the verifier, suite, workflow and mapping
approvals against deployment trust roots. This does not rerun the canary.
Source preparation carries its checked mapping groups and canonical facts
through release matching, candidate selection and activation within the same
run. The stage is bound to the exact plan and snapshot digests. Working-capital,
capital and reinvestment bindings consume that same stage; selecting mappings
and facts reads each acquisition once. A different snapshot or a new operation
selects again. Current released mapping/fact checks and independent canary
verification still run. Missing acquisitions remain a release miss so a new
plan can acquire them; corrupt evidence remains an error. This reuse does not
change input identities, signatures or the absolute execution deadline.
After source preparation and release checks, the issuer command calculates the
exact prepared input. The authenticated calculation boundary recomposes conditional
inputs and rechecks current release artifacts, every declared fact row and pinned
approved mapping metadata before calculation. Invalid evidence refuses without
publishing an execution. `--prepare-only` ends with `prepared` evidence.
Only approved decisions receive `AutomaticMappingApprovalV1` certificates.
Receipts record exact `source_revision`, input/output digests and separate
publication results. Identical inputs and retained evidence return `wrote=false`
after repeat, restart or empty-store restore. Writes use the existing atomic
immutable stores. Missing source evidence retains abstention; invalid keys,
trust configuration or command input return a redacted error and exit 2.

Approved mappings identify `automatic:<evaluator_id>`; no human review time is
invented. The observation scope pins CIK, accession, raw/parser hashes, parser
report digest and eligible observation digests. The ingestion mapper enforces
that scope. Dimensional, wrong-issuer, invalid and conflicting observations
remain in the retained input/audit.

The decision artifact contains the approved mapping. Existing ingestion/release
assembly consumes it and its certificate. The release canary checks the trusted
signature/policy, re-evaluates retained inputs and verifies that released facts
reproduce approved observations. A signature alone cannot admit a fabricated
mapping. Optional `security_identity` checks the exact original's historical DEI
before producing security-bound disclosure rules. That binding does not establish
complete economic-class or award coverage. This command does not activate
releases or run a valuation. History thresholds
remain null.

## Retain an exceptional independent mapping review

Use this optional path only when source evidence leaves a material semantic
ambiguity that the supported automatic policy cannot resolve. Automatic mapping
approval above is the default. A human review cannot waive missing evidence,
unsupported source scope, or a failed release check.

After an authorized independent reviewer has completed the semantic review, use
the service's operator command to sign their existing statement. The statement
uses `MappingReviewStatementV1`: mapping ID/digest, author/reviewer IDs, an explicit
timezone-aware `reviewed_at`, retained `evidence_refs`, and the canonical JSON
fixture's `fixture_digest`. It contains no signature. The mapping must already be
approved and name the same reviewer and review time. The signer does not create
approvals, keys, reviewer identities, trust roots or missing evidence.

Use the deployment's existing immutable trust-roots file and the reviewer's
Ed25519 private key in unencrypted PKCS8 PEM format. Keep the private key and the
generated evidence outside Git. The command checks the mapping digest, canonical
fixture digest and each retained evidence artifact's hash, media type, valid
status and evidence retention before signing. The key must match that reviewer's
configured trusted public key, and reviewer and author must differ.

```sh
fundamental-sign-mapping-review \
  --statement /reviews/statement.json \
  --mapping /reviews/mapping.json \
  --fixture /reviews/fixture.json \
  --trust-roots /run/config/data-release-trust-roots.json \
  --private-key /run/secrets/mapping-reviewer.pem \
  --source-revision "$VERIFIED_IMPLEMENTATION_COMMIT"
```

By default, this command uses the same `FUNDAMENTAL_SERVICE_DATABASE_URL` and
`FUNDAMENTAL_SERVICE_DATA_ROOT/content` as the running service. The database must
already have the installed schema; signing does not run migrations, seed policies
or activate releases. It closes database resources after success or failure.
Service readers and the existing export/restore commands can retrieve the signed
artifact directly from that data plane. For an offline canary artifact store,
pass `--artifacts-root /reviews/offline-artifacts` explicitly. Both adapters use
the same signed bytes, content identity and publication receipt contract.

The canonical receipt records the supplied implementation revision, input/output
digests and artifact publication. The signed artifact uses the unchanged
`MappingReviewEvidenceV1` contract and a content-derived ID. It is published
through the existing atomic immutable store; rerunning the same inputs, including
after process restart, returns `publication.wrote=false` without rewriting the
artifact or index. Failures return exit 2 with a stable error code and do not
publish signed evidence or print private keys, source bytes or validation values.
The statement's time is supplied by the reviewer, never generated by the command.

This command does not run semantic review or the release canary, activate a
release, approve financial policy or verify an estimated
history threshold. Continue with the existing signed release verification and
canary workflow; an authentic signature alone does not establish those gates.

### Automatic mapping approval

`fundamental-approve-mapping` uses the configured service database and content
root, with `--artifacts-root` available for an explicitly offline evidence store:

```sh
fundamental-approve-mapping \
  --request /preparation/automatic-mapping-batch.json \
  --trust-roots /run/config/data-release-trust-roots.json \
  --private-key /run/secrets/automatic-mapping.pem
```

The key must match the request's trusted automatic evaluator and current
`--print-policy-digest`. It does not represent a person. The batch request pins
the implementation revision, exact original/integrity/evidence references,
mapping version, model version and service-owned requirements. It retains every
required and supporting role once, including unsupported and missing roles.
The canonical receipt reports input/output digests and `wrote`; repeats preserve
all artifact bytes and publication identities. Batch reports depend on every
referenced child decision and approval digest.

Policy `source-bound-us-gaap-v6` carries forward the bounded accounting
disclosure case:
an annual consolidated USD share-compensation text fact containing the exact
sentence `Stock-based compensation expense was $<integer> in fiscal <year>
and $<integer> in fiscal <prior-year>.` The current year must equal that original
text fact's annual period end; the comparison must be the preceding year.
The service transcribes only the current-period amount, preserving the exact
sentence, offsets, dollar unit, unscaled integer precision and source digest
through the existing accounting-role evaluator. It does not assign a duration
to the comparative amount. Unknown phrasing, partial expense, scaled/rounded
amounts, conflicting disclosures, foreign/dimensional/future evidence abstain.
This supplies annual expense only; award inventory and dilution remain separate.

The optional `security_identity` on single and batch requests must reproduce the
existing historical DEI identity check against the exact original, including
issuer, paired ticker/share class, domicile, report period and USD GAAP scope.
It does not consult a current ticker directory. Successful disclosure decisions
then use the existing security-bound accounting rule contract. Missing or
conflicting identity evidence abstains without a certificate. Omitting the field
preserves issuer-only input bytes and rules; such rules cannot be consumed as
security-bound evidence. Neither mode proves complete economic share classes,
award coverage, market policy or release readiness. Record and trust the new
executable policy digest before running this version.

This version also requires a registered, source/period-bound continuing scope
for cash capex. NEWMARKET's mixed 2012/2013 cash-flow totals remain rejected;
the later registered continuing periods retain their original amounts. Other
originals return `MAPPING_CAPEX_SCOPE_UNREVIEWED` until classified. Treat this as
missing accounting evidence, not a parser or signing error. Review the retained
original and add a versioned classification in the owning Service policy; do
not force an approval or reuse an earlier automatic policy certificate.

The release canary reproduces the policy evaluation and accounting facts before
accepting machine approval. Unsupported classifications and absence claims still
abstain; a machine signature does not fill evidence gaps. Release verification,
numerical acceptance, required CI and independent automated review remain
required. Routine human PR approval is not a release gate.

## Recovery checks

### Export and restore the persistent data plane

`fundamental-persistence` is an offline operator command. Stop every API and
acquisition/preparation writer using the source database and content root before
export, and keep all writers off the target until restore completes. The command
locks the Fundamental tables and rejects observed content changes. It does not
provide a coordinated live backup across independently running filesystem
writers. Run it with the same installed release, migrations and PostgreSQL major
version as the source. It uses `FUNDAMENTAL_SERVICE_DATABASE_URL` and
`FUNDAMENTAL_SERVICE_DATA_ROOT`; neither credentials nor source bytes are printed.

```sh
fundamental-persistence export \
  --source-revision "$VERIFIED_IMPLEMENTATION_COMMIT" \
  --destination /backups/fundamental
```

The receipt identifies `/backups/fundamental/<manifest_digest>/manifest.json`.
Copy the complete directory to retained storage outside the disposable service
volume. The `fundamental-persistence-backup-v2` canonical manifest pins the implementation
revision, migration and schema digests, PostgreSQL major version, every table's
columns, row count and file digest, and every content file's digest and length.
It also pins the source history origin, trusted heads and database-clock frontier F.
Export takes all metadata SHARE locks in READ COMMITTED before reading any rows.
Every exported history writer must have a sealed commit receipt with U < F. Source bytes from
failed ingestion are included even if registration was interrupted. Missing or
corrupt snapshot/fact/artifact source bytes refuse publication. Table values are
exported as sorted canonical JSON lines containing PostgreSQL text values;
timestamps retain their original UTC values. Operational audit rows remain part
of the backup, separate from valuation identity.

The complete backup is staged, verified and atomically renamed to its digest.
A later export records a new frontier and therefore has a new manifest identity,
even when financial data is unchanged. Existing bundles are never rewritten.
An existing corrupt bundle is rejected.
Record the receipt and exact command in acceptance evidence. Export is not an
independent mapping review or a release signature.

For retained fiscal publications, supply their independently retained public
trust roots to both export and restore. Repeat `--release-trust-roots` when the
database contains historical suites under the same verifier ID:

```sh
fundamental-persistence \
  --release-trust-roots /run/config/current-release-roots.json \
  --release-trust-roots /run/config/historical-release-roots.json \
  export --source-revision "$VERIFIED_IMPLEMENTATION_COMMIT" \
  --destination /backups/fundamental
```

Recovery matches the complete verifier ID, workflow and suite before invoking
the existing signature and retained-publication checks. Conflicting public keys
for the same complete binding refuse recovery. The command accepts at most 16
regular root files, each at most 1 MiB, within the original operation deadline.
Root files come from independently trusted deployment records, never from the
backup itself. Keep current roots and historical signed bytes unchanged. These
historical bindings do not change normal publication or reader trust settings.

Point the environment at a **new, isolated database and content root**, then use
the recorded digest, obtained independently of the backup's current contents:

```sh
fundamental-persistence restore \
  --bundle /backups/fundamental/<manifest_digest> \
  --manifest-digest <manifest_digest> \
  --authorization /run/fundamental-maintenance/recovery-authorization.json
```

Provision the authorization separately from the bundle. Serialize a validated
`RecoveryAuthorizationV1` with `canonical_bytes`; keep its file private to the
offline maintenance process UID, with no symlink and at most 16 KiB. The pin binds
the manifest digest, source origin, exact target PostgreSQL system identifier,
timeline and database OID, runtime database role, and a retained source-fence
reference. Its canonical digest is the recovery operation ID. Do not let the
bundle supply this trust root. A missing or mismatched pin refuses import.

Use the actual metadata owner connection for offline recovery. The pin's runtime
role must exist, be independent of that owner, and lack privileged attributes,
owner membership, protected relation ownership, schema CREATE, recovery staging
access and installer EXECUTE. These checks include every role PostgreSQL permits
the runtime to assume with SET ROLE. The runtime must not hold an effective ADMIN
OPTION, including through an assumed role or inherited membership, because it
could grant itself SET or INHERIT. Membership with SET FALSE, INHERIT FALSE and
ADMIN FALSE does not by itself grant those capabilities. The runtime and its
SET actors must also lack effective `pg_read_server_files`,
`pg_write_server_files` and `pg_execute_server_program` membership. They must
not have EXECUTE on any `pg_catalog` overload of `pg_read_file`,
`pg_read_binary_file`, `lo_import` or `lo_export`, including privileges inherited
from other roles or PUBLIC. The check reads PostgreSQL privileges without
executing file or program operations. Record evidence that this exact role is
the role used by the deployed runtime DSN. The ACL check
validates the named role; it cannot detect a decoy role or prove deployment
configuration. Record the runtime
and maintenance OS UIDs and filesystem permissions too. A private file owned by
the maintenance process proves neither OS UID separation nor that the runtime
cannot replace its parent directory. Do not report recovery readiness until those
deployment boundaries are verified. Never run the runtime with the maintenance
DSN or a writable authorization directory.

Fence the source and retain that operational evidence before allowing target
writes. The command validates the bound reference, not the external fence itself.
If the source cannot be fenced, retain the bundle for historical audit and keep
the target offline. The pin does not prove that no revocation occurred after F.

Restore checks the entire inventory, referenced bytes, schema and runtime
compatibility before importing rows. It initializes the owned schema only when
absent. An existing target must be empty apart from schema bootstrap records, or
contain the same completed recovery operation and its intact imported prefix;
unrelated data or a different operation is refused. The
content root may contain only a matching subset of the backup's objects. Bytes
are published atomically before a single metadata transaction imports all rows
in foreign-key order. The owner-only staging ticket binds the current backend,
full transaction ID, target origin, manifest and exact normalized staged rows.
Ordinary history guards accept only matching staged INSERTs; restore never
disables triggers or truncates history. Failure rolls back the metadata transaction; already
restored matching bytes are retained for retry. Temporary copy bytes stay in
`.restore-pending`, which is outside the published
content inventory; a killed copy cannot publish a partial object or block retry.
Uncommitted staging bytes are retained locally and excluded from export.
The acquisition-audit sequence continues beyond restored IDs. The transaction
verifies the imported logical projection before commit. A separate transaction
seals the original import full XID with its genuine local commit time C and fresh
visibility upper bound U, requiring F < C <= U. A fresh read observes the receipt
and a later PostgreSQL clock value before the command reports success. The
recovery host clock does not establish visibility of a database commit. An
interruption after import leaves a pending
activation. Repeat the same command and pin to seal that original XID. Missing
commit proof keeps activation refused; a retry never replaces C with the current
time. Repeating a completed restore returns `wrote=false`, preserves legitimate
later local appends, and verifies both the original prefix and current metadata,
content and lineage.

Recovery opens input files without following symlinks or waiting for a FIFO
writer. The opened descriptor must identify a regular file within its byte
limit. This applies to the authorization pin, manifest, table rows, content
hashing, parser-result reads and copy sources. These checks use the original
operation deadline; a nonregular input does not start a new timeout.

Retry compares mutable metadata by its owner contract. The SEC request slot
keeps the `sec-edgar` key and cannot move backwards. Release pointers may advance
through the complete, contiguous activation audit, including an explicit rollback
to a previously active release. Every candidate keeps its manifest and
verification identities, and the current pointer must equal the final audit
result. A rebuilt parser cache may select another retained result for the same
action key only when its immutable result body and report still validate that
key. Existing source, artifact, release and audit rows retain their exact imported
identities and bytes. These checks do not reapprove a release or replace its
deployment trust-root and current-authority checks.

The target keeps its new local origin. Imported event bytes, digests, full XIDs
and sealed C/U remain unchanged. Reads preserve each ancestor recovery interval:
F < T < C is `recovery_gap`, and C <= T <= U is ambiguous. Later local epochs need
local state evidence; an imported active state is not carried through a gap.
Re-export and another restore retain all ancestor intervals.

Imported grants, reviews and decisions are historical audit evidence. They do
not authorize current actions. Current consumers must call
`FiscalHistoryReadV1.require_current_epoch` with the actual authority and decision
entries required for their operation, then validate fresh external dependencies
in the owning service. A new metadata checkpoint alone does not revalidate a
previous grant. Re-establish exact roles through the independent deployment
administrator and perform new local reviews and decisions after activation.

The history owner supplies `FiscalIssuanceContextV1` before a signing or review
capability starts. Registry and classifier executions, authority and
classification signatures, and source-preparation execution evidence bind that
same origin. Current reads require the local origin; historical authority replay
compares the signature with its retained event origin. A restored orphan or an
execution from another origin cannot acquire current permission through a new
checkpoint. Retries retain existing signed bytes and expiry.

An unchanged retained focus witness is a dependency proof, not a new grant or
review execution. Its current owner must still verify exact source, parser
actions, reports, delivery, resources, build, authority, key, expiry, revocation
and metadata. A fresh local classification can consume that verified retained
proof while preserving the witness's original execution identity.

Both entrypoints accept one absolute deadline; the CLI uses `--deadline-seconds`
with a default of 300 seconds and a maximum of 3600. Installed limits are 8 GiB
of bundle data, 256 MiB of metadata, one million rows, 100,000 objects and 8 MiB
per row. Lock waits, hash, copy, staging and readback share the same budget.
The v2 wire does not accept old v1 bundles. Retain their pinned original image
for reading them; do not rewrite old signed artifacts or retained backups.

Deployment secrets, trust roots, parser/taxonomy assets and service configuration
are not data backup contents. Restore their separately pinned deployment inputs
before starting the service; existing release-trust and exact-input checks
remain enforced. After restore, check `/readyz`, retrieve a known snapshot and
valuation artifact, and rerun its pinned preparation/calculation. Compare all
source/input/output digests with the recorded evidence. A successful copy alone
does not establish full-flow acceptance.

The current FCFF models are `fcff_dcf-v2` and `transition_fcff_dcf-v2`, with
policy IDs `fcff_dcf-us-gaap-public-v3` and
`transition_fcff_dcf-us-gaap-public-v3`. The graph is `calculator-v2`; requirements
profiles `fcff-valuation-requirements-v3` and
`transition-fcff-valuation-requirements-v3` add required `non_operating_assets`.
Supply a complete classified amount excluding cash and operating working capital
from the same original and instant as cash. Missing scope remains missing;
never seed a zero to make an old release usable. The direct automatic mapper
does not approve this aggregate role. Preserve its abstention until an owning
classification policy is supported. Preparation rejects positive observation
overlap with cash/working capital; these checks do not infer complete semantics.
Existing artifacts and policies remain retained under their original identities.
Old model versions are refused by the current graph. Prepare the new model input
and calculate it after the current evidence checks.

The v3 initial policies supply eligibility metadata with no default assumptions
or market inputs. The earlier v2 bootstrap market inputs asserted approval
without actual evidence (#369). Their exact policy digests are revoked during
selection, including explicit pins; retain their original bytes and rows for
audit/backup. Startup adds new policy IDs and does not rewrite old immutable
records. Without separately admitted market evidence the formal composer returns
`requires_input` / `MARKET_POLICY_INPUTS_MISSING`. Automatic policy approval must
reproduce source/selection/time evidence before signing; generating a signature
cannot substitute for that evaluation.

Automatic FCFF inputs identify `fcff-forecast-composer-v5` in
`provenance.preparation_version`, which participates in the input digest. This
composer implements the declared `lease-treatment-v1`:
only current/noncurrent finance lease obligations enter the equity-bridge lease
deduction. Operating lease costs remain in FCFF; operating lease balances remain
required source observations without a second equity deduction. The lease
assumption's formula and fact IDs identify only the finance lease obligations.
Existing artifacts and approvals retain their original identities; prepare and
approve the corrected input before calculating it. Unknown lease roles still
abstain, and history thresholds remain unset.

Composer v5 retains the isolation of historical metrics, automatic preparation, manual
overrides and uncertainty estimation from caller/thread Decimal state. Calculator
and uncertainty execution use the declared `decimal-50-end-of-year-v1` policy:
50 digits, HALF_EVEN, exponent bounds -999999 to 999999, clamp 0, and traps for
InvalidOperation, DivisionByZero and Overflow. Each synchronous boundary gets a
fresh local context, restores caller settings/flags even on refusal, and never
changes the importing thread's context. Same-runtime result bytes under the
previous intended 50-digit context remain unchanged for the same calculator inputs.
The preparation version changes the prepared input identity, so existing approvals
cannot authorize a newly prepared input. The prior target-table precision34 was inconsistent with the released
model inventory; moving to 34 requires a separately versioned numerical/model
policy and replay evidence. Stored artifacts are never rewritten.

Explicit scenario and sensitivity execution also accepts
`assumptions.capital_bridge.<field>` for cash, non-operating assets, debt,
preferred stock, finance lease liabilities, noncontrolling interests and diluted
shares. Use the exact field names from `CapitalBridgeAssumptionsV1`; values must
be finite nonnegative numbers and diluted shares must be positive. All changes
within one scenario (or Monte Carlo draw) are applied together before validating
the resulting input and invoking the existing calculator. This permits paired
debt/conversion hypotheses and coupled WACC weights without calculating an
intermediate combination. Scenarios must name base, downside and upside exactly
once; sensitivity paths must be distinct. One-at-a-time sensitivity cannot
express a coupled hypothesis: use a scenario when operands must change together.

The complete parent request binds every scenario and sensitivity value to its
input digest. Saved uncertainty evidence includes
the full controls and resulting calculation artifacts; replay uses the pinned
runtime. Provisional input quality remains provisional. These execution paths
provide no source completeness, probability, claim bounds or release authority.
Automatic preparation still requires its exact source, capital and award gates;
a conditional policy needs its own versioned release/composer integration.

`conditional-capital-hypotheses-v1` defines that input policy's source-binding
prerequisite. Its pure assessment retains exact verified balance observations,
every released award observation, six unresolved claim/award roles and explicit
limitations. Preferred claims, convertible treatment, other common-equivalent
shares and award dilution each require differing numeric hypotheses across the
three scenarios. These are hypothetical stresses with no probability or proven
economic bounds. Debt and if-converted shares are mutually exclusive variants;
changing only a zero-exposure variant's tag does not establish sensitivity.
The policy asserts neither complete capital claims nor a complete award
inventory. Observed roles cannot be replaced by hypotheses.

The assessment validates snapshot/issuer/security/currency/date/mapping pins,
canonical fact digests, source availability, instant context, units and latest
eligible balances. Exact and conditional bridges share the same non-operating
asset scope and positive-observation overlap policy, including computed assets.
Full-valuation manifests may pin `conditional_capital_policies`, ordered by
snapshot manifest digest, with exactly one policy per declared security snapshot.
Each observation must match its declared fact digest. The canary checks the
entire released fact set through the same assessor and requires the conditional
requirements profile; only the three unresolved claim roles move to supporting
evidence. All observed balances remain required. An absent policy preserves the
existing manifest serialization. Issuer-only operating releases cannot carry
conditional equity inputs. Existing exact award and entitled-quote canary gates
remain mandatory. Automatic source-plan binding and the serving composer do not
yet consume the conditional policy; this increment grants no valuation authority.

Earlier requirements profiles `fcff-valuation-requirements-v2` and
`transition-fcff-valuation-requirements-v2` replaced the precomputed numeric
`dilutive_instruments` input with a release-bound award inventory. Raw observations
use `equity_award_quantity`, `equity_award_unrecognized_compensation`, and, for
options, `equity_award_exercise_price`. Each class retains its original facts and
dimensions. An inventory cannot count equivalent contexts twice or combine a
consolidated total with its class components.

Original parser scope remains intact: an undimensioned observation may retain
`security_scope=unspecified`; an `AwardTypeAxis` observation may retain
`security_scope=segmented`. The signed inventory binds those observations to the
snapshot's reviewed security. Other security IDs, unknown scopes, and stock-class
or entity dimensions remain unsupported. Currency for a divided monetary unit
comes from its numerator (`iso4217:USD/xbrli:shares` retains `USD` and the exact
original unit); source facts are not rewritten to resemble prepared inputs.

For a quote-backed inventory, publish canonical `EquityDilutionEvidenceV1` as an
artifact with role `equity-dilution-evidence-v1`, and include the quote's original
bytes as an artifact with role `equity-dilution-quote-source-v1` in the same
signed data release. For a source-reviewed complete empty inventory, publish
`EquityDilutionEvidenceV2` with role `equity-dilution-evidence-v2` and its signed
coverage artifact. V1 retains its quote-required contract for existing releases.
The bundle binds one snapshot manifest, issuer/security/currency, complete
reviewed inventory, and explicit versioned dilution policy. Every inventory
fact must match the release's reviewed fact and mapping; every released award
observation must appear in the inventory. The read-only release canary and serving
path reject mismatches and missing source bytes. The formal composer applies the
treasury-stock method under the existing Decimal policy and preserves per-class
anti-dilution exclusions. Unknown performance conditions, missing inventory,
missing quotes for nonempty awards, stale/future evidence, and unsupported share
scope refuse complete or verified diluted-share preparation. For #500, the
valuation output contract is in [#500](https://github.com/sosodennis/value-investment-agent/issues/500).
Keep unresolved roles visible and do not label an assumed denominator fully
diluted.
The full bundle digest participates in the prepared input;
equal numerical share counts do not make different quote evidence interchangeable.
These contracts provide no independent review or release authority themselves.

### Inspect retained ownership filings

Use `scripts/inspect_sec_ownership.py` to transcribe accession-bound Form 3/4/5
originals and amendments already saved by `RetainedSecSourceAdapter`. This is an
offline source inspection step before inventory reconciliation. It makes no HTTP
requests, publishes no snapshot and grants no mapping or release approval.

The external `SecOwnershipRequestV1` manifest pins the exact clean commit, issuer
CIK, valuation cutoff and ordered, distinct sources. Each source supplies its
accession, form, original SHA-256, acceptance timestamp, filing date and retained
capture timestamp. The content root is the existing `FilesystemContentStore`
root containing those original `.bin` objects. Keep this manifest, source bytes
and generated reports outside Git.

```sh
PYTHONPATH=fundamental-service/src:scripts \
  uv run --frozen --project fundamental-service python scripts/inspect_sec_ownership.py \
  --manifest /absolute/evidence/ownership-manifest.json \
  --content-root /absolute/evidence/content \
  --output-directory /absolute/evidence/ownership-reports
```

The source parser checks header/XML issuer, accession, form, reporting owners and
period and converts SEC header acceptance from America/New_York. Parser profile
`sec-ownership-source-v2` retains separate filing/change/document/header dates;
later envelope dates retain a warning and conservatively delay availability until
the following local midnight. An envelope date before the change date refuses.
Unsafe XML and ambiguous
documents refuse. Every source remains in the result, including missing bytes,
future originals, amendments and filings with no derivative rows. XML locators,
verbatim field values/codes, owner totals, footnote references and text retain
their original meaning. A transaction date or A code does not establish a new
grant; post-transaction holdings do not establish per-strike quantities.

The report records exact commit, runtime versions, input/output digests and both
full-submission/XML digests. Publication uses the existing locked temporary-file
and atomic-rename publisher; identical repeats return `wrote=false` without
rewriting artifacts. `parsed` establishes source transcription only. The report
always retains `complete_inventory=false`, `mapping_approved=false` and a null
history threshold. Insider filings alone do not establish company-wide coverage,
and an amendment requires reconciliation with its original before financial use.

- A missing snapshot or artifact returns `SOURCE_UNAVAILABLE` or a stable
  not-found code. The caller receives an unavailable/degraded result and must
  not calculate locally.
- Restarting the container reconnects to PostgreSQL and reopens the
  content-addressed volume. Metadata publication is immutable and concurrent
  idempotent; retain evidence artifacts and their source dependencies. Rebuild
  a damaged artifact as a new content-addressed generation and preserve the old
  record for audit.
- A missing, stale, or incompatible Fundamental schema keeps `/readyz` in the
  `not_ready` state. Apply the checked-in migration through the service-owned
  migration runner before retrying readiness; do not point the service at Agent
  tables or select a filesystem metadata fallback.
- Disk exhaustion is an operator alert. Stop ingestion, preserve evidence, and
  repair or expand the mounted data volume before publishing another snapshot.
  Do not delete referenced evidence.
- A request over the synchronous sample, forecast, body, rate, or deadline
  budget returns a stable error. There is no server-side job queue.

Inspect `/metrics` for source health, snapshot freshness, cache hit/miss/stale,
calculation latency and budget failures, quality status, abstention,
provenance/replay failures, and provider degradation counters. Metrics are
process diagnostics only and do not replace release evidence or calibration
reports.

## Stop and clean up

```sh
docker compose -p value-investment-agent-270-integration \
  -f compose/verification/docker-compose.issue280-operations.yml down
```

Keep the named volume unless the issue's disposable verification data has been
recorded and a rebuild from captured public snapshots is available. Never use a
global Docker prune command for this service.


### Released FCFF Decimal isolation

The existing preparation, historical-metric, manual-override, calculator and
uncertainty boundaries execute in a fresh local Decimal context. The released
`decimal-50-end-of-year-v1` policy remains 50 digits, HALF_EVEN, exponent bounds
-999999 to 999999, clamp0, and traps for InvalidOperation, DivisionByZero and
Overflow. Importing the calculator does not change the importing thread. Every
boundary restores caller settings and flags after success or refusal, including
fresh worker-thread calls.

This fixes ambient-context drift while preserving the intended 50-digit FCFF
formulas, public schemas, model identities and canonical results. Stored
artifacts are not rewritten. It does not include the
separate #361 lease/composer-version/provider changes. A precision34 migration
requires its own versioned numerical policy and evidence; the former target
table contradicted the model inventory's released50-digit policy.

## 主要年度三表

`fundamental-prepare-statements` 沿用 annual discovery、original preparation、SEC ingestion、canonical facts、mapping approval、release canary 與 compare-and-swap activation。它不執行 Agent 或估值，也不取得報價與市場資料。正常新請求由 retained selected-schema import 與原件 namespace 選取已配置 US-GAAP runtime，再由 Arelle 保存的主表 presentation／calculation、概念語義及可見 fact occurrence 產生來源定位。無須逐公司或逐份加入 registry。明確缺少 parser structure 的新請求回報 `STATEMENT_STRUCTURE_REQUIRED`，不降級到人工登錄規則。歷史明確釘選的 reviewed 請求保留原判定及 wire identity。

先以正式 image 與相同資源設定讀取 runtime pins：

```sh
python -m fundamental_service.statement_preparation_runner \
  --source-revision "$IMPLEMENTATION_COMMIT" --print-runtime-pins
```

使用輸出的 `mapping_policy_digest` 配置既有 automatic mapping evaluator；使用 `verification_suite_digest` 配置既有 release verifier。`statement_profile` 必須完整放進 `AutomaticStatementReleasePolicyV1` 部署 JSON。`validation_profile_digests` 使用輸出中已配置的 V18／V31 runtime digest，排序並去重。此 policy 不含估值 model 或 market policy。Trust roots 仍由 `FUNDAMENTAL_DATA_RELEASE_TRUST_ROOTS_FILE` 載入；兩個 private key 皆須為各自部署角色的 Ed25519 PEM。

```sh
python -m fundamental_service.statement_preparation_runner \
  --cik 0000320193 --cutoff-at 2024-11-02T00:00:00Z \
  --source-revision "$IMPLEMENTATION_COMMIT" --original-count 5 \
  --mapping-evaluator-id "$MAPPING_EVALUATOR_ID" \
  --mapping-version annual-statements-v1 \
  --mapping-private-key /run/keys/statement-mapping.pem \
  --release-policy /run/config/statement-release-policy.json \
  --release-private-key /run/keys/statement-release.pem \
  --actor "$OPERATOR_SUBJECT" --organization "$ORGANIZATION_ID" \
  --activate --expected-revision 0 --timeout-seconds 7200
```

組織須同時通過既有 SEC acquisition、release publish 與 activation 授權。未提供 `--activate` 時只發佈 immutable candidate 並以正式 application read 讀回。輸出包含 discovery、original preparation、candidate refs 和 `response.data_release_manifest_digest`；workspace 以 signed `POST /v1/data/annual-statements`、該 digest 與相同 cutoff 讀取。Artifact body 不包含 enclosing manifest digest。

同一份 discovery 固定全部 originals，再按每份原件的實際 US-GAAP namespace 選唯一 configured catalog。V18 的 `FUNDAMENTAL_SEC_DQC_V18_RULESET_CATALOG_PATH` 與 V31 catalog 分開。每份 original 保留自己的完整 runtime、validation 結果及失敗原因，年度失敗不以較舊方便原件替代。不同 source revision 或新 capture 產生新 evidence identity；既有正式 adapter 僅在自己的 retained receipt 規則成立時重用 bytes。

原件 security selection 預設使用 DEI v6，歷史 DEI namespace 仍須與同份原件的 issuer、period、class axis 和配對 title 一致。保留的 v5 請求繼續使用原判定。新 annual mapping v46 將完整 installed statement profile 與 `source-structural-primary-rows-v1` 用途綁定至 batch 及逐項決定；一般 valuation mapping 不因此取得年度權限。歷史 reviewed 路徑保留 v45 的年度貨幣行項 canonical issuer scope，並讓已批准的 primary FX concept 及 locator 沿用同表 cash-balance basis。原始 FX tag、parser scope 及真正不同 cash definition 的拒絕保留；股數與每股角色不自動取得 issuer scope。

Microsoft FY2020 的 HTML block LF 表示差異只由 `sec_html_representation_registry.py` 中的單一來源登錄批准。登錄綁定原件 hashes、精確 offsets、schema/context proof、V18 profile 與 taxonomy cache。未知表示差異回報 `SOURCE_HTML_REPRESENTATION_UNREGISTERED`；profile/cache 不符回報 `SOURCE_HTML_REPRESENTATION_RESOURCE_SCOPE_MISMATCH`。不得藉由補登 hash 或忽略拒絕來取得資料資格。新登錄需先核對原文、submission、ZIP、schema 和內容語義，提交獨立審閱證據，然後更新 policy pins 並重新驗收。機器 proof 位於 `tests/fixtures/sec-integrity/msft-2020-html-block-representation-proof.json`，來源 bytes 仍依既有 capture 流程保留與重取。

重跑相同 retained inputs 與版本會重用 publication；新原文 hash、parser input、profile、mapping 或 executable pin 需形成新輸入。主表證據不足、金融 SIC、錯 namespace、缺 validation、cutoff 不符及資料毀損均具名拒絕。收入須同時具備唯一合併主表、完整競爭行項及適用總額計算關係；名稱、相同金額、空 dimensions 或單一加總不能授權。五年度為 coverage 目標，`supported_history_threshold` 維持 null。正式成功仍須核對服務數字、每格來源、partial 結果與 workspace 行為。

新 preparation 預設使用 `us-gaap-nonfinancial-annual-v4`、
`source-cash-relations-reported-decimals-v4` 及 mapping policy v52。
現金流的七項 observation 各自保存 `cash_scope` 和 `cash_proof_ref`，年度結果
以 `cash_evidence` 保存每個原件及確切年度的七項決定和五項關係。Cash scope
分開表達 restricted cash、disposal group 和 discontinued operations 的
including、excluding 或 not_specified。概念定義綁定確切 taxonomy namespace
及完整官方 documentation digest，不能跨年度套用 QName 字面意思。

讀回新 publication 時，核對期初、期末、reported change、FX 的原值與 scope，
再核對五項 reconciliation 的 applicability、operands、來源及披露精度。
主表未獨立披露 FX 時保留 missing，三活動小計及 endpoint 關係可各自成立，
完整含 FX 關係保持 unresolved。整個年度金額欄的其餘 observation 必須由
可見 section、exact namespace presentation 路徑及適用 activity calculation 路徑
正面分類；未知、nil、缺精度或衝突金額不能因已有成功 FX 而略過。
不同 disposal 或 discontinued scope 沒有
原文 bridge 時，即使差額為零也保持 unresolved。現金流口徑不改寫資產負債表
cash 或估值 cash 的定義。舊 v1、v2 profile 和 publication 保留原 bytes；
明確歷史重播使用另行釘選的 #612 execution qualification。

V4 的跨表 proof 使用 `source-primary-cash-relations-v2`。`members` 保存每張
實體表格的原始身分、年度欄、header witnesses、完整 row digests 及 occurrence
ordinals。`placements` 另外保存邏輯順序、完整 presentation path 和精確來源
cell，不改寫原始 row index。只有完整 graph partition 且所有候選均已判定時才
準入。同文件以外的延續、不完整鏈或競爭候選維持 refusal。Composition 必須
另有來源關係，不能將 primary members 當作補充 composition 表。

檢查拒絕時，先讀 `candidate_diagnostics`、row decisions 和 retained original。
`STATEMENT_CASH_DISCLOSED_NOT_ADMITTED` 表示來源中有可定位披露，但尚未
成立準入證據。它不是 filing-wide nondisclosure。沒有延續 claimant 的單表
來源仍可使用嚴格 V1 proof。明確 V3 profile 保留原本單表政策。

驗收工具 `scripts/cash_continuations.py` 使用固定六案例 cohort。`run` 保存每個
cold、repeat、saved read 及 audit 的 command、exit、input/output digests 和
observer bytes。中斷後以 `resume` 和原 `selection.json` 續跑，保留已完成階段
及全部失敗，不重建已成功 cold 的 store。`verify` 重用來源、cash/equity、
repeat 和 bounded saved-read comparators。獨立 oracle、relations 和 review
index 必須綁定同一 cohort；工具不寫入 facts、mapping 或 publication。

`verify` 預設要求六案均發布，原 `complete` 欄位及退出碼保留此定義。
`--require verified-outcomes` 另要求六案均有實際執行與綁定的非作者審閱。
來源拒絕只有在 owning validation、適用 blocking rule 及完整 parser dependencies
重現後才計入 `all_outcomes_verified`。未執行的現金準入、金額比較、repeat、
saved read 及 release reproduction 保留 `not_run`。此模式不代表正向現金覆蓋。
`independent_positive_cash_coverage` 另外要求獨立案例通過 V2 多表證明及七項
精確來源比較；上游拒絕或 V1 單表結果不能令此欄位成立。

新 preparation 的 mapping policy v49 同時支援既有 GrossProfit bridge 與
`OperatingIncomeLoss = Revenues - CostsAndExpenses`。兩種表示共用完整主表
amount census、確切 QName/期間/issuer/USD/precision 與候選保護，再獨立核對
披露精度內的等式。額外正向 contributor（含零）、重複或矛盾網路、未分類金額、
nil/dash/untagged cell 或 parser omission 保持拒絕。`CostsAndExpenses` 不填入
cost_of_revenue，也不反推 GrossProfit。Statement profile 與 generic valuation
revenue 是分開的用途契約。更新部署時重新讀取 installed runtime pins；舊的
mapping signature 不授權新執行。

#622 的獨立 comparator 使用 `verify_automatic_admission.py --source CASE EVIDENCE`。
EVIDENCE 由 installed store 讀出原本的 `sec-original-issuer-evidence-v1` 與
`primary-statement-scope-v1`，使用 `original` 和 `primary_scope` 欄位。比較器逐個
required income cell 核對 retained refs，核對三個 direct inputs 的原件身份、
namespace、年度、精度、同一可見主表、完整 operating graph，以及 expected missing
與三表 checks。它不 import production accounting helper，也不授予整張 issue 或
完整三表資格。原文與 Decimal 答案仍須事先獨立固定。

收入與營業利益可供既有 operating margin 使用，但不是完整三表 VERIFIED 的證明。所有 25 行與三表均保留，缺失、unsupported 及 reconciliation 失敗仍影響原有整體品質；不得將 `abstain` 或 provisional 改標為完整成功。歷史四份 release 的原始 certificate 不變；其明確重播 capability 使用另行釘選的 execution qualification，執行 source drift 仍拒絕。普通保存結果讀取不走完整重播。

年度 profile v2、v3 及 v4 的 balance reconciliation 保存 `equity_evidence`。其中
`total_equity` 仍是母公司股東權益；永久 NCI、temporary equity、包含關係、
原文定位及未披露 scope 由獨立的 statement accounting evidence 表示。
讀取 publication 的 reconciliation 可查到完整組成或具名拒絕，無須重跑 parser。
新 parser execution 保存完整 table cell census、explicit nil 及 calculation1.1
關係。舊 report 缺少必要來源證據時，新的 preparation 必須重新解析原件，
不能修改舊 report 或把缺失當零。部署 policy 與 machine authority 必須使用
目前安裝版輸出的新 profile、mapping、validation 及 verifier pins。

## 建立季度來源的 diagnostic focus witness

先配置獨立 fiscal acquisition owner。完整設定 `FUNDAMENTAL_FISCAL_SEC_TAXONOMY_CACHE_DIR`、`FUNDAMENTAL_FISCAL_SEC_TAXONOMY_MANIFEST_ID`、`FUNDAMENTAL_FISCAL_SEC_TAXONOMY_VERSION`、`FUNDAMENTAL_FISCAL_SEC_TAXONOMY_CACHE_SHA256`、`FUNDAMENTAL_FISCAL_SEC_SUPPORTED_FILING_YEARS` 與 `FUNDAMENTAL_FISCAL_SEC_SUPPORTED_FILING_FORMS`。沿用部署的共享 SEC contact、EDGAR、XULE 與完整 DQC catalog pins。年度 owner 保留自己的 cache 與 forms。Fiscal CLI 缺少 fiscal owner 時回報 `FISCAL_VALIDATION_UNCONFIGURED`。

由部署 operator 提供兩個檔案，並以唯讀掛載交給服務。

- `FUNDAMENTAL_FISCAL_FOCUS_AUTHORITY_FILE` 指向 `FiscalFocusValidatorAuthorityV1` JSON。它包含實際機器 `authority_id`、`principal_id`、role `fiscal-diagnostic-focus-validator-v1`、raw Ed25519 公鑰的 base64、`status` 與含時區的 `valid_until`。部署設定是 trust root，CLI 不接受 caller 傳入角色或公鑰。
- `FUNDAMENTAL_FISCAL_FOCUS_PRIVATE_KEY_FILE` 指向對應的 Ed25519 PKCS8 PEM。限制檔案權限為 `600` 或更窄。兩個配置檔皆須是非 symlink 的一般檔案，且各不超過 16 KiB。缺檔、錯格式、非一般檔案或不符角色均具名拒絕。

以相同固定 source revision 取得 retained discovery 與原件 validation。`discover` 使用 `--cik`、`--valuation-timestamp`，`validate` 使用 `--discovery-artifact-id`、`--accession`，`read` 使用 `--artifact-id`。這些命令由 `python -m fundamental_service.fiscal_source_runner` 執行，共用必要的 `--source-revision` 與 1 至 1800 秒的 `--timeout-seconds`。

需要以目前版本重新驗證保留原件時，使用 `validate-retained --command-file`。命令 JSON 為 `fundamental.fiscal-retained-original-command.v1`，只接收 `retained_validation_ref`，其 role 必須為 `fiscal-original-validation`。Service 從該 validation 取得原 discovery、完整 receipt 集合及 body hashes，透過既有 capture owner 讀取 exact bytes，禁止 provider fallback，再執行目前 parser 與資源 pins。缺原件或 receipt 不符即拒絕。新 validation 使用不同 artifact identity，`retained_source_ref` 綁定原 validation；舊 bytes 和 source revision 保持。相容的 Service readers 必須一起部署，此 lineage extension 不提供舊 reader 混版讀取保證。

Content root 為 `FUNDAMENTAL_SERVICE_DATA_ROOT/content`。跨 runtime 恢復時先核原 tuple、receipt、hash 與長度，沿原版本的 persistence owner 備份及恢復至空隔離庫，再走正式 migration。不同 capture 可能使用同 receipt ID，不能合併覆寫。V1 備份不可改標 V2。參見 [#557 原件恢復紀錄](../../docs/acceptance/issue-557-retained-original-recovery.md)。

原件必須已完成完整 EFM/DQC、metadata matched，且 raw refusal 只有唯一 active `DQC.US.0015.5970`，才能建立 witness。

```sh
python -m fundamental_service.fiscal_source_runner \
  --source-revision "$IMPLEMENTATION_COMMIT" --timeout-seconds 900 \
  focus-witness --source-artifact-id "$FISCAL_ORIGINAL_ARTIFACT_ID"
```

輸出 `evidence` 是 signed witness，`publication` 保存 immutable artifact 身分與 `wrote`。服務重建完整 parser inputs，對必要的雙表示執行受限官方 validator，再比對全量 facts、findings 與唯一 actual focus。重試相同 retained inputs、build 與 key 會重用相同 signed bytes。

```sh
python -m fundamental_service.fiscal_source_runner \
  --source-revision "$IMPLEMENTATION_COMMIT" --timeout-seconds 900 \
  read-focus-witness --artifact-id "$FOCUS_WITNESS_ARTIFACT_ID"
```

讀取重驗來源、完整 dependencies、資源、build、簽章、目前 authority 與期限，並在回傳前再次檢查。它不重新取得原件或執行 validator。Authority 可透過部署配置撤銷。Witness 最長有效 30 日，且不得超過 authority 期限。已過期或撤銷的 witness 不能以原簽章繼續 current read；新 build、來源或 key 需要新證據身分。

所有命令在同一 absolute deadline 內處理 metadata、lock、worker、publication 與 stdout pipe 寫入。消費端停止讀取時，命令到期即停止等待，以 stderr 的具名 JSON 和 exit 2 結束。失敗可能已送出部分 stdout bytes，僅 exit 0 的完整 JSON 可作成功輸出。這份 witness 只證明來源診斷。原 raw active finding 與 blocking 保留，季度或 TTM 展示仍需獨立分類與分權 release decision，年度及估值資格沿原政策。

## 固定季度與 TTM candidate 給獨立審閱

`prepare-candidate` 執行既有 fiscal mapper 與 projector，簽署整個 candidate 的實際 preparation 結果。它不授予 display release、年度資料或估值資格。Raw-refused source 仍需要 source owner 的正式 preparation、focus witness 與獨立 accounting classification。這些 producer 的部署與實質審閱必須另外完成，candidate 簽章不能替代。

先保留前節的 fiscal acquisition、PostgreSQL history 與完整 resource pins。部署配置下列檔案。命令不接受 key、principal、role、job 或 epoch overrides。

- `FUNDAMENTAL_FISCAL_AUTHORITY_DEPLOYMENT_FILE` 指向 `FiscalAuthorityDeploymentV1` JSON。Root、provisioning refs 與 active grants 必須已由 authority owner 正式建立。
- `FUNDAMENTAL_FISCAL_CANDIDATE_AUTHORITY_ID` 選定 roster 中的 `machine` principal 與 `source_preparer` grant。
- `FUNDAMENTAL_DATA_RELEASE_TRUST_ROOTS_FILE` 保留 fiscal mapping evaluator 的當前公鑰與 `fiscal_mapping_policy_digest()`。
- 寫入 process 另掛載 `FUNDAMENTAL_FISCAL_CANDIDATE_PRIVATE_KEY_FILE` 與 `FUNDAMENTAL_FISCAL_MAPPING_PRIVATE_KEY_FILE`。使用各自對應的 Ed25519 PKCS8 PEM。私鑰檔須由該 process 的 OS user 擁有，權限為 `600` 或更窄。部署檔須是非 symlink 的一般檔案，大小不超過 1 MiB。

`command.json` 必須符合 `FiscalPrepareCandidateCommandV2`。必要欄位為 `command_id`、完整 `discovery_ref` 與含時區的絕對 `expires_at`。`security_id` 是可選 selector。`classification_bindings` 按 `source_validation_ref.artifact_id` 排序，每個 raw-refused source 提供一組 exact source、witness 與 classification refs。不得提供財務 rows、公式、期間 labels 或簽署者身分。

```sh
python -m fundamental_service.fiscal_source_runner \
  --source-revision "$RETAINED_SOURCE_REVISION" --timeout-seconds 60 \
  prepare-candidate --command-file command.json
```

輸出 `evidence` 為 `FiscalStatementCandidateV3`。其 signed body 包含唯一 `FiscalCandidateContentV2`、原 discovery 與 validation pin、全部 source uses、mapping approvals、projection、period 與 row lineage、實際 machine execution 及 issuance context。Preparation executable digest 與原 source revision 分開保留。Job ID 由部署能力產生，真正的信任根是 deployment grant、key custody 與固定 builder 程式。

從 `publication.artifact` 保留完整 ref，指定 role `fiscal-statement-candidate-v3`，寫入 `candidate-ref.json`。Ref 同時包含 stable artifact ID、content hash 與 media type。

```sh
python -m fundamental_service.fiscal_source_runner \
  --source-revision "$RETAINED_SOURCE_REVISION" --timeout-seconds 60 \
  read-candidate --candidate-ref-file candidate-ref.json
```

讀取 process 使用專用的 `read_only_operator_lifespan` 與 `PostgresMetadataStore.start_read_only()`，只檢查現有 schema 和 capabilities。它不執行 migrations 或發布 model、policy catalog，即使一般服務配置允許 auto-migrate。缺少 prerequisite 時具名拒絕並關閉資源。部署 reader 使用只有 SELECT 的資料庫角色與唯讀 content volume。

Content 和 artifact reader 只驗現有 registration 與 byte length。缺 registration 或長度不符即拒絕，不自動 INSERT、repair 或更新 retained journal。一般服務和寫入 operator 保留原 publication 與 recovery 行為。

跨 UID reader 的部署在所有 writer 與 restore process 設定同一個 `FUNDAMENTAL_SERVICE_CONTENT_READER_GID`。未設定時維持 private publication，新檔案0600。空值、非法 GID 或 publisher 不屬於該群組時回 `CONTENT_PUBLICATION_ACCESS_UNAVAILABLE`，不降回 private。此群組可讀整個 content root，部署必須信任其全部成員。API 與 fiscal authority 的授權檢查仍各自執行。

同一 content root 使用單一非 root publisher 數字 UID。Registry、source preparer、classifier 與 release 各自位於獨立 container、PID 與 mount namespace，只掛當次 operation 所需的 owner-only key 和 DB secret。Installed code、installation 與 orders 由部署 owner 保護。每個 container 設定 `cap_drop: [ALL]` 與 `no-new-privileges`，不掛 Docker socket、宿主 `/proc` 或他方 keys。Reader 使用另一 UID，加入 reader GID，無 key，DB 只有 SELECT，content mount 唯讀且沒有另一個可寫別名。

隔離驗收 runtime 可將多個 writer DB logins 合併為一個非 admin writer role，另保留一個 SELECT-only reader role。合併前核對實際 ACL 聯集、影響範圍與 reader 的有效權限，並在各 installation 寫入實際 writer role。此選擇減少部署帳號與 secrets，仍保留 source preparer、display approver、registry 與 release 的簽署身分和必要獨立性。不得將隔離環境的判定直接推廣至 production。

已核對的部署以正式 owner 命令推進來源、candidate、display、release 與 read，不另增逐步人工批准或重複角色審閱。變更權限、keys、來源或契約時，重驗受影響邊界。最終獨立審閱與實際產品驗收仍須完成。

Group publication 的新 content root 與 hash directory 由 publisher 擁有，GID 為 reader GID，mode0750。新 bytes 在原子發布前於 temp FD 設定 GID 與0640並 fsync。Restore 使用同一政策，staging directory 保持 owner-only。部署 owner 另行確認 root 以上路徑可供 reader traversal。所有既存目錄與物件只驗不修，不符時回 `CONTENT_ACCESS_INSTALL_REQUIRED`；OS 拒絕讀取回 `SOURCE_BYTES_FORBIDDEN`，不是 revoked 語義判定。

既存 private content 只能由部署 owner 依本次明列的 exact registered inventory 一次安裝。先核每筆 hash、length、regular file、publisher owner 與 root confinement，再只調整列明 bytes 和必要 root/hash directories 的 GID 與上述 mode。保留 bytes、mtime、metadata refs 與原授權期限，記錄 inventory digest 及前後 bytes digest。不要遞迴掃 root bulk chmod，也不要在每次 CLI 後修復。安裝中斷時依同一 inventory 重試；尚未安裝的內容繼續具名拒絕。舊 grant 自然到期仍須拒絕 current，新 current 正控使用真正 fresh order，不修改舊 signed bytes 或時間。

讀取 process 只需要 public deployment、mapping trust 與適用的 focus authority。它不載入 candidate、mapping 或 focus 私鑰，且沒有 history append、checkpoint 或 seal 能力。它驗證 signed V3 correctness，沿各原 owner 的 typed roots 重導完整 current closure，讀取全部 bytes、retained origin、registration、resources、當前 authority/provider 與 policy，再於一個有界 PostgreSQL snapshot 核對全部 metadata、storage、heads、sealed entries 與 current epoch。純會計與 projection 正確性由同版本的完整 preparation 承擔，不把簽章當成當前權限。Source、classification、witness、grant、build、policy、expiry 或任何 binding 改變均拒絕。Raw parser action refs 保留原 owner 驗證的 evidence，不會創造未參與的 preparer、focus validator 或 classifier。

相同 command 重試保留首次 signed bytes、execution、expiry 與 source identity。變更 command scope、pins 或 expiry 必須使用新 command ID。若 `FISCAL_CANDIDATE_SIGNING_OUTCOME_UNAVAILABLE` 表示 signing intent 已留存而沒有可證明的 durable signature，該 command 不再重簽。用新 command ID 執行真實新工作。已留存 signed bytes 的同代重試可續做缺少的 publication history；純讀不補寫。Restore 後舊 candidate 或 signed orphan 保留原 issuance，不能靠新 append 取得 current。新的本代 command 需要真正本代 invocation 與有效 grants。

這個入口只回 current preparation 結果。Historical source、witness 與 classification replay 尚無完整 owning port，因此沒有 candidate as-of approval 入口。正式 display decision、outer release、authenticated API 與 workspace 驗收仍是後續 gate。

Fiscal display 與 release 的 current 起末觀測會沿 candidate reader 的公開 `current_configuration_digest()` 重新讀取當次 configuration，包括實際 accounting accreditation provider。這個 digest 只供當次內部觀測，不是持久 permission token 或快取。Provider 在 display/release 最後回傳前改變即拒絕。Raw-pass source 不依賴 Microsoft accreditation；classified source 仍須完整驗證其 provider、原件、accreditation 與 accounting basis。

Typed fiscal read 的每筆 `evidence.source_uses` 含 `source_document`：`issuer_id`、`accession_number`、`primary_document_url`、`primary_document_sha256` 與 `archive_member_sha256`。HTTP 原件 hash 保留 URL bytes 的身分；archive member hash 保留 mapping locator 的身分，兩者沿原 normalized relation 驗證，不假設相等。Candidate owner 在當次完整 source closure 與 mapping 後產生 immutable document observation，沿原 current finish 傳給 release。Release reader 核對 exact source-validation ref、source binding 與同一最後整體 read set，直接投影已驗證的 SEC 原件 claim；不使用跨請求快取。下游可連結該原件並顯示 locator，不自行推算 URL，也不公開 raw SEC body 或 accounting policy capsule。Observation 的來源 artifact、binding、issuer、accession 與原件 hash 必須符合該 inspection。

更改 producer persistence closure 或 release source 後，重新產生正式 build 身分、accreditation、installed orders 與 release trust bindings。保留舊簽章和舊 source revision；不得用新 digest 重新標記舊證據。本地 retained-adapter / UUID PostgreSQL 測試不替代正式 SEC materialization、installed custody、cohort 或產品驗收。


## V3 candidate 與 V2 fiscal release 的 correctness/current 邊界

Display review uses the trusted machine release approver with
`principal_kind=machine`. The machine checks the full projection and source
lineage. Routine display publication does not wait for human sign-off.

Prepare command 維持 `fundamental.prepare-fiscal-candidate.v2`，locator 與 intent 維持 V2，candidate role 維持 V3。`FiscalCandidateContentV2` 固定每個 source 的 retained-input binding、無條件 basis review，以及真正交給 projector 的完整 `projection_input_ref`。Full preparation 的 source/parser、mapping、classification/accounting 與 basis/projection owners 會記錄實際消費，與另一條 typed current traversal 逐 owner/use path 比較。缺 origin、basis/input root、非首來源、版本、角色或任何 consumed edge 均拒絕新 proof。

Candidate signing marker 使用 `fundamental.fiscal-candidate-signing-intent.v3`，只保留 exact `intent_ref` 與 signing body 的 `body_digest`。完整 body 留在 signed candidate outcome。Marker 仍須 durable-before-sign 與 first-writer CAS；current finish 從完整 signed body 重建 digest，核對 durable marker、dependencies 與 current closure。舊 V2 marker 不重標或轉簽。

Display review 使用 `fundamental.fiscal-display-review.v3`，scope 固定 exact candidate ref/digest、content digest、完整 projection digest、display policy/executable 與獨立 reviewer execution。完整 content 與逐 node/observation digest 不再重複嵌入 review；實際 inspection 仍遍歷完整圖、Decimal、公式、期間、PIT 與來源，簽署及 current read 再做 exact inspection 比較。Decide command、decision 與 signing role 使用 V3；request 與 reviewer execution 的未改形狀維持 V2。Display signing marker 仍保留完整 decision body。公開 `fundamental.fiscal-statements.v2` shape 不變，Service 與生成 Core consumer 的 nested decision `ArtifactRefV1` 必須為 `fiscal-display-decision-v3`。舊 evidence 保留原 bytes、版本與判定。新版 reader 不向後相容於含 V2 decision 的舊 saved payload；沿用公開 V2 名稱不代表該相容性。本次 compact 部署僅使用隔離的 Service 與新 Core/App target 及乾淨 seed，不接入或原地升級既有 007d、原 Core DB 或 saved artifacts，也不刪除或 reset 它們；舊 WIP 保留原 executable/contract 與既有可讀、重播 scope。8 MiB derived aggregate、16 MiB source body、256 MiB distinct source、全 bytes/hash 與單一 deadline 不變。

公開 `read-candidate` 完成全部 current owners 與最後 readset/history/epoch/expiry/resource terminal 才成功。它保留 mutable resources 的 fresh full bytes、32 keys/2 MiB、單一 deadline 與 caller/task/context 邊界。`replay-candidate` 是明名的完整離線重播入口，仍真執行 retained ingestion、會計、mapping、basis、Decimal/期間/PIT/TTM。舊 WIP 必須用其原 executable/contract 重播，不能換標 V3 或用舊來源冒新 materialization。

Release installation/order 使用 V2。Installation 必須指定受保護的 `canary_configuration_file`。該檔為 `FiscalCanaryConfigurationV1`，固定獨立 `database_url_file`、預期 `database_role`、唯讀 `content_root`、完整 source settings、SEC request policy、parser resource policy 與適用的公開 accreditation selector。Credential 原文只在受保護檔案，不放 JSON 報告或 issue。缺設定不降回 writer DB。Canary 自建 metadata/content/source/candidate/witness/classification/display readers，沒有 signing job 或 key capability，來源只允許 retained bytes，缺少來源就拒絕，不擷取外網。角色核對 current/session user、可切換及繼承的 service write privileges、schema/sequence 與相關 security-definer surface；唯讀 wrapper 或 transaction flag 不代替真正 SELECT-only role。部署與正式窗口仍須實驗此角色與唯讀 content mount。

發布固定按 initial current、retain proposed envelope/checks、獨立 full readonly canary、成功 terminal、retain deterministic report、durable signing marker、workflow 簽 canary/checks/manifest/correctness/replay versions、fresh final current、原 same-transaction publication 順序執行。Canary report 不反綁尚未存在的 signature。Marker 已寫但 signature outcome 不確定時拒絕重簽。Activation 保留獨立 pre-CAS、terminal/seal、same-tx CAS、post-CAS 及 pointer wait 後的期限與 epoch 檢查。

Authenticated fiscal read 使用 `fundamental.fiscal-statements.v2`；saved workspace payload 使用 `workspace.statement-read.v3`。數值、Decimal、期間、DAG、missing 與年度契約不改。GET 固定一個 manifest，真 current 驗證 signed canary/proof，source-document/graph/rows 均在最後完整 readset 內投影，不重算財務。`FiscalReleaseReader.replay_canary` 才是正式完整重播入口。V1 retained fixture/origin 保原 bytes；V2 contract-migration fixture 另檔明標 synthetic，不代表正式 V2 materialization 或 commissioning。

### Source canonical 容量政策 V6 與 compact accounting V4

使用者針對固定Microsoft九來源核定 `fundamental.fiscal-closure-resource-policy.v6`：每個operation的distinct canonical source body總量為384MiB，source單body仍16MiB，derived單body及集合仍8MiB，metadata/commitments/footprints共4096 entries。這是累積計數，nested owner共用同一budget，不按source重設。超額仍在body read/decode前拒絕，期限、完整hash/current、權限與CAS不變。V5的原FAIL與原證據身分保留，新值只用於新operation；不能因程式更新就宣稱部署已採用或候選已通。

新producer的 `fiscal-accounting-replay-v4` 保存完整會計結果、來源/witness引用，以及validation、witness、scope、archive的exact commitments。原bytes仍由retained source owner保存；full verifier核對同一source並用原evaluator重現結果，沒有省略金融或來源驗證。V4封包上限256KiB，role與body protocol必須相符。舊V3只按原格式讀取，不重標為V4。更換版本前核對實際producer/policy/parser build與closure contract digest；依受影響owner產必要新execution/重簽，capture bytes、舊fixture/oracle及已發布immutable結果保原身分。

### Projection input/result 儲存 V2

新candidate將完整filing與basis observation在單一body內按canonical SHA去重，以ordered refs保存每份proof。儲存roles為 `fiscal-statement-projection-input-v2` 及 `fiscal-statement-projection-v2`，protocol分別為 `fundamental.fiscal-projection-input-storage.v2` 及 `fundamental.fiscal-projection-result-storage.v2`。既有owner按exact role讀取V1或V2，還原完整原typed model。Wire及還原後完整body各最多8MiB，derived累積仍8MiB；pool hash、missing/unused entries、proof slots、canonical bytes與deadline不符仍拒絕。

Artifact refs、candidate/envelope與dependency commitments使用儲存wire hash。Display/read的 `projection_digest` 使用完整解碼結果semantic digest，backup recovery沿相同解碼核對。兩種digest不可互換。明確prepare/publish/revalidation/audit才讀完整來源圖；UI及saved artifact讀取已保存immutable結果，不引入新重驗鏈。更新實際parser build或相關契約時沿既有owner產必要新execution，保留capture lineage、oracle、歷史verdict及已發布結果。
