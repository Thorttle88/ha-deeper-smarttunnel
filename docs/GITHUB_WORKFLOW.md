# GitHub as the development record

An assigned GitHub Issue is the durable task source. A chat may contain only an
Issue/PR number; do not rely on missing conversation history. AGENTS.md retains
project-wide safety/architecture rules; this document defines task bookkeeping.

## Start a task

Read the current Issue body and **all comments**, linked PR reviews/comments
(including inline threads), AGENTS.md, ROADMAP.md and applicable specifications.
Verify actual main/base/merge state and preserve unrelated working changes.
An Issue records goal, scope, exclusions, dependencies and measurable acceptance.
If incomplete or conflicting, record the conflict/question in that Issue; progress
on independent work, but do not silently invent scope or bypass required approval.

Save the assigned approved requirements under `docs/specifications/`, linking the
Issue and its source revision (`updated_at` and body SHA-256 or equivalent immutable
revision reference). Keep one specification per task; link shared constraints
instead of copying them into competing documents. Amendments are recorded in the
Issue/comments and the same specification with revision/provenance notes.

## Implement and review

One task, one branch and PR unless the owner explicitly agrees otherwise. Review
fixes stay in the same PR. Name dependencies/base branches; stacked PRs may be used
to coordinate shared files before owner merge, but do not mix unrelated changes.
Research follows the project's existing evidence/API/security rules.

A PR links the Issue, identifies the reviewed commit SHA, summarizes behavior and
lists relevant files, tests/CI links/results, known limits, install/rollback steps
and hardware acceptance. Distinguish source evidence, synthetic/automatic tests
and actual owner hardware observations. A failed/pending check is not a passing
result. Keep detailed reports in the PR and/or linked repository documents; the
chat response needs only PR links and substantial blockers.

## Owner gates and privacy

Only the owner approves merge/release/tag and hardware operations. Assignment to
an Issue or code implementation is not approval for AtomOS writes. Prepare a
concrete safe contract/plan before requesting a separate device-mutation decision.
Do not publish secrets, private route exports, HARs, device identifiers or private
screenshots. Public fixtures/captures use synthetic data. Existing AGENTS.md
security rules apply without weakening CI or regression checks.

## Short commands

- `Выполни Issue #N, создай PR, не объединяй`.
- `Исправь замечания PR #N, обнови PR`.

Issue/PR templates are prompts, not duplicated policy. The current owner-assigned sequence is maintained in ROADMAP.md. Historical
Issue ordering is retained there; the latest Smart Routing diagnostics/management
priorities supersede it. A compatibility build does not start future milestones.
