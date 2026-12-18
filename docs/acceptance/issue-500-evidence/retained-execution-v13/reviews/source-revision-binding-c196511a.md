# Independent review: source-revision binding

## Review identity

- Reviewed commit: `c196511a48e56f29a63780cac1f8aeb4ab629a4e`
- Reviewer: Codex CLI `codex review --commit c196511a48e56f29a63780cac1f8aeb4ab629a4e`
- Review runtime: model `gpt-6.1-sol`, provider `tokenrouter`, session `01a28131-67c4-7430-9452-dc4b896047e3`
- Result: one P2 verifier finding

## Finding

The verifier checked the outer `runtime_probe.commit` but did not bind the
nested `probe.source_revision` or runner command's `--source-revision`. A
receipt could therefore name one reviewed commit at the top level and record a
different source revision for the actual request, then pass after rebuilding
the integrity manifest.

Reviewer output:

> [P2] Bind the reprobe source revision. This check compares only the outer
> `runtime_probe.commit`; it never checks `probe.source_revision` or parses
> `probe.command`. If the recorded `--source-revision` differs from the outer
> commit, the retained run can use a different source identity yet still pass
> after its manifest is rebuilt. Bind the nested source revision and request
> identity to the expected reprobe before accepting the evidence.

## Fix and negative control

The verifier now parses the recorded command with `shlex`, requires the
expected runner and one occurrence of each identity-bearing option, and binds
the command arguments, nested source revision, and request fields to the
recorded runtime commit and frozen CVR request. It also fixes the valuation
timestamp, CIK, security, model, profile, actor, organization, source-plan
configuration digest, original count, and prepare-only/current mode.

A negative control copied the bundle, changed only
`probe.source_revision` to forty `f` characters, rebuilt the integrity
manifest successfully, and ran the verifier against the copy. The verifier
exited 1 with
`FAIL v10_probe_source_revision_and_request_binding`. This proves the check
detects the semantic mismatch after file integrity hashes have been rebuilt.

The repaired verifier and original bundle pass with 72 files, 500 mapping
decisions, four publications, and 20 classifications. The selected Service
owner suite passes 152 tests. The exact commands and final-head CI receipt are
recorded in the #500 acceptance record and issue receipt.

## Follow-up review of the fix

- Reviewed commit: `174ebfcf`
- Reviewer: Codex CLI `codex review --commit 174ebfcf`
- Review runtime: model `gpt-6.1-sol`, provider `tokenrouter`, session `01a2813c-9008-7ff2-a173-41f0a98b6cf8`
- Result: two P2 findings about bypasses in the first remediation

Reviewer output:

> [P2] Require the recorded module to be the invoked runner. If `probe.command`
> is edited and the integrity manifest rebuilt, the verifier finds the runner
> token anywhere in the command and checks the tokens after it, without
> confirming it follows `python -m`. A command such as
> `python -m unrelated_module fundamental_service.issuer_preparation_runner`
> followed by the expected options could pass while invoking another module.
>
> [P2] Reject overridden or abbreviated command options. A rebuilt bundle
> could append `--source-revision=<other>` after the expected value. The loose
> option lookup used only the exact `--source-revision` token and returned its
> first value, while `argparse` accepts equals form and uses the later value.

The verifier now requires the exact Docker exec, container, Python module
invocation prefix. It parses the runner options once, rejects unknown,
abbreviated, equals-form, duplicate, missing, or valueless options, and binds
the complete allowed option set and request identity to the runtime receipt.
The committed
[`verify_source_reprobe_negative_controls.py`](../tools/verify_source_reprobe_negative_controls.py)
rebuilds each tampered bundle manifest and checks three cases:

- A mismatched nested source revision fails with
  `v10_probe_source_revision_and_request_binding`.
- A substituted Python module fails with `v10_probe_runner_command`.
- An equals-form source revision override fails with
  `v10_probe_runner_options`.

All three negative controls passed. The untampered verifier passes the
74-file bundle, and the selected Service owner suite passes 152 tests.

## Follow-up review of the negative-control harness

- Reviewed commit: `916c2210`
- Reviewer: Codex CLI `codex review --commit 916c2210`
- Review runtime: model `gpt-6.1-sol`, provider `tokenrouter`, session `01a28146-14bf-7b81-911e-fd6b98b82678`
- Result: two P2 findings in the harness

Reviewer output:

> [P2] Require an untampered pass before accepting negative controls. With a
> nonexistent `ISSUE500_REPLAY_INPUT_LOCATOR`, the script still printed PASS
> because it checked only for the expected error substring. It must first
> require the untampered bundle to pass.
>
> [P2] Preserve the runner token in the module-invocation control. The existing
> substitution removed the expected runner token entirely, which the older
> token-search verifier already rejected. Use a wrong invoked module followed
> by the expected runner token so the regression distinguishes the old and new
> verifiers.

The harness now runs the untampered verifier before controls and refuses to
continue if the baseline fails. The module control invokes
`fundamental_service.annual_discovery_runner` while leaving
`fundamental_service.issuer_preparation_runner` as a trailing token. It also
checks that each mutation fails with only its allowed owner error codes.

Validation:

- The clean bundle passed; all three negative controls passed.
- With a nonexistent locator, the harness exited 1 at the baseline check and
  printed no control PASS result.
- In a disposable bundle, I restored the prior token-search implementation,
  rebuilt the manifest, and ran the harness. It exited 1 at the module control
  because that broken verifier accepted the altered command. This confirms the
  regression control detects the original bypass.
- The regular bundle verifier passes with 74 manifest files and the selected
  Service owner tests pass 152 tests.

## Final review of negative-control fixes

- Reviewed commit: `a7a7f742`
- Reviewer: Codex CLI `codex review --commit a7a7f742`
- Review runtime: model `gpt-6.1-sol`, provider `tokenrouter`, session `01a28152-5abd-7072-8e29-169bb8deb44a`
- Result: no findings

Reviewer output:

> The harness requires the untampered bundle to pass, then checks each control
> against its expected verifier errors. I found no introduced defects in the
> changed files.

The review process could not query GitHub's PR discussion because the GitHub
API connection was unavailable in that CLI session. The primary session
separately checked PR #671 status and reviews.
