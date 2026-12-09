# Issue #9 implementation report

Source: https://github.com/Thorttle88/ha-deeper-smarttunnel/issues/9

- AGENTS.md now requires Issue/comments, linked PR reviews, roadmap/specification
  discovery without assuming chat availability; detailed rules have one canonical
  home in docs/GITHUB_WORKFLOW.md.
- DEVELOPMENT.md links that workflow, provides both short Codex commands, and
  corrects obsolete pre-panel architecture wording without changing runtime.
- The source-revisioned assigned specification is stored once and linked to #9.
- Lightweight task/PR Markdown templates add goals/scope/acceptance/dependencies,
  commit/CI/evidence/limits/install/rollback fields without competing policy copies.
- ROADMAP.md records #9 → #6 → #7 → #8 and explicit coordination for stacked UI work.
- No runtime, manifest version, CI, existing test or owner hardware state changed.

Validation: local Markdown links resolved (including fragments' target files),
required template fields inspected and git diff --check passed. Existing workflow
still runs normally; no check was modified. Installation/rollback are documentation
only: checkout this branch to review, restore prior documentation to revert. No HA
installation, device call, hardware test or approval for writes is involved.
