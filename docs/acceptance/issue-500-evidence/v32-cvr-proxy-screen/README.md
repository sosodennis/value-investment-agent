# V32 CVR definitive-proxy source screen

This is a bounded source-owner screen of the exact current definitive proxy
selected by the retained SEC submissions metadata for the frozen CVR case. It
does not run Service preparation, release, calculation, workspace, or Decimal
oracle, and does not infer zero awards.

## Frozen case and source identity

- Issuer: Chicago Rivet & Machine Co., CIK `0000019871`; security `CVR`; model
  `fcff_dcf-v2`; period FY2025 ending `2025-12-31`.
- Existing candidate cutoff: `2026-12-16T13:02:47Z`.
- Retained submissions response names one current proxy: accession
  `0000019871-26-000010`, form `DEF 14A`, filing date `2026-04-03`, accepted at
  `2026-04-02T23:35:29Z`, primary `cvr-20260402.htm`.
- The original proxy, accession `index.json`, and accession `index.html` were
  captured through the existing `SecEdgarSourceAdapter`, using the local
  configured SEC contact without logging it. All three returned HTTP 200. Both
  indexes uniquely bound the primary document.
- The retained submissions response has content hash
  `b8a0400ba113c2cd3c1bddd0b8ff212eb61eb20f15f3907c6f8b8838ea817cf4`. It
  contains 377 recent rows and no historical shards. The response was captured
  at `2026-12-16T13:03:17.155417Z`, 30 seconds after the V20 cutoff. The
  selection counts below support candidate screening only. They do not qualify
  a V20 point-in-time source set. A formal run needs a new cutoff after its
  source captures.
- Raw body SHA-256 and deterministic gzip digests are in
  [`source-manifest.json`](source-manifest.json). The raw proxy body digest is
  `5651f0b557a8c0db37f201c7afbd9724fd5252b5ad5592a926b7788f8f67b246`.

Capture command (exit 0):

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src \
fundamental-service/.venv/bin/python \
  docs/acceptance/issue-500-evidence/v32-cvr-proxy-screen/capture_cvr_proxy.py \
  --user-agent-file /Users/denniswong/Desktop/Project/value-investment-agent/.env
```

The first capture harness attempted to match the primary against `td` text
alone; SEC's index table exposes it as an anchor. That check failed before it
wrote evidence. The corrected verifier matches both row text and href, then the
capture command succeeded. This harness issue did not change any product gate.

## Source statements and disposition

The proxy says the Company did not provide stock awards, option awards, other
long-term incentive plan awards, or deferred compensation to named executive
officers in FY2025 and FY2024. It separately says the Company did not provide stock
awards, option awards, other long-term incentive plan awards, or deferred
compensation to directors in FY2025. It reports 966,132 common shares
outstanding on the March 13, 2026 record date and says no other class was
outstanding then.

The retained FY2024 and FY2025 10-K originals each state "The Company does not
have any equity compensation plans or arrangements." That statement is not
dated as a point-in-time outstanding-award claim. Neither those annual reports
nor this proxy states that no equity awards remained outstanding at
`2025-12-31` or at the `2026-12-16T13:02:47Z` valuation cutoff. Compensation
paid in a proxy table does not establish that no prior awards remain
unvested, and the March 13 share count is not a share count as of the December
valuation cutoff.

The automatic SEC v3 source selector is not the current CVR blocker. The
existing selection owners select one proxy, no S-8 or S-8 POS plans, five 10-Q
or 8-K followups, and six unique filings from the retained 377-row submissions
response. Six is below the 40-filing limit. The source statements do not prove
the dated complete award inventory. The V20 market sources were unavailable or
captured after cutoff. V21's dated outstanding-award rule remains fail-closed.

## Reproduction and restart

Run both offline verifiers:

```sh
PYTHONPATH=fundamental-service/src:finance-agent-core/src \
fundamental-service/.venv/bin/python \
  docs/acceptance/issue-500-evidence/v32-cvr-proxy-screen/verify_cvr_proxy_source.py

PYTHONPATH=fundamental-service/src:finance-agent-core/src \
fundamental-service/.venv/bin/python \
  docs/acceptance/issue-500-evidence/v32-cvr-proxy-screen/verify_cvr_source_scope.py
```

Both commands exited `0`. The first verified three compressed source bodies,
their raw hashes, and the primary document binding. It found no explicit dated
outstanding-award claim. The second replayed the Service selection owners and
returned one proxy, no plan filings, five followups, and six unique filings.
Neither check proves that awards exist or do not exist, and neither replaces
formal source admission.

The [independent review record](review.txt) reports no findings for this
evidence-only change.

The first unproved judgment remains source-owned complete capital/share role
admission for the CVR model. Restart formal preparation only when retained
originals and a dated, source-backed complete award/share scope can be admitted
and approved market sources are captured before a newly frozen cutoff. Do not
use this proxy screen as a positive product result.
