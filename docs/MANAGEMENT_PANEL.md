# Management panel — v0.1.4-alpha

The sidebar **Deeper SmartTunnel** panel is installed with the integration. No
Lovelace resource, add-on, CDN, Node.js or separate container is needed by users.
It is available only to administrators. The AtomOS connection remains read-only.

## Architecture and lifecycle

`api.py`, `inventory.py`, `coordinator.py`, `planning.py` and `category_csv.py`
retain the device/session, immutable category, cache and CSV/preview contracts.
`panel.py` registers the local ES module with HA's native `panel_custom` mechanism,
serves static code/icon assets, and exposes one HA-authenticated WebSocket command.
`panel_data.py` implements pure filtering, sorting, statistics and snapshot diff
views. The frontend renders backend records; it does not contact AtomOS, encrypt
credentials, calculate target routing policy or invent tunnel geography.

The integration version comes from the loaded integration's manifest; firmware is
an observed API value. Neither the owner's counts nor a firmware version are an
application constant. `last_success` is set only after a successful coordinator
read. Cached records remain distinguishable from current availability; failed or
old refreshes are marked stale. Missing category counts are null, never zero.

There is one sidebar registration for all loaded config entries. Reloading one
entry preserves the others; unloading the last removes the sidebar panel. A failed
panel registration does not unload the five sensors or remove another component's
conflicting panel. Static resources and the WebSocket command are integration
setup resources, not per-entry sessions: after unload, no entry data is accessible
through them. Existing API clients/sessions and backup tasks are closed/drained.

Search/sort/page/filter operate on coordinator memory, not full device pagination.
Page sizes are bounded at 100; the frontend renders a page, not 10000 DOM rows.
CSV preview/export deliberately obtains a fresh validated read. CPU-heavy parsing,
sorting and exports use HA's executor. Responses are capped at 8 MB; CSV requests
are bounded at 2 MB. No streaming/proxy endpoint or arbitrary filesystem path is
accepted. Pending inventory responses carry a generation guard; device selection
is disabled during operations and clears device-specific preview/history state.

## Using the panel

- **Overview:** four category counts, total only if all categories are known,
  tunnel inventory, actual Smart Domain/IP distribution and backup count. Count
  cards open their category. A tunnel code is not a connection-health measurement.
- **Routing:** four equal categories, domain/IP-specific columns, text search,
  sorting, page size, dynamic tunnel/region/country filters where applicable,
  found/total counts, full/filtered CSV, JSON and per-value clipboard buttons.
  Direct has no fabricated tunnel, country or region.
- **Tunnels:** actual codes, Smart Domain/IP counts, share of applicable rules,
  links to filtered categories. Opaque codes are not mapped speculatively to flags,
  countries, active nodes, latency, exit IP or connection quality.
- **Import and export:** local CSV file selection/drop or paste, visible source,
  category format hint, Merge by default and explicit Exact warning. The backend
  validates and calculates additions/deletions/changes/unchanged, source/target
  counts, fingerprint and timestamp. Result tabs have search/pagination and a JSON
  difference report. Editing source/category/mode invalidates the old preview.
  There is no Apply button or route-writing backend.
- **Backups:** create a fresh verified snapshot, inspect history/content, download
  JSON or the chosen category's CSV, compare two snapshots/current cached data,
  and delete a local history item after confirmation. Unknown categories are
  incomparable, not confirmed deletions. Complete covers four routing lists and
  tunnels, not all AtomOS settings or transactional consistency.
- **Settings and diagnostics:** version/firmware, TLS mode, polling interval,
  category states/errors, recovery count, native HA integration settings link,
  retention setting and safe diagnostics download. Credentials/pins/cookies and
  config-entry data are not exposed. Reauth/reconfigure use the existing HA flows.

The interface uses HA CSS variables, browser system light/dark preference and HA
language. English and Russian are bundled. All untrusted field text is inserted
as text nodes; no route/CSV/JSON content is inserted as HTML. Dialogs remain usable
when background operations rerender the panel. Clipboard/downloads require the
usual browser permissions/context; files are generated locally from authorized
responses and object URLs are revoked.

## Local CSV contracts

UTF-8, optional BOM, no header; LF/CRLF and missing terminal newline supported:

| Category | Columns | Example |
| --- | --- | --- |
| smart_domain | domainName,regionCode,countryCode,tunnelCode | `example.com,EUN,LV,LV` |
| direct_domain | domainName | `example.com` |
| smart_ip | ip,tunnelCode | `192.0.2.10,LV` |
| direct_ip | ip | `192.0.2.10` |

These are **local project formats**. Native AtomOS import/export file compatibility
is not established. CIDR/ranges remain unsupported. Final parsing and tunnel
validation are backend-only. Exact is nonempty and scoped to one category. CSV
failures report a safe reason and physical line when available; pure planner
failures identify unknown tunnels, empty Exact and unavailable categories. The
parser remains fail-fast; aggregate multiple-error reporting is not implemented.
Conflicting duplicates include the first and current physical line positions in
the panel; unknown tunnel checks use the same freshly read tunnel inventory. No rejected record values enter errors/logs.

## WebSocket protocol

Every request uses `type: deeper_smarttunnel/panel`, a native positive HA request
`id`, an `action`, and (except devices) a loaded `entry_id` belonging to this
integration. `require_admin` is enforced on the backend before dispatch. No API
mutation action, URL/path argument, AtomOS proxy or credential field exists.

| Action | Parameters / response |
| --- | --- |
| devices | manifest version; loaded entry IDs/titles, firmware and availability |
| inventory | category, page, size, search, sort, descending, tunnel/region/country filters; bounded rows, counts, distribution, firmware, stale/availability/time |
| refresh | refresh coordinator, then return the same view; failed refresh retains explicitly stale data |
| preview | category, csv, mode; validated typed difference report, counts, source fingerprint and generation time |
| export | category, format csv/json, filtered and filters; safe filename, MIME and content |
| backup | fresh read and serialized verified backup operation; existing service response fields remain |
| backups | history metadata, integrity/completeness, category checksums/counts/states and retention limit |
| download | allowlisted backup_id, format json/csv, category for CSV; verified content only |
| compare | backup_id, optional other_id (otherwise current successful coordinator snapshot); per-category comparable flag/diffs/checksums plus tunnel changes |
| delete | backup_id and confirm:true; delete local history only |
| settings | read limit or set integer limit 2–200; private local setting, not AtomOS configuration |
| diagnostics | explicitly sanitized error/network/auth/recovery structure, firmware, category states, TLS mode and polling interval |

Errors use native HA WebSocket `success:false`, safe `error.code` and a bounded
message. CSV messages include `line:<number>`; codes distinguish malformed fields,
unknown tunnel, empty Exact, unavailable category, incomplete pagination, session/
TLS/DNS/auth failures, corrupt/missing history, confirmation, storage and size.
Unexpected exceptions never return raw response bodies, paths or secrets.

## Backup storage, migration and retention

Original `.storage/deeper_smarttunnel.<entry_id>.backup` (v1) and `.backup_v2`
(v2) are **never automatically overwritten or removed** by the new backup path.
If no v2 compatibility file exists, the first snapshot creates it once. Direct v1
and v2 decoding remains supported. `load_backup` prefers the latest indexed
history item, falling back to legacy files only when no history item exists.

History uses private HA Store files:

- `deeper_smarttunnel.<entry_id>.history.index`: storage version 1, payload format 1,
  ordered metadata items and tombstones for all deliberately deleted history entries.
- `deeper_smarttunnel.<entry_id>.history.journal`: independent authoritative registry
  and durable deletion intent, verified before index removal or unlink.
- `deeper_smarttunnel.<entry_id>.history.<32hexid>`: independent, immutable payload
  in the original backup format (1 or 2), not a lossy reconstruction.
- `deeper_smarttunnel.<entry_id>.history_settings`: local retention limit.

Known legacy files are copied/verified under the same per-device lock on opening
history or creating a backup. Migration date is not claimed as original creation
time; old unknown dates remain null. Payloads preserve original fields/checksums;
invalid copies are retained privately and shown as corrupt, not exported as valid.
Unknown fields in purported v1/v2 backups are rejected to avoid leaking unrelated
content. JSON/CSV downloads require the selected entry and verified history ID.
No arbitrary filenames can be supplied.

Every new snapshot gets an independent ID and UTC creation time. Payload write and
fresh readback precede index write/readback. Only after successful verification is
retention applied. The default is 20 **new** snapshots, configurable 2–200. Migrated
legacy entries are excluded from automatic pruning; the most recent complete new
snapshot is protected when subsequent snapshots are partial. Original legacy
files remain regardless of manual history-copy deletion. Explicitly deleted
migrated items do not reappear on the next history open. No automatic restore.

The backup lock covers fresh device read, migration, payload/index verification
and retention. Cancellation and unload drain executor-backed work before releasing
ownership. Index files use HA atomic storage; a failure before index commit may
leave an unindexed private payload. It is retained, never falsely reported as a
successful indexed save. Unindexed payloads are reconciled under the device lock;
see [recovery model](BACKUP_HISTORY_RECOVERY.md). Filesystem
failures are reported without paths. Protect HA storage and downloaded files:
backups contain private routes, not an encrypted vault or a cryptographic signature.

## Installation, migration and rollback

Before merge, download the `deeper-smarttunnel-0.1.4-alpha` artifact from a successful PR GitHub Actions run (it contains the installable ZIP), or use the version PR branch ZIP from `chore/version-0.1.4-alpha`: back up HA,
replace only `/config/custom_components/deeper_smarttunnel`, restart HA Core, and
hard-refresh the browser if it retained an old module. Do not delete/re-create the
config entry. All five old sensor identifiers, credentials, TLS settings and native
preview/export/backup service schemas remain. The sidebar appears for admin users.
HACS without releases installs main, not an unmerged PR; after owner merge use the
normal HACS update. No release/tag is published by this task.

Keep a private copy of `.storage` and an earlier integration ZIP before upgrading.
To roll back code, restore the v0.1.2 directory (or the owner's retained v0.1.1
archive), restart HA and refresh the browser. Leave config entries/sensor registries
intact. Original v1/v2 files are preserved; older code does not read new history
files. Do not overwrite a production `.storage` directory with demo fixture data.
Retained history is a prerequisite for future mutations, not authorization to add
writes or automatic restoration in this release.

## Verification and limits

See [hardware acceptance](HARDWARE_ACCEPTANCE_0.1.3.md),
[visual evidence](screenshots/v0.1.3-alpha/README.md), [source audit](UPSTREAM_RESEARCH.md)
and [the consolidated specification](specifications/v0.1.3-alpha.md).
Chromium tests launch real HA/frontend with isolated synthetic AtomOS transport,
real authentication, WebSocket handlers, storage and file downloads. The test
launcher and temporary session token are development-only and are not distributed.
No actual device is accessed by CI or demo fixtures. UI category-unavailable/stale
presentation scenarios use explicit synthetic component state; backend refresh/
partial handling is independently tested with real WebSocket clients.

Remaining limits: no native AtomOS file-format guarantee, CIDR/ranges, universal
firmware claim, tunnel geography/health guesses, batch CSV error collection,
streaming downloads above 8 MB, arbitrary backup
restore or route mutations. User hardware acceptance of this panel is still pending.


### Native traffic-log privacy

The supported HA versions log raw incoming WebSocket frames at DEBUG, before
command dispatch, and serialized replies after handling. `panel_privacy.py`
installs an idempotent Python logging filter on that native traffic logger. It
replaces our command payload arguments and marked response arguments with safe
summaries; it **returns every log record**, preserves severity, and leaves other
integrations' messages untouched. No logger level, handler, framework source or
test assertion is disabled. A reserved additive response marker identifies our
serialized replies; it is stripped from user-downloaded preview/diagnostic JSON
and never stored in backup payloads. Private argument validation runs inside the
admin handler so native schema humanization cannot echo CSV on a failure.
Authenticated tests exercise both invalid incoming CSV and successful outgoing
records under DEBUG and verify unrelated native log messages remain visible.

History sizes shown in the panel refer to the generated UTF-8 JSON download,
not HA Store envelope overhead. Clipboard denial/HTTP browser restrictions open
a selectable manual-copy dialog; no false clipboard success is reported. The
panel currently requires a loaded config entry (including a loaded stale entry);
if startup fails entirely, use native HA configuration/retry before opening its data.


## PR #5 reliability and frontend lifecycle

[Failure model and recovery](BACKUP_HISTORY_RECOVERY.md) describes the journal,
verified recovery, deletion ordering, corruption and metadata cache. Changes to
retention save only the setting; cleanup waits for the next verified backup.

The panel owns one self-rescheduling 15-second timer that requests **inventory
from the existing backend cache**, never `refresh`/AtomOS reads. HA WebSocket
ready/disconnected listeners resume polling and mark retained data stale. Timers,
search debounce and listeners are released on disconnect. Background polling
retains filters/sort/page, CSV and dialogs. Last successful data, HA transport,
AtomOS availability/error and category availability are distinct states.

Every dependent WebSocket result is checked against entry/category/mode/CSV,
comparison selection, lifecycle epoch and a per-action request sequence. File/drop
reads have a separate sequence. Delayed results/errors after source edits, device
changes or unload are ignored. Backend is still the only diff/validation engine.

Overview requests `backups` with optional `summary:true`: only indexed count/IDs
and explicitly unknown integrity are returned, without decoding every payload.
Detailed History uses the unchanged default (`summary:false`) and checks verified
metadata against filesystem signatures. A failed AtomOS read remains stale even
when the next HA cache request succeeds; it clears only after a newer successful
coordinator read for that device.
