# Hardware acceptance — v0.1.3-alpha

## Owner evidence already supplied

On HA Core 2026.12.0 / AtomOS 2.0.7.h2, **v0.1.2-alpha** was installed through HACS
without replacing its config entry. The owner confirmed RSA/Cookie, DNS, SHA256
TLS fingerprint, complete pagination, Smart Domain 1053, Direct Domain 0, Smart IP
9, Direct IP 0 and 12 tunnels; Smart IP export/Exact round-trip; Smart Domain
Merge/Exact; complete v2 backup with matching category checksums; intact v1. Backup
sizes reported: v1 128.7 KB, v2 154.8 KB; both permissions 600. A v0.1.1 rollback ZIP
is retained by the owner. These are observations, not app constants or proof of
nonempty Direct lists/other firmware behavior. They are not panel hardware tests.

## Acceptance after installing the new panel

1. Back up HA/config/storage and retain the older integration ZIP. Update without
   deleting the config entry. Verify no password re-entry, unchanged TLS pin and
   all five existing sensor IDs/history.
2. As administrator, open Deeper SmartTunnel; confirm the installed manifest version,
   actual firmware and last-success time. Verify only loaded devices appear and
   switching entries isolates tables/CSV/preview/history.
3. With userscript interceptors disabled, compare each category and all pages against
   the device UI. The owner's counts above are reference observations only.
4. Test search/sort/filters/page size; full and filtered CSV/JSON downloads. Review
   Direct empty states. Test existing nonempty Direct data only if already present;
   do not add routing rules for acceptance.
5. Round-trip each available category through Merge and Exact. Verify empty Exact,
   invalid field/tunnel/encoding/columns/duplicate/oversized CSV errors. Check source
   edits invalidate preview. Verify category-scoped deletions and no Apply control.
6. Open history: original v1/v2 remain untouched and are accessible as migrated
   entries. Unknown old dates stay unknown. Verify new snapshot, counts/checksums,
   partial/complete states, JSON/category CSV and comparison with another/current
   snapshot. Confirm manual local deletion only after explicit confirmation.
7. Set local retention in a test HA instance; verify a partial snapshot cannot prune
   the last complete new snapshot. Do not remove original production backups for
   testing. Check private file permissions, free space and storage-failure messages.
8. Reload one entry, unload the last, restart HA and hard-refresh the browser. Check
   no duplicate sidebar, clean removal/reappearance, unchanged credentials/sensors.
9. As a non-admin, verify no sidebar access and server-side refusal of protected WS
   operations, even with manually constructed requests.
10. Verify actual HA light/dark theme, RU/EN, keyboard focus, file drop/paste/copy and
    mobile/tablet layout; no whole-page horizontal overflow. Review stale/offline and
    category-unavailable states: cached values must not imply live connectivity.
11. For session expiry, allow the device session to expire naturally or log out
    through the device's supported UI without changing configuration. Observe one
    serialized recovery and HA reauth after a repeated rejection. Do not induce
    repeated failed passwords/lockouts on production hardware.
12. If safe, inspect existing native exports locally and share only synthetic column/
    encoding/MIME descriptions. Do not call native import or unsupported endpoints.
    CIDR/ranges, priorities and firmware compatibility boundaries remain open.
13. Verify no AtomOS routing, DPN/Kill Switch, node refresh, reboot, App Relocator,
    Access Control, security or restore mutations occurred.

Record firmware/HA/integration version, pass/fail and anonymized error structures.
Do not publish actual lists, backups, pins, tokens, cookies, MACs, client IPs, serials
or HARs. Outstanding tests move here; they are not claimed passed by mocks/screenshots.

## PR #5 reliability acceptance additions

- Keep private originals v1/v2. In an isolated test HA (never the production
  copies), exercise invalid JSON/checksum, a missing history payload and a corrupt
  index. Verify corrupt/missing status, new valid backup creation and no restoration
  of deliberately deleted copies after restart. See BACKUP_HISTORY_RECOVERY.md.
- Test A valid/full, B newer/full then damaged, C/D partial at a small retention:
  A must survive. Simulate filesystem failures only in an isolated test instance.
- Change retention: confirm the explanatory deferred-cleanup message and no
  immediate deletion. Create/verify a new backup before retention runs.
- Leave the panel open across a normal five-minute coordinator read. Counters,
  last-success time and availability must update within the 15-second frontend
  cache cadence without extra AtomOS reads per filter/view. Preserve CSV, sort,
  page and an open dialog. Test HA WebSocket reconnect and a second device.
- Under a deliberately delayed test response, change CSV/mode/category/device,
  drop another file, leave/reopen the panel and change comparison selection.
  Old results must never appear in the new context. No Apply or device writes.

## Issue #7 presentation acceptance

- Inspect all six sections in RU/EN, native light/dark themes and custom themes,
  narrow mobile, tablet, desktop and wide desktop. Whole-page horizontal scroll
  must be absent; wide tables may scroll locally. Keyboard focus and action names
  must remain usable; copy/download/confirmed local delete must still work.
- Confirm Smart/Direct category parity, correct ISO labels/flags and literal unknown
  codes, local domain monograms and no external favicon/domain requests.
- Check staged CSV/Preview flow, human-readable backup dates/sizes and settings
  interval in minutes. Compare against synthetic before/after screenshots without
  publishing private hardware data. Operational health and rule shares stay distinct.

## PR #11/#12 review follow-up

- Unsupported optional activeIp/count/region/country affects only that field;
  distinguish missing Unknown from malformed Unavailable. Verify remaining tunnel
  fields/counts remain visible. DNS failure must not produce a current snapshot.
- If either Smart list is unavailable, overview explicitly marks distribution
  partial, keeps known counts and does not claim a combined share. Complete
  distribution shows percent and only metadata-confirmed local country labels.
- Set restrictive routing search/region/country, visit tunnels, follow either rule
  link: old filters/page must reset and Preview/comparison must be invalidated.

## Issue #16 / unchanged 0.1.4-alpha acceptance

Owner's installation is partial evidence only; do not publish private screenshots.
At browser 100% in **Windows Edge/Chromium**, inspect all table/graph labels at
390/768/1440/1920/2560/3440 CSS px, RU/EN, native light/dark. Linux headless Chromium
is automated here; native Windows Edge is not available in the development cloud
and is not claimed tested. Use synthetic data for public evidence.

Verify four solid equal accents, no flag/text/domain overlap, full values/title,
long country names/IDNA/IPv6, local table scroll without page overflow, and exact
partial/unknown percentages. Click/Enter/Space each data header, verify arrows and
aria-sort, numeric/IP/date order, unknown vs zero, page reset, preserved filters,
polling and per-device/category isolation; action columns must not sort.
Check history/raw sizes and date order, preview/diff sorting before page slicing.
Compare existing mode display with native UI **without changing owner mode**:
Smart backup is not Full target; saved Full target/raw tunnelCode only explained
in details. Disabled must not present them as active. Do not induce mode changes,
refresh nodes or routing writes for this read-only acceptance.


PR #17 review acceptance: leave DPN details expanded through at least two 15s
polls and an HA connection reconnect; verify independent open/closed state across
devices and Overview/Tunnels. Check country ASC/DESC follows displayed RU/EN names
over multiple pages, survives polling/category changes, and recalculates when HA
language changes. Tunnel search must find localized country names and ISO codes.
These are synthetic-browser regressions, not new hardware/Windows Edge evidence.
