# Unified v0.1.6-alpha cross-review and compatibility

This is a test build, not a main merge or release. Requirements:
[unified acceptance specification](specifications/v0.1.6-alpha-unified-acceptance.md).

## Reproduction and parents

Base main `7be391d2ea8bbeb5459e84d0f5fcd5ea631790fb`.
First merge PR #24 `7831a32a8401626786c27666cca903836c24196f`, then PR #25
`84a23e13ff3c2fdb0f6907a139c2116304d899d5`, using non-fast-forward local merges
on `test/pr-24-25-v0.1.6-alpha`. Neither source PR is merged into main or retargeted.
The previous `test/pr-24-25-compatibility` tree `610edac` supplies reviewed union
resolutions for these exact heads; runtime tree equality was checked before the
new cross-review fixes. No new PR #20 merge: only its selected offline files
already in #24 remain. Native Query and /api/inform stay disabled.

Conflicts in CHANGELOG, DEVELOPMENT, README/RU, ROADMAP, API/feature/upstream
documents, locales, distribution inventory and build manifest retain both scopes.
`panel.py` and `panel.js` merge automatically but were reviewed in their combined
form. Frontend hashes are rebuilt from both modules, never selected from a parent.
Manifest, frontend header, static resource URL, documentation and CI package name
are 0.1.6-alpha. Historical version-specific evidence/specifications are preserved.

## Requirement and architecture review

| Area | Finding / resolution | Regression evidence |
| --- | --- | --- |
| #23 Inspector | Four categories, IDNA/IP normalization, bounded input/overlaps, exact vs potential evidence, unknown capacity/precedence/actual route; common scoped Merge planner, no Direct move/Exact/Apply/network probes. | test_inspector.py and inspector.spec.js; reused 20 offline comparison cases. |
| Inspector suffix conflicts | **Fixed:** Smart and Direct ancestor rules with no exact match now produce a potential conflict, never a proven route/precedence claim. Unknown category stays unknown. | test_conflicting_parent_rules_without_exact_match; test_unknown_category_cannot_prove_conflict. |
| Input privacy | **Fixed:** malformed Unicode yields a bounded structured Inspector error without raw input. Request/response privacy filter and admin checks preserved. | test_malformed_unicode_input_is_structured_error; existing admin/XSS/privacy/size cases. |
| #22 identity | Two fixed optional authenticated reads; full opaque case-sensitive IDs, private digest, no telemetry/raw IDs in frontend. Fail-closed duplicate/drift/legacy/storage/controller gate, ordinary reads preserved. | test_identity.py, identity.spec.js, existing TLS/DNS/auth and five-sensor tests. |
| Credential recovery | **Fixed:** duplicate/replacement/legacy quarantine previously blocked same-origin reauth/reconfigure. Existing entries may recover credentials read-only while original binding/quarantine persist. New duplicate setup and URL change still require verified identity. | Six source × quarantine cases: test_quarantined_entry_can_recover_credentials_at_same_origin; existing new-flow/replacement/alias tests. |
| Legacy reconfigure | **Fixed:** a pre-existing entry with a verified private registry binding can change to a confirmed same-device alias even before FIELD exists in config entry; a new observation without old-owner proof cannot authorize URL change. | test_legacy_entry_alias_requires_previously_observed_binding (bound/unbound). |
| panel.py / WebSocket | Union keeps inspect/inspect_preview plus identity-safe metadata and tunnel gates. Admin/domain/runtime/size checks, executor computation, no arbitrary proxy; services unchanged. | Existing WS/security/device-isolation suites and combined browser case. |
| panel.js / locales | Both sections and EN/RU error groups retained; one lifecycle polling timer, context/request/file guards, stale states, dialogs and sort persistence. Duplicate method build checks retained. | All parent browser cases plus unified Inspector/identity flow; full four matrices. |
| coordinator | Initial snapshot reuse, five-minute polling and isolated client preserved. Optional identity failure cannot suppress inventory; no per-browser AtomOS polling. | Existing startup request-count/coordinator/read-only identity tests. |
| identity / operation journals | Private hass-scoped registry survives restart/unload; legacy unknown/corrupt bytes and cooldown retained, no automatic adoption/merge/reset/replay. Lock order remains operation → client → registry; registry never obtains operation/client locks. | Existing cancellation, restart, legacy corruption, pending, alias and identity drift regressions. |
| AtomOS writes | VERIFIED_FIRMWARES remains empty; unique identity still has immutable one-controller-unverified gate. No production mutation eligibility. | Existing firmware opt-in/POST-count tests; unified browser asserts firmware block. |
| ROADMAP | Both delivered scopes retained; future targets explicitly ordered 0.1.7/8/9 → 0.2.0/1 → 0.3.0. Hardware monitoring deferred. | Documentation diff review; no future features started. |

No existing test/check/plugin/warning policy is removed or suppressed. Previously
approved sensors/config entry/unique IDs, actions, CSV and backup v1/v2/history
remain intact. Tests use synthetic data only. Final exact-head CI, artifact SHA256,
counts and install/rollback links are recorded in the compatibility PR Conversation
and linked from both source PRs/Issues after checks finish.

## Remaining gates

No owner device tests performed. Identity stability across aliases/restarts/reset,
cross-HA arbitration, native Query real fixtures, log consuming/retention behavior,
App/ACL/built-in priority and actual traffic correlation remain unverified. These
are not bypassed by the unified build. Hardware acceptance:
[0.1.6 checklist](HARDWARE_ACCEPTANCE_0.1.6.md). No release, tag or merge permission.
