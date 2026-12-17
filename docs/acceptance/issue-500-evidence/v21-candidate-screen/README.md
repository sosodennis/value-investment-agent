# V21 bounded discovery and PRSI candidate

The eight fixed queries in `capture-search.py` ran once on 2026-12-17 and
returned HTTP 200. `manifest.json` preserves every response, request, total,
returned count, source hash, and stored gzip hash. Four queries returned only
the first 100 matches. This is bounded discovery, not a whole-market screen.
No search hit establishes source admission or absence.

The source search, candidate captures, and archive capture exited 0:

```sh
./fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/v21-candidate-screen/capture-search.py --user-agent-file /Users/denniswong/.codex/issue-evidence/504/runtime/fundamental.env --output-dir docs/acceptance/issue-500-evidence/v21-candidate-screen
./fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/v21-candidate-screen/capture-originals.py --user-agent-file /Users/denniswong/.codex/issue-evidence/504/runtime/fundamental.env --output-dir docs/acceptance/issue-500-evidence/v21-candidate-screen
./fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/v21-candidate-screen/capture-prsi-scope.py --user-agent-file /Users/denniswong/.codex/issue-evidence/504/runtime/fundamental.env --output-dir docs/acceptance/issue-500-evidence/v21-candidate-screen
./fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/v21-candidate-screen/capture-prsi-fy2023-archive.py --user-agent-file /Users/denniswong/.codex/issue-evidence/504/runtime/fundamental.env --output-dir docs/acceptance/issue-500-evidence/v21-candidate-screen
./fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/v21-candidate-screen/build-file-manifest.py
./fundamental-service/.venv/bin/python docs/acceptance/issue-500-evidence/v21-candidate-screen/verify-evidence.py
```

The source-scope and archive captures, file-manifest builder, and evidence
verifier also exited 0. The verifier reported `verified_refusal_evidence`.
`file-manifest.json` binds retained files by path, size, and SHA-256; it
excludes the manifest and the verifier's own derived receipt files.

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

Independent source inspection read the retained original with hidden Inline
XBRL and nonvisible elements removed. It confirmed the dated company-wide
statements and complete Part III. The submissions index also contains current
DEF 14A accession `0001493152-26-015685`, which the existing selector can
retain. The exact award evidence is a new source shape for the existing
source-owned evaluator. It has not been admitted.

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

## Formal Service result

The cutoff is `2026-12-17T00:00:00Z`, model `fcff_dcf-v2`, CIK
`0000079661`, security selection `PRSI` / `Common Stock`. The isolated
Fundamental Service used the PRSI Compose project, host ports 19901 and 19902,
the current worktree source at `456c34422d7d428be668fb202b39525b0ab7377e`,
and the retained SEC resources and source-use configuration. The application
image is `sha256:f72a54cf2c7bb7c28071b5618b9d9e97628bca9234f383f23fdd45783ecc35c2`.
Both containers were healthy. `/readyz` returned HTTP 200 with
`identity_resolution_configured=true`.

The formal preparation command ran inside the installed Service container and
exited 0 with a classified refusal. It requested five originals, the required
FCFF history window. The exact argument vector is retained in
`service-issuer-preparation-command.json`. Separate files retain stdout,
stderr, and the exit code. A first harness attempt supplied the raw config-file
SHA-256 instead of the required model digest and exited 2 before starting
source work. `failed-attempt-config-digest.json` records the observed command,
exit code, and error as a harness failure. Its stdout and stderr bytes were
overwritten by the corrected attempt before they were retained, so the receipt
does not claim byte-level output proof. The corrected formal command used the
configuration model digest and returned the Service refusal below.

The formal artifacts are retained in `service-source-artifacts.json`.
The five annual originals in the frozen source scope cover FY2022 through
FY2026. The Service withheld its selected set because FY2023 accession
`0001493152-23-037255` is marked `is_xbrl=false` in the SEC submission record.
The annual selector returned `ANNUAL_XBRL_UNAVAILABLE`; the source-plan
compiler returned `ANNUAL_XBRL_UNAVAILABLE` and
`ORIGINAL_SOURCE_PLAN_FILINGS_MISSING`, with `plan=null`. No original
validation, role preparation, award coverage, market acquisition, release,
calculation, workspace, or Decimal comparison ran. This is a source-selection
refusal. It does not establish an award or capital role as absent.

To test whether SEC had a separate XBRL package that the existing capture
missed, the official archive `index.json` and accession ZIP were captured. Both
returned HTTP 200. The ZIP has nine members: the index, submission text, primary
10-K HTML, and four exhibits. It contains no XBRL instance, schema, or
linkbases. Decompressed source hashes are in
`prsi-fy2023-archive-index-receipt.json` and
`prsi-fy2023-archive-zip-receipt.json`. This supports the Service refusal and
does not provide an alternate parser input.

The first unresolved judgment is now explicit: find a frozen operating issuer
whose five required annual originals pass the current source/XBRL validation
profile, or have the source owner add supported evidence for the FY2023 PRSI
original without weakening annual source admission. Only then assess PRSI's
company-wide share and award evidence, OTC market-policy eligibility,
capital-role completeness, official release/calculation, workspace display,
and Decimal oracle. Three originals is a candidate minimum only. The model
needs five years of the selected operating roles. No Yahoo value substitutes
for SEC roles, ERP, industry capital, or validated share count.

`service-readyz.json`, `service-issuer-preparation-stdout.json`,
`service-issuer-preparation-stderr.txt`, `service-issuer-preparation-exit.txt`,
and `runtime-overlay.compose.txt` retain the response, exact refusal, and isolated
runtime inputs. The env file stayed private; its SHA-256 is
`7c28a230b0db5a7243875635d5c6475db2cd10d510e97e7230f59b02f568913c`.
Compose files were validated with `config --quiet`; both service ports were
read back from Compose. Cleanup status is recorded separately in the PR's
continuation comment. Scoped `docker compose down` exited 0 and removed the
two containers and project network. The three named project volumes were
preserved. The private runtime env file was deleted. The PR worktree remains
because PR #671 is open.
