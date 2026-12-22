# V39 CVR quarterly current-debt mapping attempt

This is a formal Service/API refusal control for the quarterly mapping owner,
not a valuation-positive artifact. The request consumed the already retained
Q2 and Q3 parser packages from V38 and V37, through the current Service-owned
`POST /v1/data/quarterly-mappings` route. It returned an abstain and published
no canonical mapping.

## Frozen source and runtime identities

- Source branch `codex/issue-500-quarterly-map-operation`, code head at runtime
  build `8e17360ce2755330faf4bfd4e70a12613182beed`.
- Compose project `value-investment-agent-denniswong-500-quarterly-v35`.
- Compose files, in order:
  `compose/verification/docker-compose.issue280-operations.yml`,
  `compose/verification/docker-compose.issue312-sec-ingestion.yml`,
  `/Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.yml`,
  `/Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-immutable-runtime-v2.yml`,
  `/Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-quarterly-runtime-v3.yml`,
  `/Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-taxonomy-runtime-v4.yml`,
  and `/Users/denniswong/.codex/issue-evidence/500-qualified/v35-cvr-runtime/runtime-overrides.yml`.
- Env files: the existing private V33 and V36 `runtime.env` paths above. Their
  contents and credentials are not included here.
- Host ports: Service `127.0.0.1:19951 -> 8080`; Postgres
  `127.0.0.1:19952 -> 5432`.
- Service container `bb24829ff0930510cc1a22386599bdf29e1bfe3d6b0bc0e0985b566153cbfcad`,
  image ID `sha256:49d2f09ca021dbe70e34266f46dfb06392ed60ce540791afc8646c74fc12b153`.
- Postgres container `87f6c2b2f1362333180982d17f5c636675f67e6e03459e9b9c7e2e0b1db4a1e7`,
  image `postgres:16-alpine`, image ID
  `sha256:c54a696c68013b2f8f42f479e00a2b6ad24c5ef10ee31cdfb8972cec3dad7eb7`.
- Existing named V28 volumes were mounted externally and retained:
  `value-investment-agent-denniswong-500-cvr-v28_fundamental-postgres-data`
  and `value-investment-agent-denniswong-500-cvr-v28_fundamental-service-data`.

The runtime parser build was:

```json
{"implementation_digest":"498b7449d128de5a885cb5aa8b71968b42556b568f86224eaf2e41702a342c53","output_schema_digest":"2d0901c856da6b0e3ed317a445a479b47a63fdf003d5f3664f532ceed4b331a7","protocol":"sec-parser-build-v1","runtime_digest":"a3b1ec7a5e51da1e861e3d3e926785353eb090761afddd60f8a8039613f36806"}
```

The current Q3 retained action was built with implementation digest
`9d2182e7e1f4037ff46c6e81498a5f47356a14a4491837fcfd701e65b58f5f08` and
runtime digest `10ba9527255d9f016488b62aeb1d9ecbd67be42db7c754fee133e138e8341d85`.
Q2 retained action implementation/runtime digests are
`a664a45a231bc7d31af32c75421199671a7cf1e5a5165e633a4a376bdc0d2db8` /
`66e9405d80fa4189c0dfa367c1a68798cf1c4b3027f601336483948466a4949d`. Both
output schema digests equal the runtime schema digest. The runtime image
implementation differs from both retained parser action builds.

## Source and parser artifacts

Q2 is CIK `0000019871`, accession `0000019871-26-000022`, primary
`cvr-20260630.htm`, raw primary SHA-256
`39c00fc5fb85ed012529d823cbce00ac90ee007b5269199e1b9a0128c44a34a7`, parser
fact digest `a52ee68942ff077f4877e243999a9b916f1aa928a875c1f5a72c14da52fc3dfe`,
report artifact hash
`e9a3d1786ab4821d951e922cfeb7a9ddd8b8d299d5d2783b0b12e0c39aa4359a`.

Q3 is CIK `0000019871`, accession `0000019871-26-000025`, primary
`cvr-20260930.htm`, raw primary SHA-256
`fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce`, parser
fact digest `ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b`,
report artifact hash
`780112571aa7372083dc1dfcb93648c0c5788992007f9bbe59d81d2a2e1c930a`.

Both packages bind accepted/available time to the SEC submission acceptance
before cutoff `2026-12-21T14:15:50.918044Z`; their later capture timestamps are
preserved. The full source and action artifact refs are in `response.http-body.b64` (base64-encoded original HTTP body).

## Commands and result

Compose config validation and service discovery both succeeded with exit 0:

```sh
docker compose -p value-investment-agent-denniswong-500-quarterly-v35 --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.env --env-file /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/runtime.env -f compose/verification/docker-compose.issue280-operations.yml -f compose/verification/docker-compose.issue312-sec-ingestion.yml -f /Users/denniswong/.codex/issue-evidence/500-qualified/v33-cvr-runtime/runtime.yml -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-immutable-runtime-v2.yml -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-quarterly-runtime-v3.yml -f /Users/denniswong/.codex/issue-evidence/500-qualified/v36-cvr-runtime/parser-taxonomy-runtime-v4.yml -f /Users/denniswong/.codex/issue-evidence/500-qualified/v35-cvr-runtime/runtime-overrides.yml config --quiet
```

`config --services` returned `fundamental-postgres` and `fundamental-service`.
`up -d --build fundamental-postgres fundamental-service` exited 0. Both
containers reported healthy. `curl --fail --silent --show-error
http://127.0.0.1:19951/readyz` returned ready with identity resolution
configured.

The API request used correlation
`issue500-quarterly-map-v35-current-parser-build-check` and operation input
digest `9bc7d062a716563bd4eeaf91a3d01f22514188622f2c7d9f4ef6623917f4f185`.
It returned HTTP 200 and response SHA-256
`3d9caf6d003d8e369e48a2066677af0b1ead273d933644e2f1954f2dbb67319b`:

- `status=abstain`
- `reason_codes=[PARSER_ACTION_EVIDENCE_INVALID]`
- `source_evidence_status=declared`
- 16 source/action artifact IDs and 26 declared evidence hashes
- no mapping and no eligible observations

The endpoint preserved both packages in the refused decision. The first
unproved judgment is whether these old Q2/Q3 parser results can be accepted
under a parser build whose implementation digest is different. This run did
not reach the accounting selector, trusted release, valuation calculation,
workspace waterfall, or Decimal oracle.

## Cleanup and restart condition

`docker compose -p value-investment-agent-denniswong-500-quarterly-v35 ...
down` exited 0. The project containers and network were removed; the two named
V28 volumes remain. No global prune was run.

Restart this operation only after a source-owner run creates current-build
parser-action result/report/delivery/use artifacts for these same originals,
or the owner establishes a safe current-build reuse contract without accepting
stale parser evidence. Even a successful quarterly debt decision would still
leave other CVR capital, FCFF, shares/awards and market roles unproved; it would
not constitute #500 positive acceptance.
