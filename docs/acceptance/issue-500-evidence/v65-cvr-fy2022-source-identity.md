# V65 CVR FY2022 source identity

This receipt records issuer-scope validation for the retained CVR FY2022 10-K.
It does not record approved financial mappings, an operating release, or FCFF
admission.

## Source identity

The issuer is CVR, CIK `0000019871`. The filing is accession
`0001193125-23-083675`, form 10-K, filed and available on 2023-03-29. Its SEC
filing index names `d486850d10k.htm` and lists 430,431 bytes. The exact primary
member reconstructed from the accession-bound full submission has 430,431 bytes
and SHA-256
`21a44756e47f51188ca6416f59965b3bb958fb124fc3d000f77e9fae7a0d714a`. The full
submission response has SHA-256
`eedff008bd031496e0ce91a68c4e42176cc605d65d68aebc4d944387d40c9bd1`.

The retained SEC XBRL archive input has SHA-256
`22ebbc20cd1cd9eb385fee4f9657b262e858c2a2f444b80f1eb6ab2b7e12f10c`. Arelle
2.47.4 loaded this archive with the pinned SEC EFM and DQC V18 profile. The
parser report SHA-256 is
`4ca97c2440652b57d3956ce4ea58f82613aed83d2bb207ce7340511d7b0f2110`; its
semantic fact digest is
`42a52c49355668a195c663e11d755abb19e9b5713da1d004db3607deae0cd839`. The
report contains 466 facts and 34 EFM or DQC findings, all warnings. It records
zero network attempts and completed both validation engines.

The standalone primary-document HTTP response has SHA-256
`f705df2231d7cc119bf6fb958845a755aafc666a7c000b32aa7f522d9bc36bba`. It is
430,543 bytes and includes a trailing response script. It is excluded as the
exact primary member. The XBRL ZIP's inline-document member is a separate copy
with its own byte identity.

## Issuer-scope result

The issuer validator matched CIK `0000019871`, name `CHICAGO RIVET & MACHINE
CO`, and report period end 2022-12-31 under the frozen cutoff
`2026-12-26T08:30:40.918930Z`. Its output digest is
`2c93e5b49155aa046dfe892c2e23aeb5ca6011c0607c3ab1908bfa0b39aa7e2d`. The
result leaves security identity, domicile, regulatory approval, mapping review,
and data-release authority unestablished.

The first required financial mapping remains `contract_assets`. The FY2022
report has no consolidated `ContractWithCustomerAssetNetCurrent` observation or
contract-specific movement fact. The automatic mapping rule accepts a direct
instant observation for this role. General `OtherAssetsCurrent` and
`IncreaseDecreaseInOtherOperatingAssets` observations do not identify contract
assets. The role remains missing.

## Commands

The following commands ran from the issue-500 parser worktree on the host. Exit
codes are recorded at the end of each command.

```sh
PYTHONPATH=/Users/denniswong/.codex/worktrees/issue-500-parser-archive-support/fundamental-service/src /Users/denniswong/.codex/worktrees/issue-500-parser-archive-support/fundamental-service/.venv/bin/python /Users/denniswong/.codex/issue-evidence/500-qualified/parse-cvr-fy2022-opening-dqc.py
# exit 0

PYTHONPATH=/Users/denniswong/.codex/worktrees/issue-500-parser-archive-support/fundamental-service/src /Users/denniswong/.codex/worktrees/issue-500-parser-archive-support/fundamental-service/.venv/bin/python /Users/denniswong/.codex/issue-evidence/500-qualified/verify-cvr-fy2022-original-issuer.py
# exit 0
```

The initial standalone-source capture was retained separately and is not used
for the exact primary-document identity. The initial DQC run without the
required DEI 2022Q4 taxonomy file was also retained as a failed attempt. The
successful report uses the official SEC DEI schema response with SHA-256
`f4be9af778df87c7e315388b2eb847724a0914074dbf174ab358bcb093df3e34` in an
isolated overlay over the pinned fiscal taxonomy cache.

## Stop condition

Keep `contract_assets` missing until a source-bound owner finds a direct
eligible balance or implements and verifies an explicit cross-period
roll-forward contract. Do not use the issuer-scope match as financial mapping
or release authority.
