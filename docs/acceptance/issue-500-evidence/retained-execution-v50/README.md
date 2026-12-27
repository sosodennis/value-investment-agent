# V50 retained annual execution qualification

V50 requalifies the retained annual execution closure after a type-narrowing
correction in the quarterly capital fact-set owner. The correction preserves
the existing candidate values and refuses incomplete witness data. V49 remains
the retained predecessor.

## Identity and result

- Candidate source revision `d25a9313daefc7be32d80efdfdba7a92ad57abfc`.
- Base revision `dadf3242de6054791c4a103229579e6dd940c8bb`.
- Predecessor V49 resource SHA-256
  `20eed79d5b1c635bce3a0dae81d308d3ccd9f75a01c669118e2a5a581a8d6cfe`.
- V50 resource SHA-256
  `df319f66301bbeab70408ee6206cca48f579ce6f2299c6e20c3f74df805da7b1`.
- The 82-source execution closure digest is
  `5cb536f8b0c08aabd14507b1d12310fd3b64551dbd75844541dc7996c83311d6`.
- Candidate and installed-loader replays each reproduced 500 mapping
  decisions, 490 approved and 10 abstained. Mapping output SHA-256 is
  `60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`.
- Candidate and installed-loader historical replays each reproduced four
  publications and 20 issuer classifications. Historical output SHA-256 is
  `6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa`.
- The V50 verifier returned `PASS_CANDIDATE_AND_INSTALLED_LOADER`.

## Verification boundary

The verifier checks the V49 predecessor resource and receipts, source freeze,
82-source closure, replay input manifest, tool hashes, `uv.lock`, candidate
and installed code identities, private replay locator digest, and the public
retained annual mapping loader. Candidate and installed outputs are identical
for all retained mapping decisions and historical publications.

This annual replay does not grant release, calculation, or valuation
authority. It does not establish a positive CVR valuation. Issue #500 remains
open.

## Related Q3 evidence boundary

The retained V62 Q3 artifact closure records nine eligible roles at source
revision `935530e24995f1507425f4a39d1f42c04f9f8bba`. The current branch source
revision is `d25a9313daefc7be32d80efdfdba7a92ad57abfc`. The saved aggregate
response bytes are absent, and the saved runtime has not been replayed against
the current parser image. The V62 result remains partial evidence and is not
current exact-head Q3 acceptance.

## Commands

Exact commands, working directory, exit codes, and retained failures are in
[`command-receipts.txt`](command-receipts.txt).
