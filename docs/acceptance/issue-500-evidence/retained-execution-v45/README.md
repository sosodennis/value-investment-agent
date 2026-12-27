# V45 retained annual qualification and Q3 held-for-sale owner

## Annual execution qualification

V45 preserves the V44 resource and revalidates the 80-file annual owner closure after the Q3 held-for-sale route changed `app.py`, `quarterly_mapping.py`, and `source_acquisition.py`. The new `q3_held_for_sale_mapping.py` module is outside this annual mapping execution closure and has separate owner and runtime evidence. V45 preserves the saved annual mapping population. It does not add an annual held-for-sale role and grants no release, publication, calculation, or valuation authority.

- Qualification ID `issue500-original31b-execution-v45`.
- Candidate and installed resource SHA-256 `af71f3e88e9561c22357e1cf790428948e42812c4c16f4318f8ad09b086bdeb7`.
- Predecessor V44 resource SHA-256 `454df1f3845ed76a88d68c33a7ccb61bc8185c0466791d2a78995ca09c1ba830`.
- Candidate source revision `847ad89aa0503d414f533deff0e9a806303efacc`.
- Annual execution closure contains 80 files with digest `1c0ace59ea387095630f60998c82f18ad9052e56f7a52ae0fd1ff00f04980085`.
- Candidate and installed loader each replayed 500 decisions, 490 approved and 10 abstain, with identical mapping output SHA-256 `60ac3d693120bcaadca58c6d6eb4d847737b054f8efc585cb1a385637f3c3225`.
- Candidate and installed loader each reproduced four saved publications and 20 classifications. Candidate historical output SHA-256 `6e78bb571c3f5c3412f385c74bb2219afba8bfccb204b584081bcbb4d7fbc3aa`. Installed historical output SHA-256 `bb5469da37f0c8bb50a0a10931eecc20b7462fe2d1bcfa4312ec5b1cc4f605e4`.
- V45 verification status is `PASS_CANDIDATE_AND_INSTALLED_LOADER`.

The predecessor 500-decision inventory has no lease or held-for-sale role. V45's annual replay confirms existing annual mapping decisions through the new Service source path and does not claim that the Q3 asset is part of annual history.

## Q3 held-for-sale observation owner

The public route `/v1/data/quarterly-held-for-sale-asset-mappings` returns one observed current asset from the retained CVR 10-Q. Its typed decision remains `single_observed_asset` and does not classify the amount as complete non-operating assets.

- Issuer CIK `0000019871`, accession `0000019871-26-000025`, source raw SHA-256 `fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce`.
- Parser input SHA-256 `f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e` and parser fact digest `ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b`.
- Consolidated current held-for-sale asset is USD 179,254 at 2026-09-30. Fact digest `9dd384799fb87e09bd76a8404e1406f05113fa839e7957e20c0cfdfdc5f6ae22`.
- The same statement row reports the equivalent `AssetsHeldForSaleNotPartOfDisposalGroup` alias. Segment observations reconcile Fastener USD 179,254 and AssemblyEquipment USD 0 to the consolidated row, and are recorded as reconciliation evidence without adding those amounts again.
- Table 5 row 8 path `/*/*[2]/*[11]/*[8]/*[9]` identifies “Assets held for sale 179,254 179,254”. Table 5 row 11 path `/*/*[2]/*[11]/*[8]/*[12]` identifies “Total current assets 12,982,607 12,756,093”. The owner ties both rows to the same normalized report.
- The consolidated alias appears in a separate statement note location at table 13 row 37, path `/*/*[2]/*[47]/*/ix:nonNumeric/*[6]/ix:continuation/*[1]/*[38]`, with text “Assets held for sale 179,254 — - 179,254”. The owner records the alias's independent row identity and value without adding its amount.
- An initial exact-head public runtime refusal showed that the filing archive contains previous-period instances of the alias concept. The selector now filters to the exact target instant and period shape before applying same-value alias checks. Identical parser facts with the same semantic digest are treated as one observation.

The filing note says these H&L assets meet ASC 360 held-for-sale criteria. Their valuation inclusion, current working-capital treatment, and issuer-wide non-operating-asset completeness remain unclassified. Future capital preparation must resolve those dispositions before release admission.

## Verification and scope

The owner checks exact raw, parser-input, report, and fact identities, source availability versus cutoff, canonical and alias values, exact segment population and sum, the current-assets parent, table and row identity, response bytes, persisted decision bytes, and audit source hashes. Owner tests exercise valid, conflicting alias, segment conflict, missing parent, missing or mismatched row, unit, period, source, cutoff, and wrong-accession conditions.

The isolated V46 Service image is `sha256:dd39e9f53a55982482f0fcf46f11ea756e38d8ba5f75e016b65c706bd09ab201`. Its runner and verifier checked seven source modules from commit `57798e0bec4f8b01e5296bbd5af175c35b617abd`, the container was healthy, and `/readyz` returned 200. All four public owner routes returned HTTP 200 and approved their source-bound observations. A later review found that `q3_cash_mapping.py` and `q3_common_stock_mapping.py` were omitted from the V46 source list even though `quarterly_mapping.py` imports both. The V46 outputs remain recorded as historical results, with this source-closure limitation.

| External runtime receipt | SHA-256 |
| --- | --- |
| Four public owner responses and decisions | `45dc6df433baf5ae9032711ac2c9ce78a42ba193621db3dfcb070390a73194ce` |
| Exact parser and decision artifact closure | `64c538251e97b2ac111faeb863b4b4758bbd0af6fd170068330f326e31519fa5` |
| Four persisted decision and audit reread | `1cbb2dd7c352e81d54f5909b2cd70d1c4c927425425560461d5366ac7b886e82` |
| Independent runtime verification summary | `4149d0e84011c3bdac8daed9df0f31389cb350fdb0da8a5c59ed08d5cfcbd4b6` |
| Compose and image runtime tuple | `3a9226e91c6a7753453c7c299a6757973583532cc5a5e96611e5621e3e2d83df` |

V46 cleanup receipt `runtime-cleanup-receipt-v46.json` confirms that its project containers, network, and named volumes were removed after the evidence above was copied and verified. The older V44 project volumes remain present.

## V48 preferred-share observation owner

V48 adds a public Service owner for the retained CVR Q3 preferred-share observation. It is intentionally a shares-only role. It records a typed `none_outstanding_witness` when `us-gaap:PreferredStockSharesOutstanding` is zero at 2026-09-30. It does not derive USD `preferred_claims`, bridge the observation to the 2026-11-04 common-share measurement date, or claim issuer-wide instrument absence.

- The source revision is `66ba0a633dc1bfed4dc510aca5ca3523db56a188`.
- The isolated image is `sha256:45c5b8d670dc5225c486f2f66c0f73cf836a767a5800b3f1ed04abf9c8944ea3`.
- The retained source is accession `0000019871-26-000025`, raw SHA-256 `fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce`, parser input SHA-256 `f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e`, parser fact digest `ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b`, and parser report artifact `5c9a75638f453f7ce1b618380bd36eb32c60b496bbc9b983c88e6e3498394fb8`.
- The preferred fact is `us-gaap:PreferredStockSharesOutstanding = 0 xbrli:shares` at 2026-09-30, with issuer scope and no dimensions. The owner result is `approved`, `perimeter_status=none_outstanding_witness`.
- Cash remained USD 633,933 at 2026-09-30. Common shares remained 966,132 at 2026-11-04 for `CVR`. Operating leases remained USD 106,158 current and USD 262,787 noncurrent. Held-for-sale remained USD 179,254 with `single_observed_asset` perimeter.
- Five decisions and five audit rows were persisted. The 17-artifact closure SHA-256 is `638c87f6c9a0c4e2a54a3aadfdd2d1de5303c3cb763bc0fa78cb8911db5f3386`.
- The service result SHA-256 is `e90868355dedca9eef896fa591f0c02ffc1aba184c3d5e294a9fe72264c49537`.
- The V48 persistence reread SHA-256 is `ac1313f1778fac9067c5293e644ea73a2b575c78ee251a9b1f23b4251f50934b`.
- The V48 runtime tuple SHA-256 is `2799ea46e12687f5ad7a6c8ae715290fd05cd7e01173982a9844da57c60eb221`.
- The independent V48 verification summary SHA-256 is `f286d8d454a2443fd10ebd1407e09f39ab71367247b35f5189d2fd086f9955f6`.
- The project-scoped V48 cleanup receipt SHA-256 is `16daddd0c69752ca2004bbfb4fddbfb6545bd9edfcbebd6e5f75646239cc236c`.

The V48 owner evidence remains observation mapping. The preferred zero-share witness still does not satisfy the all-instrument, same-instant awards/convertibles/warrants/rights inventory gate.

## V47 source closure and CI repair

V47 re-ran the same four public Q3 owner routes from source commit `bb341a367673fb4053bc68ea59a27bde468e622e` in an isolated project. Its image is `sha256:a4bcd7ef07853d781e98f48dc5e9c4dad46cd4b0fbb39bd7a93008fa69db4929`. The runner reports nine service source modules, including both cash and common-share owner modules. The verifier matches every reported module hash to `git show` at the recorded source revision, verifies the response and 16-artifact closure bytes, rechecks four persisted decision artifacts and four audit rows, and recomputes the Compose configuration digest.

- Cash was approved at USD 633,933 for 2026-09-30.
- Common shares were approved at 966,132 shares for 2026-11-04, security `CVR`.
- Operating leases were approved at USD 106,158 current and USD 262,787 noncurrent for 2026-09-30.
- Held-for-sale current assets were approved at USD 179,254 for 2026-09-30 as `single_observed_asset`.
- The 16-artifact closure SHA-256 is `26e5427c0fb4b5b8970327d2de9affae1ddf463d6882e44795da8f3885c09868`.
- The service result SHA-256 is `9097a9f44dc4e62c93241627d0fa4b975c8e317c7d356a7e6a0d5d4732b097df`.
- The persistence reread verified four decision artifacts and four audit rows using the existing `verify-q3-service-persistence-v46.py` checker against the V47 service result. Its receipt retains that checker’s V46 protocol tag and has SHA-256 `1cbb2dd7c352e81d54f5909b2cd70d1c4c927425425560461d5366ac7b886e82`.
- The V47 runtime tuple SHA-256 is `76f20a2b87e5b44706ac9f31e15260bb68f38f36237322662a3b3f1076cd4f34`.
- The independent V47 verification summary SHA-256 is `e4919de7f0bdf33fc9e89f57443faf1e1c1cb1d2e9a9d311a429a533c8fc6e27`.
- The V47 project-scoped cleanup receipt SHA-256 is `91f213df30f1586f870f396abd345138c5b13950d8ea082ce6313cdb757dc89a`.

The first V47 probe used the V46 output directory as its source mount and stopped before parsing because the retained artifact index was absent. That attempt is preserved in `attempts/runtime-input-mount-failure-v47.json`. The retry used the retained parser evidence directory and completed the owner probe. V47 runtime verification grants observation-mapping evidence only. It does not admit a canonical valuation release or calculation.

The first PR #688 CI run at `bb341a367673fb4053bc68ea59a27bde468e622e` failed mypy because the cash and common-share field constants were inferred as `str` while their decision fields require `Literal` types. Both constants now declare their matching `Literal` type. The same run reached the full Service suite and found five finance-lease mapping failures. `lease_liability_concept` had generalized direct-current classification to finance leases, hiding the direct GAAP concept from standard mapping and namespace validation. The root fix keeps that direct-current classification for operating-lease roles and preserves the standard direct-concept path for finance leases. The Q3 operating-lease owner continues to use its separate report selector and overlap rules.

The final focused lease and quarterly owner suite passed 127 tests after the root fix. Changed-source mypy, Ruff, Ruff format, and the Q3 source-closure regression passed locally. The V47 Service run remains pinned to source commit `bb341a367673fb4053bc68ea59a27bde468e622e`; the lease-helper repair is a later source change. The source-closure regression is part of the Fundamental Service contract gate. The latest PR-head CI result is recorded after it completes.

The V46 affected owner suite passed 565 tests with one skipped. Ruff, Ruff format, mypy, candidate and installed annual replays, the V45 qualification verifier, and the V46 owner and persistence verifiers passed. The V47 focused owner and source-closure suite passed 67 tests. The V48 preferred owner and route/source-closure suite passed 25 tests. This work does not establish a cutoff-bound share denominator, issuer-wide award and convertible scope, complete capital claims, a canonical release, formal EV-to-equity calculation, Workspace acceptance, or a Decimal whole-bridge oracle. #500 remains OPEN.
