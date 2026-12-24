# V45 retained annual execution qualification

V45 requalifies the retained annual execution closure after the issuer operating release producer changed `app.py`. V44 remains the predecessor. V45 grants no new filing, mapping, release, publication, or valuation authority.

## Qualification identity

- Candidate product revision `51b39447396332c666d58cef0d92bd514f77f691`.
- Installed V45 loader revision `ac9be91a6bea82b3b05c0cbf9166011efc95385d`.
- Predecessor V44 resource SHA-256 `94b60c2fee24dc0c6c6fc038c3cc217ff47622c61917b747b243eda57f5ac81f`.
- V45 resource SHA-256 `d53e3ebcabdb82d46955aa991aa0b4eda96761fa4cbad6a0ece75ec6239c2c8d`.
- Executing closure contains 80 files with digest `f970ac40dd969dc20ef9a109b8b0dd95af72407b052fd1d411119f03af836f7e`.
- The only changed executing source is `app.py`, from `8cd6d823ba7d9aaf94c5a074c22d75b30d225709e98e44ab8e77de9d61869e78` to `365ae8688229c4af66ee77c0a0d68139bbd029ce939d2c5c95db07042c1e2d4a`.
- Retained replay locator SHA-256 `7f12e0ea46ada79ece8475c650225086e27404d4664b8988edb6386c93ddfecc`.
- Replay input manifest SHA-256 `45560bea1e06d809defecb87936ba1bdafe2b791bb9ce47d3c2518eb1fe03514`.

## Replay results

Candidate and installed-loader runs each reproduced 500 mapping decisions, with 490 approved and 10 abstained. Their mapping output SHA-256 is `60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`.

Candidate and installed-loader historical runs reproduced four annual publications and 20 issuer classifications. Candidate historical output SHA-256 is `6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa`. Installed historical output SHA-256 is `bb5469da37f0c8bb50a0a10931eecc20b7462fe2d1bcfa4312ec5b1cc4f605e4`.

The V45 owner suite passed 25 tests. The exact commands, working directories, exit codes, and output identities are in [command-receipts.txt](command-receipts.txt). [verification-summary.json](verification-summary.json) verifies the candidate and committed loader outputs. An earlier installed-loader attempt ran before the V45 loader commit and is retained under `attempts/pre-commit-loader-replay`. It is excluded from these results.

This qualification is retained mapping and historical replay evidence. It does not establish a CVR operating release, valuation calculation, equity bridge, diluted-share denominator, or per-share result. At PR #684 head `4b1234305b57f52b3ee806d1b2c465c8eae14da0`, `automatic_release_suite_digest()` is `6584a24eac678edb543bf0c071b4c20bfd8f8d68e03397a464380f78c43bbb80`. Retained CVR trust roots V41 and V42, SHA-256 `8164e7880c874d7a758f923b009f7849932d60106ba920321622563f250e967c` and `d775730b982a1b60851460216344671cca708ca022262722545ae712c8de058a`, contain no verifier for that suite digest. The current shell has no `FUNDAMENTAL_DATA_RELEASE_TRUST_ROOTS_FILE` configured. Keep the CVR release candidate stopped until a deployment root binds the exact installed suite, workflow, and key.
