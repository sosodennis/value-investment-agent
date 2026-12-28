# CVR Q3 capital owner revalidation at current head

This receipt replays the retained CVR Q3 filing through the current public
owner routes after the PR #684/main merge. It does not publish a capital
release and does not authorize valuation or per-share output.

## Exact identities

- Implementation commit `c33b5b902f845a345fe3d34a5ad3910270673191`.
- Issuer CIK `0000019871`, accession `0000019871-26-000025`, Form 10-Q.
- Measurement date `2026-09-30`, cutoff `2026-12-26T08:30:40.918930Z`.
- Raw filing SHA-256 `fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce`.
- Parser input SHA-256 `f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e`.
- Parser fact digest `ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b`.
- Current parser report artifact SHA-256 `4ccd724f2c0ef9f5e190c5c7f0844e1027bc3f364f3c34c0c68195ef69ccdaed`.
- Parser-preparation response SHA-256 `765dbb29d3265e946c3df36031acfb8ea6372ddec78a712279389750e7f5f498`.

## Public owner results

The public preparation and mapping routes returned HTTP 200. Each persisted
decision was reread from PostgreSQL-backed artifact storage and its audit row
matched the accepted outcome.

| Role | Result | Decision artifact | Period | Perimeter |
|---|---|---|---|---|
| `cash_and_equivalents` | approved, USD 633,933 | `quarterly-cash-mapping-decision-v1:5c63b118cc44bb8c533bb77121061a2bff0f92c6925e8d498136234706d4d4bb` | 2026-09-30 | issuer, consolidated |
| `common_shares_outstanding` | approved, 966,132 shares | persisted decision in runtime result | 2026-11-04 | CVR security |
| operating leases | approved, current USD 106,158 and noncurrent USD 262,787 | persisted decision in runtime result | 2026-09-30 | lease roles |
| `held_for_sale_assets` | approved, USD 179,254 | persisted decision in runtime result | 2026-09-30 | `single_observed_asset` |

Equivalent cash observations collapsed to one eligible observation digest
`ead3076598b2955bcf56f0a1ac557aa4c331ed39d58c84270010f4dda4385a1b`.
The lease result included working-capital overlap evidence for current
operating lease liabilities against total current liabilities. The held-for-
sale result retained row, alias, segment, and current-assets-parent evidence.

## Runtime and retained artifacts

- Compose project `value-investment-agent-denniswong-500-q3-current-head`.
- Service image `sha256:30cee89cd902726e969fd02f3b7210e085801ce6cf628b89d64d47223850d33f`.
- Service container `94325e224940aacff90abeb80b267fe9676d54a8b9948ffb453aa2d0f8eadbe1`.
- Service URL `http://127.0.0.1:19993`, readiness returned HTTP 200.
- Compose config SHA-256 `76b47507ec006003fc66bb7cb120c5e74ceadce4cab4c5bc5b505d44ada52d89`.
- Runtime owner output SHA-256 `c4fe94b58ff21a6838ad70e75b98223807e581bf9602b58ee4220025bd41aff5`.
- Runtime owner output bytes `72,898`.
- Artifact closure count `16`, SHA-256
  `3a5482ab2458b0615396382a3517e32495c64c1ccc7891a245943acc8cd46e88`.
- Retained runtime output and closure are stored at
  `/Users/denniswong/.codex/issue-evidence/500-qualified/q3-capital-roles-current-head-c33b5b902/`.

The compose project, containers, volumes, and network were removed after the
probe. Cleanup exited 0.

## Commands and exits

All commands ran from
`/Users/denniswong/.codex/worktrees/issue-500-pr684-main-sync`.

```sh
docker compose \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.env \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/runtime.env \
  --env-file /tmp/issue500-q3-current-head.env \
  -p value-investment-agent-denniswong-500-q3-current-head \
  -f compose/verification/docker-compose.issue280-operations.yml \
  -f compose/verification/docker-compose.issue312-sec-ingestion.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-immutable-runtime-v2.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-quarterly-runtime-v3.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-taxonomy-runtime-v4.yml \
  -f /tmp/issue500-q3-current-head-overlay.yml \
  -f docs/acceptance/issue-500-evidence/q3-cvr-evidence-overlay.yml \
  config --quiet
```

Exit `0`.

```sh
docker compose \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.env \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/runtime.env \
  --env-file /tmp/issue500-q3-current-head.env \
  -p value-investment-agent-denniswong-500-q3-current-head \
  -f compose/verification/docker-compose.issue280-operations.yml \
  -f compose/verification/docker-compose.issue312-sec-ingestion.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-immutable-runtime-v2.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-quarterly-runtime-v3.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-taxonomy-runtime-v4.yml \
  -f /tmp/issue500-q3-current-head-overlay.yml \
  -f docs/acceptance/issue-500-evidence/q3-cvr-evidence-overlay.yml \
  build fundamental-service
```

Exit `0`.

```sh
docker compose \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.env \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/runtime.env \
  --env-file /tmp/issue500-q3-current-head.env \
  -p value-investment-agent-denniswong-500-q3-current-head \
  -f compose/verification/docker-compose.issue280-operations.yml \
  -f compose/verification/docker-compose.issue312-sec-ingestion.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-immutable-runtime-v2.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-quarterly-runtime-v3.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-taxonomy-runtime-v4.yml \
  -f /tmp/issue500-q3-current-head-overlay.yml \
  -f docs/acceptance/issue-500-evidence/q3-cvr-evidence-overlay.yml \
  up -d --wait --wait-timeout 300 fundamental-service
```

Exit `0`.

```sh
docker compose \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.env \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/runtime.env \
  --env-file /tmp/issue500-q3-current-head.env \
  -p value-investment-agent-denniswong-500-q3-current-head \
  -f compose/verification/docker-compose.issue280-operations.yml \
  -f compose/verification/docker-compose.issue312-sec-ingestion.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-immutable-runtime-v2.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-quarterly-runtime-v3.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-taxonomy-runtime-v4.yml \
  -f /tmp/issue500-q3-current-head-overlay.yml \
  -f docs/acceptance/issue-500-evidence/q3-cvr-evidence-overlay.yml \
  exec -T -e CVR_Q3_SOURCE_REVISION=c33b5b902f845a345fe3d34a5ad3910270673191 \
  fundamental-service python - < docs/acceptance/issue-500-evidence/run-q3-share-cash-owner-probes-v47.py
```

Exit `0`. The omitted `...` is the exact compose argument set recorded by the
runtime tuple in the external evidence directory. It used the retained v33,
v36, parser immutable, parser quarterly, parser taxonomy, and Q3 evidence
overlays with the unique current-head project and ports `19993`/`19994`.

```sh
docker compose \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.env \
  --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/runtime.env \
  --env-file /tmp/issue500-q3-current-head.env \
  -p value-investment-agent-denniswong-500-q3-current-head \
  -f compose/verification/docker-compose.issue280-operations.yml \
  -f compose/verification/docker-compose.issue312-sec-ingestion.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-immutable-runtime-v2.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-quarterly-runtime-v3.yml \
  -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-taxonomy-runtime-v4.yml \
  -f /tmp/issue500-q3-current-head-overlay.yml \
  -f docs/acceptance/issue-500-evidence/q3-cvr-evidence-overlay.yml \
  down --volumes --remove-orphans
```

Exit `0`.

## Product boundary

The first unproved product judgment is the complete `non_operating_assets`
perimeter and held-for-sale overlap/disposition. The held-for-sale owner proves
one observed asset and its parent/segment relationships. It does not prove that
the issuer's full non-operating-asset universe is complete or that the asset is
outside operating forecast and working capital.

The next owner action is to build a same-filing non-operating-assets inventory
with explicit cash overlap and FCFF working-capital disposition. Stop before a
trusted capital release if that completeness or overlap witness remains
unproved. Issue #500 remains OPEN and PR #684 remains Draft / `Refs #500`.
