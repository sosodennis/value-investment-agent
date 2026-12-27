# V46 retained annual execution qualification

V46 is a retained annual execution successor to V45. It requalifies the current 80-source runtime closure after four executing Service modules changed. V45 remains preserved as the predecessor.

- Qualification ID `issue500-original31b-execution-v46`.
- Predecessor V45 resource SHA-256 `af71f3e88e9561c22357e1cf790428948e42812c4c16f4318f8ad09b086bdeb7`.
- Candidate and installed V46 resource SHA-256 `84da8be5b9a04a84ffc8c47be98d74df62faae576181b26be5b815d1b6fd7c27`.
- Candidate source revision `aa3db1ba88dcad858f2e3de46dcb2705d47d92c8`.
- Executing closure contains 80 files with digest `e687674d94f823fad7876bdc4196157846602f43c81184098c0bcaa0246e1018`.
- Candidate and installed loader each replayed 500 retained decisions, 490 approved and 10 abstain, with mapping output SHA-256 `60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`.
- Candidate and installed loader each reproduced four retained publications and 20 issuer classifications. Candidate historical output SHA-256 `6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa`. Installed historical output SHA-256 `bb5469da37f0c8bb50a0a10931eecc20b7462fe2d1bcfa4312ec5b1cc4f605e4`.
- V46 verification status is `PASS_CANDIDATE_AND_INSTALLED_LOADER`.

The four changed executing sources are `app.py`, `quarterly_mapping.py`, `source_acquisition.py`, and `lease_liability_mapping.py`. V46 replays the preserved annual mapping population and historical cases without adding a new annual role. Q3 owner modules outside that population remain recorded as outside-closure changes. The successor grants no new filing, release, calculation, or valuation authority.

## Verification receipts

| Receipt | SHA-256 |
| --- | --- |
| Candidate resource | `84da8be5b9a04a84ffc8c47be98d74df62faae576181b26be5b815d1b6fd7c27` |
| Qualification input | `f76af8786f3cafa94c17b6a98c690c924bc133bf4eb52cbf3e45fabbd62e9c40` |
| Qualification output | `674f59a5f25556af99da4e6b6f40066912a1fd10dc495db406e4f88d9824ba98` |
| Candidate mapping output | `60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225` |
| Official mapping output | `60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225` |
| Candidate historical output | `6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa` |
| Official historical output | `bb5469da37f0c8bb50a0a10931eecc20b7462fe2d1bcfa4312ec5b1cc4f605e4` |
| Verification summary | `10d13b907296f8e2922cfa0bd87a8b6c90c22e15d97480ff16f4c66458dfcce2` |

The changed-source refusal remains active. `retained_annual_mapping_policy()` now verifies the V45-to-V46 predecessor chain and binds policy evaluation to V46's exact 80-file source closure. Tests reject a tampered V46 qualification resource.

The V46 verifier also checks every changed source's `before` hash against the V45 resource and its `after` hash against the frozen V46 closure. It rehashes the candidate `code-identity.json` receipt against the SHA-256 bound by the qualification input, then verifies its candidate revision, profile, cash policy and module hashes. A temporary-copy tamper regression changes the candidate identity receipt and confirms refusal. This catches a prior verifier gap where the candidate identity hash was recorded by the builder but not checked by the final verifier.
