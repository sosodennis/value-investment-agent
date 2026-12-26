# V49 comparative finance-lease absence

## Scope

V49 preserves V48 and adds a date-token witness for the FY2023 comparative
finance-lease absence in the retained CVR FY2024 10-K. The witness binds the
exact text `December 31, 2023` in the annual duration passage to the role
instant. The evaluator also requires the passage context to be an annual
duration containing that instant and revalidates the quote and date spans
while rebuilding canonical facts.

The source is CIK `0000019871`, accession `0000950170-25-046656`. Its raw
SHA-256 is `9406072df51455a7a766aed29cb4816d39579e14cac9ece4be4d962844689503`,
parser-input SHA-256 is
`02aaf445d36f5206361fa06d05fb4beb2902feb5f96653a95bbf01ecb1730226`, complete
fact digest is `abb521df04690b9a3866f39e9553c3fc211ac0cced1e80ca4eaf97d233f8b405`,
and lease-note fact digest is
`791f20850b8de655f23d24bebbddfef9c6b74beda7c0b89b57b49c564e8cc729`.

The exact comparative passage says the lease was extended month to month from
July 1 through December 31, 2023. The same source fact states that the short-
term lease practical expedient applies to leases of 12 months or less. The
registration is limited to the cited note, accession, annual duration context,
and exact date witness.

## Owner results

| Accession | Period | Role | Status | Value | Unit |
| --- | --- | --- | --- | ---: | --- |
| `0000950170-25-046656` | `2023-12-31` | `current_finance_lease_liabilities` | approved | `0` | `iso4217:USD` |
| `0000950170-25-046656` | `2023-12-31` | `long_term_finance_lease_liabilities` | approved | `0` | `iso4217:USD` |
| `0000950170-25-046656` | `2024-12-31` | `current_finance_lease_liabilities` | approved | `0` | `iso4217:USD` |
| `0000950170-25-046656` | `2024-12-31` | `long_term_finance_lease_liabilities` | approved | `0` | `iso4217:USD` |
| `0000019871-26-000004` | `2025-12-31` | `current_finance_lease_liabilities` | approved | `0` | `iso4217:USD` |
| `0000019871-26-000004` | `2025-12-31` | `long_term_finance_lease_liabilities` | approved | `0` | `iso4217:USD` |

Candidate and deployment-loader rows match. The V49 retained successor replay
also matches 500 annual mapping decisions, with 490 approved and 10 abstained,
and four saved annual releases with 20 classifications. Qualification resource
SHA-256 is
`241af5938e16bdb0a07b02517ae0f8bc967c886c2fe83e4020ffbe13f65f29c6`.
Verification status is `PASS_CANDIDATE_AND_INSTALLED_LOADER`.

The bootstrap resource and its first loader identities are preserved under
`attempts/bootstrap/`. They are explicitly marked bootstrap-only and are not
used by the final V49 qualification digests.

The candidate replay ran on `64ddf631e` and the installed replay on `df3ace9c4`.
Mapping, historical and finance-lease outputs matched the retained files
byte for byte in both replays. The verifier checks each loader hash against
the Git revision recorded by that run. The earlier mismatched receipts are
preserved under `attempts/revision-mismatch/`.

## Product boundary

This result establishes automatic-mapping and canonical-fact reconstruction
for the two finance-lease roles over FY2023-FY2025. It does not establish
formal issuer-release admission, complete capital roles, cutoff-bound shares
or awards, market policy, valuation calculation, EV-to-equity bridge, per-share
value, workspace acceptance, or the independent Decimal oracle. No Service,
release, calculation, workspace, Decimal, or full CI acceptance was run.

Issue #500 remains OPEN. PR #684 remains Draft / `Refs #500`.
