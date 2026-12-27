# V47 retained annual execution qualification

V47 is a preserved successor to V46. It requalifies the retained annual mapping and historical populations after the quarterly capital candidate owner was registered through the public Fundamental Service route.

- Qualification ID `issue500-original31b-execution-v47`.
- Predecessor V46 resource SHA-256 `84da8be5b9a04a84ffc8c47be98d74df62faae576181b26be5b815d1b6fd7c27`.
- Candidate and installed V47 resource SHA-256 `99c8a4fa6cdbbff67adaaa4837a593453dc83c46b50ff97eb2d1dc14ae8acdf2`.
- Candidate source revision `e9498d8b0cb7afe09597c1c93b41a16f636ea27b`.
- Branch base revision `f73adb40e719e18b99ad8e4548d88b68eff525f7`.
- Executing closure contains 81 files with digest `23044998211dada33cb8e3ff95bba714b7ecf95b11764cb3decf7d49d19b4184`.
- Candidate and installed loader each replayed 500 retained decisions with 490 approved and 10 abstain. Mapping output SHA-256 is `60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`.
- Candidate and installed loader each reproduced four retained publications and 20 issuer classifications.
- V47 verification status is `PASS_CANDIDATE_AND_INSTALLED_LOADER`.

Changed executing sources are `app.py`, `quarterly_mapping.py`, `source_acquisition.py`, and `sec_rebuild.py`. `quarterly_capital_fact_set.py` is a new executing source. The candidate preserves the annual mapping population and historical outputs. It grants no new release, calculation, or valuation authority.

The public `/v1/data/quarterly-capital-fact-sets` operation revalidates retained Q3 package and mapping-decision artifacts, rebuilds source-bound candidate facts, and lists missing and unsupported capital roles. V47 replays the existing annual population to prove that this Service change did not alter its retained results. It does not constitute a positive valuation artifact for #500.

## Verification receipts

| Receipt | SHA-256 |
| --- | --- |
| Candidate resource | `99c8a4fa6cdbbff67adaaa4837a593453dc83c46b50ff97eb2d1dc14ae8acdf2` |
| Qualification input | `b601386e9aca09e86293d7afca2d0187db63473ba5b22175d35633d6d84e6816` |
| Qualification output | `8d4e936468db0df4492c216c6da3aadf211926b4754e1f7b2da0da2eece09540` |
| Candidate mapping output | `60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225` |
| Official mapping output | `60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225` |
| Candidate historical output | `6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa` |
| Official historical output | `bb5469da37f0c8bb50a0a10931eecc20b7462fe2d1bcfa4312ec5b1cc4f605e4` |
| Verification summary | `775d1ac817b236ad092b7c2507f987555958316df841cd1338aa5b7d55256bac` |
| Candidate code identity | `1d0e51b21ae2a09f109d7059ae2ca859242c931193c08042707a0e7fd4fe728a` |
| Official code identity | `76a3460951f16b832de3743b979015d7b8897d0b4c14df7ab02173d640ca4755` |
| Candidate retained-policy loader | `113d31926cc588a36f9617b474a7186145a968ef046838c5d2690eacbc8f6fcd` |
| Installed retained-policy loader | `e72907a0c16292a918f6faa1affa0735d84f9ad42bb82b4e3ccd747bd5dbb354` |

V46 remains byte-for-byte preserved as the predecessor. V47's verifier checks the predecessor resource, all 81 executing source hashes, the new source's `before_exists: false` transition, candidate receipt identity, candidate versus installed mapping output, and candidate versus installed historical output. A copied candidate identity receipt was tampered with and refused by the final verifier.
