# AtomOS API evidence

Independent research, not a vendor API specification. Primary upstream: [Deeper Tools v4.1 by lReDragol](https://greasyfork.org/ru/scripts/527972-deeper-tools/code), MIT. No userscript source code is copied into the integration. No routing writes are implemented.

## Evidence levels

| Level | Meaning | Current status |
|---|---|---|
| 1 — upstream source | Contract inferred from Deeper Tools | Endpoints/payloads below; not equivalent to hardware verification |
| 2 — owner observation | Owner reported responses on a real device/browser or Windows | Whitelist, tunnels, unauthorized response, DNS/TCP and certificate observations below |
| 3 — independent request | Device query confirmed without userscript interceptors | **Not established**: the owner has not confirmed that Deeper Tools interceptors were disabled |
| 4 — integration on HA | Verified through this integration from Home Assistant Core | **Not established**: owner installation/testing pending |
| 5 — unresearched | No sufficient evidence | Firmware compatibility, SAN/full certificate chain, extra field semantics, application success/error-code contracts |
| 6 — implementation policy | Defensive behavior, not an observed firmware contract | URL/DNS/TLS restrictions, completeness checks and error classification |

Owner observations must not be promoted to level 3 or 4 merely because responses match synthetic tests. A successful browser or Windows query does not prove availability or certificate trust from HA Core.

## Endpoints from upstream (level 1)

| Method | Path | Payload / response inferred from source |
|---|---|---|
| POST | /api/admin/login | {"username":"admin","password":"<secret>"}; validate via protected read |
| GET | /api/smartRoute/getRoutingWhitelist/domain?pageNo=1&pageSize=100 | Object with list of domainName, regionCode, countryCode, tunnelCode |
| GET | /api/smartRoute/getRoutingBlacklist/domain | Paginated list; schema unverified; not used by alpha |
| GET | /api/smartRoute/listTunnels | Array; tunnelCode, regionCode, countryCode, activeNum |
| POST | /api/smartRoute/addToWhitelist/domain | {"domainName":"example.com","tunnelCode":"US"}; not implemented |
| POST | /api/smartRoute/deleteFromWhitelist/domain | ["example.com"]; not implemented |
| POST | /api/smartRoute/editWhiteEntry/domain | {"domainName":"example.com","fromTunnelCode":"LV","toTunnelCode":"US"}; not implemented |

Reviewed [userscript](https://greasyfork.org/scripts/527972-deeper-tools/code/Deeper%20Tools.user.js) SHA-256: `32f6cdea057624ee060d5a8586551e9c7fbd9bf4c3c7907e97293fe1a0368ac3`.

`fetchAllPagesViaFetch` accesses `d.list` and stops on `list.length < PAGING.SIZE`. Its fetch/XHR interceptors construct `{ ...template, list: deduped, total: deduped.length }`: the userscript **can synthesize total**. The owner's later observation of total is recorded below, but direct firmware origin remains unconfirmed until interceptor-free testing. The integration does not synthesize missing totals or infer success from a short/missing list.

## Owner's device observations (level 2)

### Whitelist

GET `/api/smartRoute/getRoutingWhitelist/domain?pageNo=1&pageSize=100` returned HTTP 200 with integer-number `total` and array `list`. Each record contained `domainName`, `regionCode`, `countryCode`, `tunnelCode`.

| Page | Records | total |
|---|---:|---:|
| 1 | 100 | 1053 |
| 11 | 53 | 1053 |
| 12 | 0 | 1053 |

A previous owner report counted 1053 unique records with no duplicates. The observed empty twelfth page matches the integration's sentinel check. Interceptor-free origin of these responses has **not** been confirmed.

### Tunnels

GET `/api/smartRoute/listTunnels` returned HTTP 200 and a JSON array with **12** entries:

| Field | Observed JSON type | Interpretation in alpha |
|---|---|---|
| tunnelCode | string | Validated code used for inventory and preview selection |
| regionCode | string | Structural evidence only |
| countryCode | string | Structural evidence only |
| addedByUser | boolean | Semantics unresearched; no entity/state invented |
| activeNum | number | Semantics unresearched; no health/capacity inference |
| activeIp | string | Values never exported to diagnostics or entities |

### Authorization

A whitelist GET with browser `fetch` option `credentials: omit` returned **HTTP 401 Unauthorized** and a JSON object with boolean `notAuthenticated`. This supports the existing HTTP-status recovery policy; no additional success semantics for the boolean are inferred. Application-level login/session formats remain unresearched. No raw owner responses, cookies or credentials are retained here.

### DNS, TCP and certificate observations

- Windows resolved the exact name `local.deeper.network` to A record `34.34.34.34`, TTL **2 seconds**.
- Windows reported successful TCP connectivity to that name/address on port **443**. These management aliases are public-looking standard AtomOS addresses, not personal LAN settings.
- The owner's browser considered `https://local.deeper.network` protected, while `https://11.22.33.44` displayed a certificate warning; access to the latter had previously been allowed manually.
- Reported leaf Subject CN: `local.deeper.network`; Organization: Deeper Network Inc.; OU: R&D. Issuer CN: `www.deeper.network`, same organization/OU. Reported validity: **2026-06-21 through 2027-07-21**, valid at the time of the report.
- **SAN and the full chain have not been researched.** Do not call the leaf self-signed without chain evidence. Name mismatch or other verification differences are possible explanations for the IP warning, not established causes. Browser trust/exception state does not establish Python/HA trust.
- No owner certificate, certificate fingerprint or personal Windows/LAN configuration is stored in this repository. DNS, routing and certificate trust from **HA Core itself remain unverified**.

The official [AtomOS FAQ](https://deeper-network-inc.gitbook.io/deeper-connect-knowledge-base/faq/atomos) lists `11.22.33.44` and `34.34.34.34` for browser access; upstream `@match`/`ALLOWED_HOSTS` lists both too. The exact hostname `local.deeper.network` is admitted based on the owner's new observation; this does not allow other `deeper.network` names.

## Defensive implementation policy (level 6)

- Prefer `https://local.deeper.network` with **strict** TLS. Keep the hostname in URL/Host/SNI; the connector uses validated numeric DNS answers without replacing the URL. Allow only the exact AtomOS hostname, two explicit management IPs, RFC1918/ULA literals and validated `.local` names. Reject mixed/unsafe answers, redirects and environment proxies. Pin the first allowed DNS address set per client; repeated identical answers are safe regardless of short TTL. New addresses require verified entry reload.
- TLS is individual per entry: strict (chain/name/date verification); fingerprint (SHA-256 of the entire leaf DER certificate via aiohttp.Fingerprint); insecure (explicit user consent, encrypted but no identity verification). No automatic pin acquisition, global trust changes or fallback to insecure/HTTP. TLS failure categories are based on library classes/verification codes, never guessed from endpoint names.
- Require validated list records, consistent integer total and final empty page. Missing total returns `completeness_unproven`; optional integer `pageNo`/`pageSize` echoes must match the request. Reject duplicates, inconsistent totals, unknown status-code semantics and malformed responses. Bounds are **client safety bounds**, not device rule limits.
- A protected HTTP 401/403 triggers one serialized login and a full read from page 1. Repeated authorization rejection latches failure and invokes HA reauth, preserving TLS policy. HTML/unknown JSON are not guessed session expiry; login POST is not blindly retried after timeout.
- Safe structural diagnostics includes only allowlisted field names/types, including `addedByUser`, `activeNum`, `activeIp`, `notAuthenticated`. Values, unknown keys, URLs and TLS certificate pins are excluded. Only the exact known `DPN.CustomDomain.reachedMax` error may be retained, without interpreting a capacity limit.

Regression scenario: штатный импорт 955 записей не меняет исходные 1053; `DPN.CustomDomain.reachedMax`. Synthetic planning target: delete 110, add 12, retain 943. No verified hard limit. CSV example (synthetic): `example.com,AMN,US,US`.
