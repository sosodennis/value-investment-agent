# V29 MSFT source-owner screen

This is a bounded, read-only source-owner inspection after V28. It does not run
formal Service preparation, release, calculation, workspace, or SEC network
acquisition. It reads the preserved V23 Service content volume with a temporary
`--network none`, read-only container and copies only retained JSON evidence to a
private temporary path for analysis. The volume was not modified.

## Exact inputs

- Issuer: MSFT / CIK `0000789019`; model `fcff_dcf-v2`; cutoff
  `2026-12-17T00:00:00Z`.
- Retained submissions response: content hash
  `79ffac766dceefdf0106ec4152e1b7d401cb804c791cf99c05abe3f59dbf1ff4`.
- Retained historical shard 001: content hash
  `cf19bd1241f45ed6bc84799470f2226c1a8d04433f3a0b2f0aa89dcd84fa0ab7`.
- Retained historical shard 002: content hash
  `e45b119c36c80fb4642af782aac9bebdda5aa8edfcb8752168f3d2505134f081`.
- Retained annual selection evidence: content hash
  `3b35bb054efd7c17e478e7106e650803bce804d1db42170fa8ad80893f58ba42`.
- FY2026 annual index response: content hash
  `0c6da2d1db48a2823dc002da83af47cbac240a62918e92ba4679a65849311677`.

Commands used:

```sh
docker run --rm --network none \
  -v value-investment-agent-denniswong-500-v23-msft_fundamental-service-data:/data:ro \
  alpine sh -c 'find /data -type f | head -80'

PYTHONPATH=fundamental-service/src:finance-agent-core/src \
  fundamental-service/.venv/bin/python <bounded selection probe>
```

The probe used the existing `SecAcquisitionUseCase._select_award_proxy_filings`,
`_select_award_plan_filings`, and `_select_award_followup_filings` owners. It did
not create a second selector or alter policy.

## Bound attribution

The automatic v3 selector combines the 3 current proxy filings, all S-8/S-8/A/S-8
POS plan filings, and post-period 10-Q/8-K followups from the recent response and
both retained historical shards. The resulting unique accession counts are:

| Annual accession | Proxy | Plan | Followup | Unique selected | Result |
| --- | ---: | ---: | ---: | ---: | --- |
| `0001564590-22-026876` | 3 | 26 | 56 | 85 | exceeds 40 filing guard |
| `0000950170-23-035122` | 3 | 26 | 47 | 76 | exceeds 40 filing guard |
| `0000950170-24-087843` | 3 | 26 | 31 | 60 | exceeds 40 filing guard |
| `0000950170-25-100235` | 3 | 26 | 20 | 49 | exceeds 40 filing guard |
| `0001193125-26-323660` | 3 | 26 | 8 | 37 | does not exceed 40 guard |

Therefore the four V28 `SEC_SUPPLEMENTAL_SOURCE_LIMIT` outcomes are the
`MAX_AUTOMATIC_AWARD_SOURCE_FILINGS = 40` selected-filing guard at
`source_acquisition.py`, after plan/followup/proxy union. They are not the 12
proxy-companion guard and not the 32 historical-shard-reference guard. The 40
filing guard is a source-owner policy boundary; this screen does not widen it.

## FY2026 identity inspection

The retained FY2026 annual filing index response has a unique annual primary
entry `msft-20260630.htm` and the retained annual submission has the matching
`0001193125-26-323660.txt` source identity. That proves the annual 10-K original
identity is internally consistent. It does not identify the supplemental filing
that triggered `SEC_NAMED_INDEX_IDENTITY_UNRESOLVED`: the failed v3 path does not
retain a completed supplemental index/submission pair in the V28 volume. No
filename is inferred, and the annual primary is not substituted for the missing
supplemental identity.

The smallest safe next source-owner action is to retain the exact failing
supplemental accession's complete submission and index response, then run the
existing legacy locator and index comparison with a typed accession-bound
sequence fallback. If the pair is not uniquely recoverable, preserve refusal.
No formal five-year Service rerun is justified by this screen.

## Decision and restart condition

The first unproved product judgment remains automatic model-scoped award/source
coverage. Four years are blocked by the explicit 40-filing policy and FY2026 has
an unresolved supplemental document identity. The model still has 25 missing
capital/share/source roles, and V28 also has market cutoff refusals. #500 remains
blocked and Draft/`Refs #500`.

Restart a formal run only after either (a) a source-owner-supported minimal role
slice is admitted for this model without guessing awards, or (b) a new bounded
issuer passes five-year original admission, required roles, and market cutoff.
A complete release, calculation, workspace waterfall, and independent Decimal
oracle remain required for positive acceptance.
