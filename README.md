# Deeper SmartTunnel Manager

![Project icon](assets/logo.svg)

**Local control. Smart routing.** Independent Home Assistant custom integration for local AtomOS inventory. Version **0.1.0-alpha**, read only: no routing writes, reboot, DPN management or automatic recovery. Not a Supervisor add-on. No cloud, MQTT, containers or CDN required at runtime.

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
4. Settings → Devices & services → Add integration → **Deeper SmartTunnel Manager**. Enter a bare local device origin, username and password. Use the actual device address, no `/api` path. Accepted addresses are private IP literals or `.local` names; HTTPS certificates are verified. HTTP exposes credentials and cookies to the local network.
5. Compare both count sensors with the device UI. Check all pages, especially more than 1000 domains. If setup fails, obtain a **sanitized schema**, not a raw export or network capture. Do not loosen response validation just to connect.
6. In Developer tools → Actions (administrator), choose `deeper_smarttunnel.preview`, select the config entry, enter a synthetic CSV such as `example.com,AMN,US,US` with a tunnel code actually returned by your device. Run with response enabled. Confirm additions/deletions/changes. `mode: merge` is the default; `exact` requires nonempty CSV and still only previews. There is no apply action and no confirmation can enable writes.
7. Run `deeper_smarttunnel.backup` with the selected entry and response enabled. It re-reads complete inventory, saves and reads back `/config/.storage/deeper_smarttunnel.<entry_id>.backup`; response contains only count and SHA-256 fingerprint. The most recent backup replaces the previous one. Copy it privately through your existing HAOS file access if needed. No restore is implemented.
8. Test device disconnection: counts become unavailable rather than zero. Restore connectivity, reload the entry. On HTTP 401/403 HA requests reauthentication. Use Reconfigure to update credentials at the same origin. To change the device address, remove and add the entry (new entity IDs).

Remove via Settings → Devices & services, then remove the integration through HACS or delete its directory and restart. Stored local backups remain for explicit private retention/deletion; never post them in issues. No live hardware has been accessed by the automated tests.

## CSV and API boundaries

CSV has **no header**, exactly `domainName,regionCode,countryCode,tunnelCode`. UTF-8 BOM, LF/CRLF and a missing final newline work. Other encodings, malformed domains, invalid tunnel codes, blank records and conflicting duplicates are rejected. Identical normalized CSV duplicates collapse; duplicate device records always fail. Preview input is limited to 2 MB; requested tunnel codes must exist in the full tunnel inventory. Exact preview rejects an empty replacement. Domain matching is exact; no origin-country inference or suffix expansion.

The alpha accepts whitelist objects with exactly `list` and integer `total` and a tunnel array containing `tunnelCode`. It rejects undocumented envelopes/application error fields, HTML, redirects, changing totals, repeated pages, incomplete totals and responses over 2 MB. Pagination is bounded at 100,000 records / 1001 requests, including a final empty-page check. These are client safety bounds, **not device rule limits**. If your firmware uses another shape, this version may refuse to connect. Empty routes/tunnels are accepted only in the validated schemas; no DPN state, firmware or tunnel health is invented. Expired sessions returning HTML or undocumented JSON fail as unavailable; automatic reauthentication is supported for HTTP 401/403.

## Security and development

Credentials are stored in HA config entries, which are **not an encrypted vault**. Backups and preview responses contain private domain data. Administrator authorization is enforced server side; actions without a user context (including unattended automation calls) are rejected. Full inventories are not logged or attached to entities. Protect your HA storage and network. See [SECURITY.md](SECURITY.md).

Read [AGENTS.md](AGENTS.md), [DEVELOPMENT.md](DEVELOPMENT.md), [ROADMAP.md](ROADMAP.md) and [CHANGELOG.md](CHANGELOG.md). [Русская документация](README_RU.md).

Thanks to [lReDragol](https://github.com/lReDragol) for [Deeper Tools v4.1](https://greasyfork.org/ru/scripts/527972-deeper-tools/code), MIT-licensed API research. Runtime code here is original, not copied from the userscript. Original project code: MIT, copyright Thorttle88 (see [LICENSE](LICENSE)). Independent project, not affiliated with Deeper Network or Home Assistant.
