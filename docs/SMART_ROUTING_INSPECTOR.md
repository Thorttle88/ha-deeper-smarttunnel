# Smart Routing Inspector (Issue #23)

Admin panel → **Route diagnostics / Диагностика маршрутов**. Paste one literal IP
or domain per line, or load a UTF-8 text file; optional BOM. Maximum 100 lines and
30,000 UTF-8 bytes. No URLs, wildcards, CIDR/ranges or zone IDs. IDNA domains and
IPv6 literals normalize using the existing backend models; duplicates coalesce.
Invalid lines report safe line numbers without echoing rejected text.

**Inspect cached configuration** uses only the selected entry's coordinator
snapshot. It never probes submitted resources, queries DNS or rereads AtomOS.
The result separates exact rules, possible parent/subdomain overlaps (no proven
inheritance), exact Smart/Direct conflicts, possible conflicting overlaps and
tunnels absent from the inventory. Up to 30 overlaps per resource are displayed;
the total and truncation remain explicit. Unknown/unavailable categories are not
empty lists. A missing exact manual rule does **not** imply Direct or failure.

The four routing categories are only one layer. App Relocator, built-in rules,
Access Control and global mode can affect routing; their priority is unverified.
The Inspector does not equate rule presence or native Query with an actual request
route. Capacity and headroom are unknown: no guessed 1000/1024 limit.

## Scoped proposal

Select Smart Domain or Smart IP and an explicit tunnel from the current list.
Blank region/country preserve existing metadata; for new records these are
optional manually supplied opaque codes. Geography is never inferred. **Calculate scoped Merge Preview** uses the common backend planner,
category fingerprint and diff engine; no Exact, Apply, deletions or cross-category
Direct moves. Other resource types are explicitly counted as excluded. Conflicts
are shown for separate review, not automatically resolved. Counts of unchanged
rows refer only to the supplied scope, while source/target totals are category
sizes. Download the JSON diff using the existing report control.

A stale/unavailable coordinator blocks proposal generation; inspection may still
show an explicitly stale last-success snapshot. Inputs, device, target and request
ID bind async results; late answers and file loads are discarded after context
changes/disconnect. Later cache updates mark old reports as stale; regenerate.
No lists or results are persisted, put in Recorder or diagnostic logs. The existing
admin-only WS privacy filter redacts requests/results. Clear the input or leave
the browser when finished with private lists; downloaded reports are private too.

## Native evidence gate and #18 reuse

Source audit pins and limitations: [UPSTREAM_RESEARCH](UPSTREAM_RESEARCH.md).
Query uses GET `/api/smartRoute/getRoutingRecord/{domain|ip}` with query parameter
`routingAddress` in vendor code. Real response fixtures and error/not-found
contracts are still needed; **runtime Query is disabled**. Smart Route Logs reads
`/api/inform`; source alone cannot establish whether it consumes records, retention,
ordering or completeness. **No collector, automatic polling or endpoint call.**
Owner fixtures must redact resources/identifiers/cookies before sharing. Logs need
an independently verified safe contract, explicit bounded owner launch and limits.

Reuse of PR #20 (`b55d6b02a5a107028e8d17f97877029d799057d3`): the unchanged
`scripts/research/compare_trials.py`, its 20 synthetic tests and synthetic metadata
fixture are brought forward, without merging the research branch. The existing
Windows protocol/PowerShell baseline stays in [PR #20](https://github.com/Thorttle88/ha-deeper-smarttunnel/pull/20);
there is no second collector. For private, explicitly gathered Smart/Full/App
metadata (schema 1), run offline:

```sh
python scripts/research/compare_trials.py PRIVATE_INPUT.json NEW_PRIVATE_OUTPUT.json
```

Use aliases, not raw domains/IPs/URLs. Exact schema, size/trial/row bounds and
confounders are enforced; output is create-new. Condition/exit/topology differences
are not causes; Query-only is not traffic evidence; HTTP success is not application
success. Gemini is an example investigation, never a hardcoded resource pack.
No private input/output belongs in GitHub. See the synthetic fixture for format.

## WebSocket and architecture

Existing admin command `deeper_smarttunnel/panel`, actions:

- `inspect`: `entry_id`, `resources` → rows/errors/category statuses/evidence gates,
  safe coordinator metadata. Pure computation executes in the HA executor.
- `inspect_preview`: same plus `category` (Smart only), `tunnel`, optional
  `region`/`country` → scoped Merge diff, fingerprint, excluded/conflicting resources.

No new service contract, config migration, entity ID, backup format or firmware
allowlist change. Responses retain the existing 8 MB bound. Resources max 30 KB;
100 resource × 30 overlap display bounds prevent unbounded result growth.

## Install, rollback and owner acceptance

Install the PR CI runtime ZIP's `custom_components/deeper_smarttunnel` directory
into HA config, replacing the integration directory; restart HA, hard-refresh the
panel. No HACS release/tag is published. Preserve HA config/private storage. Roll
back to the previous approved main ZIP and restart; no storage migration needed.

On hardware, first verify five sensors, four category counts, TLS/session and
existing CSV/backups. Inspect a private known exact rule, Smart/Direct overlap,
unknown tunnel and missing exact rule; verify no network probes and no false route
claim. Check RU/EN, mobile/themes, mixed input exclusions, Merge conflicts,
stale device, entry switch and delayed answers. All mutation gates remain locked.
Native Query/not-found/error fixtures and log-consumption/retention research remain
open; real Smart/Full/App matched trials from #18 still require individually
approved mode changes. CI/synthetic UI screenshots are not hardware certification.
