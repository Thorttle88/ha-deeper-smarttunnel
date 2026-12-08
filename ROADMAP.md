# Roadmap

- Bootstrap: documentation, architecture and branding.
- v0.1.0-alpha: implemented read-only API client, config flow, coordinator, sensors, CSV parsing, previews, local backups, tests and CI in the task branch. Tested with mocked APIs and isolated synthetic HTTPS on HA 2026.10.4 / Python 3.14; hardware validation and maintainer review pending. Unreleased.
- v0.1.1-alpha: ThreadedResolver and confirmed RSA/cookie authentication fixes; safe operation-level diagnostics, HA 2026.12.0 regression testing and branding verification. Owner diagnostic scripts confirmed the protocol; installed-release hardware testing remains pending.
- v0.1.2-alpha: expanded four-category read-only inventory, source/API/feature audit, category-scoped CSV previews/exports, count sensors and verified Backup v2 alongside v1. Direct/IP hardware captures and native export file formats remain pending; no firmware support claim. Graphical panel work is deferred until the routing inventory is validated.
- v0.2.0: **backup history must be implemented and verified before enabling any routing mutations** (versioned retained snapshots, safe retention and explicit selection for an approved recovery plan); then verified mutations, incremental synchronization, recovery and operation journal. The v0.1 single latest snapshot is insufficient for writes.
- v0.3: administrative panel, domain and tunnel management.
- v0.4: service profiles, conflict detection and automations.
- v0.5: monitoring and DPN mode/reboot only after API research.
- v1.0: verified hardware compatibility, regression testing and stable release.

Each phase requires passing applicable tests and explicit maintainer approval for hardware writes and releases.