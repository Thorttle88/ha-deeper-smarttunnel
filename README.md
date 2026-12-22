# Deeper SmartTunnel Manager

<img src="assets/icon.png" alt="Deeper SmartTunnel Manager" width="96" height="96">

**Local control. Smart routing.** Independent Home Assistant custom integration for local AtomOS inventory. **v0.1.9-alpha, read-only by default**: no routing writes, reboot, DPN-mode changes or configuration restore. The single-tunnel reinitialization executor/UI is blocked until separate firmware acceptance (no firmware approved in this build) and per-device opt-in. Not a Supervisor add-on. No MQTT, additional containers, cloud or CDN required at runtime.

Test baselines: **HA Core 2026.10.4 and 2026.12.0 / Python 3.14**, aiohttp 3.14.5. Tests use synthetic data, including local HTTPS servers. Owner diagnostic scripts in HA Core 2026.12.0 confirmed ThreadedResolver and RSA login with a session cookie, 12 tunnels and whitelist total 1053. Installation and hardware validation **of this new integration version remain pending**; earlier browser pagination still has its documented interceptor caveat. No firmware compatibility is claimed. See [API evidence levels](ATOMOS_API.md).

## Features

- Isolated per-device sessions, bounded full pagination, one automatic session recovery, five-minute polling, native domain/tunnel counts and unavailable states.
- Stable entity IDs, reauth/reconfigure and clean reload/unload. Full inventories never enter entity attributes or Recorder.
- Strict UTF-8/IDNA four-column CSV parsing, merge/exact **preview only**, administrator-only preview and local verified backups. No apply/restore action.
- Per-device TLS policies and DNS rebinding protection; complete English/Russian UI and sanitized diagnostics.

## Install on HAOS

1. Back up HA and start on a test instance. Before this panel change is merged, download the **`feature/native-query-consistency` branch ZIP**, then copy `custom_components/deeper_smarttunnel` into `/config/custom_components/deeper_smarttunnel`. `manifest.json` must be directly in that directory. Restart HA.
2. HACS is the intended distribution path after the code is available on the default branch: add this repository URL under Custom repositories → Integration, download and restart. Without releases HACS uses the default branch, **not an unmerged PR**. This task publishes no release and claims no catalog inclusion.
3. Settings → Devices & services → Add integration → **Deeper SmartTunnel Manager**. Recommended defaults: **URL `https://local.deeper.network`, username `admin`, TLS mode `strict`**. Enter the device's actual password; it is masked and never prefilled from saved data.
4. Strict checks connection trust from HA Core. If it fails, inspect the localized category/diagnostics; do not assume the browser's trust state applies to HA. An alternative is `https://11.22.33.44` or `https://34.34.34.34` with **fingerprint**, using a certificate pin independently obtained and verified by you. The next form asks for it. No pin is fetched or accepted automatically.
5. `insecure` requires a separate unchecked confirmation. **Traffic is encrypted, but device identity is not verified; an attacker may intercept credentials.** It is never a fallback after strict/pin failure. HTTP is also supported: the password field is RSA-encrypted, but cookies and API data are unencrypted and server identity/replay protection is not provided. RSA is not a replacement for TLS. For HTTP leave TLS mode at `strict` as the neutral default; no TLS is performed. HTTP rejects fingerprint/insecure settings.

## AtomOS login and upgrade

Enter the **original device password**, not a pre-encrypted value. The backend encrypts UTF-8 bytes with the confirmed RSA-2048 OAEP SHA-1 / MGF1 SHA-1 contract, label=None, and sends Base64 in the login JSON. Maximum password size is 214 UTF-8 bytes; no plaintext fallback exists. Crypto/key loading runs off the HA event loop. The public key supplied from auth.BlFP3fCu.js is protocol material; automatic key discovery is not implemented.

Login now requires boolean `success: true` and a subsequent complete protected inventory. Cookie name/count are not hardcoded and no JWT/Bearer scheme is invented. HTTP 500 `decryptionError` is a distinct authentication/protocol failure, not device unavailability; automatic retries with rejected credentials are latched. Updating the UI public key for another firmware requires verified evidence, not disabling TLS or sending a plain password.

To upgrade: make a HA backup, replace only the integration directory from this fix branch (or use HACS after merge), restart HA Core, and reload the existing entry. Existing credentials, TLS choices, entity IDs and Smart Domain preview remain valid; no entry migration or re-creation is needed. Format-1 backups remain readable and intact; verified copies now use a separate format-2 file. Compare counts and test preview/backup privately. These are instructions for owner verification, not a claim that v0.1.2 has already run on hardware.

## Four routing categories in v0.1.2

Smart Domain, Direct Domain, Smart IP and Direct IP have separate typed inventories.
The existing domains/tunnels sensors retain identifiers/history. Three new count
sensors stay unavailable until their complete response validates; unknown is never 0.
A failed new list does not erase the existing Smart Domain snapshot. Firmware is
observed when possible; no minimum firmware/cross-version support is assumed.
Direct means direct traffic, not blocked access. Priorities between routing, apps
and Access Control are not established. The native administrative panel now provides these views.

Preview accepts optional `category` (`smart_domain` default, `direct_domain`,
`smart_ip`, `direct_ip`). Exact acts on that category only and still cannot apply.
The admin-only `deeper_smarttunnel.export` response action exports the selected
available list to local CSV. Four-column Smart Domain CSV is unchanged; new local
formats are one domain, `ip,tunnelCode`, and one IP respectively. They are **not
claimed compatible with AtomOS native import/export**. CIDR/ranges are rejected
pending evidence. Errors report a line number and localized safe reason.

See the [22-section feature matrix](docs/ATOMOS_FEATURE_MATRIX.md),
[165-operation API inventory and Backup v2](docs/ATOMOS_API.md), and
[source audit / safe hardware capture guide](docs/UPSTREAM_RESEARCH.md).
The owner confirmed the v0.1.2 reader on 2.0.7.h2, including empty Direct lists
and nine Smart IP rows; new panel/nonempty Direct acceptance is still required. Test all four counts against
your own AtomOS UI, with userscript interceptors disabled, before relying on them.

## Administrative management panel

After restart, administrators get **Deeper SmartTunnel** in HA's sidebar. The
bundled frontend needs no manual Lovelace resource, add-on, Node.js or CDN. Choose
a loaded device and use Overview, Routing, Tunnels, Import/export, Backups or
Settings/diagnostics. Tables are paginated and searchable; Direct categories have
no fictitious tunnel. Filters use cached coordinator data, not repeated device
pagination. Source changes invalidate preview; Exact never affects other categories.

The panel displays the actual manifest version, observed firmware, last successful
read and stale/availability state. Unknown counts are not zero and cached data is
not proof of connectivity. CSV/JSON and difference reports download directly from
the browser. The existing HA actions/configuration flows remain available.
See [panel usage, WebSocket architecture, storage and rollback](docs/MANAGEMENT_PANEL.md),
[actual synthetic browser screenshots](docs/screenshots/v0.1.3-alpha/README.md), and
[hardware acceptance](docs/HARDWARE_ACCEPTANCE_0.1.3.md).

The owner confirmed **v0.1.2** on HA 2026.12.0 / AtomOS 2.0.7.h2, including the
four lists (both Direct lists empty), Smart IP export/Exact and complete v2 backup.
That is not a hardware claim for this new panel or for nonempty Direct/native file
formats, session recovery or other firmware. New panel acceptance remains pending.

## TLS policy and certificate pins

| Mode | Checks | Important limits |
|---|---|---|
| strict (default) | Standard aiohttp/Python chain, hostname and validity checks | No global SSL/CA changes; HA Core may trust different CAs than a browser |
| fingerprint | `aiohttp.Fingerprint`, SHA-256 of the **entire leaf DER certificate** | Does not additionally validate chain/name/expiry; certificate renewal changes the pin |
| insecure | TLS encryption without certificate verification, after explicit consent | Does not verify device identity; DNS restrictions and redirect rejection still apply |

To obtain a pin, inspect the **leaf device certificate** in a browser connected through a trusted device/network path: site connection indicator → certificate viewer → details → SHA-256 certificate fingerprint. Independently confirm the certificate's identity through a trusted source/channel; a manual browser exception alone does not establish identity. If the viewer offers only SHA-1 or public-key information, export the leaf as **DER-encoded binary X.509** and compute the SHA-256 of that file, e.g. Windows `Get-FileHash -Algorithm SHA256 <leaf.der>` or `openssl x509 -in <leaf.pem> -outform DER | openssl dgst -sha256`. Do this yourself; do not send certificates or actual pins to public issues.

A certificate fingerprint is **not** a public-key/SPKI fingerprint, and neither is the domain-configuration fingerprint returned by preview/backup. Enter exactly 64 hex characters; upper/lower case, colons, spaces and hyphens are accepted. MD5/SHA-1 and malformed pins are rejected. After renewal, independently verify the replacement certificate and use entry menu → **Reconfigure** → fingerprint mode → new pin. No automatic trust-on-first-use or fallback is implemented.

Reconfigure can update password, TLS mode and pin while preserving the entry, entities, automations and Recorder IDs. Passwords are never suggested in forms. Reauth retains the previous TLS policy and pin unless you explicitly select another policy. The existing device origin cannot be changed through reconfigure; removing/readding an entry changes entity IDs. Old entries without TLS settings keep standard verification; old HTTP entries continue working without migration.

## DNS and first hardware verification from HA Core

Only the exact `local.deeper.network` name, the two explicit AtomOS management IPs, RFC1918/ULA literals and valid `.local` names are allowed. Other `deeper.network` names, arbitrary public IPs, loopback and link-local are rejected. Every DNS answer is checked before TCP/HTTP; mixed answers are rejected. The original hostname stays in URL, SNI and Host. The initial address set is pinned per client: the same answer at a short TTL (observed **2 seconds** in Windows) is fine; a new address requires checking the device then reloading the entry. No environment proxy or redirects are used.

1. Ensure HA Core is routed through/reaches the intended local Deeper device. The public-looking management aliases must be intercepted locally; HTTP/IP allowlisting alone cannot authenticate physical hardware. Keep local routing/DNS trusted.
2. Add the integration using the defaults above. Its actual login/protected read is the check **from the integration environment**; no extra full inventory pass is made for TLS. Successful Windows/browser checks or DNS tests from a **Terminal & SSH add-on container are not proof for HA Core**: DNS, routes and CA stores may differ. HAOS may have different routing from a workstation or another VLAN/container.
3. If setup succeeds, compare domain and tunnel counts with AtomOS. The owner's reported reference was 1053 domains / 12 tunnels, not universal expected values. Check pages 1/11/12 and compare only your own data privately. Deeper Tools interceptors were not confirmed disabled during the report; repeat with interceptors disabled to establish independent evidence.
4. As administrator, Developer tools → Actions → `deeper_smarttunnel.preview`: select the entry and enter synthetic CSV, e.g. `example.com,AMN,US,US`, using an existing tunnel code. Enable the action response. Default merge preserves existing domains; exact requires nonempty CSV and still only previews. There is no apply confirmation/action.
5. Open the admin sidebar **Deeper SmartTunnel → Backups** (or use the existing backup action). Fresh snapshots are verified in independent private history files, with category checksums and explicit `complete`. Original v1/v2 files remain intact and are copied into history without invented creation dates. The default retention is 20 new snapshots; legacy entries and the latest complete new snapshot are protected from automatic pruning. JSON/CSV downloads, comparison and explicitly confirmed local deletion are available. No AtomOS restore exists.
6. Test temporary disconnection: counts become unavailable, not zero. Restore connectivity/reload. A protected HTTP 401/403 permits one login and full reread; another authorization rejection triggers HA reauth. A TLS/DNS error is not reported as a bad password. A pin mismatch sends **no HTTP POST**, does not downgrade and requires checking the certificate/reconfigure.

## Safe diagnostics and API boundaries

Before a Config Entry exists, HA has no entry diagnostics download. Read the localized form error and Settings → System → Logs, filtering for `custom_components.deeper_smarttunnel.config_flow` / **Initial connection diagnostic**. This bounded, deduplicated record contains only an error category and allowlisted response structure; no raw aiohttp exceptions, URL, password, cookies, tokens, certificate pin or response values. No fake entry or persistent pre-entry cache is created. Copy only this sanitized record, not full HA logs.

For an existing entry, an administrator can use **Download diagnostics**. Failed entry setup retains the same sanitized evidence locally in `.storage/deeper_smarttunnel.<entry_id>.diagnostics`. The integration exports operation stage (DNS/login/whitelist/tunnels), HTTP status, allowlisted network exception class, category, known safe AtomOS codes, recovery counts and known field names/JSON types; unknown names are counted. No device network configuration or real domain/`activeIp` values are included. HA adds its standard version/system/integration metadata; review before sharing.

Whitelist validation requires a record `list`, consistent integer `total` and a final empty page; missing total produces `completeness_unproven`, not an empty inventory. The owner observed total and the sentinel, but userscript interception is not ruled out. Optional page echoes must match the request; unknown success-code semantics are not guessed. Tunnels are validated by unique codes; `addedByUser`/`activeNum`/`activeIp` have no unverified UI meaning. Bounds: 100,000 records / 1001 pages, 2 MB per response, bounded timeouts. These are client safety bounds, not firmware capacity limits. HTML/malformed responses fail closed.

CSV has no header: `domainName,regionCode,countryCode,tunnelCode`. UTF-8 BOM, LF/CRLF and a missing final newline work. Invalid records/encodings, blank rows and conflicting duplicates are rejected. Identical normalized CSV duplicates collapse; any device duplicate fails. Preview is limited to 2 MB; target tunnels must exist. Domains use exact matching, not automatic parent/subdomain deletion or country-of-origin inference.

## Security, removal and development

HA config entries store credentials and selected certificate pins; **they are not an encrypted vault**. Protect HA storage, backups, logs and preview responses. Admin authorization is enforced server side; userless automation calls are rejected. Remove the entry under Devices & services, then remove via HACS or delete its directory and restart. Private inventory backups and sanitized diagnostics caches remain until explicitly removed. No real device was contacted by automated tests.

[Security](SECURITY.md), [development and commands](DEVELOPMENT.md), [API evidence](ATOMOS_API.md), [roadmap](ROADMAP.md), [changelog](CHANGELOG.md), [project rules](AGENTS.md). [Русская документация](README_RU.md).

Thanks to [lReDragol](https://github.com/lReDragol) for [Deeper Tools v4.1](https://greasyfork.org/ru/scripts/527972-deeper-tools/code), MIT-licensed API research. Runtime code is original. Original project code: MIT, copyright Thorttle88 (see [LICENSE](LICENSE)). Independent project, not affiliated with Deeper Network or Home Assistant.

Branding: [verified native image endpoints and legacy HACS CDN limitation](docs/BRANDING.md). A local file alone does not prove a legacy Marketplace card renders it. External Brands draft submission is authorized but currently blocked by GitHub fork permissions; a ready patch is supplied in the task report.

Additional protocol research: [eneasz/ha-deeper-connect](https://github.com/eneasz/ha-deeper-connect) (MIT). Its insecure transport and write methods are not used; see [third-party notices](THIRD_PARTY_NOTICES.md).

PR #5 reliability model and recovery/retention behavior: [Backup history recovery](docs/BACKUP_HISTORY_RECOVERY.md). The panel checks the backend cache every 15 seconds, without triggering AtomOS reads. Retention setting changes apply after the next verified backup.

Issue #16 adds sortable table headers, responsive long labels, four category accents
and clearer mode-aware DPN summaries in the same 0.1.4-alpha. See docs/UI_UX.md
and the hardware acceptance plan; native Windows Edge verification remains pending.

See [gated tunnel operations and first hardware acceptance](docs/TUNNEL_REINITIALIZATION.md). Install the full PR artifact, retain config entry/history, restart HA and hard-refresh the browser. No device writes were performed by development/CI.

0.1.6-alpha (unreleased): private physical identity/alias safety, optional reads and explicit writer gates, **without hardware monitoring**. [Safety model and acceptance](docs/PHYSICAL_IDENTITY.md).
Smart Routing Inspector: admin-only cached rule evidence and scoped Merge proposals; [usage and evidence limits](docs/SMART_ROUTING_INSPECTOR.md). No traffic probing or AtomOS writes.

Unified 0.1.6-alpha acceptance build: [installation and hardware checklist](docs/HARDWARE_ACCEPTANCE_0.1.6.md), [cross-review and compatibility](docs/PR24_25_COMPATIBILITY.md).

Native Query / Route Consistency Checker (0.1.7-alpha): [usage, contracts, limits, installation and acceptance](docs/NATIVE_QUERY.md). Explicit read-only domain/IPv4 audits; no actual traffic or cause claims.

P0 0.1.8-alpha: one evidence-backed target selector and complete assignment tuple; native import stays blocked. See [contract, installation, rollback and acceptance](docs/P0_TARGET_METADATA.md).

P1a — [Native Query](docs/NATIVE_QUERY.md#p1a-acceptance) accepts 100 explicit inputs in sequential batches of up to 20. Partial observations remain provisional.
