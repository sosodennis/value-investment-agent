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

The isolated V46 Service image is `sha256:dd39e9f53a55982482f0fcf46f11ea756e38d8ba5f75e016b65c706bd09ab201`. Its source files match commit `57798e0bec4f8b01e5296bbd5af175c35b617abd`, the container was healthy, and `/readyz` returned 200. All four public owner routes returned HTTP 200 and approved their source-bound observations. The result verifier checked response body hashes, exact 16-artifact closure membership and bytes, all four persisted decision bodies, all four audit outcomes and source hash sets, and the independent container source hashes.

| External runtime receipt | SHA-256 |
| --- | --- |
| Four public owner responses and decisions | `45dc6df433baf5ae9032711ac2c9ce78a42ba193621db3dfcb070390a73194ce` |
| Exact parser and decision artifact closure | `64c538251e97b2ac111faeb863b4b4758bbd0af6fd170068330f326e31519fa5` |
| Four persisted decision and audit reread | `1cbb2dd7c352e81d54f5909b2cd70d1c4c927425425560461d5366ac7b886e82` |
| Independent runtime verification summary | `4149d0e84011c3bdac8daed9df0f31389cb350fdb0da8a5c59ed08d5cfcbd4b6` |
| Compose and image runtime tuple | `3a9226e91c6a7753453c7c299a6757973583532cc5a5e96611e5621e3e2d83df` |

V46 cleanup receipt `runtime-cleanup-receipt-v46.json` confirms that its project containers, network, and named volumes were removed after the evidence above was copied and verified. The older V44 project volumes remain present.

The final affected owner suite passed 565 tests with one skipped. Ruff, Ruff format, mypy, candidate and installed annual replays, the V45 qualification verifier, and the V46 owner and persistence verifiers passed. This slice does not establish a cutoff-bound share denominator, issuer-wide award and convertible scope, complete capital claims, a canonical release, formal EV-to-equity calculation, Workspace acceptance, or a Decimal whole-bridge oracle. #500 remains OPEN.
