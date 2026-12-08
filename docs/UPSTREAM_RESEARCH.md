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
