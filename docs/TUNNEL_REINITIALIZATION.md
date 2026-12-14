# v0.1.5-alpha: one explicitly gated tunnel reinitialization

Requirements: [Issue #6 amendment](specifications/v0.1.5-alpha.md).
Default remains read-only. **No firmware is approved for mutation in this build:**
`VERIFIED_FIRMWARES` is empty. A config entry, WebSocket flag or UI checkbox cannot
bypass that policy. Future enabling requires a separately approved firmware/API
acceptance and reviewed policy update, then independent per-entry opt-in. This
implementation task does not authorize a real operation.

## Verified source contract and unknowns

Upstream research revision `0e13ea9c08257cd63b5576e713e0fcec4e5aecd0`:

- `assets__state.Bl-YjL3W.js`, SHA256
  `52d030a9725e7f593e81cddbec63501340381092594ee13c945aede7ca9987d6`:
  refresh mutation POST `/api/smartRoute/refreshTunnel`, consumer checks success
  and otherwise reason. Separately, switchNode is another POST.
- `assets__index.BEP5kNDm.js`, SHA256
  `a62285e0fc8603491b1e8350c08dbec6d8a865570487d20d0b9a135e174af331`:
  refresh caller supplies `{tunnelCode}`; switch caller also supplies `currentIp`.
- Actual implementation accepts only a boolean success plus optional string/null
  reason, rejects conflicting or unresearched envelopes. True = device acknowledged,
  false = device reported rejection; neither is a tunnel-health test.
- GET inventory/cache refresh, POST refreshTunnel and POST switchNode are distinct.
  No switchNode client, generic endpoint proxy or routing mutation is introduced.

Source evidence is not hardware evidence. Timeout/idempotency, exact firmware
response, connection disruption and exit-selection behavior remain unverified on
owner hardware. Vendor assets are not redistributed; upstream MIT research credit
and existing notices remain. Principal upstream HEADs rechecked on 2026-12-14:
eneasz `9454b57d9a044a2a9af484d38e6c60e622bdaea8`, research revision above.

## Architecture, locks and journal

`AtomOSClient.read()` delegates to `_read_under_lock()` while owning its existing
per-config-entry client lock. The same read/session recovery is reused by the operation; public
read is never recursively called while owning that lock. `_refresh_tunnel_once()`
uses one fixed POST, strict response parsing, existing DNS/TLS/no-redirect/bounds,
and **no auth recovery or retry for the POST**. A later GET may recover its session.

`ReinitializeManager` per config entry owns a manager lock, opt-in, one expiring
60-second user/entry/target challenge and a private HA Store journal. Existing
backup lock → client lock ordering remains. Operation sequence:

1. Check release-policy firmware gate, per-entry opt-in, no unresolved operation,
   cooldown and explicit confirmation/challenge bound to initiating admin.
2. Create/verify a complete retained backup through existing BackupManager.
3. Own client lock; re-read full inventory, check exact firmware, current membership,
   fresh DPN/tunnel observations, target digest and challenge expiry again.
4. Reject ZZ/LL, absent tunnel and every selected/Smart-backup/stored-Full target.
   The initial acceptance is intentionally confined to a noncritical unused target.
5. Persist and read-verify durable `pending` intent **before** the only POST.
   Apply a 15s POST bound. No mass operation, automation/service or implicit retry.
6. Read actual activeNum/activeIp from validated tunnel observations. A change or
   lack of change in IP is not success. Persist acknowledged/failed/unknown state.

Journal key: `deeper_smarttunnel.<entry_id>.reinitialize`, private HA Store version 1.
Only enabled plus at most 20 bounded records: random id, validated tunnel code,
start timestamp, state, reconciliation/post-read booleans, backup fingerprint.
No IP, URL, username, cookie, password, nonce or domain list is persisted. Readback
verifies storage; malformed original is preserved and capability fails closed.
Local 300-second cooldown is conservative product policy, not an AtomOS limit;
its duration still needs owner acceptance before hardware enabling. It persists
across restart/disable. Clock rollback extends it; no automatic action is scheduled.

| Failure point | Behavior |
| --- | --- |
| Backup or fresh prerequisites fail | No POST |
| Intent save/verification fails | No POST; journal fault blocks writes |
| Cancellation during storage | Drain executor write before releasing ownership; no false success |
| HTTP 401/403, timeout, TLS/transport/malformed reply after dispatch | Unknown; never retry POST; GET-only recovery/readback allowed |
| Cancellation during POST | Unknown persisted, lock released only after storage drain |
| Final journal save fails | Fault; on restart durable pending becomes unknown |
| HA restarts with pending | Convert to unknown and save; never replay |
| Unknown result | Block further operations, including after opt-out/restart |
| Explicit reconciliation | Fresh verified target metrics required; mark reviewed without changing unknown to success or replaying POST |

Public commands are the existing admin-only bounded panel WebSocket plus:
`tunnel_state`, `tunnel_configure(enabled, confirm)`, `tunnel_prepare(tunnel)`,
`tunnel_execute(tunnel, confirmation, confirm)`, and
`tunnel_reconcile(operation_id, confirm)`. All validate entry/runtime and admin;
no new HA service/automation target. Metadata polling uses cache and safe journal
view, no device reads. Failed optional writes do not disable ordinary sensors.

## User interface

Tunnels and Settings show policy gate, opt-in and latest operation. Once firmware
is separately approved, Settings offers per-device opt-in with explicit unchecked
consent. A tunnel action prepares a fresh challenge and opens a checkbox-confirmed
device/country/code/disruption dialog. Generic refresh is still just a read.
Poll keeps the same checked/unchecked dialog; entry/context/disconnect/reconnect
invalidates confirmation. Unknown-result review requires separate explicit consent.
No changed IP is presented as healthy/connected or restored. EN/RU localized.

## First hardware acceptance — separate owner approvals required

Do not enable or perform this plan automatically. Before the first real test:

1. Owner confirms tested HA/AtomOS versions, network topology and a maintenance
   window, local physical/admin access and an alternate unaffected access path.
2. Verify backup history readback, last complete v2 and category checksums against
   a fresh read; download one copy privately, verify original v1/v2 preservation,
   secure permissions, free storage and no unresolved journal entry. No public
   exports, IPs, credentials or HAR. Record only anonymous counts/statuses.
3. Preserve the current complete integration directory and an HA backup. Confirm
   owner can restore that directory and restart HA without deleting config entry,
   five sensors/entity IDs, TLS credentials or storage/history.
4. Read current selected, Smart backup and stored Full targets. Owner chooses a
   **different low-importance existing tunnel**, confirms affected users and exact
   code/country. Do not change mode, tunnel list, node algorithm or routing rules.
5. Present the native/source API contract, timeout/no-retry policy, unknown path,
   cooldown and limits. Obtain **separate approval for that exact native API/UI
   verification action** on the owner's firmware. Current build's policy remains
   locked; do not edit storage or inject a test fixture to bypass it.
6. After that validation, review the real sanitized response/behavior and approve
   a narrowly scoped firmware-policy change separately. Only then opt in the one
   config entry and seek approval for the concrete one-tunnel test operation.
7. Confirm a fresh target challenge, backup and disruption warning; send once.
   Record acknowledgement/error and actual validated post-read metadata privately.
   Compare availability and counts; IP change alone proves nothing.
8. On timeout/auth/connectivity ambiguity stop; no second POST. Recover only the
   read session/connectivity through owner-authorized actions; explicitly review
   unknown state with fresh target data. If data cannot be verified, keep blocked.
9. Disable opt-in after the test. Verify config/sensor IDs, four category checksums,
   backup history and normal reads. Revert integration code if needed, retaining
   the operation journal and backups. Do not erase an unknown intent to retry.

A routing backup cannot undo node reinitialization or guarantee restoration of a
previous exit IP. No automatic device rollback/restore is implemented or promised.
An unexpected mode/route change, unavailable access, auth issue or history fault
is a stop condition, not a reason for another mutation.

## Installation and limits

Install the full 0.1.5-alpha PR runtime artifact, retain config entry/storage and
backup originals, restart HA and hard-refresh browser. No re-entry of credentials
or sensor recreation. Roll back with the previous complete integration folder,
retaining storage; when returning to 0.1.5 its journal is reconciled, never replayed.
Native Windows Edge and real AtomOS operation remain owner acceptance items.
No routing writes, DPN-mode changes, reboot, restore, add/delete tunnels, switchNode,
automatic refresh or background collector. Gemini #18 remains deferred.


## PR #21 review: evidence required before any target can be confirmed

No firmware/mode profile currently establishes an **explicitly unset** encoding.
The ordinary read model keeps absent/null fields as None for compatibility; it
cannot distinguish a verified unset from missing evidence. That never authorizes
a write. Current conservative policy, including synthetic verified fixtures:

| Mode | Required protection evidence | Unset exceptions |
| --- | --- | --- |
| Smart | selected, smart_backup and full_target are explicit valid codes in the fresh tunnel inventory | None verified |
| Full | All three fields, including stored Smart backup, required | None verified |
| Disabled | All three stored fields required; they are not called active routes | None verified |

Missing/null, empty, malformed, ZZ/LL or an absent inventory member is unknown
protection, not proof the candidate is unprotected. Both prepare and the final
execute re-read reject such evidence before any intent/POST. Adding firmware to
an allowlist must not turn absent fields into unset: any future exception requires
mode-specific raw field-presence/encoding evidence, owner review and new tests.
The release firmware allowlist remains empty.

Confirmation also requires an explicit ISO country from the existing bundled
249-code dataset, without inferring country from tunnel code. The dataset loads
in the HA executor and is cached. Current target metrics must be complete: a
nonnegative integer active count (not bool), valid literal IP when count is positive,
and no unavailable fields. Explicit zero with no IP is known zero, not missing;
it is not a health guarantee. These checks also apply to readback/reconciliation.

The journal loader validates state semantics before assigning loaded opt-in/rows:
pending must have reconciled=false and post_read=false; reviewed unknown requires
post_read=true; acknowledged/failed require post_read=true and reconciled=false.
An inconsistent original remains untouched; fault disables writes even when the
file's enabled flag is true. Legitimate pending still becomes unknown without replay,
and legitimate reviewed unknown retains its unknown label. Schema version and
valid existing snapshots/services stay compatible.

## Identity / alias gate before firmware enabling

Client lock, manager lock, journal, cooldown, opt-in and challenges are scoped to
**one config entry**, not to a proven physical-device identity. Config Flow's unique
ID is the normalized URL. A hostname and a management address may point to the
same router while creating independent entries/clients; different HA installations
are independent too. There is no cross-entry/instance physical-wide serialization
or deduplication in this build. DNS address or certificate equality alone is not
verified identity proof; no device-ID endpoint/schema is invented.

Therefore the AGENTS physical-device safety requirement for aliases remains an
additional unresolved **enabling gate**, not permission to operate aliases as two
devices. Before any future firmware approval/opt-in, privately inventory entry URL
aliases and verify an enforceable canonical identity/cross-entry lock+cooldown
policy (or an enforceable one-entry-per-physical-device restriction). Test alias,
reload/restart and multiple-HA behavior first. Firmware API evidence alone is not
sufficient for physical-device-wide safety. No alias claim is made by today's
synthetic per-entry concurrency tests; all real writes remain release-policy blocked.
