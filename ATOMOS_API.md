# AtomOS API evidence

Source: Deeper Tools v4.1 by lReDragol, MIT, https://greasyfork.org/ru/scripts/527972-deeper-tools/code . Verify against actual firmware before enabling mutations.

| Method | Path | Payload / response |
|---|---|---|
| POST | /api/admin/login | {"username":"admin","password":"<secret>"} |
| GET | /api/smartRoute/getRoutingWhitelist/domain?pageNo=1&pageSize=100 | Object with list of domainName, regionCode, countryCode, tunnelCode |
| GET | /api/smartRoute/getRoutingBlacklist/domain | Paginated list; verify schema |
| GET | /api/smartRoute/listTunnels | Array; tunnelCode, regionCode, countryCode, activeNum |
| POST | /api/smartRoute/addToWhitelist/domain | {"domainName":"example.com","tunnelCode":"US"} |
| POST | /api/smartRoute/deleteFromWhitelist/domain | ["example.com"] |
| POST | /api/smartRoute/editWhiteEntry/domain | {"domainName":"example.com","fromTunnelCode":"LV","toTunnelCode":"US"} |

Only whitelist pagination is confirmed in the maintainer's reported hardware test: 1053 unique records, no duplicates. Other endpoints above are sourced from the userscript, not hardware-verified. Authentication/session semantics and application-level response codes remain unknown. No firmware version confirmed. Do not invent endpoints for reboot or DPN mode.

Regression scenario: штатный импорт 955 записей не меняет исходные 1053; DPN.CustomDomain.reachedMax. Synthetic target: delete 110, add 12, retain 943. No verified hard limit. CSV example (synthetic): `example.com,AMN,US,US`.
## Review evidence and defensive compatibility policy (2026-12-07)

- Official [AtomOS FAQ — How do I access AtomOS?](https://deeper-network-inc.gitbook.io/deeper-connect-knowledge-base/faq/atomos): “Once you have successfully set up the device, please go to the link for AtomOS at 11.22.33.44 or 34.34.34.34.” The same FAQ repeats both addresses for browser access. These two **management aliases** alone are explicitly allowlisted despite being public-looking addresses. The user must verify local interception/routing; HTTP cannot authenticate physical hardware. No additional public address is inferred from this evidence.
- Deeper Tools v4.1 also lists exactly these hosts in `@match` and `ALLOWED_HOSTS`. Reviewed source: [userscript](https://greasyfork.org/scripts/527972-deeper-tools/code/Deeper%20Tools.user.js), SHA-256 `32f6cdea057624ee060d5a8586551e9c7fbd9bf4c3c7907e97293fe1a0368ac3`. No source code was copied into the integration.
- In `fetchAllPagesViaFetch`, upstream accesses `d.list` and uses `list.length < PAGING.SIZE` to stop. Its XHR/fetch interceptors then construct `{ ...template, list: deduped, total: deduped.length }`. Consequently **the userscript creates `total`; this is not evidence that AtomOS returns `total`**. Its other readers also use a short-page heuristic. An absent/short list is not sufficient proof that an unknown firmware honored the requested page size or returned its full state. The alpha returns the distinct `completeness_unproven` diagnostic when no total is available; it does not invent a second endpoint, a total field, or an empty inventory.
- Where an integer total is supplied, the alpha verifies all pages, duplicates, consistency and a final empty page. Optional `pageNo`/`pageSize` echoes are accepted only if integer values equal the request. This is a conservative compatibility **validation policy**, not a hardware-observed response contract. Unknown metadata/status-code semantics still fail with a structural diagnostic until evidenced. Explicit error indicators are recognized; numeric `code=0` or `code=200` is not guessed to imply success.
- Cookie/session/application-code semantics remain unverified. A protected HTTP 401/403 is treated as session expiry: one serialized login followed by a fresh complete read, then HA reauth on another authorization rejection. HTML/unknown JSON are format errors, not guessed session-expiry signals. A timeout does not trigger a blind repeat of login POST.
- Safe HA diagnostics exports known field names and types, not raw values or arbitrary keys. Only the exact known `DPN.CustomDomain.reachedMax` code can be retained, with no capacity inference. Sanitized real-firmware evidence is still needed before broadening contracts or enabling writes.
