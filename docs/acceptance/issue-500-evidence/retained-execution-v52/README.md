# V52 retained annual execution qualification

V52 preserves V51 as its direct predecessor and requalifies the existing 500-decision annual mapping plus four saved historical releases after the Q3 capital owners changed shared Service sources pinned by V51. It preserves the V51 500-decision and 20-classification outputs and adds the current asset-perimeter, finance-lease, and NCI owner modules to the executing closure. Candidate and installed-loader replays must reproduce those predecessor outputs byte-for-byte. This is a retained annual execution qualification. It does not grant valuation or release authority.

The candidate source revision, execution source closure, replay output digests, resource digest, official loader verification, affected owner tests, and source commands are recorded in this directory. Exact-head CI and cleanup receipts will be added after the final PR head is verified.

## Frozen result

- Candidate source revision `135d472714b35930c3ace7c260335b5913702e68`.
- Direct predecessor V51 resource SHA-256
  `5443e778fc186479905d27a0300eeb815c9a301941d5b9bc05a37a88efef6b54`.
- V52 resource SHA-256
  `1978d26ab7214dc4ae60deea800424c47d6e05759fd709ee762d91cd2b32a4a2`.
- The 86-source execution closure digest is
  `145747062a89dd1f5ea8e70f72f308e59ba83550e160704b4bd7d74e0b5c1dcd`.
- Candidate and installed-loader replays each reproduced 500 annual decisions,
  490 approved and 10 abstained. Both mapping output hashes are
  `60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`.
- Candidate historical replay reproduced four saved publications and 20
  classifications with output SHA-256
  `6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa`.
  Installed-loader replay reproduced the same outputs with its deployment
  identity marker and SHA-256
  `bb5469da37f0c8bb50a0a10931eecc20b7462fe2d1bcfa4312ec5b1cc4f605e4`.
- The verifier returned `PASS_CANDIDATE_AND_INSTALLED_LOADER`.
- The annual mapping and verifier suites passed 47 tests. The broader changed
  Service and quarterly capital owner suites passed 851 tests.

Exact commands, working directories, exit codes, and retained red attempts are
in [`command-receipts.txt`](command-receipts.txt).

The retained annual successor establishes no capital-release, valuation,
calculation, dilution, per-share, or Workspace authority. Issue #500 remains
OPEN and PR #684 remains Draft / `Refs #500`.
