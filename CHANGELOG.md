# Changelog

## 0.1.9-alpha (P1a, unreleased)

- Share diagnostic snapshot IDs and distinguish read time from configuration and runtime changes.
- Audit up to 100 explicit inputs in sequential batches of 20. Preserve observations on cancellation, drift or timeout. Show batch progress and retain the bounded category sample.
- Existing read-only limits and native import restrictions remain.

## 0.1.8-alpha (unreleased)

- Stabilize PR #30 async boundaries: coherent captured inventory metadata and a
  final snapshot/expiry fence immediately before WS enqueue. Scoped Preview
  diagnostic JSON and UI share a click-time freshness status; no extra reads.

- Fix Inspector scoped Merge Preview: resolve the complete region/country/tunnel
  tuple from fresh per-device listTunnels evidence; never inherit old geography.
- Replace manual region/country overrides with one validated target selector.
  Reject missing, ambiguous, inconsistent or older-than-300s metadata; explicit
  refresh only, no hidden device reads per Preview.
- Add snapshot provenance and additive diagnostic export capability markers.
  Native import-ready stays blocked; legacy CSV, services and Backup v1/v2 stay
  compatible. No routing writes, new firmware approval or monitoring.
- Add backend/browser regressions and commit-specific runtime ZIP/checksum.
- Record general Issue #29 specification and P0/P1/P2/P3 sequencing; P1 scrolling
  and global Inspector/Query snapshot consistency remain deferred.

## 0.1.7-alpha (proposed; unreleased)

- PR #28 blocking review 7771127277: keep native controls and table/disclosure nodes mounted across audit/status/cache updates; independently patch audit progress/results, preserve keyboard menus, caret, scroll and filters. Add real-browser same-node regressions without stopping polling or restoring focus artificially.

- PR #28 review 7770205780: require complete fresh runtime context separately from configuration equality; invalidate runtime-only drift, bind executor checks to the exact snapshot, and terminate unexpected audit exceptions safely. Preserve all read-only features, version and gates.

- Explicit no-cache domain/IPv4 Native Query, strict echoed response validation, bounded safe session recovery and one request/second. No packet route/precedence/cause claims.
- Route Consistency Checker: selected resources/category/tunnel samples (up to 20), progress/cancel, before/after configuration and tunnel context verification, per-category/target coverage and matching/mismatching/unknown/unchecked metrics.
- Compact Inspector configuration/audit tables, possible parent/subdomain and same-category mixed targets, RU/EN filters/details/JSON export; preserve scoped Merge. Known ZZ/user=false/blocked=false displays Routing not found.
- Synthetic regressions reproduce reported 21/21 domain sample and 4/9 IPv4 pattern, without owner resources or claiming integration hardware acceptance. No writes, logs, monitoring, automatic repair, release or tag; firmware allowlist remains empty.

## 0.1.6-alpha (unified acceptance build; unreleased)

- Add optional dual-endpoint physical identity, persistent private binding, alias/drift/legacy-journal quarantine, bounded session recovery and safe RU/EN status. Preserve existing per-entry journals/cooldowns/entities and ordinary reads; no CPU/RAM/temp monitoring or device writes. Independent single-controller policy and empty firmware allowlist keep mutations blocked.
- Add read-only Smart Routing Inspector, bounded local resources, exact/overlap/conflict evidence and scoped Merge Preview; reuse offline #18 analyzer. Native Query/logs remain contract-gated, no traffic or mutation claims.

- Combine PR #24 Smart Routing Inspector and PR #25 physical identity/alias/journal safety, preserving all existing read-only features and security gates. No hardware monitoring or new native Query/log endpoint calls.
- Cross-review fixes: credential recovery at an existing quarantined origin preserves the private binding; Inspector detects possible Smart/Direct suffix conflicts without an exact rule and rejects malformed Unicode safely. Legacy entries use an already verified private registry binding for same-device URL reconfiguration; unknown old-owner identity cannot authorize URL changes.
- Unified frontend hashes, versioned installable package, combined browser regression and hardware acceptance protocol. Updated planned milestones prioritize Smart Routing diagnostics/management; no new milestone implemented.
- No production firmware approved; no AtomOS write, merge, release or tag authorized.

## 0.1.5-alpha (proposed; unreleased)

- PR #21 review: reject incomplete protected-target evidence in all modes, require explicit country/current metrics, reject inconsistent journal state combinations, and document the unresolved URL-alias/physical-identity enabling gate.

- Issue #6: separately gated single-tunnel reinitialization executor and EN/RU UI, disabled per device and blocked for all unverified firmware.
- Durable intent journal, verified complete backup, fresh membership/protected-target confirmation, shared operation lock, 15s single POST, 300s cooldown and explicit unknown-result reconciliation without replay.
- Native HA synthetic transport/storage/concurrency/auth/restart/browser regressions; preserve #17/#19 and all prior services, sensors, CSV/backups and security. No real device operation or release.


## 0.1.4-alpha (proposed; unreleased)

### UI acceptance corrections (#16; version unchanged)

- Equal solid category borders and blue/green/purple/teal accents; responsive flag/country/domain/IPv6 layout and explicit distribution percentages without duplicate country codes.
- Accessible ASC/DESC column headers in all data tables, raw typed ordering with unknown-last and stable ties; full cached server routing and full local preview/diff sorting before pagination, isolated sort state and no extra AtomOS reads.
- Mode-aware DPN summary separates Smart backup and stored Full target/raw selection, with read-success wording and preserved stale/unavailable states. JSON size header matches human-readable units.
- Bundle licensed RU/EN country names to avoid HA host-locale polyfill fallback; synthetic native Chromium visual/sort regressions, no device writes or version change.

- PR #17 review: preserve DPN disclosure state per device/section through polling/reconnect; sort countries by visible RU/EN names across the full filtered inventory, and search localized tunnel countries. Legacy WebSocket requests without language keep ISO ordering.

### Version packaging (#15)


- Packaging-only version bump for the already merged GitHub workflow (#10), read-only DPN/tunnel observations and review fixes (#11), panel UX and review fixes (#12), and resource-pack research only (#13); no new functionality.
- Updates manifest, CI ZIP/artifact names, current installation documentation and existing version expectations to 0.1.4-alpha. Entity IDs, configuration, CSV and backup formats remain unchanged.
- Frontend build verified: unchanged bundled modules obtain the version from backend manifest metadata; no JavaScript behavior or asset changes are needed.
- The separate version PR remains open for review. No release or tag is published; historical 0.1.3 specifications/evidence and pending hardware acceptance are preserved.

## 0.1.3-alpha (proposed; unreleased)

- PR #12 review: partial Smart distributions remain unknown, complete shares show percentages/country metadata, and tunnel links reset filters through shared navigation.

- Issue #7: compact HA panel hierarchy, accessible local icons/ISO flags, localized countries, sortable distribution bars, responsive tables, three-stage CSV workflow and human-readable backup/settings values. No external favicons or routing writes.

- PR #11 review: preserve valid tunnel metadata when an optional field is malformed; expose per-field unavailability and propagate device DNS failures.

- Issue #6: separate read-only DPN/node-selection/tunnel metadata, independent stale observations and UI; no reinitialize or other AtomOS writes.

- PR #5 review: tolerate corrupt legacy originals, revalidate retention protection, reconcile history with independent deletion-intent journal and prevent compatibility-copy duplication/resurrection.
- PR #5 review: lifecycle-owned backend-cache polling, HA/AtomOS/stale status separation and context/request-ID guards for Preview, comparisons, file/drop/download operations.
- PR #5 review: executor-backed large snapshot computations, signature-validated metadata cache, real-file crash regressions, delayed-response browser tests and reproducible 20/200-copy heartbeat benchmarks. Retention settings explicitly defer cleanup until the next verified backup.

- Added a bundled, native HA admin management panel with six sections, four equal routing categories, cached search/sort/filter/pagination, dynamic tunnel statistics, safe CSV/JSON downloads, graphical Merge/Exact preview and detailed localized errors. No Apply or device mutations.
- Added independent backup history, verified non-destructive v1/v2 migration, configurable retention (default 20), last-complete protection, content/category export, two-snapshot/current comparison and confirmed local deletion. Existing v1/v2 compatibility files remain intact.
- Preserved all five sensors/identifiers, config entry/TLS/credentials and native service contracts; handled multi-entry sidebar registration/unload and stale data explicitly. Version comes from manifest.
- Added authenticated WebSocket validation/size limits, safe diagnostics and XSS-resistant text rendering; retained RSA/Cookie/DNS/TLS/session and API completeness safeguards.
- Added real HA frontend/Chromium tests on synthetic 1053/10000-record inventories, both HA baseline frontend dependencies, reproducible build hashes, browser screenshots and a four-combination frontend CI matrix; all earlier checks remain.
- Prepared version-matched native HA component dependencies for clean browser CI and fail-fast readiness checks of service descriptions.
- Recorded owner hardware evidence for v0.1.2 on AtomOS 2.0.7.h2 separately from pending v0.1.3 panel acceptance. Added consolidated specification, architecture/protocol/usage/storage/rollback and hardware plans.

## 0.1.2-alpha (proposed; unreleased)

- Audited current AtomOS implementations, official documentation and vendor domain/IP JavaScript; added a 22-section feature matrix and 165-operation API inventory with firmware/evidence boundaries.
- Added typed Direct Domain, Smart IP and Direct IP inventory with shared bounded pagination, strict schema/completeness checks and explicit unknown/unavailable states. Firmware observations do not fabricate support thresholds.
- Preserved existing Route, entry/entity identifiers, four-column Smart Domain CSV and default Preview Merge/Exact behavior. Added category-scoped previews and administrator-only local CSV export; unavailable sections fail closed. Native AtomOS import/export formats remain unconfirmed.
- Added three count sensors with unavailable states, safe structural diagnostics and full English/Russian labels/errors.
- Added verified Backup v2, category checksums/overall fingerprint and explicit partial/complete state, with v1 reading and non-destructive copy migration under the per-device backup lock. No restore.
- Loaded the official HA pytest bootstrap before other plugins in CI to establish Core 2026.12 httpx2/probatio aliases regardless of plugin installation order; no plugins or checks disabled.
- Retained RSA/Cookie authentication, serialized session recovery, DNS/TLS protections and read-only device behavior. New functionality is tested with synthetic data; Direct/IP hardware compatibility is not claimed.

## 0.1.1-alpha (proposed; unreleased)

- Fixed HA Core DNS compatibility by explicitly choosing ThreadedResolver while retaining address filtering, DNS pinning and isolated sessions.
- Added RSA-2048 OAEP SHA-1/MGF1 SHA-1 UTF-8/Base64 login with the owner-confirmed UI public key; offloaded crypto, bounded input and no plaintext fallback.
- Require confirmed login success:true plus protected reads. Distinguish HTTP 400, HTTP 500 decryptionError, missing login result and RSA/key failures; retain one serialized recovery and rejection latch.
- Added allowlisted diagnostic operation/status/exception metadata without secrets or payloads; simplified Russian TLS/preview labels.
- Added HA 2026.12.0 official pytest toolkit alongside the full existing 2026.10.4 compatibility suite; real HTTPS tests now decrypt synthetic RSA login and verify cookies.
- Reduced README artwork to 96×96. Verified native HA integration/Marketplace image serving and documented the legacy HACS CDN blocker; external Brands draft is authorized but fork creation was denied by GitHub (403).
- Updated API evidence with owner diagnostic-script results, preserved MIT attributions, and included notices in the HACS runtime distribution.
- No entry/entity/CSV/backup migration and no routing mutations. Hardware verification of the installed new release remains pending.

## 0.1.0-alpha (proposed; unreleased)

### TLS, DNS and owner-observation completion

- Added the exact AtomOS hostname local.deeper.network and made https://local.deeper.network / strict the new-entry defaults; retained address filtering, per-device DNS pinning, SNI/Host, redirects/proxy rejection and short-TTL compatibility.
- Added per-entry strict, SHA-256 leaf-certificate fingerprint and explicitly confirmed insecure modes without global trust changes or automatic downgrade. Added safe TLS/DNS error categories and certificate renewal guidance.
- Added native conditional certificate/consent steps, TLS-preserving reauth/reconfigure and backward-compatible defaults for old entries; entry/entity IDs and CSV/backup/configuration-fingerprint contracts are unchanged.
- Added safe structural logging for failed initial setup before an entry exists, plus extra observed field types without values; no persistent pre-entry cache or fake entry.
- Recorded owner-reported whitelist/tunnels/401/DNS/TCP/certificate observations with separate evidence levels; interceptor isolation and HA Core hardware validation remain unconfirmed.
- Added real local HTTPS tests with ephemeral synthetic CA/certificates, including verification that pin mismatch sends no HTTP request with credentials. Existing regression guarantees remain intact.

### Independent-review fixes

- Allowlisted the two official AtomOS management aliases; filtered every `.local` DNS answer at connection time, rejected mixed/unsafe destinations and kept redirects/proxies disabled.
- Accepted checked pagination echoes, split missing/unknown/business/pagination/tunnel errors, and explicitly refused inventories whose completeness cannot be proved. Documented that upstream synthesizes `total`; hardware presence is unconfirmed.
- Added one serialized session recovery on protected HTTP 401/403, failed-credential latching, supported HA reauth and no blind login timeout retries.
- Used native password masking and nonsecret form suggestions; kept config-entry/entity IDs stable on reauth/reconfigure.
- Serialized per-device backup read/save/verification, drained cancellation, rejected shutdown saves and added an additive `operation_id` to format-1 snapshots to detect stale identical files. Existing snapshot fields and service response contracts are unchanged; no migration is required.
- Reused the initial verified snapshot through coordinator setup, eliminating duplicate startup inventory reads.
- Added native administrator-only HA diagnostics with value-free response shapes and safe cached evidence after failed setup; complete English/Russian error localization.
- Preserved all original regression tests; added security, concurrency, startup-count, backup failure and diagnostic privacy tests. Routing writes and restoration remain absent.

- Implemented read-only local AtomOS client, isolated authorization, bounded validated pagination and tunnel inventory.
- Added HA setup, reauthentication/reconfiguration, coordinator, domain/tunnel count sensors, multi-device isolation and clean unload.
- Added strict UTF-8 CSV parsing, normalized merge/exact previews and verified per-entry local inventory backups without secrets; administrator-only HA actions.
- Added English/Russian UI and installation/security/development documentation, synthetic regression tests and Ruff/pytest/Hassfest/HACS CI.
- Mock-tested baseline HA 2026.10.4 / Python 3.14. Hardware and firmware compatibility remain unverified. No routing writes, apply/restore actions, stable release or migration from another integration.

## Bootstrap

- Prepared project documentation, API evidence, development rules, roadmap and original branding.
