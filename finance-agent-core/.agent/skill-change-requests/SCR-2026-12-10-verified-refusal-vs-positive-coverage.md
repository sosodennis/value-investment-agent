# Skill Change Request

## 1) Context
- Request title: Separate verified refusals from positive capability coverage
- Date: 2026-12-10
- Requestor: User
- Related incident/issue/PR links: [Issue #639](https://github.com/sosodennis/value-investment-agent/issues/639); [Issue #656](https://github.com/sosodennis/value-investment-agent/issues/656)

## 2) Problem Statement
- What happened? Issue #639's frozen six-case cohort contained five verified publications and one correctly verified strict source refusal. The refusal satisfied refusal-path validation, while the acceptance record correctly kept independent positive multi-member cash coverage false.
- Why current skills/standards were insufficient: `principle-prove-it-works` required evidence for successful and refused outcomes, and the issue lifecycle prohibited reporting partial acceptance as complete, but neither explicitly separated verified outcome correctness from positive capability coverage. Without separate claims, a correct refusal can be misreported as feature coverage or treated as an acceptance substitute.
- Reproduction signals or evidence: The merged #639 acceptance record reports `all_outcomes_verified=true`, while publication-only completion and `independent_positive_cash_coverage` remain false. The original cohort and denominator remain unchanged; FY2023's downstream cash comparison did not run after strict DQC refusal.

## 3) Impact Scope
- Affected area(s): Acceptance verification guidance.
- Affected modules/paths: `.agents/skills/principle-prove-it-works/SKILL.md`.
- Severity (P0/P1/P2/P3): P3.
- User/business impact: Reports distinguish correct failure handling from demonstrated positive product capability, reducing the risk of overstating acceptance.

## 4) Proposed Skill/Standard Update
- Target category:
  - [ ] Standard (`architecture-standard-enforcer`)
  - [ ] Planner (`architecture-modification-planner`)
  - [ ] Executor (`agent-refactor-executor`)
  - [ ] Debug/Review (`agent-debug-review-playbook`)
  - [x] Skill governance/maintenance (`principle-prove-it-works`)
- Proposed update summary: Require separate reporting for outcome verification and positive capability coverage when a cohort includes refusals; preserve the cohort denominator and identify downstream checks that did not run.
- Exact file(s) to change: `.agents/skills/principle-prove-it-works/SKILL.md`; this SCR.
- Why this is generalizable (not case-specific): Any system with valid refusals can correctly verify a refusal path without proving that the requested positive capability works. Separating those claims applies to acceptance cohorts across domains.
- Topology impact: None. This changes verification/reporting guidance only; no layer, ownership, shared-kernel, or orchestration boundary changes.

## 5) Risk and Compatibility
- Potential false positives/over-constraint risk: Low. The rule applies when an acceptance cohort includes refusals and does not require positive coverage where the accepted criteria do not require it.
- Backward compatibility considerations: No runtime or output contract changes; acceptance summaries may expose separate status fields already present in the evidence.
- Rollback plan: Revert the added paragraph and this SCR.

## 6) Validation Plan
- Required checks (lint/tests/contracts/log checks): `quick_validate.py` for the changed skill; `git diff --check`; repository search for duplicate or conflicting guidance; representative dogfooding against the merged #639 acceptance record.
- Expected outcomes: Skill metadata/content passes; the #639 evidence is described as all outcomes verified while positive multi-member coverage remains unproven; existing refusal and partial-acceptance rules remain complementary.
- Dogfooding scenario (real or representative task): Read `docs/acceptance/issue-639-acceptance.md` on `main` and report the six frozen cases, verified outcomes, publication count, and positive multi-member cash coverage separately.
- Results: `python3 /Users/denniswong/.codex/skills/.system/skill-creator/scripts/quick_validate.py .agents/skills/principle-prove-it-works` passed; `git diff --check` passed. Dogfooding the merged #639 record yields six verified outcomes (five publications and one applicable strict source refusal), while the original publication-only completion and independent positive multi-member cash coverage remain false; FY2023 downstream cash comparison is explicitly unrun. A repository search found no conflicting rule; the existing `maintain-verification-skill` instruction to report coverage honestly is complementary but does not distinguish refusal-path correctness from positive coverage.

## 7) Decision and Ownership
- Skill owner: `principle-prove-it-works`.
- Required approver(s): User.
- Decision:
  - [x] Approved
  - [ ] Needs revision
  - [ ] Rejected
- Decision notes: Approved by the user's explicit request to extract a reusable lesson from #639 and deliver it to `main`.

## 8) Follow-up
- Implementation PR: [#657](https://github.com/sosodennis/value-investment-agent/pull/657).
- Post-merge verification date: Pending.
- Additional actions: None unless later acceptance reviews show confusion between verified refusals and positive capability coverage.
