# V56 retained annual execution qualification

V56 qualifies the change that recognizes dated issuer statements of no
outstanding warrants in the comparative “warrants or options” form. A warrant
witness covers warrants alone. Complete award coverage still needs its own
evidence. The release verifier tests also exercise a wrong date, a limited
holder group, and an exception in the same statement.

The candidate revision is `9c65a05864a67d74fb4bd05e9246736d68012de6` and the
installation revision is `d10dc19341229d6ee7872b65121ca8440fa7d4ea`. V56
preserves V55 as its direct predecessor and changes one of the 87 executing
sources, `equity_coverage.py`.

Both replays reproduced 500 mapping decisions, of which 490 were approved
and 10 abstained, and matched four saved publications and 20 classifications.
The verifier returned `PASS_CANDIDATE_AND_INSTALLED_LOADER`. See the
[verification summary](verification-summary.json) for the committed identities
and digests. These results qualify historical mapping replay. PCSV's filing
wording is a category-level source example. Its full source preflight remains
open.

From the repository root at the candidate revision, set
`PYTHONPATH="$PWD/fundamental-service/src"`,
`ISSUE500_QUALIFICATION_ROOT` to this bundle, and
`ISSUE500_REPLAY_INPUT_LOCATOR` to the retained local v10 locator. Run
`tools/freeze-v56.py`, `tools/replay-scripts/candidate-replay.py`,
`tools/replay-scripts/candidate-historical.py`, and
`tools/build-candidate-resource.py` with the Fundamental Service Python.
At the installation revision, rerun both replay scripts with `--official`,
then run `tools/verify-v56.py`. Each recorded command exited 0.
