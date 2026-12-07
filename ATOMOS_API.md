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