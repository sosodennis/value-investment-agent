# Retained CVR Q3 capital candidate fact set

This receipt rebuilds a partial candidate fact set from the already-retained CVR Q3 parser report, five persisted quarterly owner decisions, and the retained primary filing. It does not grant release or valuation authority.

## Verified retained identities

- SEC filing accession `0000019871-26-000025`.
- Primary filing SHA-256 `fab6e80c44be483b8b2d11b39269726de19854872fd09a056506447a36c979ce`.
- Parser input SHA-256 `f097c00723f491bf31a8c984920bfcb51572a94dc32e9c7c0e728cc05569c74e`.
- Parser report artifact ID `sec-parser-action-report-v1:888a11c979db591a69ca96078eb7d60416917473ef5d5bd74a6cbdfe97f671b9`.
- Parser report artifact SHA-256 `888a11c979db591a69ca96078eb7d60416917473ef5d5bd74a6cbdfe97f671b9`.
- Parser fact digest `ac539d9820b0192e7b97c8ce5eaa073b0f6f10654af6ed382fda3ec6c0e5565b`.
- Retained V48 owner artifact closure SHA-256 `638c87f6c9a0c4e2a54a3aadfdd2d1de5303c3cb763bc0fa78cb8911db5f3386`.

The verifier hashes the retained parser report bytes, then checks their canonical JSON-mode serialization reproduces the same artifact hash. It also hashes each of the five persisted decision artifacts, checks their artifact IDs and parser-report references, and checks the retained original filing bytes against the fixed raw-source SHA.

## Candidate fact-set result

Six roles are present and eligible.

| Role | Value | Unit | Period | Security |
| --- | ---: | --- | --- | --- |
| `cash_and_equivalents` | 633,933 | USD | 2026-09-30 instant | issuer |
| `common_shares_outstanding` | 966,132 | shares | 2026-11-04 instant | CVR |
| `current_operating_lease_liabilities` | 106,158 | USD | 2026-09-30 instant | issuer |
| `held_for_sale_assets` | 179,254 | USD | 2026-09-30 instant | issuer, one observed asset |
| `long_term_operating_lease_liabilities` | 262,787 | USD | 2026-09-30 instant | issuer |
| `preferred_shares_outstanding` | 0 | shares | 2026-09-30 instant | issuer |

No conflicts were found among the selected candidates. The held-for-sale decision retains the `single_observed_asset` perimeter. Zero preferred shares remains a shares observation and does not establish a USD preferred claim.

Required roles still missing from this filing's candidate set include convertible instruments, current and long-term finance leases, current and long-term interest-bearing debt, non-operating assets, noncontrolling interests, other share classes, and preferred claims. The complete non-operating-asset perimeter and same-instant all-holder award/instrument inventory remain unsupported.

`formal_release_authority`, `complete_capital_claims`, and `complete_award_inventory` are all false. This is not a canonical release or positive valuation artifact.

## Reproduction

This verifier is preserved byte-for-byte with the V49 receipt. Its decision
union and `quarterly_mapping` import belong to the source snapshot that
introduced this verifier, commit
`e1cfd8381efae2d86f8c5252112a57a3f9d265aa`. I reran it in that detached
checkout with both the current venv and the checkout's locked `uv` environment.
Both attempts exited `1` while validating the retained preferred-stock
decision. The decision omits `preferred_claims_reason_codes`, which the pinned
owner contract requires when a preferred-claims mapping is absent.

The checked-in `verification-summary.json` still records
`PASS_PARTIAL_SOURCE_BOUND_FACT_SET`, but this exact-source replay does not
reproduce that status. The first unproved judgment is which verifier/source
identity produced the saved pass. The saved output therefore remains a retained
receipt, while its independent replay is unverified.

```sh
git worktree add --detach /private/tmp/issue500-q3-v49 e1cfd8381efae2d86f8c5252112a57a3f9d265aa
PYTHONPATH=/private/tmp/issue500-q3-v49/fundamental-service/src:/private/tmp/issue500-q3-v49/finance-agent-core/src \
/Users/denniswong/.codex/worktrees/issue696-symbol-clean-cutover/fundamental-service/.venv/bin/python -B \
/private/tmp/issue500-q3-v49/docs/acceptance/issue-500-evidence/q3-capital-fact-set-v49/verify-retained-fact-set.py \
  --evidence-root /Users/denniswong/.codex/issue-evidence/500-qualified/q3-capital-roles-v48/evidence \
  --raw-source /Users/denniswong/.codex/issue-evidence/500-qualified/research/cvr-five-followups-20261220/0000019871-26-000025-cvr-20260930.htm \
  --output /private/tmp/issue500-q3-v49/retained-fact-set-recheck.json

PYTHONPATH=/private/tmp/issue500-q3-v49/fundamental-service/src:/private/tmp/issue500-q3-v49/finance-agent-core/src \
uv run --project /private/tmp/issue500-q3-v49/fundamental-service --python 3.12.12 --locked python -B \
/private/tmp/issue500-q3-v49/docs/acceptance/issue-500-evidence/q3-capital-fact-set-v49/verify-retained-fact-set.py \
  --evidence-root /Users/denniswong/.codex/issue-evidence/500-qualified/q3-capital-roles-v48/evidence \
  --raw-source /Users/denniswong/.codex/issue-evidence/500-qualified/research/cvr-five-followups-20261220/0000019871-26-000025-cvr-20260930.htm \
  --output /private/tmp/issue500-q3-v49/retained-fact-set-recheck-locked.json
```

Both commands exited `1` at
`q3-capital-fact-set-v49/verify-retained-fact-set.py:139` with a Pydantic
validation error stating `unresolved preferred claims require a reason and no
value`. Remove the detached worktree after replay with
`git worktree remove /private/tmp/issue500-q3-v49`.

The candidate JSON SHA-256 is `ce2504b1d3a70b8c7223ae45fc53e9b6cced82fedaeb69deb9926869894e6cc2`. Its canonical fact-set digest is `a5fdc6d3a5393ccb9e3d6d5b42b586617d6c2e324444f94df3d4216135a2431e`.

V48 retained only four SEC response receipt envelopes, the parser action artifacts, and the five decisions. It does not contain all source response bodies required to independently replay `_read_quarterly_package` from that closure. This receipt therefore verifies the retained original primary filing, exact parser report artifact, and exact decision artifacts at the owner fact-set layer. Full public preparation with a complete SEC parser package remains unverified by this receipt.
