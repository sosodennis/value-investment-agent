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
