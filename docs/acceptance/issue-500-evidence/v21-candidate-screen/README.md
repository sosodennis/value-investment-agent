# V21 bounded discovery and PRSI candidate

The eight fixed queries in `capture-search.py` ran once on 2026-12-17 and
returned HTTP 200. `manifest.json` preserves every response, request, total,
returned count, source hash, and stored gzip hash. Four queries returned only
the first 100 matches. This is bounded discovery, not a whole-market screen.
No search hit establishes source admission or absence.

Commands, both exit 0:

```sh
./fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/v21-candidate-screen/capture-search.py --user-agent-file /Users/denniswong/.codex/issue-evidence/504/runtime/fundamental.env --output-dir docs/acceptance/issue-500-evidence/v21-candidate-screen
./fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/v21-candidate-screen/capture-originals.py --user-agent-file /Users/denniswong/.codex/issue-evidence/504/runtime/fundamental.env --output-dir docs/acceptance/issue-500-evidence/v21-candidate-screen
```

Two operating candidates from query 4 received latest-original inspection.
`originals-manifest.json` freezes their model, cutoff, selection basis,
submissions, original bytes, and text identities before any admission change.

EACO FY2026 accession `0001104659-26-129592` reports 36,000 convertible preferred
shares and 40,000 potential common shares. This is outside the selected simple
single-common-security case. No conversion policy is added for this candidate.

PRSI FY2026 accession `0001493152-26-044485`, original SHA-256
`1920578f00f04feb576c7428c8ca76b768068efdb0248144bf5488aec462a403`,
is the next candidate. The company owns and operates a hotel. Its original
contains all Part III Items 10 through 14 and incorporates no documents by
reference. Item 11 says, "The Company did not have any outstanding equity awards
as of June 30, 2026 and had no equity compensation plans in effect." Item 12
says there were no equity compensation plans or securities authorized under
one at that date. Note 1 states that no potentially dilutive securities were
outstanding during FY2026 and FY2025. These are company-wide disclosures,
not an inference from EPS equality. PRSI is quoted on OTC Pink.

Independent source inspection by `positive_path_owner` read the retained
original with hidden Inline XBRL and nonvisible elements removed. It confirmed
the dated company-wide statements and complete Part III. The current automatic
coverage owner accepts only its existing two disclosure shapes and requires a
separate definitive proxy. Any support for a self-contained Part III annual
must be a source-owned reusable rule with negative controls. It is not yet
implemented or admitted.

The current FCFF profile requests five complete years of its required operating
fields. Three originals are the runner's candidate minimum, not proof of a
complete requested window. The next formal attempt must request enough
originals for the five-year window and retain every source refusal. No parser,
release, valuation, workspace, or real-artifact Decimal success is claimed here.

Yahoo is already integrated through `yahoo_quote_source.py`; it supports a
bounded latest completed daily-close profile with listed US exchange metadata.
It is not an award-coverage or canonical capital source. The existing complete
empty-inventory path does not require a treasury-stock quote. PRSI's OTC status
still needs formal model/source-policy evaluation rather than assumed quote
eligibility. No Alpha Vantage account or key was created.
