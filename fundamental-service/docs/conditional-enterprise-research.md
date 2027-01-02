# Conditional enterprise value without a complete equity bridge

`capabilities.valuation.enterprise_research.research_enterprise_value` asks a narrower question when
complete capital-claim, award or quote evidence is unavailable: what enterprise
value follows from the operating forecast under each declared discount scenario?
It produces no common-equity value or per-share price. Missing capital claims
remain unknown. Full valuation preparation retains all its existing gates.
This EV-only endpoint does not define the #500 full-valuation output contract.
See [#500](https://github.com/sosodennis/value-investment-agent/issues/500) for
the partial, range, and refusal behavior of equity and per-share outputs.

The request pins complete canonical facts, snapshot/operating-source identity,
mapping and release references, model/policy versions, optional history window
and composite working-capital inputs. When no complete data release exists,
the caller explicitly supplies a null release reference. The internal
`fundamental.operating-forecast.v2` contract preserves that null in its input
and output identity. A snapshot digest cannot stand in for a release manifest;
a supplied release reference alone establishes no authority. Trusted full
valuation preparation still requires its real release evidence.
Research calls the existing #352
`prepare_operating_forecast`, which selects eligible annual facts, derives
metrics and composes the forecast. Tax comes from that preparation; a scenario
cannot override it. Operating refusals remain in every requested scenario.

Each named scenario carries the existing market-policy input schema, rationale
and evidence digests. Evidence must declare both as-of and available-at times,
each no later than the valuation timestamp. These references preserve the researcher's assumptions and lineage;
they do not authenticate source bytes, source-use permission, mapping review,
market-policy approval or release authority. The schema's name
`ApprovedMarketPolicyInputsV1` is shared with the existing internal composer;
accepting it here grants no approval. Scenario rationale must explain the
assumption and source limits. Source admission and trusted release remain
separate responsibilities.

The full calculator and research use the same `project_enterprise_nodes`
function. It evaluates the existing operating graph, WACC, annual discounting,
terminal value and enterprise value in the released 50-digit Decimal context.
The extraction preserves the calculator's node ordering, operation ordering,
formulas and model/numerical versions. Research also retains the composer's
terminal-growth gate against cost of equity. It never supplies dummy zero
claims or a dummy diluted-share denominator to call the full calculator.

Successful rows are `provisional_conditional_enterprise_value`; unavailable
operating evidence, undated/future market evidence and invalid discount
scenarios retain `abstained` rows and stable reason codes beside successful
siblings. Negative enterprise values, if produced by valid assumptions, remain
negative. Scenario counts do not increase independent issuer count. Results
are sampled conditional conclusions, without confidence intervals or global
bounds. `supported_history_threshold` stays null.

Requests canonicalize facts, scenario order and evidence references. Reports
retain the complete operating preparation, discount scenarios, model-spec
digest and input/output digests. Existing immutable artifact storage can persist
requests/reports by digest, using its locks and temporary-file/atomic-rename
writer. The research functions perform no I/O, signing, release activation or
HTTP orchestration. This is a callable research method;
it is not automatically substituted into production valuation preparation.

The authenticated Service route `POST /v1/valuation/enterprise-research` exposes
the same conditional scope. Its typed request selects a Service-owned snapshot,
a pinned data release (null only when the deployment permits unreleased
research), the selected ticker, model and policy identities, and explicit
discount scenarios. An issuer-only release additionally pins its immutable
release artifact and issuer source snapshot. The Service verifies that release
through deployment trust roots and requires its issuer CIK, reporting basis,
currency and valuation cutoff to match the selected ticker identity snapshot.
That security snapshot supplies the ticker binding, while the issuer release
supplies operating facts. `POST /api/v1/threads/{thread_id}/runs` accepts the
operation in the separate `enterprise_research_request` field and rejects a
request that also contains `valuation_request`. The root workflow passes the
intent to the Fundamental service-valuation workflow. That workflow sends the
snapshot and policy references plus scenario assumptions. The Service loads
canonical facts from its own repository or an exact verified issuer release and
applies the operating requirements profile before calling the shared research
method. The request does not accept caller-supplied facts or snapshots. The
report binds the Service-selected security identity snapshot, operating source
snapshot, valuation cutoff, selected canonical facts, release and
operating-forecast policy to its output digest.
Core persists a separate conditional-EV artifact and Workspace shows each
scenario's value, assumptions, market-policy evidence, and calculation nodes.
This artifact does not create equity or per-share values. Discount scenario
evidence remains unreviewed research input, and the report retains
`market_policy_authority`, mapping/release authentication, complete capital
claims, awards and quote entitlement as unestablished claims. The route grants
no full valuation, equity or per-share authority.

`fundamental-research-enterprise` persists this method through the Service's
existing evidence store. The default uses `FUNDAMENTAL_SERVICE_DATABASE_URL`
and `FUNDAMENTAL_SERVICE_DATA_ROOT`; request, result and execution references
then participate in the existing PostgreSQL/content backup and restore. An
explicit `--artifacts-root` selects offline storage. Missing Service storage
configuration fails without creating an implicit local cache.

```sh
fundamental-research-enterprise --request /outside-checkout/request.json \
  --request-digest <canonical-request-sha256> --source-revision <exact-commit>
```

The request file must contain exactly the canonical serialization of
`EnterpriseResearchRequestV1`. Validation, digest checking and official
evaluation complete before the command opens storage. Valid abstentions are
saved alongside successful scenarios. The receipt returns immutable request,
result and execution artifact references. Exact repeats return `wrote=false`
without rewriting prior artifacts; interrupted publication can resume from
already saved artifacts. Existing corrupt evidence refuses without repair.

Execution identity binds the canonical request, declared source revision,
actual installed Service source digest and Python/package/platform pins.
The source revision is an operator declaration, not an authenticated Git or
release assertion; exact-commit acceptance must separately establish that the
installed source matches the claimed commit. A changed revision, source or
runtime produces a different execution identity, even when the numerical result
is reusable. Output paths, run IDs, wall time and random values do not define
identity. This command grants no source rights, mapping/release authority or
threshold promotion, and does not turn a research result
into a complete equity valuation.
