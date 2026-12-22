# AtomOS API inventory — v0.1.2-alpha

The [root API contract](../ATOMOS_API.md) retains earlier owner evidence, authentication,
TLS and security details. This inventory adds an audit of **152 discovered paths / 165
method operations** from [lReDragol's pinned research](https://github.com/lReDragol/deeper-router-api-research/tree/0e13ea9c08257cd63b5576e713e0fcec4e5aecd0).
Facts adapted from MIT research © 2026 lReDragol; see [research and licensing](UPSTREAM_RESEARCH.md).
No vendor assets, device fixtures or real configuration values are included.

## Evidence levels

- **DOC** — found in documentation (function semantics, not necessarily an API).
- **SRC** — found in third-party source/catalog.
- **JS** — found in AtomOS JavaScript; call site is not hardware verification.
- **TEST** — our automated synthetic parser/transport tests; not hardware verification.
- **HW-owner** — earlier owner diagnostic/device evidence, with limitations in root API notes.
- **HW-upstream** — upstream claims an authenticated probe; independently unverified here.

No new hardware tests were performed. Firmware in the catalog is its research context
(h2/h3), **not a supported-version declaration**. There is no proven minimum-version
map. Runtime reads the known `softwareVersion` string, when available, and probes
list schemas independently on every poll; missing/unknown version does not imply
supported or unsupported. Failed reads are `unavailable`, unattempted sections
`unknown`; a future proven unsupported-version contract may use `unsupported`.

## Implemented reads

| Category | GET endpoint | Required row fields | Evidence | Hardware limitation |
| --- | --- | --- | --- | --- |
| Smart Domain | `/api/smartRoute/getRoutingWhitelist/domain` | `domainName`, `regionCode`, `countryCode`, `tunnelCode`: strings | JS, TEST, HW-owner | Earlier 1053-row script evidence; interception caveat retained |
| Direct Domain | `/api/smartRoute/getRoutingBlacklist/domain` | `domainName`: string | DOC semantics, JS, TEST | Owner confirmed empty list on AtomOS 2.0.7.h2; nonempty untested |
| Smart IP | `/api/smartRoute/getRoutingWhitelist/ip` | `ip`, `tunnelCode`: strings | DOC semantics, JS, TEST | Owner confirmed nine literal IP rows on AtomOS 2.0.7.h2 |
| Direct IP | `/api/smartRoute/getRoutingBlacklist/ip` | `ip`: string | DOC semantics, JS, TEST | Owner confirmed empty list on AtomOS 2.0.7.h2; nonempty untested |

All send integer `pageNo` starting at 1 and `pageSize=100`. The vendor consumers
require `{list: array, total: integer}`; optional pagination echoes are checked,
unknown status/error formats fail closed. Read through an empty sentinel page;
reject changing/boolean/negative/oversized totals, repeated keys/pages, early end,
missing fields, more than 100 rows/page, over 100000 records or unbounded paging.
A stable count does not prove a transactionally consistent snapshot if the device UI
changes rules concurrently. No stronger snapshot guarantee was found.

Direct is **not** a tunnel code or DNS blocking policy. Direct models contain no
tunnel. IP parsing accepts literal IPv4/IPv6 only; CIDR/ranges/zones fail closed
until actual firmware evidence establishes their representation. No route precedence
is assumed. Additional row fields are ignored after error checks, never exposed in
HA diagnostics/Recorder. `GET /api/system-info/software-info` optionally reads a
bounded version-like `softwareVersion` string; other hardware/software data is discarded.
A failure to read version does not fabricate a firmware version or block valid lists.

Startup consumes the initial verified inventory once: one login POST, complete
Smart Domain pages, tunnel GET, firmware GET, complete pages for each new list.
Only the authentication POST is allowed by this implementation. Legacy direct
Python callers may retain the Smart-only transport via `expanded_inventory=False`;
HA entry setup enables expanded inventory. Session recovery remains serialized.

## Local CSV / preview / export

`deeper_smarttunnel.preview` defaults to `category: smart_domain`, `mode: merge`.
The optional category selects one list; Exact never plans deletions in another list.
Unavailable/unknown sections reject preview/export; empty Exact input is rejected.
`deeper_smarttunnel.export` is an admin-only response action returning local CSV.
It does not invoke AtomOS export endpoints. UTF-8/BOM input, LF/CRLF, no header:

| Category | Columns | Compatibility |
| --- | --- | --- |
| smart_domain | domainName,regionCode,countryCode,tunnelCode | Existing four-column contract unchanged |
| direct_domain | domainName | Local project interchange, native export unverified |
| smart_ip | ip,tunnelCode | Local project interchange, native export unverified |
| direct_ip | ip | Local project interchange, native export unverified |

Structured CSV errors carry physical line number and safe reason code; HA translates
the reason into English/Russian. No rejected row contents enter errors/logs.
Native import/export call sites exist but file schemas remain unknown: see research.
No device mutations or restoration are implemented.

## Backup format 2

HA storage uses a separate `deeper_smarttunnel.<entry_id>.backup_v2` key/version 2.
The prior `.backup` file (storage version 1 / payload format 1) remains intact.
Payload format 2 stores an operation ID, four category records/status/checksum
objects, tunnels, overall SHA256 fingerprint and explicit `complete` boolean.
Only validated available sections carry records/checksums. Unknown/unavailable
sections have no fabricated empty inventory and force `complete: false`.
The overall fingerprint covers category names, statuses, records/checksums, tunnels and optional firmware metadata;
it is a change/integrity checksum, not a signature or encryption. Local backup files
contain private network configuration and must never be published.

Before the first backup operation, a legacy file is decoded/validated, copied to v2,
then read back and checked under the same per-device backup lock. The old file is
never deleted. Corrupt existing v2 fails closed instead of silently falling back to v1.
A new operation ID plus fresh readback prevents reporting a stale identical file as
a successful save. Cancellation/unload drains disk operations. `complete` means the
four routing lists and tunnel inventory were read, **not all AtomOS functionality**.
No restore or automatic apply is provided.

## Full discovered surface (research only)

Parameters below are extracted key names, not authoritative type/requiredness
contracts. `params` is the HTTP client's query wrapper, not a literal query key.
For unimplemented operations, response information is only upstream probe shape:
missing schema is written **unknown**. A probe status is not a success contract.
All rows are SRC/JS discoveries according to the upstream extraction; their source
column names the archived vendor bundle. H2/H3 denotes research context, with
explicit h3 additions in source snapshots. **Only the implemented reads above are
covered by this integration's tests.** Every other operation remains research-only,
including GETs that can have side effects. Do not invoke this table as a scanner.

| Method | Endpoint | Extracted parameter/body keys | Response evidence | Source bundle | Firmware context / status | Limitation |
| --- | --- | --- | --- | --- | --- | --- |
| POST | `/api/accessControl/delete` | macList | unknown | assets__actions.CDXTKKH4.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/accessControl/list` | none extracted | HTTP 200; dict; keys: online, offline | assets__actions.CDXTKKH4.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| POST | `/api/accessControl/setOne` | bwLimit, bypass, regionCode, remark, routeMode | unknown | assets__actions.CDXTKKH4.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/accessControl/switch` | none extracted | HTTP 200; dict; keys: value | assets__actions.CDXTKKH4.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| POST | `/api/accessControl/switch` | value | unknown | assets__actions.CDXTKKH4.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/admin/changePassword` | none extracted | unknown | assets__index.BsQdlffd.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/admin/connect` | none extracted | unknown | assets__index.SMSNCy-w.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/admin/consent` | privacyPolicy, termsOfUse | unknown | assets__index.Cn0M_pb9.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/admin/deeperLog` | level, message | unknown | assets__index.j1L27DJZ.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/admin/downloadLog` | none extracted | unknown | assets__index.SMSNCy-w.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/admin/getDeviceId` | none extracted | HTTP 200; dict; keys: deviceId | assets__actions.BcRzSJ0R.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/admin/getMyCountry` | none extracted | HTTP 200; dict; keys: myCountry | assets__actions.BcRzSJ0R.js, assets__state.DWtk4kGo.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/admin/language` | none extracted | unknown | assets__language.BP3LqOTW.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/admin/language` | val | unknown | assets__language.BP3LqOTW.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/admin/logOut` | none extracted | unknown | assets__Layout.corvXxLa.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/admin/login` | password, username | unknown | assets__index.j1L27DJZ.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/admin/reboot` | none extracted | unknown | assets__index.CljWzoTA.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/admin/remoteWeb` | none extracted | HTTP 200; dict; keys: running | assets__index.SMSNCy-w.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| POST | `/api/admin/remoteWeb/start` | none extracted | unknown | assets__index.SMSNCy-w.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/admin/remoteWeb/stop` | none extracted | unknown | assets__index.SMSNCy-w.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/admin/reset` | none extracted | unknown | assets__index.ddX4Lx1L.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/admin/validateToken` | none extracted | unknown | assets__actions.BcRzSJ0R.js, assets__index.gHG1NCGy.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/appRelocator/addApp` | none extracted | unknown | assets__state.BMZevs80.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/appRelocator/apps` | none extracted | HTTP 200; list; keys:  | assets__state.BMZevs80.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/appRelocator/appsData` | none extracted | HTTP 200; dict; keys: apps, categories, meta | assets__state.D40PYnix.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| POST | `/api/appRelocator/delApp` | appName | unknown | assets__state.BMZevs80.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/autoReboot/config` | none extracted | HTTP 200; dict; keys: on, freq, day, hour, minute | assets__index.CljWzoTA.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| POST | `/api/autoReboot/config` | none extracted | unknown | assets__index.CljWzoTA.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/betanet/getBalanceAndCredit` | none extracted | HTTP 403; dict; keys: walletLocked | assets__index.C09gRyaU.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/betanet/getBalanceHistory` | none extracted | HTTP 403; dict; keys: walletLocked | assets__index.C09gRyaU.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/betanet/getOnChainStatus` | none extracted | HTTP 403; dict; keys: walletLocked | assets__index.C09gRyaU.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/betanet/getTransactionList` | params | HTTP 403; dict; keys: walletLocked | assets__index.DOE0vzot.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/betanet/getTransactionSum` | params, position | HTTP 403; dict; keys: walletLocked | assets__index.9KobG3oN.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/betanet/redeemCredit` | none extracted | unknown | assets__index.DnlURU1K.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/betanet/setCreditLevel` | none extracted | unknown | assets__index.DnlURU1K.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/betanet/transfer` | none extracted | unknown | assets__index.DnlURU1K.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/betanet/walletData` | none extracted | HTTP 403; dict; keys: walletLocked | assets__index.DnlURU1K.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/captivePortal/start` | none extracted | unknown | assets__index.XH0bwsDk.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/captivePortal/status` | none extracted | HTTP 200; dict; keys: country | assets__index.XH0bwsDk.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/dailyTraffic/getHistory/{window}` | none extracted | HTTP 200; dict; keys: history, success | assets__index.BJM-ozb-.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/dynamic-data` | none extracted | HTTP 200; dict; keys: upLoadData, downLoadData, xData | assets__index.Dr-ktp7K.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/info` | none extracted | HTTP 200; list; keys:  | assets__index.Dr-ktp7K.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/inform` | none extracted | HTTP 200; dict; keys: app, rgn, dns, https | assets__index.Dr-ktp7K.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/liquid` | none extracted | HTTP 200; dict; keys: scale | assets__index.Bagt5HqK.js, assets__index.Dr-ktp7K.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/microPayment/getDailyTraffic` | none extracted | HTTP 200; dict; keys: success, consumed, shared | assets__index.C09gRyaU.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/notifications` | none extracted | unknown | assets__index.DWWaWrVa.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/rustdesk/config` | none extracted | HTTP 200; dict; keys: on, forced, port, pubKey, vpnSupport | assets__index.MnKnF552.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| POST | `/api/rustdesk/forced` | none extracted | unknown | assets__index.MnKnF552.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/rustdesk/hbbrLog` | none extracted | HTTP 200; list; keys:  | assets__index.BGtX8-ae.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| DELETE | `/api/rustdesk/keys` | none extracted | unknown | assets__index.MnKnF552.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/rustdesk/port` | none extracted | unknown | assets__index.MnKnF552.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/rustdesk/switch` | none extracted | unknown | assets__index.MnKnF552.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/rustdesk/version` | none extracted | HTTP 200; dict; keys: hbbr, hbbs | assets__index.BGtX8-ae.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/rustdesk/vpnConfig` | none extracted | HTTP 200; dict; keys: on | assets__index.MnKnF552.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| POST | `/api/rustdesk/vpnSwitch` | none extracted | unknown | assets__index.MnKnF552.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/security/addToBlacklist` | domainName | unknown | assets__index.CrxL-7Kd.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/security/addToWhitelist` | domainName | unknown | assets__index.CrxL-7Kd.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/security/blockedCounts` | none extracted | HTTP 200; dict; keys: ads, tracker, malicious, porn, social, game, black, total | assets__index.Dr-ktp7K.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| POST | `/api/security/clearBlacklist` | password | unknown | assets__index.CrxL-7Kd.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/security/clearWhitelist` | password | unknown | assets__index.CrxL-7Kd.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/security/deleteFromBlacklist` | none extracted | unknown | assets__index.CrxL-7Kd.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/security/deleteFromWhitelist` | none extracted | unknown | assets__index.CrxL-7Kd.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/security/exportBlacklist` | none extracted | unknown | assets__index.CrxL-7Kd.js | h2/h3 context; SRC/JS | Not invoked; native file format unknown |
| POST | `/api/security/exportWhitelist` | none extracted | unknown | assets__index.CrxL-7Kd.js | h2/h3 context; SRC/JS | Not invoked; native file format unknown |
| GET | `/api/security/getFilterBlacklist` | pageNo, pageSize | unknown | assets__index.CrxL-7Kd.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/security/getFilterWhitelist` | pageNo, pageSize | unknown | assets__index.CrxL-7Kd.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/security/getUrlFilterData` | none extracted | HTTP 200; dict; keys: timeline, totalSeries, blockedSeries, queries, categoryStates, shortInterval | assets__index.BWB2vwqs.js, assets__index.Dr-ktp7K.js, assets__index.WXnVqVp2.js, assets__state.CCN6UJfP.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| POST | `/api/security/importBlacklist` | listFile | unknown | assets__index.CrxL-7Kd.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/security/importWhitelist` | listFile | unknown | assets__index.CrxL-7Kd.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/security/setCategoryStates` | none extracted | unknown | assets__index.BWB2vwqs.js, assets__index.WXnVqVp2.js, assets__state.CCN6UJfP.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/security/settings/udpServer` | none extracted | HTTP 200; dict; keys: enabled | assets__index.DccU__We.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| POST | `/api/security/settings/udpServer` | enabled | unknown | assets__index.DccU__We.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/security/wanIpAccess` | none extracted | HTTP 200; dict; keys: val | assets__state.DWtk4kGo.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| POST | `/api/security/wanIpAccess` | none extracted | unknown | assets__state.DWtk4kGo.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| DELETE | `/api/sharing/blacklist` | data | unknown | assets__index.CbvcFa62.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/sharing/blacklist` | pageNo, pageSize, params | HTTP 400; unknown; keys:  | assets__index.CbvcFa62.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/sharing/blacklist` | domain | unknown | assets__index.CbvcFa62.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/sharing/clearBlacklist` | none extracted | unknown | assets__index.CbvcFa62.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/sharing/getSharingConfig` | none extracted | HTTP 200; dict; keys: success, sharingEnabled, btEnabled, smtpEnabled, maxBandwidth, dnsBlacklistForSharing | assets__actions.CC343xZA.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/sharing/getTrafficLimit` | none extracted | HTTP 200; dict; keys: limit, monthly | assets__index.3PvT7rsi.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| POST | `/api/sharing/setBandwidthLimit` | number | unknown | assets__index.3PvT7rsi.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/sharing/setBtSharing` | btEnabled | unknown | assets__index.3PvT7rsi.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/sharing/setDnsBlacklistForSharing` | dnsBlacklistForSharing | unknown | assets__index.CbvcFa62.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/sharing/setSharingState` | none extracted | unknown | assets__index.3PvT7rsi.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/sharing/setSmtpSharing` | smtpEnabled | unknown | assets__index.3PvT7rsi.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/sharing/setTrafficLimit` | number, unit | unknown | assets__index.3PvT7rsi.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/sharingSecurity/getList/1000` | none extracted | HTTP 200; list; keys:  | assets__index.DqIyz8Vy.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/sharingSecurity/getList/{start}/{end}/{pageSize}/{offset}/{keyword}` | none extracted | unknown | assets__index.DqIyz8Vy.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/sharingSecurity/getMode` | none extracted | HTTP 200; dict; keys: mode | assets__index.DqIyz8Vy.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/sharingSecurity/getTotal/{start}/{end}/{keyword}` | none extracted | unknown | assets__index.DqIyz8Vy.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/smartRoute/addToBlacklist/domain` | none extracted | unknown | assets__index.BhYV-5Mr.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/smartRoute/addToBlacklist/ip` | none extracted | unknown | assets__index.B0IPt6Tx.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/smartRoute/addToWhitelist/domain` | none extracted | unknown | assets__index.BhYV-5Mr.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/smartRoute/addToWhitelist/ip` | none extracted | unknown | assets__index.B0IPt6Tx.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/smartRoute/addTunnel` | none extracted | unknown | assets__state.Bl-YjL3W.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/smartRoute/deleteFromBlacklist/domain` | none extracted | unknown | assets__index.BhYV-5Mr.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/smartRoute/deleteFromBlacklist/ip` | none extracted | unknown | assets__index.B0IPt6Tx.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/smartRoute/deleteFromWhitelist/domain` | none extracted | unknown | assets__index.BhYV-5Mr.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/smartRoute/deleteFromWhitelist/ip` | none extracted | unknown | assets__index.B0IPt6Tx.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/smartRoute/deleteTunnels` | none extracted | unknown | assets__state.Bl-YjL3W.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/smartRoute/editWhiteEntry/domain` | none extracted | unknown | assets__index.BhYV-5Mr.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/smartRoute/editWhiteEntry/ip` | none extracted | unknown | assets__index.B0IPt6Tx.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/smartRoute/exportDirect/domain` | none extracted | unknown | assets__index.BhYV-5Mr.js | h2/h3 context; SRC/JS | Not invoked; native file format unknown |
| POST | `/api/smartRoute/exportDirect/ip` | none extracted | unknown | assets__index.B0IPt6Tx.js | h2/h3 context; SRC/JS | Not invoked; native file format unknown |
| POST | `/api/smartRoute/exportSmart/domain` | none extracted | unknown | assets__index.BhYV-5Mr.js | h2/h3 context; SRC/JS | Not invoked; native file format unknown |
| POST | `/api/smartRoute/exportSmart/ip` | none extracted | unknown | assets__index.B0IPt6Tx.js | h2/h3 context; SRC/JS | Not invoked; native file format unknown |
| GET | `/api/smartRoute/getDpnMode` | none extracted | HTTP 200; dict; keys: dpnMode, tunnelCode, killSwitch, smartTunnel, fullTunnel | assets__state.eF2SevIn.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/smartRoute/getRoutingBlacklist/domain` | pageNo, pageSize, params | HTTP 400; dict; keys: paramError | assets__index.BhYV-5Mr.js | h2/h3 context; SRC/JS | Implemented strict candidate; upstream 400 without page parameters; TEST |
| GET | `/api/smartRoute/getRoutingBlacklist/ip` | pageNo, pageSize, params | HTTP 400; dict; keys: paramError | assets__index.B0IPt6Tx.js | h2/h3 context; SRC/JS | Implemented strict candidate; upstream 400 without page parameters; TEST |
| GET | `/api/smartRoute/getRoutingWhitelist/domain` | pageNo, pageSize, params | HTTP 400; dict; keys: paramError | assets__index.BhYV-5Mr.js | h2/h3 context; SRC/JS | Implemented strict candidate; upstream 400 without page parameters; TEST |
| GET | `/api/smartRoute/getRoutingWhitelist/ip` | pageNo, pageSize, params | HTTP 400; dict; keys: paramError | assets__index.B0IPt6Tx.js | h2/h3 context; SRC/JS | Implemented strict candidate; upstream 400 without page parameters; TEST |
| POST | `/api/smartRoute/importDirect/domain` | none extracted | unknown | assets__index.BhYV-5Mr.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/smartRoute/importDirect/ip` | none extracted | unknown | assets__index.B0IPt6Tx.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/smartRoute/importSmart/domain` | none extracted | unknown | assets__index.BhYV-5Mr.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/smartRoute/importSmart/ip` | none extracted | unknown | assets__index.B0IPt6Tx.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/smartRoute/listTunnelOptions` | none extracted | HTTP 200; list; keys:  | assets__actions.BGOOFw72.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/smartRoute/listTunnels` | none extracted | HTTP 200; list; keys:  | assets__state.CSlyoAGu.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/smartRoute/nodeLbMode` | none extracted | HTTP 200; dict; keys: mode | assets__state.Bl-YjL3W.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| POST | `/api/smartRoute/nodeLbMode` | none extracted | unknown | assets__state.Bl-YjL3W.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/smartRoute/refreshTunnel` | none extracted | unknown | assets__state.Bl-YjL3W.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/smartRoute/setDpnMode` | none extracted | unknown | assets__state.eF2SevIn.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/smartRoute/switchNode` | none extracted | unknown | assets__state.Bl-YjL3W.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/speedometer` | none extracted | HTTP 200; dict; keys: guage | assets__index.Bagt5HqK.js, assets__index.Dr-ktp7K.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/system-info/device-name` | none extracted | HTTP 200; dict; keys: deviceName, target | assets__actions.DP06Ifij.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/system-info/get-autoupdate` | none extracted | HTTP 200; dict; keys: autoUpdate | assets__index.Bagt5HqK.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/system-info/get-latestversion` | none extracted | HTTP 200; dict; keys: latestVersion, currentVersion | assets__index.Bagt5HqK.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/system-info/hardware-info` | none extracted | HTTP 200; dict; keys: SN, deviceId, cpuCount, cpuModel, totalMem, tempInCelsius | assets__index.Bagt5HqK.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/system-info/network-address` | none extracted | HTTP 200; dict; keys: ip, pubIp, routerMac, gatewayMac | assets__index.Bagt5HqK.js, assets__index.MnKnF552.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/system-info/session-info` | none extracted | HTTP 200; dict; keys: maxSessionNum, currSessionNum, tcpSessionNum, udpSessionNum, icmpSessionNum, tunnelSessionNum | assets__index.Bagt5HqK.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/system-info/set-autoupdate` | params | HTTP 200; dict; keys: code, desc | assets__index.Bagt5HqK.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/system-info/software-info` | none extracted | HTTP 200; dict; keys: softwareVersion, appSigVersion, builtinRuleVersion, urlSigVersion | assets__index.Bagt5HqK.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/system-info/update-latestversion` | none extracted | HTTP 200; dict; keys: success, reason | assets__index.Bagt5HqK.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/system-info/usage` | none extracted | HTTP 200; dict; keys: xData, cpuUsageData, memUsageData | assets__index.Bagt5HqK.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/tproxy/adsFilter` | none extracted | HTTP 200; dict; keys: success, enable | assets__actions.BSDc0uML.js, assets__index.C07NpMhh.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| POST | `/api/tproxy/adsFilter` | none extracted | unknown | assets__actions.BSDc0uML.js, assets__index.C07NpMhh.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/tproxy/rootCaCert` | none extracted | unknown | assets__actions.BcRzSJ0R.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/tproxy/rule` | none extracted | HTTP 200; dict; keys: success, list | assets__index.C07NpMhh.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| POST | `/api/tproxy/rule` | none extracted | unknown | assets__index.C07NpMhh.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/tproxy/sslBypass` | none extracted | HTTP 200; dict; keys: success, enable | assets__actions.BSDc0uML.js, assets__index.C07NpMhh.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| POST | `/api/tproxy/sslBypass` | none extracted | unknown | assets__actions.BSDc0uML.js, assets__index.C07NpMhh.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/traffic/routedInfo` | none extracted | HTTP 200; dict; keys: count, traffic | assets__index.Dr-ktp7K.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/traffic/savedTraffic` | none extracted | HTTP 200; dict; keys: total, saved | assets__index.Dr-ktp7K.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/traffic/session-speed` | none extracted | HTTP 200; dict; keys: timeline, traffic | assets__index.CaZRWQuY.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/traffic/total-traffic` | none extracted | HTTP 200; dict; keys: localTraffic, clientTraffic, serverTraffic | assets__index.CaZRWQuY.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| POST | `/api/wallet/bindWallet` | none extracted | unknown | assets__index.DnlURU1K.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/wallet/downloadKeystore` | none extracted | unknown | assets__index.DnlURU1K.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/wallet/generateWallet` | password | unknown | assets__index.DnlURU1K.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/wallet/publicKey` | none extracted | HTTP 403; dict; keys: walletLocked | assets__state.CmWONeJ1.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/wallet/resetPassword` | none extracted | unknown | assets__actions.B3aE-YOO.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/wallet/setPassword` | password | unknown | assets__Layout.corvXxLa.js, assets__actions.B3aE-YOO.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/wallet/unbindWallet` | none extracted | unknown | assets__index.DnlURU1K.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/wallet/unlock` | password | unknown | assets__Layout.corvXxLa.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/wallet/unstaking` | none extracted | HTTP 403; dict; keys: walletLocked | assets__index.DnlURU1K.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/wallet/unstaking` | choice, password | unknown | assets__index.DnlURU1K.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/wifi/captivePortal` | none extracted | HTTP 200; dict; keys: enabled, success | assets__state.Cv-Ib6WD.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| POST | `/api/wifi/captivePortal` | enabled | unknown | assets__state.Cv-Ib6WD.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| POST | `/api/wifi/connect` | none extracted | unknown | assets__state.DWtk4kGo.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/wifi/enable` | none extracted | HTTP 200; dict; keys: success, enable | assets__state.CSlyoAGu.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| POST | `/api/wifi/forget` | ssid | unknown | assets__state.DWtk4kGo.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/wifi/getAPConfig` | none extracted | HTTP 200; dict; keys: success | assets__state.DWtk4kGo.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/wifi/hostapdLog` | none extracted | HTTP 200; list; keys:  | assets__index.BCbjQJ8i.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| POST | `/api/wifi/setDownstream` | none extracted | unknown | assets__state.DWtk4kGo.js | h2/h3 context; SRC/JS | Not implemented; no local hardware verification |
| GET | `/api/wifi/upstreamList` | none extracted | HTTP 200; dict; keys: success, list | assets__ConnectWifiModal.DKbjEQ-3.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/wifi/workingInfo` | none extracted | HTTP 200; dict; keys: success, workingInfo | assets__state.DWtk4kGo.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |
| GET | `/api/worldmap-data` | none extracted | HTTP 200; dict; keys: self, peerList, routedList, ngn | assets__index.Dr-ktp7K.js | h2/h3 context; SRC/JS; HW-upstream | Not implemented; no local hardware verification |


## v0.1.3 panel protocol and evidence update

No additional AtomOS endpoint or mutation is introduced. The owner verified the
installed v0.1.2 four-list reader on 2.0.7.h2, with empty Direct lists and nine
Smart IP rules; earlier source-audit limitations above describe what was known
before that report. Full details and remaining gaps are in
[hardware acceptance](HARDWARE_ACCEPTANCE_0.1.3.md).

The authenticated HA-only command `deeper_smarttunnel/panel` adds cached views,
preview/export, safe diagnostics and local history operations. Every action is
admin-checked and entry-scoped, with bounded schema/response sizes. It is not an
AtomOS proxy. Exact schemas, storage/migration/retention, corruption handling and
known limits are documented in [panel architecture](MANAGEMENT_PANEL.md).

PR #5 reliability review adds only HA-local history recovery/deletion intent,
cache summaries and frontend lifecycle/context guards. No AtomOS endpoint, write,
firmware capability claim or wire format was added. Owner hardware evidence and
pending Direct/native-format/session-expiry acceptance remain unchanged.

Issue #6 extends **read-only** observations for getDpnMode/nodeLbMode and the existing listTunnels extras. See DPN_TUNNELS.md for exact fields/evidence, separate availability and the disabled reinitialize contract. Existing tunnel-code and backup contracts stay unchanged. No operational field is claimed owner-hardware verified.

## Issue #7

Presentation-only changes reuse the existing cache and operational responses.
No new requests, mutation endpoints or native import/export contracts.

PR #11 review: optional listTunnels fields are independently validated. Missing
fields are unknown; unsupported/malformed activeIp representations are explicitly
unavailable without discarding valid activeNum/other rows. Safe per-field model
names are exposed in `unavailable_fields`; no invented IP collection schema.
DnsError propagates at all optional read boundaries; no successful snapshot is
reported for a device-resolution failure. See DPN_TUNNELS.md and operational tests.

## Issue #8: native app research versus local resource packs

Research only; no new API client method or call is implemented. At the pinned
upstream revision in UPSTREAM_RESEARCH.md, `GET /api/appRelocator/apps` is a
category/subcategory list, whereas authenticated `GET /api/appRelocator/appsData`
is a normalized `apps`/`categories`/`meta` object. The inspected sample's `rules`
is empty: no rule item schema or completeness guarantee can be derived from it.
Vendor TunnelSelect uses ZZ for Not Set (`delApp`) and LL for Direct (`addApp`);
these are native selector semantics, **not Smart rule tunnel IDs**. Mutating
endpoints remain prohibited. Access Control is separate per-client policy;
priority relative to App Relocator/Smart/Direct/global DPN is unestablished.

Proposed local JSON packs and typed device bindings are documented in
[RESOURCE_PACKS_DESIGN.md](RESOURCE_PACKS_DESIGN.md). No service schema changes,
pack Exact semantics, collection or future Apply are implemented by this research.

## Issue #16 — cached presentation sorting and DPN labels

No AtomOS endpoint/client or response-model change. Existing panel `sort` and
`descending` remain backward compatible; `route_type` is additionally accepted
for Direct tables. Routing sorts the **entire filtered coordinator inventory**
before page slicing in the executor. IP literals use family/numeric address order;
text uses casefold, ties are deterministic and missing values stay last in both
directions. Sorting/filtering does not read AtomOS.

Preview/comparison retain their existing full bounded report responses. Frontend
sorts these complete filtered arrays **before** local pagination; raw values are
used for numbers, percentages, IPs, creation dates and before/after record keys.
No change to the preview plan or downloaded report content.

`fullTunnel` remains a stored Full Route target, not a current global exit in
Smart. Smart summary displays Smart backup; Full summary displays Full target;
Disabled has no active target summary. Saved targets and raw `tunnelCode` are in
explained details. A successful observation is labelled Read successfully, not
Connected to that tunnel. Unknown/unavailable/stale states are preserved.


PR #17 review: the local panel WebSocket accepts optional `language: en | ru`.
For `sort: country`, it orders bundled visible country labels on the complete
filtered snapshot before slicing a page. Omitting language preserves ISO ordering.
This parameter is never sent to AtomOS; unsupported values are rejected. Country
names load once in the existing inventory executor, not the HA event loop.

## v0.1.5 scoped mutation boundary

POST refreshTunnel is implemented behind an empty verified-firmware policy plus per-entry opt-in and fresh user-bound confirmation. Native caller payload is exactly {tunnelCode}; switchNode additionally takes currentIp and is not implemented. Response is strict boolean success with optional reason; conflicting/unknown envelopes yield unknown, not success. No auth/timeout POST retry; only subsequent reads may recover session. See TUNNEL_REINITIALIZATION.md for exact source hashes, state machine, readback and owner hardware gate. GET/manual coordinator refresh remains a read. No hardware contract is claimed verified.

PR #21 review: optional DPN fields remain optional for read-only compatibility, but absence/null/sentinels never prove an unset protected target for writes. All modes currently require explicit valid protected members plus target country/metrics; no firmware-specific unset exception verified. See TUNNEL_REINITIALIZATION.md.

## Issue #22 — minimal identity (2026-12-14)

Fixed authenticated GET `/api/admin/getDeviceId` and `/api/system-info/hardware-info` only. Owner AtomOS 2.0.7.h2 observed matching full string deviceId once; hardware-info SN/CPU/memory/temp are deliberately ignored. Opaque case-sensitive equality, bounded schema, no SN/URL/certificate fallback. Optional failure blocks write eligibility, not inventory. No identity stability across aliases/restart/reset/firmware certified. See PHYSICAL_IDENTITY.md.
## Issue #23 — Query and log boundary (2026-12-14)

Vendor Query consumer: GET `/api/smartRoute/getRoutingRecord/{domain|ip}` query parameter `routingAddress`; consumes domain/ip/tunnelCode/blocked and ZZ not-found presentation. No real response contract/error fixtures verified here; runtime disabled. Vendor Smart Route Logs polls GET `/api/inform`, rendering `rgn`/`app`/DNS/HTTPS messages. Consumption, retention and traffic correlation unproved; no calls/collector. `/api/appRelocator/apps`/`appsData` remain source-only catalog evidence (rules sample empty); no precedence claim or new native calls. Inspector uses cached four-category inventory only.

## Native Query / Issue #27

Issue #27: fixed authenticated GET getRoutingRecord/domain or /ip with routingAddress, strict {domain,ip,tunnelCode,user,blocked}, normalized echo and null opposite field. Owner AtomOS 2.0.7.h2 found/not-found domain/IPv4 evidence now supports runtime Query. Only ZZ/user=false/blocked=false means corroborated Routing not found; Direct/LL/blocked=true/other ZZ combinations unknown. Cache-Control/Pragma, bounded 16KiB response and 304 unknown. Query is lookup, not actual traffic. See NATIVE_QUERY.md. No model/backup change for observed IP region/country metadata.

## P0 assignment evidence (0.1.8-alpha)

Existing listTunnels regionCode/countryCode/tunnelCode feed TunnelInfo. Timestamp begins before GET, not after subsequent pagination. Resolver requires one fresh <=300s complete matching observation; legacy region/country arguments cannot override it. No listTunnelOptions or native import/export call added. Typed SmartIP remains IP/tunnel; native extra fields are not lossless. Native import-ready is blocked independently on file bytes/encoding/schema, operation semantics and lossless preservation. See P0_TARGET_METADATA.md and revision spec.

### P1a · #29

No new AtomOS paths. Existing Native Query GETs are serialized, with ordinary
inventory reads at start, between batches and on completion. The coordinator
cache supplies Inspector and Preview. Limits and observation identity are local
[diagnostic policy](NATIVE_QUERY.md#explicit-audit-and-ui).
