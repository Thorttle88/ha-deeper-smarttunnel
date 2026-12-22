# AtomOS feature matrix

Audit: 2026-12-08; proposed v0.1.3-alpha. Evidence codes and per-method details:
[API inventory](ATOMOS_API.md), [upstream review](UPSTREAM_RESEARCH.md).
DOC, SRC and JS are discoveries, TEST means synthetic tests, HW-upstream is an
upstream author's observation, and HW-owner is the maintainer's earlier evidence.
None establishes hardware certification for this integration version.

| # | Section | Evidence and API finding | HA prospect / module boundary | This alpha / uncertainty |
| --- | --- | --- | --- | --- |
| 1 | Smart Domain List | DOC, JS `getRoutingWhitelist/domain`; TEST; earlier HW-owner | Shared paged transport + existing Route/planner; existing count sensor | Implemented; preserves IDs, CSV, merge/exact; no writes |
| 2 | Direct Domain List | DOC, JS `getRoutingBlacklist/domain`; TEST | Separate DirectDomain with no tunnel; count/preview/export | Implemented strict read candidate; owner confirmed empty Direct on 2.0.7.h2; nonempty still pending; blacklist here means direct routing |
| 3 | Smart IP List | DOC, JS `getRoutingWhitelist/ip`; TEST | Separate SmartIP model with tunnel; count/preview/export | Implemented literal IP read candidate; owner confirmed nine literal IP rules on 2.0.7.h2; IPv6/CIDR still unestablished |
| 4 | Direct IP List | DOC, JS `getRoutingBlacklist/ip`; TEST | Separate DirectIP model without tunnel | Implemented literal IP read candidate; owner confirmed empty Direct IP on 2.0.7.h2; nonempty still pending |
| 5 | Default Route | DOC DPN modes; JS `getDpnMode` | Separate routing-policy module; distinguish global/per-client defaults | Research only; no independent universal default-route endpoint/precedence proved |
| 6 | Routing Query | DOC Query page, no authenticated query method established in inspected catalog | Separate on-demand diagnostic module; never infer country of website origin | Research only; UI says country/tunnel lookup, not route precedence proof |
| 7 | App Relocator | DOC, SRC/JS `apps`, `appsData`, `addApp`, `delApp`; upstream samples | Separate app rules module and planner category | Research only; no writes; not part of routing snapshot completeness |
| 8 | Access Control | DOC, SRC/JS `accessControl/list`, `switch`, `setOne`, `delete` | Separate client policy module; admin-only sensitive identities | Research only; online/offline clients and per-client routing cannot be flattened into domain rules |
| 9 | DPN Mode | DOC Smart/Full/Disabled; SRC/JS `getDpnMode` / `setDpnMode` | Separate mode state/control module | Not exposed; no mode mutations |
| 10 | Kill Switch | JS setDpnMode body; upstream getDpnMode sample boolean conflicts with eneasz helper comment | Separate policy state; validate per firmware | Research only; do not silently reset kill switch or guess default |
| 11 | Tunnel Management | DOC, SRC/JS `listTunnels`, `listTunnelOptions`, add/delete/refresh/switch methods; earlier owner script read | Existing read transport/count; future separate lifecycle module | Only tunnelCode inventory/count; no node refresh/add/delete |
| 12 | Node Selection Mode | DOC, SRC/JS `nodeLbMode` GET/POST; upstream sample | Separate enum mapping with firmware validation | Research only; no modes guessed or changed |
| 13 | DNS Whitelist / Blacklist | DOC, JS `/security/getFilterWhitelist`, `getFilterBlacklist`, import/export/add/delete | Separate filtering module/models; unrelated to smartRoute Direct | Research only; **not** included as routing categories |
| 14 | HTTPS Filter | DOC, SRC/JS `/tproxy/adsFilter`, `sslBypass`, `rootCaCert`, `rule` | Separate security module; trust/certificate workflow requires research | Research only; integration TLS pin is independent of HTTPS interception CA |
| 15 | Parental control | DOC, JS `/security/getUrlFilterData`, `setCategoryStates` | Separate schedule/category module, sensitive data policy | Research only; no time/category schema guaranteed |
| 16 | Traffic statistics | DOC, SRC/JS `/traffic/*`, `dynamic-data`, `dailyTraffic/getHistory/{window}`; upstream samples/h3 probe | Separate telemetry coordinator, units/reset semantics validation | Not collected; app/client histories excluded from diagnostics |
| 17 | System Information | DOC, SRC/JS hardware-info, usage, session-info, software-info; upstream samples | Separate system module; collect minimum data | Only optional bounded softwareVersion read for observation context; no serial/IP/MAC collection retained |
| 18 | Firmware | DOC, SRC/JS software-info/get-latestversion/set-autoupdate; h2/h3 snapshots | Separate firmware metadata/update module | Reads version only; no updater or auto-update changes; no known support-version thresholds |
| 19 | WAN | DOC system/network info, JS network-address and security/wanIpAccess | Separate network/security module; distinguish info from remote management | Not collected/changed; credentials never follow redirects |
| 20 | Sharing | DOC, SRC/JS sharing/getSharingConfig, traffic limits, sharingSecurity logs | Separate sharing telemetry/policy module | Not collected/changed; logs may contain third-party identities |
| 21 | Reboot / Scheduled Reboot | DOC, SRC/JS POST admin/reboot and GET/POST autoReboot/config | Separate explicitly authorized lifecycle module | Excluded, including scheduled reboot changes |
| 22 | Logs / diagnostics | DOC, JS admin/deeperLog, downloadLog, sharingSecurity log methods | Separate on-demand admin diagnostics with strict redaction | Only native HA value-free diagnostic structures; no raw vendor logs/downloads |

A successful empty paginated list is available with count 0. Failed parsing/transport
is unavailable; unattempted sections are unknown. No firmware is declared unsupported
on the basis of a guessed version threshold or a single HTTP error. Sensors for new
categories are unavailable until their complete response validates. Firmware and
capability observations are refreshed; there is no hard-coded cross-version guarantee.

Do not infer rule priorities between these sections. A “complete” Backup v2 means
all **four routing lists and tunnel inventory**, not the other 18 feature families.
Before any v0.2 routing write: retained backup history, per-category stale-plan checks,
verified preconditions, explicit preview/approval, mutation journal and separate
recovery research remain mandatory. The read-only panel is implemented and tested in real HA/Chromium on synthetic data; owner hardware acceptance remains pending.


The v0.1.3 native panel covers views/analysis/local export/history/preview only.
Existing modules for other sections remain research-only; no empty future controls
are shown. See MANAGEMENT_PANEL.md and HARDWARE_ACCEPTANCE_0.1.3.md for the exact
owner evidence boundary and outstanding acceptance items.

PR #5 reliability review adds only HA-local history recovery/deletion intent,
cache summaries and frontend lifecycle/context guards. No AtomOS endpoint, write,
firmware capability claim or wire format was added. Owner hardware evidence and
pending Direct/native-format/session-expiry acceptance remain unchanged.

Issue #6 extends **read-only** observations for getDpnMode/nodeLbMode and the existing listTunnels extras. See DPN_TUNNELS.md for exact fields/evidence, separate availability and the disabled reinitialize contract. Existing tunnel-code and backup contracts stay unchanged. No operational field is claimed owner-hardware verified.

## Issue #7 presentation

Local ISO flags, localized country labels and compact operational cards add no
AtomOS endpoint or hardware claim. Rule distribution remains distinct from
health. See [UI design](UI_UX.md) and actual synthetic screenshot gallery.

## Issue #8 research refinement

- Native App Relocator: SRC/JS maps ZZ Not Set and LL Direct in its selector;
  appsData normalized object is HW-upstream evidence, not owner/integration HW.
  Empty sample rules do not establish rule item schema or completeness.
- Resource packs: proposed **separate local module**, not native App Relocator;
  design/prototype only, no runtime/catalog/collector/writes. Exact pack scope
  requires ownership protection and is distinct from full-category Exact.
- Access Control: client-level policy remains separate; cross-mechanism priority
  and nonempty native app rule details need private, controlled future research.
- See [design](RESOURCE_PACKS_DESIGN.md) and pinned [audit](UPSTREAM_RESEARCH.md).

## Issue #16 — owner acceptance and presentation correction

Owner reports partial 0.1.4-alpha acceptance on AtomOS 2.0.7.h2: panel, four
categories, DPN/tunnel data, flags and two legacy backups are visible. This does
not certify all workflows/firmwares; private route screenshots are not included.

DOC/JS mode semantics confirm stored Full target only applies as a target in
Full, not proof of actual traffic/exit in Smart or Disabled. The UI now separates
summary from saved metadata without changing API fields or switching modes.
Table sorting is cache-only; backend routes sort before pagination, frontend full
preview/comparison arrays before local pagination. No added AtomOS API or writes.


PR #17 review adds only local country-name ordering/search and remembered UI
disclosures. AtomOS endpoints, operational observations and hardware compatibility
claims are unchanged; Windows Edge remains manual acceptance.

## v0.1.5-alpha

Single refreshTunnel executor/UI: implemented and mock/synthetic tested, **firmware-policy locked and per-entry disabled by default**. No owner hardware mutation evidence. ActiveNum/activeIp readback is observation, not success/health; acknowledged/rejected/unknown explicit. switchNode, modes, tunnel list and routing mutations remain excluded. See TUNNEL_REINITIALIZATION.md.

PR #21 review: write preparation/dispatch require complete protected-target/country/metric evidence. Per-entry locking is not a verified physical-device/URL-alias lock; identity/alias behavior remains an enabling prerequisite. Firmware allowlist stays empty.

## Issue #22 narrowed identity prerequisite

Two identity endpoints owner-observed on one AtomOS 2.0.7.h2 in one session; integration binding/quarantine/reconfigure/privacy tests synthetic only. ID stability and cross-controller arbitration unverified; all device writes stay blocked. No hardware telemetry/monitoring/sensors implemented.
## Issue #23

Inspector: synthetic tests cover cached exact/overlap/Smart–Direct conflicts, unknown categories/tunnels, scoped Merge and stale/privacy bounds. No new hardware validation. Native Query, logs, built-in/App Relocator/ACL precedence, actual route and capacity remain unknown; no implicit Direct fallback.

## Native Query / Issue #27

Issue #27 / 0.1.7: explicit Native Query domain/IPv4 plus bounded configuration consistency audit. Owner samples 21/21 domain, exhaustive 4/9 IPv4, repeated no-cache WEB mismatches; active inventory observations do not prove connectivity. New implementation hardware acceptance pending. Unknown IPv6/Direct/blocked/precedence and /api/inform retention/consuming remain gated. Inspector/Merge retained, no repair/monitoring/writes.

## P0 0.1.8-alpha / Issue #29

Authoritative target tuple from existing listTunnels TunnelInfo, fresh <=300s (local policy), validated independently on backend. One selector; malformed optional metadata blocks proposals only. No new endpoint, hardcoded geography, activity inference, native import-ready or hardware certification. Typed backups are not lossless native configuration. P1 scrolling/global snapshot consistency deferred. See P0_TARGET_METADATA.md.

### P1a · #29

Up to 100 explicit inputs in local sequential batches. Sample remains ≤20.
Synthetic regression coverage only. Owner acceptance of 0.1.8 does not validate
P1a or establish routing precedence. See [acceptance](NATIVE_QUERY.md#p1a-acceptance).
