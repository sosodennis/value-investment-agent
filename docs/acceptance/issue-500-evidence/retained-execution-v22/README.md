# Retained annual execution replay V22

V22 is the successor qualification for the exact V21 retained annual execution certificate. It requalifies the existing 73-file closure after `preparation_runner.py` changed to keep provisional three-of-five history separate from source acquisition quality. It adds no filing, mapping, release, publication or valuation authority.

The direct predecessor is V21 resource SHA-256 `fac88c220b943c1e3065ebc03f9fce3684393a7e04711d68d5561b591ee38507`. Candidate source revision was `34217fca4e6f929ef974d9cee7a33bd324b7e960`; only `preparation_runner.py` differs from V21, with its old and new source hashes in `changed-executing-sources.json`. The execution closure has 73 sources and digest `be004369cccb5e52e16ee253b866cf05ce1826761f35d00ec35168d4388d1704`.

Candidate replay completed successfully:

- Mapping command exited 0 and reproduced 500 decisions: 490 approved and 10 abstained.
- Historical command exited 0 and reproduced four publications and 20 classifications.
- The candidate output digest matches the established V20 replay baseline; source/cutoff and retained inputs are fixed by the existing private replay locator whose SHA-256 is `7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc`.
- Both candidate command receipts, stdout/stderr hashes, outputs and the V22 resource are retained in this directory.

The V20 predecessor remains immutable. The official installed-loader replay is not yet recorded in this candidate packet; no deployment qualification is claimed until that exact resource is installed, the current loader replays the same results, the owner tests pass, and the final-head CI gate passes. The original product refusal remains unchanged: no valuation-positive artifact exists.
