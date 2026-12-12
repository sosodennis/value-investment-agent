# Issue #507 acceptance record

This delivery records reproducible offline parser evidence for the two fixed Tesla SEC originals. All standard QName/context occurrences are present, including the four typed date contexts repaired in #662. The FY2023 value oracle verifies 1,338 values and explicitly leaves 82 markup/textBlock values unsupported. Strict validation refusals remain recorded separately. No complete accounting or downstream product support is claimed. The #662 prerequisite merged after all applicable CI and independent reviews passed. Final integration-head CI and merge verification are recorded in the [issue delivery receipt](https://github.com/sosodennis/value-investment-agent/issues/507).

## Source identity and scope

The originals came from `fundamental-service/tests/fixtures/sec-edgar/capture_manifest.json`. The capture manifest SHA-256 is `b15468dec2c85c163ad3ef86b4ee4b8096bb71aa699f960a3981b235da4f88da`.

| Case | Accession | Form | HTML SHA-256 | XBRL archive SHA-256 | Amendment scope |
| --- | --- | --- | --- | --- | --- |
| Tesla FY2023 original | `0001628280-24-002390` | `10-K` | `450428c73c70775ccc288b2ac48ac2d6b81a128357fe6e92f0cf3ab76a05322e` | `078b4b6ecfcb19653af5b75e87435104eb015094da70c050d9c568e1a43d1ec4` | not an amendment |
| Tesla FY2024 Part III amendment | `0001104659-25-042659` | `10-K/A` | `ac21201742aa3e815678e0f1dad7605b9f659423966981497b1e1e285233a432` | `90f1933fa37f4937af8a88f70206274b2e6594496f27ed16445f807469761036` | `unknown` |

The amendment names parent accession `0001628280-25-003063`. The parent was excluded from the cohort and was not loaded. No FY2023 facts were used to complete the amendment.

The prior #493 portable evidence remains represented by its pinned identity in `results.json.xz`: archive SHA-256 `512ab606420e002b42130f3baa68f4d36c9abae8cce5036dcef16a655fcfdcaf`, result SHA-256 `639d63ae43cd4d3931aedee3845c577e8eed42cd1369efaa5b7dafe07e4a88ea`. It reported 276 FY2023 parser facts and zero Part III facts under its parse-only profile; both retained `SEC_VALIDATION_REQUIRED`. This run is separate evidence under the strict offline profile.

## Pinned resources and runtime

The existing cache builder used the two #494 official-resource manifests, the #602 CYD delta, and a retained cache. It ran with Docker networking disabled and did not use a network fallback.

- Taxonomy cache SHA-256: `ad77a4354c9583657e18f6349c48d76e13da435c439edce7abf224bf332d8b82`
- Cache resources: 3,231, including 403 resources and 53,359,842 bytes from the 2023 edition
- Total pinned resource bytes: 495,354,814
- Validation profile: `sec-efm-us-dqc-v31.0.3`
- Profile digest: `6f42bdbf9060f90e0a5037feb28b05b7ae62d289a551758607703a5457683018`
- Arelle: `2.47.4`; Python: `3.12.16`; Pydantic: `2.14.2`; isodate: `0.7.2`
- Container image: `sha256:c4acfec35c905d43ceba333beb3a1dc07c1e4cd6b206a3726d4aa3ff87b31c8a`; network: `none`
- Selected DQC US-GAAP 2023 resource SHA-256: `25114f8810ad4650d37f0c0e973e243378902c5cccc828e1bf4b12507d089059`
- Default DQC ruleset SHA-256: `0eb33d095ac0ae08f01c508526b35523534659d661bc62873ac1400deec87930`
- EDGAR plugin SHA-256: `054a21fa824797787acc2c6e98af4bb040c51bbee41b613cee1793db8fd144af`
- XULE plugin SHA-256: `63123d67048019e3c49a0efde0e0aa8ec3eba0fc971da56ebd96dea8e40cd713`

`resource-pins.json.gz` contains the complete pinned inventory. `results.json.xz` records each filing’s direct and transitive dependencies, official URLs, cache paths, byte sizes, and SHA-256 values.

## Parser coverage and validation

The formal parser command completed with exit code `0` and wrote both complete XZ parser reports. It used code revision `d6860268365801386588dfc742e581044037b61e`, the image and profile above, and no network. The source, cache and runtime resource mounts were read-only; the new evidence directory was writable. The two-CPU, 3 GiB container completed in 77.3 seconds.

| Case | Parsed facts | Standard QName/context occurrences | Value comparison | Parser result | First unproven judgment |
| --- | ---: | ---: | --- | --- | --- |
| FY2023 original | 1,696 | 1,420 source / 1,420 parsed | 1,338 matched; 82 markup or textBlock values unsupported | `partial` | Value oracle: unsupported markup/textBlock transforms |
| FY2024 Part III amendment | 37 | 37 source / 37 parsed | 37 matched, including 35 unitless DEI facts | all retained inline QName/context occurrences read | EFM/DQC |

For FY2023, entity, period, unit, and dimension checks each matched 1,420/1,420 occurrences. No standard facts or QName/context occurrences are missing or extra. The four typed RPO date dimension members preserve the original 2023 QName, XML structure, namespace scopes, and `2024-01-01`. The independent source inventory constructs its identity directly from the original XML without calling the production serializer. The 82 unsupported markup/textBlock values retain fact identity, QName, context, transform, and a hash of source lexical content. They are unverified by this value oracle and are not classified as undisclosed or as parser omissions.

Both cases ran strict EFM/DQC over the retained filing package. FY2023 retains `EFM.5.02.05.disallowedElement`; filename and graphic-file findings from the incomplete staging path disappeared after correction. The amendment retains `DQC_TAXONOMY_RULESET_UNAVAILABLE` and `EFM.5.02.05.disallowedElement`; its DQC ruleset applicability gate still refuses it.

Identity resolution, mapping, accounting semantics, calculation execution, and publication did not run. Parser success is not accounting verification, calculation qualification, or release. This delivery does not claim complete Tesla product support.

The typed-dimension defect is tracked in [blocker #662](https://github.com/sosodennis/value-investment-agent/issues/662), delivered through PR #664. It changes the annual parser execution closure. Its owner requalified all 66 source files, replayed 500 decisions (490 approved, 10 abstain), four historical publications, and 20 classifications through the actual installed loader. These historical replays grant no new filing authority. The original defect, initial exclusive-C14N attempt, descendant namespace correction, and separate replay identities remain in the #662 acceptance evidence.

The first unproved judgment for FY2023 is the 82-value markup/textBlock oracle limit. A future consumer of those values must add independently source-bound transform evidence and repeat the affected comparisons. The amendment's first unproved judgment is EFM/DQC, including `DQC_TAXONOMY_RULESET_UNAVAILABLE`; resumption requires a qualified applicable ruleset and strict revalidation of that exact amendment. Identity, mapping, accounting, calculation and release keep their own gates. Neither FY2023 nor the excluded parent can complete the amendment.

## Retained replay and tamper checks

Retained replay completed with exit code `0`. It reported zero parser calls, zero network calls, zero evidence rewrites, unchanged source bytes, and an unchanged taxonomy cache. It preserved the #493 refusal identity. Replay checks the canonical cohort and source metadata, exact refusal-to-case correspondence, result/report/runtime hashes, and resource paths. It rejects symlinks at the bundle root and inside the bundle.

The replay receipt pins `results.json.xz` SHA-256 `6d1fff6a63511ee0ded7787211d446bbc54329dd299b80a15595dae80e16f8f4`. This is the compressed file hash. Replay completed in 22.51 seconds. Self-test completed in 50.75 seconds. A separate full replay rejected a disposable bundle containing the excluded parent in 4.94 seconds; all three commands exited `0`.

The self-test completed with exit code `0`. It detected altered QName/context, parser value, independent oracle value, source hash, cache hash, and DTS pin. It also rejected a changed amendment form, scope, parent accession, and URL; adding the excluded parent or duplicating the amendment; duplicate, out-of-cohort, or status-inconsistent refusals; absolute and traversal inventory paths; root and internal bundle symlinks; and changes to the image, network, dependency versions, source identity, profile, Compose settings, ports, and parser limits. A disposable synthetic parser refusal replay made zero parser/network calls and zero evidence rewrites.

The self-test receipt records the same compressed result hash and unchanged result bytes. The environment validation uses the full source revision supplied by the command, a pinned image ID, and disabled Docker networking. Replay checks every runtime field against the same pinned environment.

## Commands and local checks

Exact argv, runtime image, mount identities, network mode, exit codes, stdout, and stderr are in the adjacent command receipts:

- `cache-builder-command.json`: existing pinned-resource builder, exit `0`
- `parser-command.stdout.json`: formal offline parser, exit `0`
- `replay-command.stdout.json`: retained replay, exit `0`
- `self-test-command.stdout.json`: verifier self-test, exit `0`
- `excluded-parent-replay-command.json`: full replay rejects the excluded parent accession in a disposable bundle, exit `0`
- `review-results.json` and `final-independent-review.json`: independent source and evidence reviews, including fixed-image replay, self-test, and excluded-parent controls, all exit `0`
- `prerequisite-662-delivery.json`: exact #662 reviewed head, completed CI and merge identities
- `test-command-results.json` and `test-command-results.md`: full-suite, focused, and static checks with exact commands, source identities, and exit codes

Ruff `0.14.10`, formatting, mypy `1.19.1`, Python compileall, and `scripts/architecture_guard.py` passed. The combined evidence, parser, fiscal focus, retained mapping and architecture tests passed with 153 passed and 10 skipped on `d6860268365801386588dfc742e581044037b61e`. The previous complete #507 suite passed 7,247 tests at `9afebe924c6b4abbfd1580067869d84aca525261`; this is historical evidence and does not verify the changed serializer. The final #662 local suite at `b9d750027ef865fb1ffc9b41d2746a2e7cefa8cd` recorded 7,245 passed, 876 skipped and one deadline/retry test failure. Its unchanged authority module separately passed all 49 cases. Those results remain distinct; neither focused rerun turns the failed full suite into a pass. Final-head complete CI, including `fundamental-service-contract-gate`, is required independently.

The earlier wrong-database-role full run and corrected pre-#662 parser evidence remain recorded under their original revisions. `prior-attempts.json` pins the old result `43664abd…` at `066f573c…`, its four typed-context mismatches, and a new output-directory refusal that occurred before any parser work. The corrected command used a fresh child output directory and then completed both sources. No capture, resource pin, EFM/DQC policy, or financial oracle value changed.

## Qualification and release state

The taxonomy cache and validation profile are unchanged. The parser source SHA-256 is now `a48fc457ed8ca61fab49c889f0a0373058e68344817828fb20897d7f41b8b5ed`. New #662 qualification resource SHA-256 `7ae97b57a9072731022a2dcf3151d819dfec5be331432f67aa34159a7f1ad8b5` pins the 66-file closure `7746c31bfbbd7ba1f492b0042b8af9577e5c52708f301ab05087a83853f6c56d`. Every source hash matches this #507 worktree. The evidence oracle and runner files are outside that closure; their own source hashes are bound into the parser bundle and replay.

The parser-evidence acceptance preserves successful coverage and explicit limits. Product calculation and release remain unexecuted. Independent reviews passed on the prior pinned bundle; the type-correction source review also passed. The current bundle evidence follow-up is required before merge and recorded on the issue. PR #664 merged to `main` as `86ca63e31be9bbb1cbaf8a0d292178c8a1e79a8a`, and #662 closed. Its exact reviewed head `0c46a045c15c4292e2a54d9304f954ac78276796` passed every applicable CI gate, including the complete service suite with 7,250 passed and 872 skipped, the 19-test caller boundary, lint, format, and mypy. The merged main tree matches that reviewed head.

The #507 branch merged this main ancestry without a file change. All ten bundle source hashes and 66 qualification source hashes remain identical to the formal execution. Repeating acquisition, parser work, or qualification for this metadata and ancestry update would not exercise changed inputs. The final PR head still requires every applicable CI gate, including `fundamental-service-contract-gate`. The issue delivery receipt records the final head, all check conclusions, merge commit, issue states, main tree comparison, and cleanup after they complete. No older CI run is presented as a check on that final head.

## Caller-pinned manifest correction

Independent source review of `9de45f07e250531966edd7893594f56e9b5497d2` found that report hashes stored only inside the result allowed coordinated report/result edits. [Blocker #665](https://github.com/sosodennis/value-investment-agent/issues/665) records that provenance defect. The evidence producer now writes a manifest over the exact result, resource inventory, and report blobs. Replay and self-test require an explicit caller-provided `--bundle-manifest-sha256` before loading the result. The final caller pin is `17c4df2dd2151434d2cb7edb69dc8d8f1f70fef91d9f8cc5687d0c846c8d93cb`. Changing the manifest together with report/result bytes still refuses against this independent pin.

The final self-test rejects coordinated report/result/manifest replacement, missing pins, and wrong pins. Its disposable parser-refusal fixture receives its own explicit pin and retains zero HTTP/parser/rewrite work. Runtime-field mutations also receive a disposable bundle pin so they continue to exercise the inner runtime checks. The excluded-parent control checks both the original pin refusal and the canonical cohort refusal under an explicitly pinned disposable bundle. The original valid bundle remains unchanged.

The #665 code follow-up reviewer ran eight evidence tests, lint, format and architecture checks with no actionable regression. Its locally reconciled Python/Pydantic replay is recorded as a limited review probe, separately from the author's exact fixed-image parser/replay/self-test receipts. Before the type correction, the independent evidence reviewer directly repeated replay, self-test, and excluded-parent controls in the exact pinned image, with read-only repository evidence and network `none`; all exited `0`. Replay reported zero HTTP, parser calls, and rewrites, with source and cache unchanged. It verified all bundle blobs, four filing-source hashes, ten tool hashes, unchanged fact/context/value outcomes, and explicit limits against the prior bundle. The reviewer did not repeat parser or qualification work; those runs and the separate #662 review remain separately bound. Final head CI is a delivery gate recorded on the issue.

## Acceptance boundaries and delivery record

The original #507 criteria are satisfied as an evidence delivery when the final CI and merge receipt passes: official pinned 2023 dependencies are retained, the exact originals have complete standard QName/context coverage, scope stays separate, strict validation and downstream gates remain explicit, and same-input replay adds no work or evidence writes. The 82 markup values and amendment EFM/DQC refusal remain partial or unsupported outcomes with the restart conditions above. They do not establish issuer nondisclosure or complete Tesla support.

The final metadata update changes only these acceptance records. CI results and post-merge cleanup are written to the linked GitHub issue because the exact final head and merge identity are known only after this commit. The receipt includes commands, exit codes, exact heads, check URLs, merged tree checks, issue closure, and task-owned cleanup. Retained private sources, evidence, and pinned cache are preserved.

## CI type correction

The prior `da491b23` CI ran the complete service suite successfully with 7,258 passed and 872 skipped, then failed its all-changed-source mypy invocation with seven type errors. The earlier local scripts-only invocation did not expose the inferred model signatures from simultaneously checked production modules. This failed gate is retained in `type-ci-prior-attempt.json`; the superseded `0e327cc6` run was cancelled after that finding.

Commit `d6860268365801386588dfc742e581044037b61e` names the existing profile arguments explicitly and marks the unconditionally raising parser-refusal callback `NoReturn`. The all-ten-source-file mypy command now passes, alongside 153 focused tests, lint, format, architecture and documentation checks. Both exact originals, replay, self-test and excluded-parent controls were repeated in the pinned image; fact/context/value and strict validation outcomes remain unchanged. The two modified evidence scripts are outside the 66-file annual execution closure, so its source hashes and qualification stay unchanged. Original failed and successful attempts retain their identities in Git and private evidence. The new bundle requires a separate independent follow-up and final-head CI before merge; their exact results are recorded in the GitHub delivery receipt.
