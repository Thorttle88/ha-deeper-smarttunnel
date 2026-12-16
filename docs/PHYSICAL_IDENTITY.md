# Physical identity safety — Issue #22 / 0.1.6-alpha

Scope amendment: [owner comment](https://github.com/Thorttle88/ha-deeper-smarttunnel/issues/22#issuecomment-7706416733).
Only read-only identity and alias/journal safety. **No hardware monitoring**, CPU,
RAM, temperature, sessions, traffic graphs or new entities. Inspector #23 remains
independent and higher priority. No device mutations authorized or performed.

## Evidence and two explicit reads

Owner observed AtomOS 2.0.7.h2: authenticated GET `/api/admin/getDeviceId` →
`{deviceId: string}` and GET `/api/system-info/hardware-info` → object including
`deviceId`, `SN`, CPU/memory/temperature fields. The two full deviceId values agreed
on **one device in one session**. No raw owner captures/values are in the repository.
This does not establish ID persistence across aliases, reboot/reset/firmware.

The existing isolated secure client makes exactly those two GETs, serializing
with its normal client lock; same TLS/RSA/cookie/DNS and redirect policy. JSON and
business-error checks remain; IDs must be visible nonempty strings ≤256 UTF-8
bytes, objects ≤32 fields, both full values exactly equal, case-sensitive. No
substring parsing, trim/case normalization, SN/URL/IP/certificate fallback.
Hardware-info telemetry is ignored. Hashing occurs in an executor; raw IDs/SN
never reach models, config entries, panel, diagnostics, journal or logs.

`sha256("deeper_smarttunnel:physical-identity:v1\0" + full_deviceId)` is a private
linkable identifier, **not anonymization** or authentication of a device. Strict
TLS/fingerprint remains necessary. The fingerprint is never public/frontend data.
Optional endpoint failure/schema mismatch preserves ordinary routing reads and
reports identity unknown/unavailable; it cannot grant write eligibility.

Identity is observed at initial setup, reload/reconfigure and the existing
five-minute coordinator read, without browser/device polling or interval changes.
Read failures mark the last identity observation stale. Future gated preparation
and dispatch require fresh identity under the same client lock as the final
snapshot read. Session recovery is bounded; a rejected retry cannot re-login
indefinitely. No new mutation endpoint or service is introduced.

## Private bindings, aliases and journal model

HA-private Store `deeper_smarttunnel.physical_bindings` v1 contains at most 1000
entry IDs and `{digest, claims, quarantine}` bindings. No raw hardware identifier or serial
number. First verified identity binds an entry only if its old per-entry journal
is absent or has an explicitly empty records list. Nonempty/unknown/corrupt legacy
journals are quarantined as `legacy_unbound`; their bytes and cooldown are retained,
not guessed/migrated/merged. Old pending operations are never replayed. Pending
becomes unknown on ordinary restart only when physical binding is already known.

Up to eight observed identity claims are retained per entry for conservative alias detection, including replacement collisions; the original binding remains unchanged.
Identity drift latches `identity_changed`; the original binding is never replaced,
even if a later observation returns the old ID. Duplicate hashes across persisted
bindings/config entries quarantine **all affected entries**, including existing
aliases. Bindings survive unload/removal/restart: deleting/recreating an entry
must not reset an old cooldown or erase ambiguous operations. Read-only aliases
remain usable. Resolving quarantines requires a separately reviewed owner plan
from preserved bindings/journals; there is no automatic merge or reset control.

One hass-scoped registry lock serializes initial binding, config-flow reservations
and persistent verification. Flow reservations bridge concurrent setup until a
new config entry's private binding is visible. Reconfigure to another URL requires
a verified match, preserves config entry/unique_id, entities/history/TLS/credentials
and the original per-entry journal. URL remains a stable historical unique_id;
the configured connection URL may change only after identity proof. Unknown
identity cannot authorize an address change. New same-device flows are refused. Existing quarantined entries may renew credentials
at the same origin without removing quarantine or adopting a new binding. A legacy
entry may reconfigure to a proven alias using its existing private registry binding;
a new observation alone cannot authorize an unknown old owner/address change.

Lock order: per-entry operation → backup (drains/releases) → client → registry.
Registry operations never acquire client/operation/backup locks or perform network
calls. Storage uses atomic HA Store writes plus independent readback verification;
cancellation drains before releasing registry ownership. Invalid registry or failed
write/verification blocks writes and preserves originals; no corruption recovery
silently replaces the file. All filesystem work uses HA asynchronous storage.

**There is no cross-HA lock.** The immutable current policy returns
`identity_one_controller_unverified` even for a unique verified binding. An
independently enforceable one-controller policy or verified device arbitration
and stability testing are prerequisites for any later enabling. In addition,
`VERIFIED_FIRMWARES` remains empty and opt-in defaults off. Neither setting a
firmware string nor passing synthetic tests enables production mutations.

## Panel and privacy

Settings shows status, observation time, stale indicator, alias/replacement/legacy
explanation and the controller gate in RU/EN. No ID, digest, SN or telemetry. Native
HA diagnostics includes only this safe status. Existing admin checks/privacy
filters and five sensor IDs, CSV/actions and backup formats are unchanged.
HA config entries/private storage are not an encrypted vault; protect HA backups
and local storage. Do not publish binding files, real API captures or screenshots.

## Installation / migration / rollback

Use this PR's CI runtime ZIP (not a release): replace `custom_components/deeper_smarttunnel`
in HA config, restart and refresh the panel. No password re-entry, entity migration,
backup rewrite or routing change is needed. Original journal/history files stay
where they were. Unknown older firmware remains usable read-only.

Rollback: restore the previous approved integration ZIP, restart, keep **all**
private binding and journal/history files. An older version cannot enforce the new
identity gate; keep firmware allowlist empty and operations disabled. Do not delete
files to clear a quarantine/cooldown; resolve ambiguous ownership with the owner.

## Private hardware acceptance (not executed in Cloud)

1. Preserve HA config/history/old journal privately. Confirm empty firmware gate,
   five sensors, four routing lists and CSV/backup before and after upgrade.
2. Owner authenticates natively; read the two endpoints in the current approved
   origin. Compare full IDs locally; publish only equality/status/firmware.
3. If a second authenticated alias is already available under valid TLS, compare
   repeated reads; do not expose management publicly, weaken TLS or change DNS.
   If unavailable, record that limitation. A matching observation is not reboot
   stability proof. Verify duplicate aliases remain read-only without merging.
4. Reconfigure an alias only with same-identity proof; verify entity IDs/history,
   config entry/TLS/credentials and journal bytes/cooldown preserved.
5. During a separately owner-planned normal restart, repeat identity observations.
   No automatic restart/reset/firmware update is authorized. Reset stability is
   unverified; device replacement must stay quarantined, not auto-adopted.
6. Verify optional endpoint outage leaves routing/sensors available, identity stale,
   RU/EN settings and private diagnostics contain no raw IDs/SN/hash/telemetry.
7. Check pending/unknown legacy journal is preserved, no POST, no replay. Hardware
   mutation acceptance remains a separate task with explicit approval.
