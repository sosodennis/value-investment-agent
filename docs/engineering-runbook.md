# Engineering runbook

Use this guide when deciding how to investigate, change, or verify the system. Start with the matching situation. Use the [documentation index](README.md) for coding rules, product contracts, operations, and module supplements.

## Reconcile the task before resuming

**When:** Work resumes after a handoff or compaction, or the issue's acceptance criteria change.

**Decide and act:** Read the current issue and latest user decisions. Compare them with the implementation and verified results. Record newly required behavior, samples and expected outcomes before implementing it.

**Boundary:** A handoff locates prior work but does not replace current requirements. Preserve earlier samples, failures and verdicts under their original scope. Reuse unchanged evidence through [selective revalidation](#revalidate-what-a-change-can-affect).

**Verify:** Account for each current acceptance criterion with applicable evidence or an explicit remaining gap. Do not treat an earlier completed checklist as proof of a newly added requirement.

## Find the owner before adding a fix

**When:** A fix crosses layers, duplicates a rule, or needs another wrapper or compatibility path.

**Decide and act:** Trace the caller to the boundary that owns the decision. Check its canonical contract and existing implementation before designing another mechanism. Prefer changing that owner and its callers in one verifiable slice. Apply the [backend ownership procedure](backend-guideline.md#required-architecture-change-procedure) or [frontend guide](frontend-guideline.md#1-organize-code-by-feature).

**Boundary:** A distinct trust, state, or release boundary can justify another component. File length alone does not. Keep financial rules and calculations at their domain owner.

**Verify:** Exercise the public entrypoint and inspect its dependencies. Confirm that callers use the same authoritative rule and that the old path is removed or has an explicit migration endpoint.

## Revalidate what a change can affect

**When:** Code, policy, parser, configuration, or evidence changes after a successful check.

**Decide and act:** List the changed inputs and the results that depend on them. Rerun those checks and any required integration gate. Keep unchanged capture bytes and historical evidence under their original identities. Record why other results remain applicable, with the original input, version, and result references. Use the [Fundamental supplement](../fundamental-service/docs/engineering-runbook.md#separate-source-execution-and-publication-identities) for financial-source identities.

**Boundary:** An unrelated UI layout change does not invalidate source parsing. A parser change does invalidate results derived from that parser, even if the original bytes are unchanged. Reading an existing published result follows its serving contract; it does not implicitly request a new release. Access and payload-integrity checks still apply. Follow the [merge evidence rules](issue-worktree-lifecycle.md#require-evidence-before-merge); never label an old run as a new one.

**Verify:** Record a short changed-input → affected-result map in the issue or PR. Check both an affected path and an unchanged control. Explain any reused evidence instead of silently replaying or relabeling it. For changed-file static checks, derive the file set from the same base and path filters as CI, then run the same checker flags over that full set. A narrower local glob does not establish that the CI gate will pass.

## Test the shared premise before another patch

**When:** Several fixes fail at the same point, a synthetic example suggests a broader defect, or an acceptance harness needs validation.

**Decide and act:** State the hypothesis and identify the first observable divergence. Trace the real supported caller, then run the smallest check that can distinguish competing explanations. Test the harness against one normal result and one known failure before trusting its verdict. Check subprocess exit status, output shape, async completion, and retained outputs, rather than assuming an empty report means success.

For a comparison harness, declare the required input and result identities before processing. Check each required input against its expected case. When a successful result is required, treat missing or error-only output as failure or inconclusive. Other matching results cannot satisfy that requirement. Report optional or excluded inputs separately. Matching counts alone do not establish coverage. Test a valid result beside a failing required input, then swap result assignments without changing counts. Reject both incomplete and misassigned sets.

Match nested comparisons to the owning contract's ordering and duplicate rules. Where only order is irrelevant, compare complete members with their multiplicity. Test reordered, omitted, duplicated and changed members separately. Bind each passing verdict to the expected case and execution, the actual command exit, and the checked output bytes. A summary's `PASS` field or success text is not that evidence.

For a retained qualification bundle, rehash every receipt file named by the qualification input and verify its embedded identity. Check candidate receipts against the frozen candidate revision and executing-source closure. If installing the resource changes the loader at a later commit, record that commit in the installed replay receipt. Read the resource and loader bytes from that commit, match them to the verified files, and check the same frozen execution closure. Exercise the verifier with the actual installation revision and with a substituted candidate revision.

For a CI acceptance gate, exercise the entrypoint that selects the issue, profile, and schema before calling its validator. Check that an incomplete target issue fails through that entrypoint. Try an older schema or default route that could skip the required checks. A passing validator test does not prove that CI invokes it. Fix a bypass at the routing or validation owner and retain the entrypoint regression.

**Boundary:** A synthetic case can establish a mechanism defect. It does not establish real-source frequency or full-path reachability. Apply [finding impact assessment](issue-worktree-lifecycle.md#assess-findings-before-expanding-scope) before adding blockers, expanding syntax support, or deleting protections. Preserve severe contract risks even when frequency is unknown.

**Verify:** Keep the original counterexample and verdict, the supported-path result, and the reason for the disposition. Stop broad mutation searches when the bounded decision is resolved. Escalate a demonstrated contract gap at its owner.

For UI acceptance, establish one real route and action before expanding the viewport or data matrix. Include representative actions that select or switch displayed results. Traversing every value in the initial view does not establish those transitions. Use real response identities and verify the displayed subset, saved binding, and provenance after selection or navigation. Check reload and return paths when they belong to the promised workflow.

Verify the action's observable state change before checking the resulting layout. For example, a narrow-pane check first requires the pane width to decrease; a successful drag command followed by an unchanged width is not narrow-pane evidence. Inspect the current accessible state when a locator fails before changing product behavior or weakening the expected result.

## Recover partial success before retrying

**When:** A request times out, a process crashes, or a multi-step operation only partly completes.

**Decide and act:** Distinguish the caller's timeout from the operation's commit state. Query the owning operation or stored result by its stable identity. Reuse successful immutable work, resume missing stages, and make retries converge through the owner's idempotency mechanism. Verify that recovery can locate the retained inputs before starting another expensive run.

**Boundary:** A timeout proves that the caller stopped waiting. It does not prove rollback. Retrying a non-idempotent external action requires its documented recovery procedure. A missing object, empty result, and failed request must remain distinguishable.

**Verify:** Interrupt at the commit boundary, inspect what persisted, and retry with the same identity. Confirm no duplicate effect and no false success. Use disposable isolated inputs when testing interruption.

If the contract also promises no repeated source or parser work, test that claim separately. Keep the same inputs, versions, and runtime configuration, deny or count the provider and parser entrypoints, then compare the response and retained data. Identical output proves convergence, not absence of recomputation. If configuration changes to enable reuse, establish a new cold run and repeat under that configuration. Keep both attempts under their actual runtime identities.

Before trusting zero calls, exercise a bounded cold-path control that must reach each guarded operation. Confirm that the exact helper used for the repeat or saved read counts or rejects that call, including through imported aliases or alternate bindings used by the caller. A patched definition alone may leave those bindings untouched. The control can stop at the guard without completing acquisition or parsing. Keep it separate from the repeat result. If it exposes a missed call, repair the guard and rerun the affected check before claiming no recomputation.

## Measure the complete path before increasing a limit

**When:** A timeout, payload cap, or resource limit blocks an otherwise valid operation, or a timing result mixes startup with request work.

**Decide and act:** Measure stage time, queueing, serialization, storage, and the final response. Inspect nested deadlines and the total request graph, including aggregate payload and stored-artifact growth. First determine whether the slow work belongs on this user action. Then compare a bounded limit increase with removing repeated work or changing the owning operation.

When a measured command constructs the application, record command wall time separately from setup, the operation, returned-payload serialization, and shutdown. Identify where resource or build checks run before attributing their cost to a request. For a claim about work excluded from an ordinary read, activate the relevant guards after setup and keep them active through serialization. Prove those guards with the [bounded controls](#recover-partial-success-before-retrying). Keep the startup and serving checks required by the owning contract.

**Boundary:** A larger request timeout does not fix expensive work placed on every UI read. A limit protects a resource or contract; changing it requires capacity evidence and explicit scope. Keep mutable numerical budgets in their operational or acceptance owner, not in this guide.

**Verify:** Compare the same representative workload before and after the change. Record data size, environment, warm or cold state, stage durations, end-to-end outcome, and remaining limit. Exercise the aggregate path rather than only one item below the cap.

Check the returned result as well as the timed spans. Label inclusive spans that overlap. Do not add them into an exclusive cost breakdown. A command that starts a new process does not establish reader method or steady-state endpoint latency. Retain the command duration when reporting the narrower operation cost.

## Finish a verifiable slice before broadening work

**When:** Many components pass separately but there is still no usable end-to-end result.

**Decide and act:** Choose a supported real input and complete its path through the owning service, authenticated API, saved result, and user action. Resolve actual shared-contract blockers. Track unrelated findings separately using their impact assessment. Inspect the actual output and error paths, not just test counts or a checker summary.

**Boundary:** One completed slice does not satisfy a promised cohort or all acceptance criteria. Follow the [issue lifecycle](issue-worktree-lifecycle.md#deliver-an-issue-to-main), including required checks and review. Broaden or repeat tests when changed behavior or unresolved risk requires them.

**Verify:** Report what users can now do, the exact remaining gate, and the evidence identity. For a document change, demonstrate that representative tasks lead to the correct owner and action. A link checker cannot establish that advice is correct.

## Maintain this guide

Before adding advice, follow the [documentation maintenance rules](README.md#maintain-engineering-experience). Reuse a decision that already answers the situation. Keep incident details and run evidence in their issues, reports, or acceptance records.
