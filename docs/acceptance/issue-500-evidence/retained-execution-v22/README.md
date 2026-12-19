# Retained annual execution replay V22

V22 is the successor qualification for the exact V21 retained annual execution certificate. It requalifies the existing 73-file closure after `preparation_runner.py` changed to keep provisional three-of-five history separate from source acquisition quality. The fix allows only a complete annual-history window with the declared provisional history limitations; any non-verified source acquisition quality still blocks the source-preparation result. It adds no filing, mapping, release, publication or valuation authority.

The direct predecessor is V21 resource SHA-256 `fac88c220b943c1e3065ebc03f9fce3684393a7e04711d68d5561b591ee38507`. Candidate source revision was `34217fca4e6f929ef974d9cee7a33bd324b7e960`; only `preparation_runner.py` differs from V21. Its previous/current hashes are in `changed-executing-sources.json`. The execution closure has 73 sources and digest `be004369cccb5e52e16ee253b866cf05ce1826761f35d00ec35168d4388d1704`.

Candidate and installed-loader replays both passed:

- 500 mapping decisions matched exactly: 490 approved, 10 abstained.
- Four retained publications and all 20 classifications matched exactly.
- Candidate and official qualification input/output digests match. The packaged V22 resource SHA-256 is `018a7b0a14de39f283bd6e46afc8b9a840d07efbc55918c9f30dbec1c435df65`.
- `verify-v22-bundle.py` verifies the V21 predecessor hash, V22 packaged resource, exact 73-source closure, candidate/official decision equality and historical output equality.

The V20 predecessor remains immutable. Exact candidate and official commands, exit codes, output hashes, source freeze, replay inputs and receipts are retained here. The private replay locator and source data remain outside Git; the locator is the existing V10 locator with SHA-256 `7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc`.

The affected retained mapping/transfer/API and provisional-history/preparation owner tests passed: 96 passed. The preceding exact-head CI failure is retained separately at run `50464599808`: 10 retained annual mapping/transfer trust-root failures occurred because deployment still expected V21 after `preparation_runner.py` changed. V22 updates the owner qualification; no refusal guard was relaxed. A fresh final-head CI run is still required. The previous failed exact-head run was `50464599808`; V22 owner tests and replay now pass locally, and the new exact-head CI run will determine whether the deployment-owned qualification repairs the gate.

This replay qualification only preserves the approved historical mapping behavior for its frozen inputs. It does not resolve #500's product blocker: there is still no valuation-positive calculation artifact, workspace waterfall or real-artifact Decimal oracle.
