# P0 target metadata — 0.1.8-alpha

## Scope and architecture

[Issue #29](https://github.com/Thorttle88/ha-deeper-smarttunnel/issues/29),
[revision specification](specifications/v0.1.8-alpha-p0.md) and
[general specification](specifications/project-development-2026-12-17.md).
This PR fixes only scoped Inspector Merge proposals. Existing generic CSV Merge /
Exact actions retain their compatibility semantics; Route.parse stays permissive.

`api.py` timestamps the existing GET listTunnels at request start (before later
pagination); `Snapshot.tunnel_details` remains the single evidence source.
`targets.py` resolves an immutable full tuple from this observation. No new
endpoint, global geography map, exit-IP lookup or hidden refresh. Tunnel codes
are opaque and need not equal country codes. Activity counts/exit IPs neither
supply nor invalidate assignment geography. Country labels/flags use country
metadata only, never tunnel-code inference.

Required: available, error-free observation, aware timestamp, age 0..300 seconds,
not stale, unique membership and row IDs with matching catalog, selected row's
nonempty syntactically valid region/country and no unavailable-field conflict.
300s is an approved conservative local policy, not an AtomOS guarantee. Optional
metadata degradation never prevents the existing read-only sensors/inventory.
`target_metadata_{missing,stale,ambiguous,inconsistent,unsupported}` are safe
RU/EN errors. Backend enforcement is independent of frontend disabled controls.
Legacy region/country request fields are assertions if nonempty, never overrides.

`inspector.propose` replaces all assignment fields atomically for selected typed
records; unrelated records/categories and Direct rules remain unchanged. Smart IP
keeps the existing two-column representation. A same-target inconsistent tuple
is repaired in the calculation; correct tuple reapplication is idempotent.
No Apply, native add/edit/delete/import/export request or device mutation.

The WebSocket command captures one coordinator snapshot, offloads calculation,
then rejects replacement during the await (even with equal timestamps).
`provenance` identifies entry, cache source, read time and opaque snapshot ID.
`proposal_context` fingerprints typed category content/quality and assignment
metadata; unchanged refresh timestamps and active-node changes do not constitute
configuration changes. UI compares contexts and metadata expiry to label old
proposals stale. This fence is deliberately scoped to Merge Preview: a global
Inspector/Query job/snapshot redesign belongs to P1a.

## UI and wire compatibility

Inspector has one target selector; selected region/country/tunnel appear read-only.
Unavailable options explain the metadata failure. Use the existing Refresh button
to read configuration explicitly. The existing mounted DOM patcher, async context
fences, search/filters, native controls, Native Query and all other tabs remain.
No frontend business-logic geography map is introduced.

New additive inventory fields: `merge_targets`, `proposal_context`.
New additive inspect_preview fields: `target_metadata`, `proposal_context`,
`provenance`, `created`, `export_capabilities`. Existing result keys remain.
Metadata options contain no raw device/exit-IP/credential fields.

Existing CSV/JSON payload bytes, service arguments and backup schemas are unchanged.
The additive `export_capabilities` envelope describes diagnostic-only artifacts:
`kind=diagnostic`, `artifact_type=current_configuration/diagnostic_diff/backup`, `import_ready=false`, `native_lossless=false`, with three
independent blockers: native file format unverified, import semantics unverified,
native lossless representation unavailable. A correct tuple resolves none of
these import gates.

| Artifact | Meaning | Native import-ready |
| --- | --- | --- |
| Current category CSV/JSON | Current typed read, existing local format | No |
| Merge/Exact/Inspector JSON diff | Diagnostic calculation, not native operations | No |
| Full target / incremental native configuration | Not exposed by this P0 | Blocked |
| Backup v1/v2/history JSON or category CSV | Existing typed backup/export, not lossless native restore | No |

Typed Smart Domain keeps four fields; Smart IP keeps IP/tunnel. Unknown native
fields are not losslessly represented. No backup migration or false native
restoration promise. Existing backup integrity/complete flags retain their
four-category typed meaning, not atomic full AtomOS configuration.

## Installation and rollback

Use the successful PR Actions runtime artifact `deeper-smarttunnel-0.1.8-alpha`.
Inside is `deeper-smarttunnel-0.1.8-alpha-<tested-commit-sha>.zip` and SHA256SUMS.
The SHA is the actual tested checkout (PR CI may use a synthetic merge commit;
branch push CI uses the source head). Verify checksum and compare the reported
source/tree before installation. This is a test build, not a Release/tag.

Back up Home Assistant and preserve the existing 0.1.7 integration directory and
local backups. Unpack only `custom_components/deeper_smarttunnel` into the HA
configuration directory, replacing integration files; restart HA and reload the
panel/browser if cached. No config-entry deletion, password reentry or TLS reset
is required. HACS custom branch download is optional; the SHA ZIP is unambiguous.
Rollback: restore the previous integration directory and restart HA. Preserve
config entries, `.storage`, Backup v1/v2/history and operation journal/quarantine.
No new persistent format requires downgrade conversion.

## Hardware acceptance (owner, not yet performed for this P0)

1. Confirm entry, URL/TLS fingerprint, five entity/unique IDs and Recorder history
   survive upgrade; identity, journal/cooldown/quarantine and read-only gates stay.
2. Compare live listTunnels country/region with selector details. Test new domain,
   LV→US, US→LV, NL→US and same-target tuple; use actual available targets, not
   assumed geographic mapping. Preview only, no application on the device.
3. Check missing/ambiguous/expired (>300s) metadata gives a clear local error;
   explicit Refresh restores valid metadata. Existing sensors keep working.
4. Verify additions/changes show full Before→After, others and Direct preserved;
   repeated correct target gives no change. Synthetic 1053→1073 counts are a
   regression shape, never device constants.
5. Download diagnostic JSON/current CSV/backup JSON; legacy CSV round-trip and
   Backup v1/v2/history still work. No file is described as native import-ready.
6. Verify RU/EN, light/dark/mobile, native dropdown remains open across cache/audit
   updates; no hidden full read per proposal. Recheck Native Query, Inspector,
   generic Merge/Exact, exports and all five sensors.
7. Record source SHA, AtomOS version, outcome and remaining limits privately/safely
   in the PR. Do not publish owner resource sets or device IDs/exit IPs.

Known unresolved P1 defects: page/inner scroll can move during Query progress;
Inspector and Query can observe different generations after external edits.
This P0 does not claim to resolve either. Native file/duplicate/partial-failure
semantics, unknown fields, cross-firmware bounds and P0 hardware acceptance are
unverified. VERIFIED_FIRMWARES stays empty; Logs/monitoring remain deferred.
