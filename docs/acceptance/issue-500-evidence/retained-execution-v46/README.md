# V46 retained annual execution qualification

V46 qualifies the installed retained annual mapping loader after the issuer operating producer changed the executing closure. V45 remains the predecessor. V46 preserves the prior mapping and historical outputs and grants no new filing, mapping, release, publication, or valuation authority.

## Qualification identity

- Candidate product revision `66cd9c075d94fc2fd8390313f8cf13f7c3ce7645`.
- Installed V46 loader revision `0c0f31f20`.
- Predecessor V45 resource SHA-256 `d53e3ebcabdb82d46955aa991aa0b4eda96761fa4cbad6a0ece75ec6239c2c8d`.
- V46 resource SHA-256 `63e7385f6f4e0fb594023892d10ff461e1ceb37874a997ab5457d6b0906a24de`.
- The executing closure contains 80 files with digest `90b567b2c122cb6ecf6645036b0efb05cb40579295a893a6f7f4c16c29d61447`.
- The only changed executing source is `app.py`, from `365ae8688229c4af66ee77c0a0d68139bbd029ce939d2c5c95db07042c1e2d4a` to `829445c87ca110376be5622c583d1ad3a5d3f58f1d0d26e521dc0f41e6e4a77b`.

## Replay results

Candidate and installed-loader runs each reproduced 500 mapping decisions, with 490 approved and 10 abstained. Both mapping output files have SHA-256 `60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`.

Candidate and installed-loader historical runs each reproduced four annual publications and 20 issuer classifications. Candidate historical output SHA-256 is `6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa`. Installed historical output SHA-256 is `bb5469da37f0c8bb50a0a10931eecc20b7462fe2d1bcfa4312ec5b1cc4f605e4`. The outputs match after excluding the field that identifies whether the retained reprojection ran through the candidate snapshot or the installed loader.

The affected owner suites passed 165 tests. The [command receipt file](command-receipts.txt) records the failing controls, passing focused command, verifier, documentation checks, working directory, and exit codes. The [verification summary](verification-summary.json) checks candidate and installed loader outputs, predecessor identity, executing closure, and the qualification input and output digests.

The [working-capital role audit](working-capital-role-audit.json) records all six retained working-capital roles for FY2023 through FY2025 with source accession, raw and validation artifact hashes, period, unit, observation hash, mapping decision IDs and owner function. Every row is present and approved at the parser or automatic-mapping owner. Formal release admission stops at the first required role, `operating_current_receivables`, because no current canonical issuer-operating release or composite working-capital artifact is retained.

The [red working-capital binding attempt](working-capital-binding-attempt-v1.json) called the current `bind_working_capital_recipe` boundary with the retained CVR source identity and an empty canonical fact set after the retained volume scan found zero `CanonicalFactV1` shape candidates. It returned `BLOCKED`, `candidate_fact_count=0`, `policy_bound=false` and 21 missing binding reasons. This confirms the next owner gap is canonical fact admission with exact source, snapshot and mapping membership.

The [canonical fact rebuild attempt](canonical-fact-rebuild-attempt-v1.json) then loaded both retained validation artifacts and 12 approved working-capital mapping decisions through the current `original_rebuilt_facts` owner. It stopped with `SnapshotError: scoped mapping requires its exact approved parser report`. Current retained validation reports have replay digests `77fa71e6…` and `af54a9f5…`, while the mapping observation scopes require `bf6de516…` and `0f435bb1…`. No retained artifact for either required parser replay was found.

The same receipt records a retained mapping policy digest `b7f0e705…` and current policy digest `570733d6…`. Both parser report identity and mapping policy identity require requalification before canonical fact admission.

The read-only requalification audit then passed the two retained originals through
the current public `automatic_mapping.evaluate_automatic_mapping` entrypoint for
the six working-capital roles. It stopped at the first role,
`operating_current_receivables` for FY2024, because the retained source volume
does not contain an artifact that reproduces the report taxonomy manifest
`ad77a4354c9583657e18f6349c48d76e13da435c439edce7abf224bf332d8b82`. The
retained filing archive bytes produce different taxonomy digests for the two
reports. The exact command, exit code, current policy digest and per-source
identities are recorded in
[`working-capital-requalification-attempt-v1.json`](working-capital-requalification-attempt-v1.json).

The v1 attempt granted no canonical fact, release, calculation or valuation
authority.

The predecessor refusal was corrected after the retained mapping-input envelopes
were inspected. Those envelopes contain the exact taxonomy archive reference
`automatic-source-taxonomy-ad77a4354c9583657e18f6349c48d76e13da435c439edce7abf224bf332d8b82`
with content SHA
`291911c92cc5860a87c196428e5b1d26b931f721f70710ca20822e94e2773051` and role
`sec-taxonomy-cache-archive-v1`. The v1 failure therefore records an incomplete
audit input selection, not an absence of the retained cache. The corrected
current-policy requalification passed all 12 period-role bindings with zero
blocked rows. Its receipt is
[`working-capital-requalification-correction-v2.json`](working-capital-requalification-correction-v2.json).

Using those current mapping decisions, `original_rebuilt_facts` reconstructed 18
candidate facts covering six roles across FY2023–FY2025 in USD. The candidate
fact set digest is `95a7f2591861568d08fde730c0e6e8d85380966fdf0e3ec67e5ef25ad8b0c482`.
The exact values, accession and source hashes are in
[`canonical-fact-rebuild-attempt-v2.json`](canonical-fact-rebuild-attempt-v2.json).
The accrued-liabilities values changed under the current registered selector,
which sums accrued liabilities and employee-related liabilities. This is a
current-policy candidate result and still lacks trusted release admission.

The next required working-capital role audit approved the parent balances and
cash role, then stopped at the first required exclusion,
`current_finance_lease_liabilities`. Both retained inputs return
`unsupported-proposal`. FY2024 has generic operating lease liability facts but
no current finance lease fact. FY2025 has an operating lease current fact of USD
103,420, which does not establish a finance lease liability. The exact per-role
disposition is recorded in
[`working-capital-required-role-audit-v1.json`](working-capital-required-role-audit-v1.json).

To increase the bounded scope, the retained FCFF historical role audit then
covered the six annual duration roles and six working-capital roles across
FY2023–FY2025. All 24 current-policy mappings approved and
`original_rebuilt_facts` produced 36 candidate facts with three observations
per role. The candidate role receipt is
[`fcff-historical-role-candidate-v1.json`](fcff-historical-role-candidate-v1.json).
This advances historical role completeness and leaves formal FCFF admission
dependent on the working-capital exclusion, issuer release, and remaining #500
gates.

This is retained mapping and historical replay evidence. It does not establish a CVR operating release, valuation calculation, equity bridge, diluted-share denominator, or per-share result. The first unresolved product gate remains a deployment trust root bound to the current installed release suite, workflow, and key.
