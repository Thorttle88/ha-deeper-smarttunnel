# Native Query and Route Consistency Checker — 0.1.9-alpha

The Inspector now includes a compact configuration table and an explicit native
lookup audit. P1a builds on merged #30. No mutations,
repair, native logs, monitoring or release. All five sensors, identities, CSV,
backup/history and scoped Merge Preview remain. Firmware allowlist stays empty.

## Evidence, contract and meaning

Issue #27 and all seven amendments are preserved in the revisioned specification.
Owner AtomOS 2.0.7.h2 observations (not new integration hardware acceptance):

- Domain: bounded first-in-list sample US 10/10, DE 1/1, NL 10/10 agrees,
  echoed domain and tunnel, user=true, blocked=false. **21 sampled domains** is
  not all 1053 domains; no before/after domain fingerprint for that trial.
- IPv4: exhaustive nine configured rules, US 3/3, DE 0/1, NL 1/5; **4/9** agree
  with user=true, five return ZZ/user=false/blocked=false. Repeated owner runs,
  correct echoes and unchanged config. Native WEB with Disable cache and HTTP200
  corroborates the not-found display for tested mismatches.
- US/DE/NL all had reported active nodes and nonempty activeIp. These observations
  neither explain lookup differences nor prove connectivity/actual traffic.
- No owner resources/IDs/cookies/addresses or captures are copied into fixtures.
  Synthetic unit patterns reproduce the counts, not owner traffic or a cause.

Fixed authenticated GET `/api/smartRoute/getRoutingRecord/domain` or `/ip`, with
`routingAddress` only. Domain IDNA normalization and literal IPv4 only; no external
DNS, URL probing or arbitrary proxy. IPv6/CIDR/ranges remain unsupported.
Strict response keys: domain, ip, tunnelCode, user, blocked. The applicable echo
must normalize to the requested resource; other resource field must be null.
Booleans are strict, tunnel code bounded to 32 ASCII alphanumeric/_/- characters.
Unknown/extra fields fail closed as schema errors; unknown code is retained safely
but not assigned invented semantics. HTTP200 alone is insufficient.

`ZZ/user=false/blocked=false` is **Routing not found**, corroborated by owner WEB.
Other ZZ combinations, LL/Direct and blocked=true are unverified interpretations.
A known inventory target with blocked=false is a reported lookup, not a packet
route. user=false does not identify a built-in/App Relocator/ACL source. No exact
manual match does not prove Direct. No policy precedence or root cause is inferred.
Native source renderer treats ZZ more broadly and ignores user; runtime deliberately
uses the narrower hardware-confirmed combination. See pinned upstream audit.

Comparison is permitted for a single exact Smart rule, available Smart/Direct
categories without a conflicting Direct exact rule, and a known configured tunnel
plus interpretable Query. Independent flags: target differs; exact Smart assignment
missing (`user=false`). Either yields mismatch. Direct/unknown codes/blocked semantics,
conflicting rules, absent exact rules or unavailable categories remain unknown.
Parent/subdomain and mixed same-category targets stay possible configuration
relationships, not inherited rules or app dependencies. Flags are nonexclusive.
Smart IP region/country metadata is a future mutation-contract concern: Query does
not change existing CSV, model, backup or inventory schemas.

## Explicit audit and UI

Inspector → enter up to 100 domain/IPv4 resources, then Audit input resources.
Per-resource Query buttons audit one resource. Category/tunnel selectors apply to
**Audit category/tunnel sample**, which takes at most the first 20 configured
resources. Input lists are explicit and not silently filtered by those selectors.
No automatic continuation, whole-device scan or hidden requests. To inspect another
sample, explicitly supply its resources. Existing Inspector accepts up to 100 lines;
Native Query deduplicates normalized resources and schedules sequential batches of up to 20.

One in-memory job per config entry; one Query start/second, serialized by the existing
client lock. Only one bounded GET auth recovery; no retries of timeouts or schema
errors. Cache-Control: no-cache, no-store and Pragma: no-cache; no conditional cache.
HTTP304 without a validated local body is unknown, never a fabricated result.
Each response ≤16 KiB, existing request timeout 15s, 60s per Query batch,
300s for the whole job including reads. Known matching private bindings share
one job slot and a cooldown within this HA process. Unknown identities retain
per-client limits. There is no cross-controller lock.

Audit performs explicit ordinary complete inventory reads before and after the
job and once per internal boundary, including DPN/tunnel context. Fingerprints include all four category statuses
and records, membership, DPN/selection and firmware; runtime fingerprint separately
tracks tunnel observations without exporting raw exit IP. Incomplete categories,
configuration/runtime context drift or failed after-read make comparisons unknown.
Two matching reads are observations, **not an atomicity guarantee** or proof that
nothing changed between them. Current cache changes or HA/device outage mark a
completed report stale. Query and snapshot times remain separate.

During the run comparisons are provisional/unknown until verification succeeds.
Counters partition selected resources: matching + mismatching + unknown + unchecked
= selected; checked = selected − unchecked. Errors are included in unknown;
comparable = matching + mismatching. Per-category/target groups and category totals
show sample denominators and rules outside the selected batch as unchecked. Unknown
category totals remain unknown, not zero. Groups can overlap for conflicting rules.
No counter is a device-health or actual-route metric.

Compact sortable tables, text/status filters, expandable details, safe localized
country/flag only from explicit tunnel inventory, and JSON report download. Before/
after evidence and error code are available in details. RU/EN, existing themes,
mobile width and keyboard controls preserved; filters/sort stay through status polls.
The existing scoped Merge remains separate and never automatically consumes audit
mismatches. No automatic broad-domain rules, Exact/Apply or repair suggestion.

Progress polls the backend job cache each second while visible; it does not issue
Query. Entry/input/selection changes reject late responses and cancel the old job
best-effort; removal releases local timer and requests cancellation. WebSocket
reconnect only resumes status, never restarts queries. Cancel stops further reads,
keeps untested rows unchecked, and makes unfinished verification unknown. Unload/
restart cancels jobs and never resumes them. A lost browser's already explicit bounded
job may finish if the cancellation message cannot arrive.

## API, lifecycle and privacy

Admin-only existing `deeper_smarttunnel/panel` command:

- audit_start: entry_id, resources (optional), audit_category (all/four categories),
  tunnel; returns job ID and progress. Empty resources selects the bounded sample.
- audit_status / audit_cancel / audit_export: entry_id and 32-hex audit_id.

Backend validates entry domain/runtime, admin and originating admin user, per-entry
job ID, limits and existing 8MB response bound. Another entry/admin cannot access a
job. All fingerprint/selection/configuration scans execute off HA event loop.
Existing preview/export/backup services unchanged; no new automation service.

Reports are private routing data: in memory only, expire after 10 minutes, no
Recorder/storage/diagnostics or raw input logging. Expiry/unload clears results;
no credentials, cookie, identity hash/ID or raw active exit IP in reports. Downloaded
JSON remains private; never upload it publicly with actual resources. Existing
WS request/response logging privacy filter applies to every new action too.

## Install, rollback and hardware acceptance

Use the push artifact matching the reviewed commit. Check the inner ZIP against SHA256SUMS. Replace the full integration directory, retain config entry/TLS/credentials,
private bindings/journal/cooldown and all backups/history; restart HA and hard-refresh
frontend. Header must show 0.1.9-alpha. Roll back to the complete accepted 0.1.8-alpha archive,
restart and retain all private storage. No migration or device restore is required.

Owner acceptance, read-only:

1. Verify existing five sensor IDs/history, four category counts, TLS/session,
   Inspector, Merge/CSV/backups and settings before starting explicit queries.
2. Test known domain and IPv4 controls against native WEB without cache. Record
   safe outcome counts, firmware, independent Query/snapshot times and before/after
   verification. Compare the earlier 21-domain sample and 9-IP inventory privately;
   quantities are not constants and new results may differ.
3. Verify not-found exact combination and independent missing-assignment/target
   flags; unknown response/code/blocked/Direct stays unknown. No traffic/root-cause
   claim. Confirm tunnel metrics are merely reported observations.
4. Check sample/explicit coverage and all five status counters, per-target/category
   groups, filtering/sorting/details/JSON, RU/EN, themes/mobile and keyboard.
5. Cancel a bounded run; unchecked rows stay unchecked. Switch entry/input during
   response, disconnect/reconnect, reopen panel, restart HA: no hidden resume or
   late report assigned to a new context. Device outage marks stale. Test natural
   session expiry only if available without device changes; no mode switches.
6. Confirm non-admin cannot invoke endpoints, query rate/limits/no-cache, no raw
   credentials/IDs in logs/diagnostics, no POST except auth. Never alter routes,
   modes, node state or firmware allowlist to obtain fixtures.

Native Query integration acceptance is still pending. Smart Route Logs, automatic
repair and hardware monitoring are outside this milestone. Missing API evidence is
reported explicitly; no fabricated cause, packet trace or hardware certification.

## Review 7770205780 — context evidence correction (version unchanged)

Configuration equality and runtime completeness are separate evidence. An audit
may report `configuration_equal: true` yet `runtime_verified: false`. All four
routing categories must be available to establish configuration equality; the
collected fingerprint is not proof of the complete AtomOS configuration.

Minimum runtime evidence at both reads: a validated nonempty firmware version;
available, non-stale DPN/node-selection/tunnel-detail observations with valid
observation timestamps; recognized DPN mode and node-selection value (including
Regular `none`); one tunnel-detail row per known member, known nonnegative integer
active count and a valid literal active IP when count is positive. Explicit zero
with no active IP is known context, **not health**. Missing metrics, coverage,
timestamps, firmware or stale/unavailable observations remain unknown. Optional
geography and unset stored DPN targets do not authorize any device operation.
No extra network reads, sensors, probes or firmware approvals are added.

Equal unavailable/stale context cannot yield verified comparisons. It returns
`runtime_context_incomplete`, preserves Query observations and moves comparisons
to unknown. Runtime-only drift during or after the audit returns
`runtime_context_changed` (or incomplete if evidence becomes unavailable), marks
the report stale and invalidates verified comparisons conservatively. Observation
timestamps alone do not count as drift. Status captures exactly the immutable
snapshot sent to the executor; a replacement arriving during that await remains
unprocessed and is checked on the next poll, not falsely recorded as verified.

Unexpected ordinary exceptions in preparing/running/verifying, including executor
work, produce terminal `failed`, generic `internal_error`, a finished timestamp
and unknown comparisons. Raw exception text/tracebacks/private values are not
returned or logged by the audit task. Cancellation remains a separate `cancelled`
outcome with untested rows unchecked. TTL, request rate/max20, Query/Inspector/
Merge, identity and write gates remain unchanged.

Hardware acceptance addition: with naturally missing/stale context, confirm Query
observations remain visible but the report does not claim unchanged verified
runtime/matches. Compare the explicit completeness flags, separate configuration
equality, reason and timestamps. Do not change routing/modes/node state to create
failures; public automated tests use synthetic snapshots and injected exceptions.

## Frontend mounted-control correction — review 7771127277

The panel mounts its body once. `frontend/ui.js` reconciles keyed existing nodes
against detached view descriptions, changes only differing attributes/text/data
and replaces registered handlers without accumulating listeners. Correctly placed
controls and their ancestors are never removed/reinserted on background updates.
Audit status updates patch only the audit region (progress, metrics, rows); cache
updates reconcile the current view. User navigation/device changes still select
the appropriate view/context. Table sort callbacks resolve their mounted wrapper.

Native input/textarea nodes own focus, selection ranges and scroll; details nodes
own their open state. A focused native select keeps its existing options and
uncommitted keyboard selection until native blur, when the latest option set is
reconciled. This uses the control lifecycle, not a delay, forced reopening, fake
menu or suspension of data updates. A missing selected inventory choice remains
explicitly unavailable, without silently changing the filter.

Audit and cache request schedules, terminal stale/expiry checks, rate limits,
context fencing, cancellation, admin checks and disconnect cleanup are unchanged.
There are no extra device reads. Local module inventory/build hashes include
`ui.js`; HACS/ZIP installations need no extra frontend registration or dependency.

### Owner Windows Edge acceptance (still required)

1. Install the exact-head CI ZIP as described above; reload browser resources.
   Confirm version 0.1.7-alpha, existing five sensors, identity and read-only state.
2. In each section (Overview, Routing, Tunnels, Import/export, Inspector, Backups,
   Settings), open every applicable native category/tunnel/mode/status/device
   dropdown with mouse and keyboard. Leave it open across several cache polls
   (15-second schedule), then select with arrows/Enter and mouse. Confirm the
   choice applies once, remains selected and no popup closes unexpectedly.
3. Run a bounded read-only Smart IP/domain audit. While it runs, and after completed
   or cancelled, keep category/tunnel/status menus open across several one-second
   status ticks. Confirm progress, counters and changed rows continue updating,
   without losing native selection/focus. Do not write to AtomOS.
4. Type/edit multiline CSV/Inspector text and search text with a nonempty selection;
   preserve caret/range, scroll the table/page, open resource details and a local
   backup dialog. Confirm they remain in place through status/cache ticks. Verify
   sort, filter, pagination, Inspector/Merge Preview and backup comparison still
   work after background ticks. Switch device and reconnect HA to check isolation.
5. Observe natural availability/context drift, stale and expiry states without
   changing device settings. They must still update after an audit has finished.

`tests/frontend/mounted.spec.js` exercises production cache/status handlers and
scheduled running/completed ticks, retains actual node references, uses native
keyboard/pointer interaction and checks cancellation, filters, range, scroll and
disclosures. Linux headless Chromium automation is synthetic evidence; it does
not certify Windows Edge, owner hardware or actual packet routing.

## P1a acceptance

Inventory, inspect and inspect_preview include diagnostic_snapshot. Compare
snapshot_id and read_at with audit before, batch checkpoints and after.
Fingerprints, completeness and category counts describe the scope. An equal
refresh changes observation time without proving a configuration change.
The Query baseline is a fresh coordinator publication. Older Inspector results
are marked stale on differing cache content. Use Refresh and repeat Inspector
and the audit explicitly. Historical observations remain attached to their
own baseline. If intermediate changes cannot be verified, stop provisionally.
The bounded queue holds two intermediate observations and an overflow marker.
On cancellation, timeout or drift, check stale, verification, unchecked and
per-row query timestamps. An incomplete run cannot certify matching rows.

1. Install as above. Verify the five sensors, entry, TLS, previous backup
   history, Inspector and read-only Merge Preview. Never apply changes.
2. Try 20, 21, 25, 42 and 100 synthetic lines. For 42 expect 20/20/2,
   progress and four inventory reads for the job. Check ≥1s between starts.
3. Cancel during batch two. Export JSON before starting another job.
   Check timestamps and partial observations, with the rest unchecked.
4. Refresh unchanged data. Confirm content remains comparable. Use synthetic
   fixtures for mid-run edits, failures and timeouts. Do not edit AtomOS.
5. Test disconnect, expiry, unload and restart. No automatic replay. Check
   owner isolation, existing sample ≤20 and Edge controls. Keep reports local.
