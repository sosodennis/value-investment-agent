# Issue #662 acceptance record

## Result

The Arelle adapter now serializes a typed XBRL dimension from its XML element. It preserves the expanded namespace context and inclusive canonical XML instead of serializing Arelle's `ModelObject[...]` debug representation. The parser report keeps the existing `dimensions` field shape. Typed members use the `typed:` prefix followed by canonical JSON with format `xbrl-typed-dimension-xml-v1`.

The fiscal diagnostic focus adapter uses the same serializer. The focused parser tests cover nested child elements, the typed member QName, namespace URI, and source value. A descendant QName binding regression distinguishes identical `c:Account` text bound to `urn:customer:a` and `urn:customer:b`.

## Retained Tesla original

The formal parser ran on Tesla FY2023 accession `0001628280-24-002390` using the retained HTML SHA-256 `450428c73c70775ccc288b2ac48ac2d6b81a128357fe6e92f0cf3ab76a05322e` and archive SHA-256 `078b4b6ecfcb19653af5b75e87435104eb015094da70c050d9c568e1a43d1ec4`.

The run used Arelle `2.47.4`, Python `3.12.16`, image `sha256:c4acfec35c905d43ceba333beb3a1dc07c1e4cd6b206a3726d4aa3ff87b31c8a`, Docker network `none`, cache hash `ad77a4354c9583657e18f6349c48d76e13da435c439edce7abf224bf332d8b82`, and profile `sec-efm-us-dqc-v31.0.3` with digest `6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018`.

The parser read 1,696 facts and retained 31 strict EFM/DQC findings across seven finding codes. It made zero network attempts. All four typed RPO occurrences in contexts `c-89` and `c-104` preserve the US-GAAP 2023 typed-member QName and XML value `2024-01-01`. The source value remains separately recorded; these findings do not establish accounting qualification or product publication.

The independent TDD failure showed `ModelObject[777, typed-dimensions.xbrl line 5)` where the regression expected a typed identity. The same test passed after the adapter fix.

## Retained annual execution qualification

The change to `arelle_parser.py` changes the existing 66-file annual execution closure. The new resource `retained-annual-mapping-31b-execution-662.json` pins all 66 source hashes and closure digest `7746c31bfbbd7ba1f492b0042b8af9577e5c52708f301ab05087a83853f6c56d`. Its SHA-256 is `7ae97b57a9072731022a2dcf3151d819dfec5be331432f67aa34159a7f1ad8b5`. Existing qualification resources, including the #632 resource with SHA-256 `04a385766173d97c57dbfb320eab405efb4a32bc7303ba884028925de64c9db3`, remain byte-identical.

Candidate and deployment-loader replays reproduced 500 retained mapping decisions, with 490 approvals and 10 abstentions. They reproduced four historical publications and 20 issuer classifications. Mapping decisions match the #632 predecessor bytewise. Historical statement results match the #632 predecessor, apart from the expected execution identity. The replays record `current_live_authorization=false` and grant no new filing authority.

The [machine-readable acceptance results](issue-662-results.json) and [final retained-original parser receipt](issue-662-evidence/descendant-namespace-review-fix/retained-original-parser-receipt.json.xz) record source/runtime identities, exact commands, exit codes, result hashes, and skips. The remaining qualification inputs and replay receipts are in `docs/acceptance/issue-662-evidence/`.

## Checks

The previous full Fundamental Service suite passed with 7,245 tests, 876 skips, and 6 warnings in 2,218.78 seconds at `1184dc6f1d19091faa38bc24234c5281977cacd8`. That source used exclusive canonicalization. Independent review then found that namespace bindings declared on descendants were lost, so this earlier result does not verify the final serializer. The final local full suite at `b9d750027ef865fb1ffc9b41d2746a2e7cefa8cd` exited `1`: 7,245 passed, 876 skipped, one failed, and six warnings in 2,244.65 seconds. The 0.4-second authority registry deadline test returned its expected deadline error before the command artifact was available, then failed the retained-artifact read. The same-source authority module rerun passed all 49 tests. This rerun does not turn the failed full run into a pass; full CI remains required. It used the isolated Compose project `value-investment-agent-denniswong-662-tests`, PostgreSQL `16-alpine`, host port `15592`, database role `fundamental`, and `track_commit_timestamp=on`.

The focused parser, fiscal diagnostic focus, and retained annual mapping tests passed with 121 passed and 10 skipped. Ruff, formatting, mypy, compileall, and the architecture guard passed. The serializer follow-up independent review passed. Whole-PR review passed after the reviewer ran 277 targeted tests (12 skipped), checked parser identity and fiscal evidence paths, and verified every source hash in the new qualification. Acceptance-evidence review verified all 30 compressed artifacts, source and loader pins, retained outputs and source-bound typed RPO dates. Its one stale pending-review sentence was corrected. Final pull request CI remains pending.

#662 PR #664 remains draft until the final CI suite and remaining gates pass. The PR references #662 and #507 until its acceptance gates complete. Service/Core caller boundaries passed separately with 19 tests. #507 remains open until its retained parser bundle is regenerated against the merged serializer and its remaining acceptance checks pass.

## Descendant namespace review correction

The first independent review demonstrated that exclusive C14N discarded namespace bindings used only by descendant QName text. Two different typed values therefore produced identical dimensions. The fix uses inclusive C14N and reruns the full 66-file qualification. Candidate, provisional installed loader, and final installed loader each reproduced 500 decisions, four historical publications, and 20 classifications. The final installed loader ran at `b9d750027ef865fb1ffc9b41d2746a2e7cefa8cd`.

The final parser probe retains 1,696 facts, 31 strict findings, and zero network attempts. The four typed dates remain `2024-01-01`; inclusive XML preserves all namespace scopes. Its exact command, exit code, script bytes, source hash, and output are in [the correction evidence inventory](issue-662-evidence/descendant-namespace-review-fix/integrity-manifest.json). The initial evidence remains under its original identities in the parent evidence directory.
