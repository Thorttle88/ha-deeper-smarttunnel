# AtomOS API evidence

Independent research, not a vendor API specification. Primary upstream: [Deeper Tools v4.1 by lReDragol](https://greasyfork.org/ru/scripts/527972-deeper-tools/code), MIT. No userscript source code is copied into the integration. No routing writes are implemented.

## Evidence levels

| Level | Meaning | Current status |
|---|---|---|
| 1 — upstream source | Contract inferred from Deeper Tools | Endpoints/payloads below; not equivalent to hardware verification |
| 2 — owner observation | Owner reported responses on a real device/browser or Windows | Whitelist, tunnels, unauthorized response, DNS/TCP and certificate observations below |
| 3 — independent request | Direct diagnostic scripts reported by the owner | New HA Core 2026.12.0 DNS/RSA/cookie/API checks below; old browser interception caveat remains |
| 4 — integration on HA | Verified through this integration release from HA Core | **v0.1.1 installation/testing pending**; diagnostic scripts do not prove this release |
| 5 — unresearched | No sufficient evidence | Other firmware keys/compatibility, SAN/full certificate chain, extra field semantics and other application-code contracts |
| 6 — implementation policy | Defensive behavior, not an observed firmware contract | URL/DNS/TLS restrictions, completeness checks and error classification |

Owner observations must not be promoted to level 3 or 4 merely because responses match synthetic tests. A successful browser or Windows query does not prove availability or certificate trust from HA Core.

## Endpoints from upstream (level 1)

| Method | Path | Payload / response inferred from source |
|---|---|---|
| POST | /api/admin/login | {"username":"admin","password":"<RSA-OAEP Base64>"}; success:true plus protected read |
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

A whitelist GET with browser `fetch` option `credentials: omit` returned **HTTP 401 Unauthorized** and a JSON object with boolean `notAuthenticated`. This supports the existing HTTP-status recovery policy; no additional success semantics for the boolean are inferred. The earlier browser observation did not establish login semantics; the newer direct-script evidence is recorded below. No raw owner responses, cookies or credentials are retained here.

### DNS, TCP and certificate observations

- Windows resolved the exact name `local.deeper.network` to A record `34.34.34.34`, TTL **2 seconds**.
- Windows reported successful TCP connectivity to that name/address on port **443**. These management aliases are public-looking standard AtomOS addresses, not personal LAN settings.
- The owner's browser considered `https://local.deeper.network` protected, while `https://11.22.33.44` displayed a certificate warning; access to the latter had previously been allowed manually.
- Reported leaf Subject CN: `local.deeper.network`; Organization: Deeper Network Inc.; OU: R&D. Issuer CN: `www.deeper.network`, same organization/OU. Reported validity: **2026-06-21 through 2027-07-21**, valid at the time of the report.
- **SAN and the full chain have not been researched.** Do not call the leaf self-signed without chain evidence. Name mismatch or other verification differences are possible explanations for the IP warning, not established causes. Browser trust/exception state does not establish Python/HA trust.
- No owner certificate, certificate fingerprint or personal Windows/LAN configuration is stored in this repository. That browser report did not establish HA Core behavior. New DNS/login diagnostic scripts are recorded below; strict certificate trust of the installed integration still needs owner verification.

The official [AtomOS FAQ](https://deeper-network-inc.gitbook.io/deeper-connect-knowledge-base/faq/atomos) lists `11.22.33.44` and `34.34.34.34` for browser access; upstream `@match`/`ALLOWED_HOSTS` lists both too. The exact hostname `local.deeper.network` is admitted based on the owner's new observation; this does not allow other `deeper.network` names.

## Defensive implementation policy (level 6)

- Prefer `https://local.deeper.network` with **strict** TLS. Keep the hostname in URL/Host/SNI; the connector uses validated numeric DNS answers without replacing the URL. Allow only the exact AtomOS hostname, two explicit management IPs, RFC1918/ULA literals and validated `.local` names. Reject mixed/unsafe answers, redirects and environment proxies. Pin the first allowed DNS address set per client; repeated identical answers are safe regardless of short TTL. New addresses require verified entry reload.
- TLS is individual per entry: strict (chain/name/date verification); fingerprint (SHA-256 of the entire leaf DER certificate via aiohttp.Fingerprint); insecure (explicit user consent, encrypted but no identity verification). No automatic pin acquisition, global trust changes or fallback to insecure/HTTP. TLS failure categories are based on library classes/verification codes, never guessed from endpoint names.
- Require validated list records, consistent integer total and final empty page. Missing total returns `completeness_unproven`; optional integer `pageNo`/`pageSize` echoes must match the request. Reject duplicates, inconsistent totals, unknown status-code semantics and malformed responses. Bounds are **client safety bounds**, not device rule limits.
- A protected HTTP 401/403 triggers one serialized login and a full read from page 1. Repeated authorization rejection latches failure and invokes HA reauth, preserving TLS policy. HTML/unknown JSON are not guessed session expiry; login POST is not blindly retried after timeout.
- Safe structural diagnostics includes only allowlisted field names/types, including `addedByUser`, `activeNum`, `activeIp`, `notAuthenticated`. Values, unknown keys, URLs and TLS certificate pins are excluded. Only the exact known `DPN.CustomDomain.reachedMax` error may be retained, without interpreting a capacity limit.

Regression scenario: штатный импорт 955 записей не меняет исходные 1053; `DPN.CustomDomain.reachedMax`. Synthetic planning target: delete 110, add 12, retain 943. No verified hard limit. CSV example (synthetic): `example.com,AMN,US,US`.


## v0.1.1 owner diagnostic evidence (2026-12-08)

The owner reports direct diagnostic scripts in **HA Core 2026.12.0 / aiohttp 3.14.5**, distinct from browser userscript observations and from validation of the new integration release:

- DefaultResolver selected AsyncResolver and intermittently raised `OSError(None, 'DNS server returned answer with no data')`. **ThreadedResolver** returned the standard AtomOS address 34.34.34.34 for AF_INET and AF_UNSPEC. The implementation now chooses that system resolver explicitly, without weakening answer filtering or pinning.
- The public RSA key extracted from AtomOS `auth.BlFP3fCu.js` was supplied by the owner and confirmed by successful device authentication. `auth.py` contains this public protocol key, not a private key or user credential. No key discovery endpoint or automatic update is invented.
- Password contract: **RSA-2048 / OAEP SHA-1 / MGF1 SHA-1 / label=None**, UTF-8 input, Base64 ciphertext. Maximum OAEP plaintext for this contract is 214 bytes. SHA-1 here is the required OAEP parameter, not a password hash chosen by the integration. No fallback to plaintext is allowed.
- POST `/api/admin/login`, application/json, fields username/password: HTTP **200** with boolean `success: true`, one cookie observed in the isolated CookieJar. The code does not require a fixed cookie name/count and does not invent JWT/Bearer authentication. Positive login is still checked with complete protected reads.
- Empty JSON: HTTP **400** (required username/password). A plaintext-password request: HTTP **500** with a `decryptionError` field. Protected reads without a valid session: HTTP **401**. `decryptionError` is an authentication/protocol category, not device unavailability. Unknown/missing/nonboolean success is not accepted; explicit false rejects login.
- After RSA login, GET listTunnels: HTTP 200, **12 array entries**. GET whitelist page 1/pageSize 100: HTTP 200, integer **total 1053**, **100 records**. This confirms total for that diagnostic session; earlier pages 11/12 retain their separate browser evidence level. Complete pagination and the sentinel are still mandatory in the integration.

Additional source: [eneasz/ha-deeper-connect](https://github.com/eneasz/ha-deeper-connect), [API recipe](https://github.com/eneasz/ha-deeper-connect/blob/main/custom_components/deeper_connect/api.py), MIT, copyright 2026 eneasz. It corroborates RSA-OAEP SHA-1 and success/cookie login. The project warns about device login lockout; we retain serialized, bounded reauthentication and rejection latching. Its `ssl=False`, raw error strings, writes and broader endpoints are **not adopted**. See THIRD_PARTY_NOTICES.md for retained attribution/license. Deeper Tools remains the domain-management research source; its mutations are not enabled.

Strict response rules outside LOGIN are unchanged: `success:true` is recognized for login only, not as a generic protected-API success envelope. Request/response payloads, ciphertext, cookies and arbitrary exception text never enter diagnostics. Safe metadata includes operation, HTTP status, allowlisted exception class and known code names. No new release hardware success is claimed before owner installation.

## v0.1.2 routing inventory audit

The new [API inventory](docs/ATOMOS_API.md), [feature matrix](docs/ATOMOS_FEATURE_MATRIX.md)
and [source audit](docs/UPSTREAM_RESEARCH.md) document all four routing categories,
165 discovered method operations and exact evidence boundaries. Vendor domain/IP JS
confirms GET `getRoutingBlacklist/domain`, `getRoutingWhitelist/ip` and
`getRoutingBlacklist/ip` under `/api/smartRoute`, their page parameters and list/total
consumers. Official documentation identifies Direct as direct traffic, not blocking.
Successful Direct/IP hardware responses have not yet been supplied; those sections
fail closed as unavailable on incompatible/partial responses. No minimum firmware
version, CIDR/range representation or native export file schema is assumed.

The shared validator now reads all four categories; HA enables expanded inventory.
An optional software-info GET retains only a bounded softwareVersion for context.
Smart Domain remains mandatory for the existing session/preview contract. New
category failures yield an explicitly partial snapshot; authentication/security
failures still propagate and use existing recovery/reauth. Counts never substitute
zero for an unknown/unavailable category. Backup v2 lives alongside v1; v1 is read
and copied without deletion. Complete means four routing categories, not full AtomOS.


## Owner hardware acceptance of v0.1.2 and v0.1.3 boundary

The maintainer subsequently confirmed v0.1.2 on HA 2026.12.0 / AtomOS 2.0.7.h2:
four-list complete reading (Smart Domain 1053, Direct Domain 0, Smart IP 9,
Direct IP 0), 12 tunnels, Smart IP export/Exact, Smart Domain previews and verified
complete v2 with intact v1. RSA/Cookie/DNS/TLS fingerprint and entry-preserving HACS
update were confirmed. Earlier statements that Direct/IP hardware captures were
pending describe the prior research stage. Empty Direct does not prove nonempty
Direct support. No native export file format, CIDR/range representation, precedence,
firmware range or real session expiry recovery claim follows from this report.

v0.1.3 adds a local HA panel and backup history without new AtomOS methods. See
[panel protocol](docs/MANAGEMENT_PANEL.md), [source audit](docs/UPSTREAM_RESEARCH.md)
and [outstanding hardware tests](docs/HARDWARE_ACCEPTANCE_0.1.3.md).
