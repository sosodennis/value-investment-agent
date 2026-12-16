# Retained replay v10

This bundle requalifies the installed retained-mapping loader after v9. The 69
executed Service files and their closure are unchanged from v9; the successor
binds the v9 resource, relocatable replay tooling, original input hashes, and the
current-source diagnostic identity. It does not authorize a new filing, release,
or valuation.

The local replay package includes the #495 fixture report, record map, release
manifest rows, twenty mapping batches, four operator inputs, the #621 expected
input record, and the two #500 v5 predecessor outputs. The 78 content objects
read by the four-release replay total 438,214,264 bytes and remain in the
separately retained #495 recovery store. The reproducible input contract records
27 external source-file identities, names, sizes and SHA-256 digests, plus the
78 content-object paths, sizes and hashes, in `replay-input-manifest.json`.

To replay from another checkout, copy `replay-input-locator-template.json` to a
private local file, replace each placeholder with the corresponding retained
path, and pass the file in `ISSUE500_REPLAY_INPUT_LOCATOR`. Keep the locator
outside Git: it contains local paths, while the checked-in manifest binds every
external file and content object by identity, size and hash. The scripts reject
missing, added, duplicated or changed inputs before replay. They do not depend
on the original workstation path.

The formal Service refusal retained in this bundle is a current-source probe at
`2026-12-16T13:02:47Z` for CIK `0000019871`, security `CVR`, and `fcff_dcf-v2`.
It is not evidence for the separately screened historical `2026-04-15` case.
The verifier binds the refusal to the copied Service result, source-plan request,
acquisition artifact and capture timestamps.

The commands recorded in `replay-command-receipts.json` use the exact worktree
and `ISSUE500_QUALIFICATION_ROOT` for the run. The input locator is supplied as
an environment variable so another reviewer can reproduce the run from an
equivalent retained-source bundle.
