# Issue #7 implementation report

## Scope and evidence

Presentation-only follow-up to PR #11, kept at 0.1.3-alpha. The exact GitHub
request is preserved in specifications/issue-7-panel-ux.md. See UI_UX.md for
architecture, privacy and limitations, and screenshots/issue-7/README.md for
24 actual before/after screenshot pairs (six sections, four configurations).
No AtomOS mutation, new endpoint, service/CSV/backup schema or entity change.

## Changes

- frontend/panel.js and locales.js: compact navigation/header, original icons,
  distinct equal Smart/Direct tabs, metric hierarchy, sortable distribution
  bars separate from operational health, sticky/zebra/hover tables, accessible
  compact actions, local flags and translated countries, domain monograms,
  staged CSV workflow, localized size/time/minute values and responsive layout.
- frontend/flags and both THIRD_PARTY_NOTICES: 249 ISO SVGs from MIT flag-icons
  7.5.0 with license, no remote favicon/CDN/domain lookup.
- scripts/check_distribution.py: asset completeness, license and unsafe-SVG checks.
- tests/frontend/visual.spec.js: strict six-section actual-HA visual sweep and
  no whole-page overflow at desktop, wide, tablet and mobile widths.
- tests/frontend/panel.spec.js: local-only assets/monograms, unknown codes,
  accessible keyboard action labels; reconnect timer assertion is now atomic
  (avoids racing its zero-delay callback; repeated scheduling already clears
  the previous timer).

## Validation

- Python HA 2026.10.4: 396 passed; HA 2026.12.0: 400 passed, 86 existing warnings.
- Ruff lint and format, frontend format/build, distribution and git diff check
  passed locally. No checks, warnings, plugins or existing scenarios disabled.
- Strict visual sweep passed all 24 after configurations. Before capture exposed
  mobile import overflow; fixed by bounded grid/column widths and wrapping.
- Full browser/CI results are recorded in the PR and linked GitHub Actions runs.
  Existing synthetic 1053/10000-record matrix and both HA versions remain enabled.
- Native HA development startup reports missing optional turbojpeg acceleration;
  it is not suppressed and does not prevent rendering. No hardware claims.

## Install, rollback and acceptance

This PR is stacked on PR #11 until that dependency is merged by the owner.
Install the complete custom_components/deeper_smarttunnel directory from this
branch/PR artifact, preserving HA configuration and all backups; restart HA and
hard-refresh the browser. Do not copy only panel.js: flags and module hashes
must match. HACS custom branch/version selection may be used where supported.
Rollback by restoring the previous complete integration directory/archive,
restart HA and clear the frontend cache. No config-entry migration is introduced.

Owner acceptance: check actual counts and unchanged five sensors/config entry,
CSV/backup/history/Preview workflows, flags for real tunnel metadata, keyboard,
RU/EN and light/dark custom themes, narrow mobile and wide desktop, browser
reload/reconnect and stale states. Retain the existing v0.1.3 hardware plan;
this iteration was tested against synthetic native-HA fixtures only. Remaining
limits: alternative browser/OS rendering and hardware acceptance, no site logos,
no assertion that country code establishes tunnel health or website geography.

PR #12 review follow-up: partial/unknown distribution without misleading zeros or
renormalized shares; explicit percentages and metadata-backed local country flags;
shared navigation clears old routing filters and invalidates dependent results.
Three new browser scenarios cover either missing Smart category and both tunnel
links. Backend fixes from PR #11 merged into this dependent branch without rebase
or force push. Base remains PR #11 until the owner merges it; only then retarget
main. Current commit/CI and cross-PR compatibility report live in PR comments.
