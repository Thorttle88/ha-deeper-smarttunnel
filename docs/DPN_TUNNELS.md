# Read-only DPN and tunnel observations (#6)

GET `/api/smartRoute/getDpnMode`: raw enum `smart`, `full`, `disabled`;
`tunnelCode` current selection; `smartTunnel` stored Smart backup and `fullTunnel`
stored Full Route target when returned. Missing fields are unknown. Disabled DPN
is not equivalent to Direct Domain/IP rules, and stored targets need not be active.
The DPN-only `ZZ` sentinel is shown raw; it is not translated into routing/App rules.

GET `/api/smartRoute/nodeLbMode`: `none` = Regular (not DPN disabled), `random`,
`domain`, `rr`. Unknown enums fail the observation without guessing a mode.

Existing GET `listTunnels` is reused once. Additional typed fields: explicit region,
country, integer `activeNum >= 0` and singular validated `activeIp`. Missing is null,
not zero. Active IP count is independent from counts/shares of domain/IP rules and
is not evidence of healthy exits, latency, throughput or node reachability. No
unobserved node-list fields or geolocation lookups are invented.

`Snapshot.tunnels` and backup v1/v2 payloads retain their old contracts. Operational
observations are separate immutable optional fields and are not part of backup
completeness. Each observation has independent status/error/time/stale state;
a failed optional read retains earlier values explicitly stale. Firmware and routing
stay on the existing coordinator/cache. Frontend cache polling/filtering performs
no device reads; manual Refresh reads, never reinitializes. Direct API callers keep
the old default; HA explicitly enables operational reads, adding exactly two GETs.
Authentication, DNS and TLS failures still fail closed through the existing client.

## Reinitialize source contract — gated in v0.1.5-alpha

Source evidence only: POST `/api/smartRoute/refreshTunnel` with JSON
`{"tunnelCode":"<validated selected code>"}`. Vendor mutation handler inspects
`success`; exact device-side timeout/idempotency and all failure semantics are not
hardware confirmed. It differs from POST switchNode with `currentIp` and from GET
reads. No mutation method, endpoint proxy or inactive button is exposed.

Before enabling: obtain separate owner approval for API contract and hardware test;
admin-only UI confirmation naming device/tunnel and connection-disruption risk;
validate current membership, acquire the same device operation lock, read state,
record operation intent, enforce a per-device/per-tunnel cooldown (duration to be
approved from hardware observations), make one bounded request, never retry an
ambiguous POST timeout automatically, then re-read/verify actual tunnel state.
Unchanged activeIp alone cannot prove failure or success; partial/ambiguous results
must remain diagnostic and block automatic repetition. No promise of atomicity,
non-disruption, fixed node count or rollback. Global DPN, Kill Switch, tunnel
membership and routing rules remain unchanged by this integration.

Owner decision requested in Issue #6: approve further contract/hardware research or
keep reinitialize deferred. Assignment to implement read-only views is not write
approval; no decision is needed to install/review this read-only PR.

## Hardware acceptance

On owner AtomOS 2.0.7.h2 compare modes/targets/node selection, region/country/code,
actual activeNum/activeIp against the native DPN pages. Privately verify missing,
zero and unavailable distinctions; compare independent rule counts/shares; verify
manual read vs cache polling, reconnect, multiple devices, existing sensors/services/
CSV/backup integrity and prior regression scenarios. Do not induce mutation for
acceptance or publish actual device/IP/configuration lists. Synthetic captures
exercise UI only and do not certify hardware compatibility.

## PR #11 review correction

Vendor `assets__state.eF2SevIn.js` / `assets__state.Bl-YjL3W.js`
getDpnMode/nodeLbMode consumers and upstream sample objects establish the raw
mode keys/enums; `assets__index.BEP5kNDm.js` consumes activeNum/activeIp in the
listTunnels table. These are source/fixture evidence, not universal firmware
schemas. activeIp may be missing or another type: only a valid singular literal
string is supported; other nonempty representations are not guessed or coerced.

Each TunnelInfo now has `unavailable_fields` (safe model field names only).
Malformed optional region/country/count/IP clears only that field and marks it
unavailable; missing/empty fields remain unknown. Valid activeNum (including 0)
and other rows survive. The overall details observation means the structural
list/code inventory was parsed, not that every optional field is available.
No old value is substituted as current after malformed field input. Structural
failure still uses the existing explicitly stale observation fallback.

DnsError now propagates from firmware, category and operational reads, like
unsafe DNS destination and TLS/auth failures. An ordinary optional endpoint
failure remains isolated; failure to resolve the device invalidates the read.
Regression tests cover mixed valid/missing/malformed values, list/dict activeIp,
and DNS failure at each optional read boundary. Backup formats are unchanged.

The executor/UI is now implemented but firmware policy and per-entry defaults block writes. The current authoritative implementation/acceptance contract is [TUNNEL_REINITIALIZATION.md](TUNNEL_REINITIALIZATION.md); earlier source-only descriptions above remain historical evidence, not permission to operate.
