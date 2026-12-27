# Retained annual mapping and Q3 capital owner evidence

## V44 retained annual mapping qualification

V44 retains the V43 certificate and predecessor, verifies the current 80-source annual mapping closure, and replays the saved annual owner population through candidate code and the deployment loader. The Q3 lease source change is outside that annual execution closure. Its source hash is recorded separately. This qualification grants no release, publication, calculation, or valuation authority.

- Qualification ID `issue500-original31b-execution-v44`.
- Candidate and installed resource SHA-256 `454df1f3845ed76a88d68c33a7ccb61bc8185c0466791d2a78995ca09c1ba830`.
- Predecessor V43 resource SHA-256 `97c07c6886a774457aecf18bb85ac13226f49965941d0fafce6721f1e112a58c`.
- Candidate revision `1bfe986b3c4b48c83a3eac128702d9ff00836481`.
- Annual executing closure has 80 files and digest `c3a0ec011ee86f1d9ad21fdebbb86549a08d58cddd878a2e97a1d93e374039c6`.
- Candidate and installed loader each reproduce 500 decisions, with 490 approved and 10 abstain. Both reproduce four historical publications and 20 classifications.
- Candidate and installed mapping outputs are byte-identical at SHA-256 `60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`.
- Candidate historical output SHA-256 `6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa`. Installed historical output SHA-256 `bb5469da37f0c8bb50a0a10931eecc20b7462fe2d1bcfa4312ec5b1cc4f605e4`. The replay labels distinguish candidate and deployment-loader runs.
- The prior role inventory contains no lease roles. The 500-decision replay is a full annual mapping replay and does not claim a new annual lease disposition.

The source-bound Q3 lease receipt is `source-owner-result.json`, SHA-256 `67662afd923b34b6a4fa533a2f5558bd48bd28b1a012c01567b4c50d72c621e8`. It records accession `0000019871-26-000025`, raw filing SHA-256 `fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce`, period end 2026-09-30, and USD lease amounts 106,158 current, 262,787 noncurrent, and 368,945 total. The same normalized table has the lease row at index 23 and total current liabilities row at index 26. This is source-bound mapping and row-overlap evidence. It does not itself publish a canonical working-capital exclusion or admit a valuation release.

V44 candidate output is preserved beside its predecessor material. `verify-v44.py` checks the predecessor chain, frozen current closure, exact candidate and installed resource bytes, candidate versus deployment-loader annual outputs, source-owner receipt, role inventory boundary, and code identity. The verification summary records status `PASS_CANDIDATE_AND_INSTALLED_LOADER`.

## Public Q3 capital owner runtime

The isolated Compose project `value-investment-agent-denniswong-500-q3-capital-v45` ran the retained Q3 10-Q through the public parser-preparation, quarterly cash, common-share, and operating-lease routes. The built Service image was `sha256:8687ab0066e64c81a1aa21686a52a467cafa3d1193f128fe8dbe6a1d4b17c5e3`. The container was healthy and `/readyz` returned HTTP 200. The runtime tuple stores its container ID, Compose configuration hash, exact image source-file hashes, overlay hash, and runner hash.

- CIK `0000019871`, accession `0000019871-26-000025`, USD, cutoff `2026-12-26T08:30:40.918930Z`.
- Retained raw filing SHA-256 `fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce`.
- Parser report artifact hash `5fc469dccdeef1292351f700158f7b79370772a9071e41406317b207bdfde4ce` and parser fact digest `ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b`.
- Cash owner approved USD 633,933 at 2026-09-30.
- Common-share owner approved 966,132 `xbrli:shares` for security CVR at 2026-11-04.
- Lease owner approved USD 106,158 current and USD 262,787 noncurrent at 2026-09-30. It bound the USD 368,945 total and same-table current-liability overlap evidence to the retained filing.
- All three public routes returned HTTP 200. The response body hashes, decoded response payloads, persisted decision bytes, parser references, exact 15-artifact closure membership, and three audit source-hash sets are checked by `verify-q3-capital-owner-v45.py`.
- A second query of the Service artifact store and PostgreSQL audit table verified the three persisted decision artifacts and three audit rows.

Runtime receipts are kept outside the repository at `/Users/denniswong/.codex/issue-evidence/500-qualified/q3-capital-roles-v45/evidence/`.

| Receipt | SHA-256 |
| --- | --- |
| Public Service response and decisions | `233111f421fcd4597cb93dbacc0bf61e993ffdb432e5e1221b716ed881175394` |
| Exact parser and decision artifact closure | `064f3ee4faa9c05720c662facb30804a998aa831579e38c7fdbc08643642330f` |
| Persisted artifact and audit reread | `b78a684760d516015973d76f77b066a254d1cef645c9d6d7ec9ff6356f827484` |
| Compose and image runtime tuple | `953fd39698b93e30b299a188d67ea8ccec094063b693d47769081ac884ef002c` |

This closes a public Q3 mapping-owner slice. It does not establish cutoff-complete common-share scope, issuer-wide award or convertible inventory, non-operating-asset overlap disposition, canonical release, formal EV-to-equity calculation, workspace acceptance, or an independent Decimal oracle. #500 remains OPEN and the related PR must remain Draft/Refs #500 until all product acceptance criteria pass.

## Revalidation decision

The expert-level controls applied here bind claims to original filing bytes, parser inputs and output, period and units, public owner calls, persisted artifact bytes, audit rows, and the actual image source hashes. Deterministic mapping and exact decimal equality test the owner result. The SEC filing is the external source; parser and artifact digests make the data path reproducible.

Development was bounded to changed owner tests and one isolated public runtime. The annual owner suite passed 552 tests with one skipped test. Ruff, Ruff format, mypy, the V44 candidate/deployment replay, and both runtime receipt verifiers passed. Full repository CI remains an exact-head delivery check.

No general engineering runbook lesson was added. Existing guidance already requires source-bound identity, overlap disposition, and testing through the public owner entrypoint. This same-table shape is currently one issuer-specific source case.
