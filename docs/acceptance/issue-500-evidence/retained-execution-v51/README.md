# V51 retained annual execution qualification

V51 requalifies the retained annual execution closure after PR #684 was synced
with main. Eight sources already covered by V50 changed in the merge, and
`sec_identity_resolution.py` entered the current execution closure. The replay
preserves V50's retained mapping decisions and historical outputs.

## Identity and result

- Candidate source revision `8cd8499caca0df718bec944d0b7b981ad3639a10`.
- Branch base revision `30106cbcc0fe1099d185371e0ab747378ec6475f`.
- Predecessor V50 resource SHA-256
  `df319f66301bbeab70408ee6206cca48f579ce6f2299c6e20c3f74df805da7b1`.
- V51 resource SHA-256
  `5443e778fc186479905d27a0300eeb815c9a301941d5b9bc05a37a88efef6b54`.
- The 83-source execution closure digest is
  `af7f540bab29cac65bd0ce22b4be399adec17a44d19baf9d1fa4c97a84ad15e4`.
- Candidate and installed-loader mapping replays each reproduced 500
  decisions, 490 approved and 10 abstained. Both mapping output hashes are
  `60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`.
- Candidate and installed-loader historical replays each reproduced four
  publications and 20 issuer classifications. Candidate output SHA-256 is
  `6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa`.
  Installed-loader output SHA-256 is
  `bb5469da37f0c8bb50a0a10931eecc20b7462fe2d1bcfa4312ec5b1cc4f605e4`.
- The V51 verifier returned `PASS_CANDIDATE_AND_INSTALLED_LOADER`.

## Verification boundary

The verifier checks the V50 predecessor resource and receipts, exact source
freeze, 83-source closure, replay input manifest, replay-tool hashes, `uv.lock`,
candidate and installed code identities, private replay locator digest, and
the public retained annual mapping loader. Mapping output is byte-identical to
V50. Historical publication and issuer classification results also match V50
after accounting for the candidate-versus-deployment replay label.

This annual replay does not grant release, calculation, or valuation authority.
It does not establish a positive CVR valuation. Issue #500 remains open.

## Related Q3 evidence boundary

The retained V62 Q3 artifact closure records nine eligible roles at source
revision `935530e24995f1507425f4a39d1f42c04f9f8bba`. The current branch source
revision is `8cd8499caca0df718bec944d0b7b981ad3639a10`. The saved aggregate
response bytes are absent, and the saved runtime has not been replayed against
the current parser image. The V62 result remains partial evidence and is not
current exact-head Q3 acceptance.

## Commands

Exact commands, working directory, exit codes, and retained failures are in
[`command-receipts.txt`](command-receipts.txt).
