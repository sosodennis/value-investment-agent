# CVR Q3 cash owner result

## Verdict

The public Fundamental Service route approved one retained CVR Q3 cash mapping.
It selected USD 633,933 at 2026-09-30 from the source-bound parser report for
accession `0000019871-26-000025`. The result is a quarterly mapping decision.
It has not entered a trusted capital release.

Issue #500 remains OPEN. This result does not satisfy the full capital bridge,
diluted-share, per-share, Workspace, or Decimal-oracle criteria.

## Source and parser identities

- Issuer: CVR, CIK `0000019871`.
- Accession: `0000019871-26-000025`, Form 10-Q, accepted
  `2026-11-06T16:31:34Z`.
- Primary document: `cvr-20260930.htm`.
- Primary raw SHA-256:
  `fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce`.
- Parser input SHA-256:
  `f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e`.
- Current parser report artifact and content SHA-256:
  `sec-parser-action-report-v1:ef0c475b262343098e74794bd3c5264d60903d07655cf8071355786e5603d338`.
- Normalized fact semantic digest:
  `ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b`.
- Valuation cutoff: `2026-12-26T08:30:40.918930Z`.
- Balance-sheet measurement date: `2026-09-30`.
- Current parser build implementation digest:
  `2d032348e1ec344818ef35a39d581e28f7f918bf4342caefb132fb25f2a3d017`.
- Current parser build runtime digest:
  `b8e3bf6595819fa6654ea041fa5ab6d3d14b2040c460caa4d079ba75887ddc8e`.
- Parser output schema digest:
  `2d0901c856da6b0e3ed317a445a479b47a63fdf003d5f3664f532ceed4b331a7`.

The normalized parser action references consumed by the route were:

| Role | Artifact ID | Content SHA-256 |
|---|---|---|
| Delivery | `sec-parser-action-delivery-v2:4217a31de26673425d4fdc804acf2ceb1789e25a87323a2aed0c904f17b6d425` | `4217a31de26673425d4fdc804acf2ceb1789e25a87323a2aed0c904f17b6d425` |
| Report | `sec-parser-action-report-v1:ef0c475b262343098e74794bd3c5264d60903d07655cf8071355786e5603d338` | `ef0c475b262343098e74794bd3c5264d60903d07655cf8071355786e5603d338` |
| Result | `sec-parser-action-result-v2:2bb1787bca93034ca06776a41a4b689eac3ed63a87ec7dd3b4abe4b0845eb44d:119ce2b57614cc230dcffde136e92afacae69a3559c5ceef0f73314d66715373` | `119ce2b57614cc230dcffde136e92afacae69a3559c5ceef0f73314d66715373` |
| Use | `sec-parser-action-use-v2:b70092a50d6dd74782d46f65561de53759f2fb6ce42e2bb3fe0db844b3ca24b0` | `b70092a50d6dd74782d46f65561de53759f2fb6ce42e2bb3fe0db844b3ca24b0` |

## Mapping result

The route was `POST /v1/data/quarterly-cash-mappings`. It returned HTTP 200 with
`status=approved`, value `633933`, unit `iso4217:USD`, and instant
`2026-09-30`. The selected observation digest was
`ead3076598b2955bcf56f0a1ac557aa4c331ed39d58c84270010f4dda4385a1b`.

The source-bound mapping decision was
`quarterly-cash-7d11071cf2357bbbef83913d7df057c89f9a632b37a0dfc97257284f6ba2d3ab`.
The persisted decision artifact was
`quarterly-cash-mapping-decision-v1:1d770eef4b25236f27d608793609922793767199a5ae114541d4fef43572d7aa`.
Its content SHA-256 was
`1d770eef4b25236f27d608793609922793767199a5ae114541d4fef43572d7aa`.

The raw HTTP response SHA-256 was
`6eda5b5a028b155ccb93d982d17d18afe8cd95a0fe5d076d4cb0d8545a7cb0b1`.
The response body bytes are saved as base64 in
[`cvr-q3-cash-owner-response.json`](cvr-q3-cash-owner-response.json).
The parser preparation response is saved in
[`cvr-q3-parser-preparation-response.json`](cvr-q3-parser-preparation-response.json)
with SHA-256
`4d03ea779909969a676efa85e07cd1b91a6410e8812da90c996735624cf4e13c`.
Each capture records the SHA-256 of the decoded HTTP body. This preserves the
wire response bytes when repository formatting adds a newline to the outer JSON
capture file.

The probe read the decision bytes back from PostgreSQL-backed artifact storage.
Those bytes matched both the response decision and the stored content hash.
The audit row matched correlation ID
`issue500-q3-cash-owner-public-route-v2`, organization `issue500-cvr`, and
outcome `quarterly-cash-mapping-approved`.
Before cleanup, the route's four SEC receipt artifacts, all eight normalized
and archive parser-action references, and the persisted mapping decision were
exported from the service store. Their content hashes were checked against
the stored records. The export path and SHA-256 are in the runtime tuple.

## Runtime and commands

- Worktree:
  `/Users/denniswong/.codex/worktrees/issue-500-q3-capital-roles`.
- Branch: `codex/issue-500-q3-capital-roles`.
- Implementation commit: `5e1b0df38526014087d50552536c8045824a28f4`.
- Compose project: `value-investment-agent-denniswong-500-q3-cash-owner`.
- Service URL: `http://127.0.0.1:19941`.
- PostgreSQL binding: `127.0.0.1:19942`.
- Fundamental image ID:
  `sha256:57cc836b836d1cca2b6180a79f400848a89a573c1a45ec2190842908658c498e`.
- Compose env files and SHA-256 values are recorded in
  [`cvr-q3-cash-owner-runtime.json`](cvr-q3-cash-owner-runtime.json).
- Compose overlays and SHA-256 values are recorded in the runtime tuple.
- The Compose project used the Q3 parser artifacts mounted read-only at
  `/q3-evidence`.

Commands ran from the worktree's `fundamental-service` directory unless noted.

| Command | CWD | Exit or result |
|---|---|---|
| `uv run --frozen --extra dev --project . pytest -q tests/test_q3_cash_mapping.py tests/test_quarterly_mapping_operation.py` | `fundamental-service` | `0`, 18 passed |
| Compose command from the runtime tuple with `config --quiet` | Worktree root | `0` |
| Same Compose command with `up -d --build --wait --wait-timeout 300 fundamental-service` | Worktree root | `0`, Service healthy |
| `curl --fail --silent --show-error http://127.0.0.1:19941/readyz` | Worktree root | `0`, ready, identity resolution configured |
| `ParserBuildChecks().current()` in the running Fundamental container | Worktree root | `0`, matched the build identity above |
| Exact `parser_preparation_command` from the runtime tuple, with an authenticated `POST /v1/data/parser-preparations` request using the retained Q3 SEC receipt closure | Worktree root | HTTP 200, response SHA-256 `4d03ea779909969a676efa85e07cd1b91a6410e8812da90c996735624cf4e13c` |
| Exact `cash_mapping_command` from the runtime tuple, with an authenticated `POST /v1/data/quarterly-cash-mappings` request using the current normalized parser action closure | Worktree root | HTTP 200, request digest `7d11071cf2357bbbef83913d7df057c89f9a632b37a0dfc97257284f6ba2d3ab`, response SHA-256 recorded above; persisted decision and audit matched |

Two probe configuration failures were corrected before the accepted run. The
first Compose start exited 1 because the V36 environment pinned the taxonomy
hash for a different mounted directory. The container log reported
`pinned SEC taxonomy cache hash does not match`. The corrected stack added the
V33 runtime and V36 parser immutable, quarterly, and taxonomy overlays.

The first parser-preparation request then returned HTTP 422 with
`FILING_RUNTIME_INCOMPATIBLE`. Its response SHA-256 is
`67d5866a6f360e6018a54e772f6f3077b9790c6345b9f0f883c1346323c0e03c` and its
body is saved in
[`cvr-q3-parser-preparation-runtime-refusal.json`](cvr-q3-parser-preparation-runtime-refusal.json).
That stack did not enable the 2026 10-Q runtime. Neither failed result reached
the cash selector. The accepted route ran inside the corrected Linux Service
image and used its Uvicorn process.

## Remaining capital acceptance

The current parser report also contains current debt, operating leases, a
held-for-sale asset, and preferred-stock observations. Their same-cutoff
capital-release admission and economic overlap remain unproved. The retained
Q3 source has no date-matched noncontrolling-interest balance. The
November 4 common-share observation and issuer-wide awards, convertibles,
warrants, and rights coverage remain separate required gates. No release,
calculation, Workspace full-positive run, or whole-bridge Decimal oracle was
run in this slice.

The retained 10-Q describes the USD 179,254 held-for-sale balance as certain
H&L assets management planned to sell in 2026. The balance appears in the
Fastener segment asset table and was unchanged from December 31, 2025 through
September 30, 2026. The filing's ASC 360-10 policy says held-for-sale assets
are not depreciated and are measured at the lower of carrying amount or fair
value less cost to sell. These disclosures establish the carrying value and
management's sale intent. They do not establish that the asset is outside the
operating forecast or excluded from working capital. The next capital owner
must resolve that perimeter before release membership.
