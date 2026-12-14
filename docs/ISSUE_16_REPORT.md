# Issue #16 — acceptance correction report

Base: main f281b93b46142100c6edaa708a24cd1bab1b29ef (owner merged #15).
Version remains **0.1.4-alpha**. Requirements:
[revisioned Issue snapshot](specifications/issue-16-hardware-ui.md).
No AtomOS mutation, config migration, sensor/ID/service/CSV/backup schema change.

## Requirement → implementation and regression evidence

| Requirement | Implementation | Regression / evidence |
| --- | --- | --- |
| Equal solid borders / four colours | panel.js CSS removes double style; four solid 4px accents, HA-adapted blue/green/purple/teal, labelled tabs/legend | issue16.spec.js checks solid equal borders, four distinct colours, all themes/widths |
| Long values / country flags / diagram | bounded flex labels, fixed nonshrinking local flags, wrapping/full titles; no visible duplicated country code; identity above bar, responsive counters, 1600px graph maximum; static pager cannot cover rows | geometric flag/text/cell/page/pager assertions; 39 real synthetic screenshots |
| Typed header sorting | panel_data.py full filtered executor sort before routing pagination; backward-compatible WS schema adds route_type; shared keyboard headers/aria-sort/arrow; local raw number/IP/date/share ordering and stable ties/unknown-last; scoped per table/device/category | test_panel_sorting.py: 13 cases across all categories/columns/directions, >1000, IP families, ties/unknown and real WS page 2 without device reads. issue16.spec.js: real routing/tunnel/history/diagnostic/content headers, typed values, preview/comparison full set before page, Enter/focus, polling/filter/scope restoration |
| DPN semantics | Smart summary = mode/backup/node choice, Full summary = Full target, Disabled no active target summary. Saved targets/raw tunnelCode only explained details. Read-success wording instead of tunnel connection claim; unknown/stale/unavailable retained | source audit in UPSTREAM_RESEARCH.md; Smart/Full/Disabled and stale/read-status browser regression. Backend operational fields unchanged |
| Backup size heading | RU/EN JSON size, with existing human-readable units and raw numeric size/date sort metadata | real history browser headers; locales.js and typed/date table tests |

## Localization, privacy and source notices

Native HA's DisplayNames polyfill may only have its host locale loaded. The panel
now bundles 249 ISO country names per language from offline Node 24.22.3 / ICU
78.3 / Unicode 17.0, with Unicode License v3 and both third-party notices. Build
validates coverage. Explicit regeneration: scripts/update_country_names.mjs;
not run implicitly and no runtime CDN/network. Unknown codes stay literal.
Country flag/name is based on explicit country metadata, never tunnel-code guessing.

Visual tests use native HA's selectedLanguage preference/reload (source inspected),
not a transient panel.hass replacement that the host can overwrite. The complete
UI is genuinely RU/EN. No private owner screenshots/routes/IP/MACs/credentials are
included. Synthetic fixtures use .example / documentation IPs; the dev-only rich
coordinator view is admin-authenticated and excluded from distribution.

## Validation

- Baseline HA 2026.10.4: 405 passed. Added 13 backend regressions: local full
  suites **418 / 422 passed** on HA 2026.10.4 / 2026.12.0. HA12 warnings retained
  (88 including two new WS fixture requests); no warning/plugin disabled.
- Existing 25 browser scenarios retained, plus six Issue #16 scenarios = **31**.
  Local final full 31-scenario run passed (4.5 minutes); focused typed/header and
  native language/layout sweeps also passed. Final exact
  head full CI results are recorded in the PR and linked Actions runs.
- New visual sweep checks all six sections × six widths
  390/768/1440/1920/2560/3440 × RU/EN × light/dark at normal 100% CSS scale.
  A real backend Smart IP preview is reused only for repeated presentation captures.
  The 39 committed images cover mobile/desktop/ultrawide and all six sections;
  [gallery](screenshots/issue-16/README.md).
- Ruff, format, frontend format/build, distribution (module hashes, flags/notices),
  and git diff --check pass locally. Both HA/record combinations remain in CI;
  no previous test/scenario/check is removed or weakened.
- A test-only View/View content selector typo was corrected. CI also exposed an
  existing focus test racing the disabled state during navigation refresh; it now
  explicitly waits for the button to be enabled before the unchanged focus check.
  No retries/skips/timeouts were added. Manual visual review
  also found the old sticky pager covering table rows; it is now static and has a
  dedicated rectangle-intersection regression. No phantom success or skipped gate.

## Installation, rollback and remaining acceptance

Install the complete PR runtime artifact/integration folder over the existing
custom_components/deeper_smarttunnel, preserving config entry/TLS/credentials,
five sensors/IDs and all backup files. Restart HA and hard-refresh browser cache
(the version intentionally remains 0.1.4-alpha). No reconfiguration required.
Rollback by restoring the previous complete directory/archive and restarting HA;
do not delete storage/config entries. Default filenames/formats/services are intact.

Automated real-browser testing is **Linux Chromium**. Native Windows Edge is not
available in this Cloud environment and is **not claimed tested**; its 100%/DPI/
font/theme checks remain in HARDWARE_ACCEPTANCE_0.1.3.md for owner acceptance.
No live device/mode changes or new hardware tests were performed. The owner's
reported 0.1.4 installation is partial evidence only, not blanket compatibility.
No merge, release or tag is performed by this task.


## PR #17 review follow-up

Review source and exact amendment are appended to the task specification.

- DPN disclosure state: panel.js saves native open/closed state synchronously
  before render/disconnect and on toggle, scoped by entry/view. Regression:
  issue16.spec.js “DPN disclosure remembers…” exercises automatic cache timer,
  real WebSocket reconnect, device/view isolation and immediate close/disconnect.
- Localized country ordering: panel_data.py uses generated bundled labels in the
  existing executor; panel.py accepts optional validated language. Old requests
  without it keep ISO ordering. panel.js sends HA language, invalidates old-language
  responses and sorts/searches tunnel countries by displayed names. Build produces
  country_names.json from the same locale maps and hashes it; distribution checks
  both languages/249 codes. Nine additional backend cases cover RU/EN/legacy in
  both directions, 1053 rows/page 2/no device reads and rejected language values.
- Browser “Visible localized country order…” covers RU/EN orders differing from
  ISO, >1000 cached records, polling, category changes, in-place HA language changes
  and tunnel-name search. All original scenarios remain.

Targeted local results: 22 sorting/backend tests passed; both new browser scenarios
passed. Final full CI counts/links are recorded in the PR follow-up report. Version,
read-only behavior, CSV/backups/services/sensors and security are unchanged.
