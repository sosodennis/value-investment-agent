# Issue #507 acceptance record

This delivery provides partial offline evidence for the fixed Tesla SEC originals. It does not satisfy the parser completeness and downstream qualification criteria, so the pull request uses `Refs #507` and the issue stays open.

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

The formal parser command completed with exit code `0` and wrote both complete XZ parser reports. It used code revision `9afebe924c6b4abbfd1580067869d84aca525261`, the image and profile above, and no network.

| Case | Parsed facts | Standard QName/context occurrences | Value comparison | Parser result | First unproven judgment |
| --- | ---: | ---: | --- | --- | --- |
| FY2023 original | 1,696 | 1,420 source / 1,420 parsed | 1,338 matched; 82 markup or textBlock values unsupported | `partial` | Parser coverage: typed context semantic mismatch and unsupported value transforms |
| FY2024 Part III amendment | 37 | 37 source / 37 parsed | 37 matched, including 35 unitless DEI facts | all retained inline QName/context occurrences read | EFM/DQC |

For FY2023, entity, period, and unit checks matched 1,420/1,420 occurrences. Dimension checks matched 1,416/1,420. Four typed RPO date dimension members have source value `2024-01-01`, while the current Arelle adapter records an Arelle `ModelObject[...]` value. This is retained as a parser adapter defect. The 82 unsupported markup/textBlock values retain fact identity, QName, context, transform, and a hash of source lexical content; they are not classified as undisclosed.

Both cases ran strict EFM/DQC. FY2023 is blocked by `EFM.5.01.01.tooManyCharacters`, `EFM.5.02.05.disallowedElement`, and `EFM.5.02.05.graphicFileError`. The amendment is blocked by `DQC_TAXONOMY_RULESET_UNAVAILABLE`, `EFM.5.01.01.tooManyCharacters`, and `EFM.5.02.05.disallowedElement`. The amendment’s resource closure is complete and pinned; the DQC ruleset applicability gate still refuses it.

Identity resolution, mapping, accounting semantics, calculation execution, and publication did not run. Parser success is not accounting verification, calculation qualification, or release. This delivery does not claim complete Tesla product support.

The typed-dimension defect is tracked in [blocker #662](https://github.com/sosodennis/value-investment-agent/issues/662). Fixing the adapter changes the annual parser execution closure. Requalification would need to replay 500 mapping decisions, 4 publications, and 20 classifications. The current estimate is 2–4 effective engineering days, excluding CI wait.

## Retained replay and tamper checks

Retained replay completed with exit code `0`. It reported zero parser calls, zero network calls, zero evidence rewrites, unchanged source bytes, and an unchanged taxonomy cache. It preserved the #493 refusal identity. Replay checks the canonical cohort and source metadata, exact refusal-to-case correspondence, result/report/runtime hashes, and resource paths. It rejects symlinks in the evidence bundle.

The replay receipt pins `results.json.xz` SHA-256 `dcdba6b479db9189da0ae91ffe6f81b51451dc6c6a389bf831f47894747ee8e3`. This is the compressed file hash.

The self-test completed with exit code `0`. It detected altered QName/context, parser value, independent oracle value, source hash, cache hash, and DTS pin. It also rejected a changed amendment form, scope, parent accession, and URL; adding the excluded parent or duplicating the amendment; duplicate, out-of-cohort, or status-inconsistent refusals; absolute and traversal inventory paths; and a symlink passed through the replay entrypoint. A disposable synthetic parser refusal replay made zero parser/network calls and zero evidence rewrites.

The final self-test receipt records the same compressed result hash as replay and confirms that the result bytes were unchanged after the test.

## Commands and local checks

Exact argv, runtime image, mount identities, network mode, exit codes, stdout, and stderr are in the adjacent command receipts:

- `cache-builder-command.json`: existing pinned-resource builder, exit `0`
- `parser-command.stdout.json`: formal offline parser, exit `0`
- `replay-command.stdout.json`: retained replay, exit `0`
- `self-test-command.stdout.json`: verifier self-test, exit `0`
- `test-command-results.json`: test suite results; final full-suite run is in progress and will be recorded before delivery

Ruff `0.14.10`, formatting, mypy `1.19.1`, Python compileall, focused issue tests (4 passed), and `scripts/architecture_guard.py` passed on the current source. The full Fundamental Service suite is running with database role `fundamental` on the isolated `value-investment-agent-denniswong-507-tests` Postgres 16 container at `127.0.0.1:15591`, with `track_commit_timestamp=on`. No full-suite result is claimed until that command exits.

## Qualification and release state

The parser source SHA-256, taxonomy cache identity, validation-profile digest, and 66-file annual execution closure match the existing #632 qualification. The source/report evidence change does not modify that execution closure. The typed-dimension parser repair would require new qualification and replay by its owner.

This is partial evidence. The PR must use `Refs #507`; keep the issue open. Applicable PR CI, including `fundamental-service-contract-gate`, and the independent final diff review remain required before merge.
