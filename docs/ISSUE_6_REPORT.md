# Issue #6 report

Source: https://github.com/Thorttle88/ha-deeper-smarttunnel/issues/6
Base: main after PR #5 (`c816b94`). Version remains 0.1.3-alpha.

- Separate immutable operational observations in operational.py / Snapshot retain
  the tunnel-code contract and existing backups; runtime enables only two new GETs.
- DPN raw enum/targets and node-selection values are validated from inspected
  vendor state/UI and upstream samples. Each has independent status/time/stale
  retained values. Invalid extras do not become zero or destroy valid routing.
- Tunnel region/country, activeNum and reported activeIp reuse listTunnels; rule
  counts/shares remain separate, with search/sort and routing links. No fabricated
  health, geolocation, latency, per-node catalog or fixed count of nodes.
- GET manual refresh remains a read. No refreshTunnel/switchNode/global DPN/Kill
  Switch/routing mutation API or inactive button is provided.
- docs/DPN_TUNNELS.md describes source evidence, the unimplemented write contract,
  separate owner gate and hardware plan. Source hashes/revisions/licenses recorded
  in UPSTREAM_RESEARCH; API/feature matrix and roadmap amended.

Validation: initial full Python regressions 396/400 passed (15 new cases; 86 HA12
warnings retained); all 20 browser workflows passed, including independent
operational-unavailable/recovery coverage. Both HA/record
size combinations are exercised by unchanged full CI. Latest actual CI results
and reviewed commit SHA are recorded in the PR. No hardware verification claimed.

Installation/rollback: use current PR runtime ZIP or branch directory, replace
only the integration folder, restart HA and hard-refresh; keep existing entry,
credentials/TLS/sensor registries/storage. Roll back to main's folder and restart;
backup v1/v2 and history are unchanged. Screenshot uses synthetic documentation IPs.

Potential reinitialize is NOT enabled. Owner decision is requested separately in
Issue #6 before any future mutation implementation/hardware action, not as a
blocker for this completed read-only scope.

PR #11 review follow-up: independent optional-field validation and explicit
unavailable field names preserve other tunnel counts; DnsError propagates rather
than becoming optional failure. Nine additional regressions cover mixed field
representations and four DNS read boundaries. Current CI/report is in PR comments.
