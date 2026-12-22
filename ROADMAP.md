# Roadmap

- Bootstrap: documentation, architecture and branding.
- v0.1.0-alpha: implemented read-only API client, config flow, coordinator, sensors, CSV parsing, previews, local backups, tests and CI in the task branch. Tested with mocked APIs and isolated synthetic HTTPS on HA 2026.10.4 / Python 3.14; hardware validation and maintainer review pending. Unreleased.
- v0.1.1-alpha: ThreadedResolver and confirmed RSA/cookie authentication fixes; safe operation-level diagnostics, HA 2026.12.0 regression testing and branding verification. Owner diagnostic scripts confirmed the protocol; installed-release hardware testing remains pending.
- v0.1.2-alpha: expanded four-category read-only inventory, source/API/feature audit, category-scoped CSV previews/exports, count sensors and verified Backup v2 alongside v1. Owner hardware validation subsequently confirmed HA 2026.12.0 / AtomOS 2.0.7.h2 with empty Direct lists and nine Smart IP records. Nonempty Direct, native file formats, session expiry and cross-firmware boundaries remain open.
- v0.1.3-alpha: native admin-only read-only management panel, cached category views, local CSV/JSON downloads and Preview, append-only backup history with verified migration/retention/comparison/deletion, real HA/Chromium visual acceptance with synthetic data. Hardware acceptance of the new panel remains pending; outstanding v0.1.2 checks move to its acceptance plan.
- v0.1.4-alpha (prepared, unreleased): consolidation of approved #10–#13 and version metadata; merge only after owner confirmation. Resource packs remain design-only; AtomOS stays read-only. See docs/MERGE_PREPARATION_0.1.4.md.
- v0.2.0: **backup history must be implemented and verified before enabling any routing mutations** (versioned retained snapshots, safe retention and explicit selection for an approved recovery plan); then verified mutations, incremental synchronization, recovery and operation journal. v0.1.3 implements retained history; it must still pass owner acceptance before any future approved mutation executor.
- v0.3: administrative panel, domain and tunnel management.
- v0.4: service profiles, conflict detection and automations.
- v0.5: monitoring and DPN mode/reboot only after API research.
- v1.0: verified hardware compatibility, regression testing and stable release.

Each phase requires passing applicable tests and explicit maintainer approval for hardware writes and releases.
PR #5 review gate for v0.2 writes: independently journal deletion intent; reconcile/verify history after crashes, validate protected full payloads, complete the new hardware recovery/cache/async acceptance cases. v0.1.3 remains read-only; passing synthetic tests does not authorize writes.

## Assigned development order (GitHub #9 → #6 → #7 → #8)

1. [#9](https://github.com/Thorttle88/ha-deeper-smarttunnel/issues/9): GitHub task/specification/review workflow, documentation only.
2. [#6](https://github.com/Thorttle88/ha-deeper-smarttunnel/issues/6): verified read-only DPN/tunnel operational data; separately document future reinitialize and owner approval gate.
3. [#7](https://github.com/Thorttle88/ha-deeper-smarttunnel/issues/7): UI/UX after or explicitly coordinated with #6 navigation. If stacked before owner merge, declare PR base/dependency explicitly.
4. [#8](https://github.com/Thorttle88/ha-deeper-smarttunnel/issues/8): independent resource-pack research/design, no runtime/catalog/collector implementation.

Each Issue gets its own branch/PR; this order does not authorize merges, tags,
releases or device writes. Resource-pack research may be independent, but the
current assignment requests it after UI/UX. See docs/GITHUB_WORKFLOW.md.

Issue #6: read-only DPN/tunnel operational observations proposed; reinitialize contract documented separately in docs/DPN_TUNNELS.md. Owner decision/hardware confirmation required before any write implementation. UI #7 coordinates on this navigation.

- Issue #7: compact, local-asset HA panel presentation; owner visual/hardware
  acceptance remains required. Resource-pack research follows separately (#8).

## Issue #8: resource packs (design delivered, implementation deferred)

- Design local JSON pack registry, provenance/license/confidence, revision diff
  and separate per-device typed bindings; no real catalog or collector now.
- First future MVP: admin-only local import/validation and scoped Merge Preview,
  synthetic fixtures and unknown/shared/manual ownership protection. Existing
  CSV Exact remains full-category semantics; pack Exact needs a proven ledger.
- Separate gates for cross-category Direct moves, native App Relocator/ACL
  precedence, licensed curated catalogs, and opt-in private log observation.
- Future Apply requires independently approved writes and owner acceptance of
  verified retained backup/recovery. No native sentinels in Smart rules, no
  domain-derived automatic favicon/source fetch or background collection.
- See docs/RESOURCE_PACKS_DESIGN.md for staged acceptance and unresolved choices.

- Issue #16: 0.1.4-alpha UI acceptance corrections, full cached typed table sorting and mode-aware DPN labels; native Windows Edge/owner acceptance remains pending. No new AtomOS writes.

## Maintainer-approved development direction — 2026-12-13

This sequencing supersedes the earlier high-level future-version bullets, while
retaining their historical context and all safety gates. Version labels are
planning targets, not releases or permission to mutate the device.

| Target | Scope and gate |
| --- | --- |
| v0.1.4-alpha | Finish Issue #16 / PR #17 review and owner hardware acceptance; verify history, UI, read-only inventory and DPN fields. |
| v0.1.5-alpha | Tunnel reinitialization research and narrowly scoped management (Issue #6); explicit owner approval and verified API contract before enabling writes. Single bounded operation, journal, confirmation, cooldown, no ambiguous retry, re-read verification. |
| v0.1.6-alpha | Unified read-only Smart Routing Inspector (#23/PR #24) and minimal identity/alias/journal safety (#22/PR #25); no hardware dashboard, empty firmware allowlist. Acceptance build only. |
| v0.1.7-alpha | Native Query: verify real domain/IP found/not-found/error fixtures, bounded explicit read-only requests, distinguish lookup from observed traffic. |
| v0.1.8-alpha | Smart Route Logs: establish non-consuming safe read contract, retention and privacy; explicit bounded observation only after evidence and owner authorization. |
| v0.1.9-alpha | Application resource diagnostics: local resource sets, configuration/Query/log evidence correlation, conflicts and scoped Merge proposals; no universal route or coverage promises. |
| v0.2.0-alpha | Rule management across four categories: explicit individual add/change/delete through reviewed contracts, fresh Preview → verified retained Backup → owner-approved Apply. Identity, single-controller arbitration, minimum recovery and hardware acceptance are prerequisites, not deferred. |
| v0.2.1-alpha | Bulk application, incremental synchronization, explicit recovery/restore and reconciliation with tested partial-failure handling. Minimum safe recovery remains a prerequisite to v0.2.0 writes. |
| v0.3.0-alpha | Own App Relocator building on #8 and validated application diagnostics: sourced local resource packs, per-device bindings and ownership/conflict-aware proposals; writes only through the separately approved executor. |
| v0.4.0-alpha | HA entities, monitoring, automations and separately approved DPN control; no unattended disruptive operations by default. |
| v0.5.0-alpha | Opt-in local resource discovery and routing diagnostics, source provenance and privacy boundaries. |
| v1.0.0 | Verified firmware compatibility, regression and hardware acceptance, stable public HACS release only with owner approval. |

### Parallel research: Gemini routing discrepancy

- [Issue #18](https://github.com/Thorttle88/ha-deeper-smarttunnel/issues/18):
  differential diagnosis of AtomOS Smart Routing versus Full Route and the
  standalone DPN App. Research can run now, independently of mutation milestones.
- Use local, owner-authorized Codex Computer Use/browser diagnostics and
  metadata-only captures. No public raw logs, credentials, private routes or IPs.
- Compare actual routing, DNS, protocol and endpoint behavior; distinguish
  hypotheses from demonstrated findings. Feed validated methods into the
  resource-pack design and future diagnostics milestone, not automatic rules.
- No production writes, collector, release or tag authorized by this roadmap.

### v0.1.5-alpha implementation checkpoint

Issue #6 scoped tunnel executor/UI proposed with default-off opt-in, empty verified-firmware gate, durable no-replay journal and first hardware protocol in docs/TUNNEL_REINITIALIZATION.md. This preserves the approved #19 sequencing; no device operation or release authorized. Gemini #18 remains deferred.

## Owner priority amendment — 2026-12-14

#23 Smart Routing Inspector and safe rule management precede hardware dashboards and do not depend on #22. #22 / 0.1.6-alpha is only read-only physical identity, alias quarantine and journal/cooldown safety. CPU/RAM/temp, sessions/traffic/graphs and hardware monitoring move to a future separate milestone. Device mutations remain locked by empty firmware policy and unverified single-controller/stability gates. Old ambiguous journals require explicit owner resolution, never automatic merging/replay.
## Current priority — 2026-12-14 (#23 / #22)

Smart Routing Inspector and safe rule management precede hardware dashboards. #23 is independent read-only configuration evidence + scoped Merge Preview, reusing #8/#18/PR #20; native logs/Query need contracts and real fixtures. #22 is only identity/alias/journal safety prerequisite, without CPU/RAM/temp/session/traffic/graphs monitoring. Future Apply needs identity, verified add/delete/import/restore contracts, retained backup/recovery, hardware acceptance and separate owner permission. Hardware dashboards move to a later milestone; earlier sequencing is historical.

## Unified acceptance build (#24 → #25)

The current owner-approved sequence is diagnostics and management of Smart Routing:
0.1.7 Native Query → 0.1.8 Smart Route Logs → 0.1.9 application resource diagnostics
→ 0.2.0 rule management → 0.2.1 bulk application/recovery → 0.3.0 own App Relocator.
This supersedes historical roadmap ordering above. None of these future tasks is
started by the compatibility build. Hardware monitoring remains deferred. PR #20
is not merged; reviewed offline tools already selected in #24 are retained.
See docs/PR24_25_COMPATIBILITY.md and docs/HARDWARE_ACCEPTANCE_0.1.6.md.

## v0.1.7-alpha — Issue #27

Native Query and Route Consistency Checker implemented in a separate branch stacked
on agreed #26, pending review/hardware acceptance. Explicit bounded domain/IPv4
reads, configuration-versus-lookup evidence and no repair; owner reports 21/21
sampled Smart Domain and 4/9 exhaustive Smart IP on AtomOS 2.0.7.h2 are evidence,
not constants or new-version hardware certification. Native logs remain v0.1.8;
application diagnostics v0.1.9; rules/bulk/recovery/App Relocator sequencing and
all identity/backup/controller/write approval gates preserved.


## Current approved general specification — 2026-12-17 / Issue #29

This table supersedes all earlier future-version sequencing above (including
0.1.8 Logs). Historical checkpoints remain for provenance. General requirements:
[consolidated specification](docs/specifications/project-development-2026-12-17.md).

| Target | Scope / gate |
| --- | --- |
| 0.1.7-alpha | Merged #26/#28; Native Query, Inspector, identity and consistency checker. |
| 0.1.8-alpha / P0 | Merged #30 at 27a051c. Core owner acceptance passed 2026-12-21 ([scope and limits](docs/P0_TARGET_METADATA.md#hardware-acceptance)) on 61a48a5. Authoritative tuple resolver, one target selector, scoped Merge Preview and diagnostic/native-import boundary. No writes or Inspector redesign. |
| 0.1.9-alpha / P1a | [In review](docs/specifications/v0.1.9-alpha-p1a.md). Shared snapshot evidence, ≤100 inputs, ≤20 per batch, 60 s/batch and 300 s total. Owner hardware checks pending. |
| 0.1.9-alpha / P1b | Unified Inspector, actual scroll stability, conflicts/source evidence, explicit row selection, compact table and local progress. |
| 0.1.9-alpha / P1c | Diagnostic JSON/CSV/Markdown artifacts and safe redaction. |
| P2, version TBD | One reusable session comparison model before dependent zone/DNS comparison; bounded storage/expiry design first. |
| 0.1.10-alpha | Domain Zone Audit with label boundaries and scoped selection. |
| 0.1.11-alpha | Explicit DNS Routing Audit; domain/IP assignment metric separate from exact-rule consistency. |
| 0.1.12-alpha | Smart Route Logs deferred; safe non-consuming read, retention/privacy and separate approval gate. Not a prerequisite for profiles. |
| 0.1.13-alpha / P3 design | Application resource diagnostics and profiles after stable diagnostics, reusing #8/#18. Profile import is local data, never native import. |
| 0.2.0-alpha | Rule management only after separate write permission, identity/controller gates, verified retained backup and minimum safe recovery. |
| 0.2.1-alpha | Bulk apply, reconciliation and restoration; minimum recovery must already precede 0.2.0 writes. |
| 0.3.0-alpha | Own App Relocator through approved executor and ownership-aware profiles. |
| Later | Hardware monitoring and automation, separately scoped. |

P1a/b/c are successive PRs within one milestone, not mandatory releases.
P0 does not fix outstanding scrolling or cross-generation Inspector/Query
consistency. Native import-ready remains blocked (file bytes, semantics and
lossless native fields unverified); 300-second target metadata policy is local,
not firmware compatibility or write permission. VERIFIED_FIRMWARES stays empty.
No auto merge, device writes, tags or releases.

PR #30 final P0 stabilization: final WS enqueue fence and shared Preview UI/JSON
freshness only. Full P1 snapshot/job/scroll redesign remains deferred.
