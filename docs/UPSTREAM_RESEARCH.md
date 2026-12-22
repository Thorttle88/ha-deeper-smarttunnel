# AtomOS upstream research — v0.1.2-alpha

Research date: 2026-12-08. This is a source audit, not a hardware certification.
Every functional iteration must refresh this audit and the feature/API matrices.

## Sources actually inspected

| Source | Pinned revision / artifact | Material inspected | License / reuse |
| --- | --- | --- | --- |
| [eneasz/ha-deeper-connect](https://github.com/eneasz/ha-deeper-connect) | `9454b57d9a044a2a9af484d38e6c60e622bdaea8` | API, coordinator, utility builders, sensors, fixture field structure, relogin/access/migration tests, commit history, open issues | MIT, existing attribution retained; no runtime source copied in this iteration |
| [lReDragol/deeper-router-api-research](https://github.com/lReDragol/deeper-router-api-research) | `0e13ea9c08257cd63b5576e713e0fcec4e5aecd0` | full catalog, extracted calls/payloads, GET probe results, sample structures, h2/h3 research snapshots, actual vendor domain/IP JS bundles, history, open issues | Original research MIT © 2026 lReDragol; vendor assets explicitly excluded. Catalog facts attributed below; vendor code/assets are not redistributed |
| [Deeper Tools v4.1](https://greasyfork.org/ru/scripts/527972-deeper-tools/code) by lReDragol | SHA256 `32f6cdea057624ee060d5a8586551e9c7fbd9bf4c3c7907e97293fe1a0368ac3` | whitelist/blacklist interception, pagination aggregation, import/edit/delete call sites, login hook | Reference only; no userscript bundled/copied |
| [Deeper official knowledge base](https://deeper-network-inc.gitbook.io/deeper-connect-knowledge-base) | Live Markdown pages and sitemap, retrieved 2026-12-08 | Custom Domain/IP, routing query, DPN modes/tunnels, App Relocator, Access Control, DNS rules, HTTPS filter, parental control, sharing, system/traffic/logs, reboot | Vendor documentation; paraphrased facts, no assets copied |
| [djfil/node-red-contrib-deeper-network-client](https://github.com/djfil/node-red-contrib-deeper-network-client) | `615de018d90489efe1680e729866fca0bee94a54` | RSA login node, package manifest, login/liquid tests, history | MIT declared in package; no code reused |
| [darklordVirtual/deepernetworkapi](https://github.com/darklordVirtual/deepernetworkapi) | `cfb11bdd0fc17c82742757e7038da74286faaacd` | synchronous Python script and endpoint list | No license file found; no code reused |
| [edwardgrubb3rd/deeper-chain-atomos](https://github.com/edwardgrubb3rd/deeper-chain-atomos) | `7a04c908d6e364eb2022b362d1ff036f253c8783` | README, captured login/encryption JavaScript, history | No license file found; no code reused |

Discovery used GitHub repository searches for `deeper atomos`, `deeper-connect`,
and `"Deeper Network" api`, and the public lReDragol repository list. The firmware
archive and a Shelly watchdog surfaced but are not routing client libraries. No
additional maintained, authoritative four-list SDK was established by this search;
this is not a claim that none exists. The research repository is documentation-only,
with no executable test suite. Open issue queries for the two principal upstreams
returned no open issues during this audit; that does not establish bug absence.

## Findings and conflicting evidence

The vendor bundles `assets__index.BhYV-5Mr.js` (domain) and
`assets__index.B0IPt6Tx.js` (IP) contain both GET calls and consumers that destructure
`list` and `total`. Smart tables use `domainName`/`ip` plus `tunnelCode`; Direct
renders `noTunnel` and labels the tooltip `directRouteList`. These are **vendor JS
findings**, independently consistent with official Custom Domain/IP documentation.
They do not prove a successful device response on every firmware.

Artifact SHA256:

- Domain: `f045d14feb09797b545ef0da86a6ae71822bd21af505409863834aa30f2dbf82`.
- IP: `b2f83cd2be04cde155cf989602b06d3872625d46cb43b04aaeae2bbc9740a61c`.

The catalog's parameterless GET probes of all four routing lists returned HTTP 400
with a `paramError` key. Do not call these successful list captures. Its h2/h3
snapshots document firmware changes and other successful GET probes; those must
not be generalized into routing list hardware compatibility. This project has the
owner's earlier successful paginated Smart Domain/script evidence, but no successful
Direct Domain/Smart IP/Direct IP integration capture yet.

The userscript can aggregate/intercept whitelist **and blacklist**, synthesize
`total`, and mask native pagination. New hardware checks must disable it. The
vendor JS provides an independent `list`/`total` contract candidate, not an excuse
to infer an empty list when either is missing.

The Node-RED implementation assumes a login token; recent owner evidence instead
confirms Cookie authentication. The simple Python script assumes Bearer auth and
prints raw data. Neither assumption/practice is adopted. The eneasz implementation
contains `ssl=False`, controls, raw exception handling and a helper that always sends
`killSwitch=False` while asserting the state cannot be read. Conversely, the research
catalog's `getDpnMode` sample includes a boolean `killSwitch`. This contradiction
requires per-firmware read validation, not a global conclusion or copied write helper.
Its latest relogin regression explains concurrent-login lockouts; our serialized,
one-recovery implementation and regression coverage remain intact.

## Native exports and unresolved questions

The vendor UI calls separate `POST /api/smartRoute/exportSmart/{domain,ip}` and
`exportDirect/{domain,ip}` using `postRes`; imports use FormData `file` and matching
`importSmart`/`importDirect` endpoints. No trustworthy file bytes/content-type/encoding
capture for the three new categories was found. Discovery of those endpoints is
not proof of their CSV layout. This alpha does **not** call any of them.

The legacy four-field Smart Domain CSV remains unchanged. The other local CSV
schemas are explicitly project interchange formats, needed to preview/export typed
inventory without inventing AtomOS upload compatibility. See [API notes](ATOMOS_API.md).
CIDR, address ranges, IPv6 device support, rule precedence, maximum capacities,
firmware capability boundaries and behavior during concurrent UI changes remain
unverified. Literal IP syntax acceptance in Python does not assert firmware support.

## Safe read-only hardware capture procedure

1. Record model and AtomOS version privately. Disable Deeper Tools and other request
   interceptors. Use the already trusted AtomOS UI; never disable integration TLS
   automatically or send credentials to a public capture service.
2. In DevTools Network, inspect the existing Domain Config and IP Config page GETs:
   four `getRouting{White,Black}list/{domain,ip}` calls with `pageNo`/`pageSize`.
   Read every page plus the terminating empty page; check stable integer `total`.
3. For each category report method/path, numeric page parameters, HTTP status,
   field **names and types**, firmware, and whether a real empty/nonempty case was
   observed. Replace every domain/IP/MAC/serial/tunnel selection and list value
   with synthetic placeholders. Do not publish full HARs, headers, cookies, tokens,
   login payloads, ciphertext, original exports or screen recordings containing data.
4. If HTTP 400/404, missing total, non-list `list`, duplicate pages, unknown IP syntax
   or errors occur, share only the anonymized structure; keep the section unavailable.
5. Optionally compare existing native exports **locally**, then describe only column
   count, order, delimiter, encoding, BOM/header and MIME type. Do not run imports,
   add/delete rules, refresh nodes, change DPN or reboot for this audit.
6. In HA compare count sensors with the UI for all four lists, test session expiry,
   reload/reauth, and create a local Backup v2. A snapshot is complete only when
   every routing category was read and validated. No restore is implemented.


## v0.1.3 refresh and native HA panel audit (2026-12-08)

Re-fetched the principal upstreams before panel implementation. Research catalog
remains `0e13ea9c08257cd63b5576e713e0fcec4e5aecd0`; eneasz remains
`9454b57d9a044a2a9af484d38e6c60e622bdaea8`; Node-RED remains
`615de018d90489efe1680e729866fca0bee94a54`. Re-downloaded Deeper Tools: SHA256
is unchanged (`32f6cdea057624ee060d5a8586551e9c7fbd9bf4c3c7907e97293fe1a0368ac3`).
Official Custom IP Markdown was re-read; native export formats/precedence remain
unestablished. Principal upstream open issue queries again returned zero. No new
AtomOS endpoint is introduced by the panel.

Also inspected **thomasloven/hass-browser_mod**, MIT © Thomas Lovén, revision
`f5e53159e9cd56482f694e9f5b5d0c5f792e2ef1`: native sidebar registration in
mod_view.py, WebSocket handlers/permissions in connection.py, config panel docs,
test configuration and recent history. Its non-admin browser panel and frontend
patching/session storage patterns are not copied. Our whole panel is admin-only,
uses the native supported panel_custom helper and exposes no user/session secrets.
No upstream source/assets are redistributed by this iteration.

Verified actual installed HA Core **2026.10.4 / 2026.12.0** implementations of
frontend.async_register_built_in_panel/async_remove_panel,
panel_custom.async_register_panel, HTTP async_register_static_paths and
WebSocket websocket_command/require_admin/async_response. Decorator ordering is
covered by authenticated tests and real frontend runs. Matching official frontend
wheels are `20260930.5` / `20261125.4`. Native sidebar, multi-entry unload/reload,
authorization and no-CDN module serving are tested rather than inferred from docs.

The owner's new **v0.1.2 hardware report on HA 2026.12.0 / AtomOS 2.0.7.h2**
supersedes earlier uncertainty for four-list reading: Smart Domain 1053, Direct
Domain 0, Smart IP 9, Direct IP 0, tunnels 12, Smart IP export/Exact round-trip,
Smart Domain Merge/Exact, complete v2 with matching checksums and original v1
preserved. Counts and file sizes/permissions are observations, not constants.
Nonempty Direct, native file formats, CIDR/ranges, priorities, firmware boundaries
and real session expiry recovery are still unverified. v0.1.3 panel hardware tests
remain pending in HARDWARE_ACCEPTANCE_0.1.3.md; screenshots use synthetic data.

PR #5 reliability review is a correction of the same v0.1.3 panel iteration,
not a new AtomOS feature. The pinned upstream/API audit above remains the evidence
baseline; these changes introduce no additional inferred device behavior. Native
HA Store corruption handling (including automatic rename), executor semantics,
coordinator cache metadata and HA frontend WebSocket ready/disconnected lifecycle
were inspected for the storage/reconnect fixes.

## Issue #6 audit (2026-12-09)

Fetched all three upstream repositories again; HEADs remain eneasz `9454b57d9a044a2a9af484d38e6c60e622bdaea8`, router research `0e13ea9c08257cd63b5576e713e0fcec4e5aecd0`, Node-RED `615de018d90489efe1680e729866fca0bee94a54` (MIT licenses inspected). No upstream runtime code copied. Source files, not only README, reviewed:

- `assets__state.eF2SevIn.js` SHA256 `2b4bb4c26a823561f19f99769c8f0cc1705fa8ea4c927e856f5a726e5bc45e0a`.
- `assets__state.Bl-YjL3W.js` SHA256 `52d030a9725e7f593e81cddbec63501340381092594ee13c945aede7ca9987d6`.
- `assets__index.BEP5kNDm.js` SHA256 `a62285e0fc8603491b1e8350c08dbec6d8a865570487d20d0b9a135e174af331`.
- `assets__index.gHG1NCGy.js` SHA256 `e30a31b0d5a3a5882733a13407bde28ed56f9923039c983e2d61aada9ce93ac1`.

Vendor mode state proves raw `smart/full/disabled`, separate `tunnelCode`, `smartTunnel`, `fullTunnel`; tunnel UI uses `activeNum` and singular `activeIp`, not rule counters. Node selection values `none/random/domain/rr` have vendor labels Regular/Random/Domain-Aware/Round-Robin. Reinitialize handler posts `{tunnelCode}`; switch-node uses `{tunnelCode,currentIp}` and is a distinct mutation. Vendor text mentions three IPs; this is not adopted as a firmware-independent constant. Upstream health inference from missing activeNum/activeIp is deliberately not copied.

Official pages re-fetched: [Mode](https://deeper-network-inc.gitbook.io/deeper-connect-knowledge-base/atom-os-functions/dpn/dpn-mode.md), [Tunnel](https://deeper-network-inc.gitbook.io/deeper-connect-knowledge-base/atom-os-functions/dpn/dpn-tunnel.md). They corroborate UI modes, not a universal wire/API or precedence guarantee. Source samples remain upstream observations; new code has synthetic tests, not owner hardware verification. Deeper Tools code page re-fetched; no new mutation behavior adopted.

Fresh Deeper Tools 4.1 raw download SHA256 `32f6cdea057624ee060d5a8586551e9c7fbd9bf4c3c7907e97293fe1a0368ac3`; code-page extraction differs only by generated downloadURL/updateURL headers. No runtime source was copied.

## Issue #7 presentation audit — 2026-12-09

The principal Deeper upstream revisions remain those refreshed for Issue #6;
no new AtomOS contracts are introduced. Presentation source: flag-icons 7.5.0
(https://github.com/lipis/flag-icons), npm package ISO country metadata, SVG
assets and MIT license inspected. Only iso:true two-letter country assets are
bundled, with local license and distribution safety validation. No website
logos or vendor UI code copied. See UI_UX.md for privacy and evidence.

PR #11 review re-examines the same pinned getDpnMode/nodeLbMode/listTunnels vendor
consumers and upstream fixtures: activeIp's table use is not proof every firmware
returns a singular string. Unsupported optional field types are surfaced per field,
not generalized into a new schema. No endpoint or hardware claim added.

## Issue #8 resource-pack audit — 2026-12-09

Re-fetched upstream HEADs: eneasz/ha-deeper-connect remains
`9454b57d9a044a2a9af484d38e6c60e622bdaea8` (MIT); router research remains
`0e13ea9c08257cd63b5576e713e0fcec4e5aecd0` (MIT research, vendor assets excluded).
Read API `get_apps`/assignment methods, coordinator and platform tests (native
LL/assignment/delete expectations), latest relogin/history commits; research
catalog/probes, normalized apps/appsData and ACL sample **structures**, vendor
state/select/action consumers and h2/h3 history. Neither principal repository
had an open non-PR issue in the current GitHub query; no absence-of-bugs inference.
The research repository has no executable suite; fixtures are not integration HW.

Deeper Tools v4.1 raw script was re-downloaded and searched for native app/pack
support: SHA256 `32f6cdea057624ee060d5a8586551e9c7fbd9bf4c3c7907e97293fe1a0368ac3`.
It remains a reference for domain pagination/import, not a native pack engine;
no code copied or requests intercepted by this project.

Inspected vendor bundles at the pinned research revision:

| Artifact | SHA256 | Finding |
| --- | --- | --- |
| assets__state.BMZevs80.js | `3abade91c2c5e7aba04db104c0bdbc0dee7269ede2ed471cd1a6dffe10f98423` | apps GET, addApp/delApp POST and success handling |
| assets__TunnelSelect.BFqgByhs.js | `f84a9cb62d55df45736d85c7cdb5cfb350e1921806298fc74a4c58d6778bc536` | ZZ Not Set, LL Direct, guarded native tunnel selection |
| assets__actions.CDXTKKH4.js | `d1be1e4a57f8cd5c2425ff9599b9125e1c3f48e032be562f6bede4c151b323bc` | separate per-client Access Control mutations |

Re-fetched official Markdown (paraphrased facts, no vendor assets copied):

- [App Relocator](https://deeper-network-inc.gitbook.io/deeper-connect-knowledge-base/atom-os-functions/app-relocator.md), SHA256 `91cacb13e3c5a6a430d323e96d18c8f53dca293bcd054e1bf8480e8044202623`.
- [Access Control](https://deeper-network-inc.gitbook.io/deeper-connect-knowledge-base/atom-os-functions/access-control.md), SHA256 `fa146abd2fcb4e1213b0dc80afb3304e73b3f3919448aef6da683e56aa1efca9`.

Additional source comparison (no lists/code redistributed):

- [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community/tree/9841dd80a8f23c0281e7c8f1d568037694b3b40c), HEAD `9841dd80a8f23c0281e7c8f1d568037694b3b40c`; inspected LICENSE (MIT © 2018–2019 V2Ray), README rule grammar, main.go parser/export logic and main_test.go (domain/full/regex distinctions). Suffix/regexp/includes/attributes must not be silently reduced to our exact rule model.
- [Loyalsoldier/v2ray-rules-dat](https://github.com/Loyalsoldier/v2ray-rules-dat/tree/9a1fbf47e0a1f673eac87ebe90178db5ecd7d21c), HEAD `9a1fbf47e0a1f673eac87ebe90178db5ecd7d21c`; master LICENSE is GPL v3 (GitHub SPDX GPL-3.0). Read README and .github/workflows/run.yml: generated data combines other repositories, geoip and multiple downloaded lists/transformations. Top-level license alone is not per-dataset redistribution approval; no feed adapter or catalog included.

No new runtime contract or hardware certification. The design separates native
catalog, local packs, private optional observations and future approved writes;
see RESOURCE_PACKS_DESIGN.md. DNS ownership, ACL/routing precedence and actual
appsData rule representation/completeness remain unresolved.

## Issue #16 acceptance correction audit — 2026-12-09

Rechecked current HEADs: eneasz/ha-deeper-connect remains
9454b57d9a044a2a9af484d38e6c60e622bdaea8 (MIT), router research remains
0e13ea9c08257cd63b5576e713e0fcec4e5aecd0 (MIT research; vendor assets excluded).
The earlier API/coordinator/tests/history/license review is retained; re-read
getDpnMode consumers and native UI translation semantics at these revisions.
Vendor state.eF2SevIn.js assigns dpnMode/tunnelCode/smartTunnel/fullTunnel
separately. Vendor index.gHG1NCGy.js explains fullTunnel specifically for Full
Routing mode and Smart backup separately. No vendor source/assets copied.

Deeper Tools v4.1 raw script refetched: SHA256
32f6cdea057624ee060d5a8586551e9c7fbd9bf4c3c7907e97293fe1a0368ac3 (unchanged).
Official [DPN Mode](https://deeper-network-inc.gitbook.io/deeper-connect-knowledge-base/atom-os-functions/dpn/dpn-mode.md)
refetched and read, SHA256
05f3c66cb9b05edaef762dc8cd5c6d5fb3fbb14f25f47bad3433ae6c53ac97e3.
DOC describes Smart/Full/Disabled; these findings do not establish active traffic,
precedence or owner mode-switch hardware validation. No owner mode was changed.

Native HA frontend testing exposed its Intl.DisplayNames polyfill having only
the host language loaded; explicitly requesting ru can then resolve to en.
Country labels are now bundled RU/EN ISO names generated offline with Node
24.22.3 / ICU 78.3 / Unicode 17.0, using the existing 249 ISO flag codes.
Unicode License v3 and both third-party notices are bundled; regeneration is
explicit scripts/update_country_names.mjs, never a runtime request or implicit
build step. Unknown codes stay literal; no geography inferred from tunnel codes.
The project remains MIT for original code. No CDN/favicon/vendor catalog reuse.


PR #17 review follow-up (2026-12-09): rechecked upstream HEADs; eneasz remains
9454b57d9a044a2a9af484d38e6c60e622bdaea8 and router research remains
0e13ea9c08257cd63b5576e713e0fcec4e5aecd0. The previously audited same-day sources
and license findings still apply. Review changes use existing bundled Unicode
labels and cached panel data only, with no new AtomOS contract or copied code.

## v0.1.5 audit (2026-12-14)

Re-fetched upstream HEADs: eneasz 9454b57d9a044a2a9af484d38e6c60e622bdaea8 and router research 0e13ea9c08257cd63b5576e713e0fcec4e5aecd0 unchanged. Re-inspected native state.Bl-YjL3W and index.BEP5kNDm consumer/caller: refreshTunnel POST {tunnelCode}, boolean-like success/reason handling; switchNode sends currentIp as well. Exact SHA256 and unknowns are in TUNNEL_REINITIALIZATION.md. Existing licenses/attribution retained, proprietary assets not copied. No production firmware is added to allowlist without separate owner/API acceptance.

PR #21 review 7704393961: existing pinned vendor consumers show optional stored targets but do not establish absent/null/ZZ/LL as safe explicitly-unset protection for every mode/firmware, nor a canonical physical-device identity across URL aliases. No such inference or new endpoint is introduced. Source evidence remains distinct from hardware proof; conservative write validation and the identity gate are documented in TUNNEL_REINITIALIZATION.md.

## Issue #22 identity refresh — 2026-12-14

Reused refreshed principal refs from #23 audit: ha-deeper-connect `9454b57d9a044a2a9af484d38e6c60e622bdaea8`, router research `0e13ea9c08257cd63b5576e713e0fcec4e5aecd0`. Catalog getDeviceId/hardware-info GET consumers were revisited alongside source/history/licenses/issues; no source establishes reboot/alias/reset stability or distributed writer arbitration. Owner evidence is only the two equal opaque deviceIds in one session on 2.0.7.h2. No raw identifier/capture/proprietary code copied. #18 / PR #20 are research context, not physical identity proof; no changes to Gemini tools in this PR.
## Issue #23 refresh — 2026-12-14

Fetched principal upstream refs again: ha-deeper-connect `9454b57d9a044a2a9af484d38e6c60e622bdaea8`, router research `0e13ea9c08257cd63b5576e713e0fcec4e5aecd0` unchanged. Revisited source, tests/catalog, licenses/history/issues and #8 design. Vendor Query `assets__index.DstDD4yz.js` SHA256 `61ee567a982ae16ea255e319c7ffe4ff6f89aff3e997a87295eeaee2ee45d199`; Logs `assets__index.Dr-ktp7K.js` SHA256 `88e69a9e21b20cf5a171e28a47ae8d5b70e5026b3492f16a45fa654b052d928f`. Proprietary assets not copied. App Relocator/ACL source findings remain as in Issue #8; priority unresolved. DeeperTools 4.1 reference hash remains in sources table; no unsafe TLS/retry practices reused. Official KB prior dated evidence does not establish a new firmware contract. PR #20 head `b55d6b02a5a107028e8d17f97877029d799057d3` reviewed including follow-up baseline default-route fixes; no owner trial/root cause asserted. Selected unchanged offline analyzer + tests/fixture reused, no wholesale merge, duplicate collector or proprietary lists. Runtime native Query/log calls deferred pending safe real fixtures/consumption evidence.

## Native Query / Issue #27

Issue #27 refresh: upstream HEADs rechecked, eneasz 9454b57d9a044a2a9af484d38e6c60e622bdaea8 and router research 0e13ea9c08257cd63b5576e713e0fcec4e5aecd0 unchanged. Re-read native assets__index.DstDD4yz.js SHA256 61ee567a982ae16ea255e319c7ffe4ff6f89aff3e997a87295eeaee2ee45d199: fixed GET and routingAddress; renderer uses domain||ip, ZZ → routingNotFound, appends blocked; it ignores user and has no dataplane evidence. Runtime narrows sentinel interpretation to hardware corroborated false/false combination. Existing source/license/issue/history audit retained; no proprietary assets copied. PR20 remains unmerged; selected existing offline tools untouched. No evidence establishes runtime IP-index sync or policy-precedence cause.

## P0 refresh — 2026-12-17

Refetched upstream heads: eneasz/ha-deeper-connect `9454b57d9a044a2a9af484d38e6c60e622bdaea8` (MIT); lReDragol/deeper-router-api-research `0e13ea9c08257cd63b5576e713e0fcec4e5aecd0` (MIT research, vendor assets excluded). Reviewed current source, relogin tests, location helpers, history/license and issue evidence in Stage A; no new revision since audit. Deeper Tools 4.1 raw SHA256 `32f6cdea057624ee060d5a8586551e9c7fbd9bf4c3c7907e97293fe1a0368ac3`: hardcoded map/active-node choices not copied. Native domain consumer SHA256 `f045d14feb09797b545ef0da86a6ae71822bd21af505409863834aa30f2dbf82`; IP consumer `b2f83cd2be04cde155cf989602b06d3872625d46cb43b04aaeae2bbc9740a61c`. Add/edit consumers send resource+tunnel / old+new tunnel, not proof of four-field CSV import semantics. listTunnels/listTunnelOptions source fields are evidence candidates; only existing listTunnels runtime read used. Native multipart/download endpoints were not invoked. Official domain/IP guides describe UI target choice, not native file bytes or duplicate/update/replace semantics. No proprietary assets copied.

Stage A reports: Issue #29 comments 7806364350 and 7806378682; review7806690145 and full hardware supplement7806944024. Reused #18 offline research/#23 inventory/#27-28 Query boundaries, without importing all PR20 or claiming a Gemini cause. See P0_TARGET_METADATA.md for remaining evidence gaps.

## P1a · 2026-12-22

Rechecked GitHub HEADs for eneasz/ha-deeper-connect and lReDragol/deeper-router-api-research.
Both match the P0 pins above. Revisited client locking and the native
assets__index.DstDD4yz.js single-resource routingAddress caller (same SHA256
as the Issue 27 audit). The local Deeper Tools asset still matches the 4.1
digest above. No vendor bulk contract inferred. Batching is local orchestration
of existing validated calls. No vendor files included.
