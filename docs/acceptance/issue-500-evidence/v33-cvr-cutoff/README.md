# V33 CVR new-cutoff formal source attempt

This is a bounded, source-owner attempt for the named CVR issuer. It is not a
valuation-positive result. It records a new cutoff, a fresh SEC source screen,
and the official Service preparation refusal. The V32 cutoff and its evidence
were not reused as a product acceptance case.

## Frozen identities

- Issuer: Chicago Rivet & Machine Co., CIK `0000019871`, security `CVR`.
- Model: `fcff_dcf-v2`; annual period target: FY2025 ending `2025-12-31`.
- Source-owner cutoff screen: `2026-12-19T06:06:00Z`.
- SEC proxy: accession `0000019871-26-000010`, form `DEF 14A`, primary
  `cvr-20260402.htm`.
- Source capture commit: `51e40c4fec03e41aaa787efc88c29866337eab2e`.
- V21 retained annual policy was loaded by the built Service image. The first
  isolated runtime initially used the predecessor mapping trust root
  (`fc0e20c0...`); after the owner policy digest changed to
  `cb1e3c993b8e923c6d4f08f1a23c31a9be205074745ddbfeec44285ed7e5f192`, the
  runtime trust root was updated to that digest while keeping the same
  machine public key. The failed stale-root attempt is retained in
  `issuer-preparation-annual2.stdout` and its exit file.

## Source screen

`capture_v33_cvr_sources.py` exited `0` and captured four HTTP 200 originals:
submissions JSON, accession `index.json`, accession `index.html`, and the
definitive proxy. The manifest records capture times, availability, URI, raw
hash, compressed hash, and the cutoff. `verify_v33_cvr_sources.py` exited `0`:

```json
{"sources_hash_verified":4,"selected":{"proxy":1,"plans":0,"followups":5,"unique":6},"dated_outstanding_award_claims":[],"coverage_disposition":"insufficient_for_complete_dated_award_scope","positive":false}
```

Both SEC indexes bind the primary exactly once. The proxy reports 966,132 common
shares as of 2026-03-13 and no other class, but it does not state that no awards
remain outstanding at the valuation date. Its no-award wording is period-limited
compensation disclosure. V21 therefore correctly does not admit a complete
empty award inventory or a current share denominator.

## Official Service execution

The runtime used Compose project
`value-investment-agent-denniswong-500-cvr-v33`, host ports 19941/19942,
identity resolution enabled, and the pinned SEC/DQC/taxonomy resources. The
runtime tuple and readiness receipt are retained. `/readyz` returned HTTP 200
with `identity_resolution_configured=true`.

The first five-annual invocation exited `0` at the issuer runner boundary but
returned `status=blocked` with source-plan issues
`FILING_RUNTIME_INCOMPATIBLE` and `ORIGINAL_SOURCE_PLAN_FILINGS_MISSING`.
It produced no acquisition, release, calculation, or bridge artifact.

One bounded two-annual rerun was then executed. The first invocation reached the
formal preparation owner but refused the stale mapping trust root; this was a
runtime configuration failure, not a product result. After updating the
runtime-owned trust root to the current V21 policy digest, the rerun reused the
captured current source records and exited `0` with `status=blocked`.

Its official source-acquisition artifact is
`source-preparation-acquisitions:ac2374ab1e280e98cc21e12b233e104e70a46c6bfad135e3cc5260dd60fff1ac`
with content SHA-256
`eb9d149ab9f4fe61afa929f2a9e3363d831fd30f6889b617ea9642bd634ed47d`. Both
annual source outcomes have `quality_status=abstain` and
`source_coverage_status=verified`, but required capital/share facts remain
missing. The FY2025 accession has DQC/EFM and mapping refusals; neither annual
produces a canonical `common_shares_outstanding`, preferred, NCI, debt/lease,
capex or D&A role. No trusted release, calculation, EV/equity bridge, diluted
shares, per-share value, workspace waterfall, or Decimal oracle was produced.

The earliest product judgment still unproved is source-owned canonical capital
and share-role admission for this issuer/model. Independently, the new cutoff
proxy screen proves that dated complete award absence is also unavailable. The
restart condition is a source-backed original set that admits the model's
required annual/capital/share roles and a dated complete award/security scope;
only then should the Service release/calculation and real workspace waterfall
be attempted.

## Commands and cleanup

- capture: `capture_v33_cvr_sources.py ...` — exit `0`.
- source verifier: `verify_v33_cvr_sources.py` — exit `0`.
- five-annual issuer runner: `issuer-preparation.stdout` — exit `2` inside
  runner with typed blocked result.
- two-annual initial runner: `issuer-preparation-annual2.stdout` — exit `2`
  (`machine key and executable policy must match deployment trust roots`).
- two-annual corrected runner: `issuer-preparation-annual2-rerun.stdout` —
  exit `0`, official `status=blocked` result.
- runtime cleanup is recorded separately after this evidence packet is closed.

This packet preserves the refusal and does not change PR #671 from Draft or
`Refs #500`. It does not authorize a merge or issue closure.

The local `pre-commit run --files ...` probe was attempted but the executable was
not installed (`zsh: command not found: pre-commit`, exit `127`). JSON parsing,
source verification, and `git diff --check` passed. The final GitHub head gate is
therefore required before any delivery decision.
