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

## Issue #18 research delivery

Local-only Smart/Full/App differential protocol and offline metadata analyzer are in docs/research/issue18/REPORT.md. Smart and Full both returned Gemini 1060 in a signed-out session, matched exits and App evidence pending; no runtime collector. Independent of pending roadmap PR #19; its proposed sequencing is not altered here.
