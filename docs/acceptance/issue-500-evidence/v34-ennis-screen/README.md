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
`036c269d188e5d28596df00ff33c2e9c363b3e2eea24de9bad6e831beb52fb92`.

All five annual originals were HTTP `200` and source-bound by accession and
primary document. Each filing discloses a non-empty award scope: stock option,
restricted stock, and/or RSU plan/instrument evidence, including unvested
quantities. The screen therefore refuses the candidate before formal Service
preparation; it does not infer zero awards or claim parser/canonical admission.

The first unproved judgment is formal Service admission of a complete dated
award inventory and the remaining capital/share roles. Restart only after the
award owner supports that disclosed inventory and all required market sources
are available by the chosen cutoff. No fixture, CompanyFacts candidate, or
same-value substitution was used.
