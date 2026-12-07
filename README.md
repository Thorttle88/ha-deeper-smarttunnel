# Deeper SmartTunnel Manager

![Project icon](assets/logo.svg)

**Local control. Smart routing.** Independent Home Assistant custom integration for local AtomOS inventory. Version **0.1.0-alpha**, read only: no routing writes, reboot, DPN management or configuration recovery. Not a Supervisor add-on. No cloud, MQTT, containers or CDN required at runtime.

Mock-tested baseline: **Home Assistant Core 2026.10.4 / Python 3.14**. Other HA versions and all AtomOS firmware versions are unverified. Only whitelist pagination has been reported working on maintainer hardware; login and tunnel contracts come from upstream research. See [API evidence](ATOMOS_API.md). Unknown response formats fail closed instead of showing an empty inventory.

## Features

- Isolated cookie session per device, verified protected read after login, five-minute polling, bounded requests and pagination.
- Native domain/tunnel count sensors, stable per-entry IDs, unavailable state, reauthentication, reconfiguration, reload and clean unload. Domain lists never enter sensor attributes or Recorder.
- Strict four-column UTF-8 CSV parsing, IDNA normalization and merge/exact **preview only**. Merge preserves existing domains; requested domains may explicitly change their tunnel. Parent domains never remove subdomains.
- Administrator-only preview and local backup actions. Backups contain routes and tunnel codes, never credentials/cookies. No public custom panel or backup download endpoint.

## Install and safely test on HAOS

1. Make a full Home Assistant backup. Use a test instance first. Do not copy real credentials or exports into this repository.
2. Before this PR is merged, download the **task branch** `feat/read-only-alpha` ZIP from GitHub and copy its `custom_components/deeper_smarttunnel` directory to `/config/custom_components/deeper_smarttunnel` using your normal HAOS file access. Ensure `manifest.json` is directly inside that directory, without an extra nested folder. Restart Home Assistant.
3. HACS is the intended distribution path: once the implementation is on the default branch, add `https://github.com/Thorttle88/ha-deeper-smarttunnel` in HACS → Custom repositories → Integration, download, then restart. HACS normally installs the default branch when there are no releases; it will **not** install this unmerged PR automatically. No release is published by this task, and catalog inclusion is not claimed.
4. Settings → Devices & services → Add integration → **Deeper SmartTunnel Manager**. Enter a bare local device origin, username and password. Use the actual device address, no `/api` path. Accepted addresses are RFC1918 private IPv4 / IPv6 ULA literals, the explicit standard AtomOS aliases `34.34.34.34` and `11.22.33.44`, or `.local` names whose complete DNS answers pass the same address allowlist at connection time. Arbitrary public IPs, loopback and link-local addresses are rejected. HTTPS certificates are verified. Before using a standard alias, verify that your local Deeper device intercepts it: this integration cannot prove physical device identity over HTTP. HTTP exposes credentials and cookies to the local network.
5. Compare both count sensors with the device UI. Check all pages, especially more than 1000 domains. If setup fails, obtain a **sanitized schema**, not a raw export or network capture. Do not loosen response validation just to connect.
6. In Developer tools → Actions (administrator), choose `deeper_smarttunnel.preview`, select the config entry, enter a synthetic CSV such as `example.com,AMN,US,US` with a tunnel code actually returned by your device. Run with response enabled. Confirm additions/deletions/changes. `mode: merge` is the default; `exact` requires nonempty CSV and still only previews. There is no apply action and no confirmation can enable writes.
7. Run `deeper_smarttunnel.backup` with the selected entry and response enabled. It re-reads complete inventory, saves and reads back `/config/.storage/deeper_smarttunnel.<entry_id>.backup`; response contains only count and SHA-256 fingerprint. Backup operations on one device are serialized from fresh read through verified storage. A unique `operation_id` prevents a previous identical snapshot being mistaken for a newly saved one. Cancellation drains the disk operation before releasing the lock. The most recent backup still replaces the previous one; backup history is a prerequisite for v0.2 routing writes. Copy it privately through your existing HAOS file access if needed. No restore is implemented.
8. Test device disconnection: counts become unavailable rather than zero. Restore connectivity, reload the entry. On a protected HTTP 401/403 the client attempts one login with stored credentials and restarts the full inventory read. If login or the protected retry rejects authorization, it latches the failure and HA requests reauthentication. Concurrent requests cannot trigger a login storm. Connection errors and unknown formats are not guessed to be bad credentials. Use Reconfigure to update credentials at the same origin. To change the device address, remove and add the entry (new entity IDs).

Remove via Settings → Devices & services, then remove the integration through HACS or delete its directory and restart. Stored local backups remain for explicit private retention/deletion; never post them in issues. No live hardware has been accessed by the automated tests.

## CSV and API boundaries

CSV has **no header**, exactly `domainName,regionCode,countryCode,tunnelCode`. UTF-8 BOM, LF/CRLF and a missing final newline work. Other encodings, malformed domains, invalid tunnel codes, blank records and conflicting duplicates are rejected. Identical normalized CSV duplicates collapse; duplicate device records always fail. Preview input is limited to 2 MB; requested tunnel codes must exist in the full tunnel inventory. Exact preview rejects an empty replacement. Domain matching is exact; no origin-country inference or suffix expansion.

Whitelist responses require a `list` array of validated records. Optional `pageNo` / `pageSize` metadata is accepted **only when its integer values match the request**; this is a defensive compatibility policy, not a claim that hardware returns these fields. Unknown envelopes/status codes are not guessed to mean success. Explicit `error`/`errors` values or `success: false` are recognized as application errors. An integer `total`, consistent across all pages, plus a final empty page is currently required to establish completeness. The upstream userscript **synthesizes** `total` after collecting pages; its presence on hardware is **unconfirmed**. A missing `total` produces the distinct `completeness_unproven` error, even for an empty or short `list`. No partial/unproven inventory is used for sensors, previews or backups. See [API evidence](ATOMOS_API.md).

Tunnels must be an array of unique validated `tunnelCode` entries. HTML, redirects, changing totals, repeated/incomplete pages and responses over 2 MB are rejected. Pagination is bounded at 100,000 records / 1001 requests, including a final empty-page check. These are client safety bounds, **not device rule limits**. Firmware using an unevidenced response format may refuse to connect. No DPN state, firmware or tunnel health is invented. Expired sessions returning HTML or undocumented JSON remain format errors; only protected HTTP 401/403 triggers automatic session recovery. Login POST is never blindly retried after a timeout.

## Safe diagnostics

Settings → Devices & services → integration entry menu → **Download diagnostics** (administrator). Categories distinguish device unavailability, rejected authentication, expired session, unknown response format, missing required fields, pagination failure, unproven completeness, tunnel format, AtomOS application errors and unsafe destinations. English/Russian flow and exception messages explain these errors.

The integration payload exports only category identifiers, recovery counters and a bounded anonymized response **structure**: allowlisted field names and JSON types. Unknown field names are counted, not exported. Scalar values, response bodies, domains, credentials, cookies, tokens, config entry data, device URLs and network configuration are excluded. Only the exact known `DPN.CustomDomain.reachedMax` code may be retained, without interpreting a capacity limit. HA itself adds its standard version/system/integration metadata around this payload. Review the download before sharing it.

After failed setup, the same sanitized evidence is retained locally in `.storage/deeper_smarttunnel.<entry_id>.diagnostics` so the HA diagnostics download can still explain an incompatible response. No diagnostics request contacts the device. Diagnostics cache and backups remain until explicitly removed. Localized messages do not imply that a firmware version has been tested.

## Security and development

For `.local` connections the first validated DNS address set is pinned for the lifetime of that client. New addresses, even another private address, are rejected before sending credentials. If the device legitimately changes its address (e.g. DHCP), reload the entry to create a new verified session. This cannot authenticate the first DNS answer or replace trusted HTTPS.

Credentials are stored in HA config entries, which are **not an encrypted vault**. Backups and preview responses contain private domain data. Administrator authorization is enforced server side; actions without a user context (including unattended automation calls) are rejected. Full inventories are not logged or attached to entities. Protect your HA storage and network. See [SECURITY.md](SECURITY.md).

Read [AGENTS.md](AGENTS.md), [DEVELOPMENT.md](DEVELOPMENT.md), [ROADMAP.md](ROADMAP.md) and [CHANGELOG.md](CHANGELOG.md). [Русская документация](README_RU.md).

Thanks to [lReDragol](https://github.com/lReDragol) for [Deeper Tools v4.1](https://greasyfork.org/ru/scripts/527972-deeper-tools/code), MIT-licensed API research. Runtime code here is original, not copied from the userscript. Original project code: MIT, copyright Thorttle88 (see [LICENSE](LICENSE)). Independent project, not affiliated with Deeper Network or Home Assistant.
