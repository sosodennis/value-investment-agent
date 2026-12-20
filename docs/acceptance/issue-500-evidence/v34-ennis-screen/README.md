# V34 bounded Ennis source screen

This is a bounded source screen, not a Service acceptance. It inspected the
five retained SEC annual originals for Ennis, Inc. (CIK `0000033002`, ticker
`EBF`) using the existing `fcff_dcf-v2` scope and cutoff
`2026-12-19T00:00:00Z`.

The exact command was:

```sh
python3 /tmp/ennis_screen.py
```

It exited `0` and wrote the retained source bytes and compact result outside
the repository at
`/Users/denniswong/.codex/issue-evidence/500-qualified/research/v34-ennis-screen/`.
The result JSON SHA-256 is
`8a04f69c564b3e0ba7be934ac0e0caa4f58c9e7140043aaacccb41780364fb35`.

All five annual originals were HTTP `200` and source-bound by accession and
primary document. Each filing discloses a non-empty award scope: stock option,
restricted stock, and/or RSU plan/instrument evidence, including unvested
quantities. The screen therefore refuses the candidate before formal Service
preparation; it does not infer zero awards or claim parser/canonical admission.

The first unproved judgment is formal Service admission of a complete dated
award inventory and the remaining capital/share roles. Restart only after the
award owner supports this issuer's disclosed conditional inventory and all
required market sources are available by the chosen cutoff. The FY2026 10-K
(`0001193125-26-213764`, raw SHA-256
`948101fd412bc5d50eb4da63be84371ef42443eacba14c962ea921ef686c97fe`) reports,
as of 2026-02-28, 39,560 stock options, 40,061 unvested restricted shares,
67,976 unvested time-based RSUs, and 198,827 unvested performance-based RSUs.
It estimates 55,037 additional performance RSUs at maximum achievement, with
actual payout from 0% to 130%. For employees who have not met stock ownership
requirements, time RSUs may convert at vesting to 50% common shares and 50%
two options per RSU, with strike set to the closing price on conversion.
Performance measurement ends 2027-02-28 and the committee determination
deadline is 2027-03-15, both after the 2026-12-19 cutoff. The current award
producer does not model this conditional performance/conversion shape, so the
candidate is refused. Do not infer target or maximum payout or call an EPS
denominator a complete inventory. No fixture, CompanyFacts candidate, or
same-value substitution was used.
