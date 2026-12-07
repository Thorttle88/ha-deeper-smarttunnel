# Roadmap

- Bootstrap: documentation, architecture and branding.
- v0.1.0-alpha: implemented read-only API client, config flow, coordinator, sensors, CSV parsing, previews, local backups, tests and CI in the task branch. Mock-tested on HA 2026.10.4 / Python 3.14; hardware validation and maintainer review pending. Unreleased.
- v0.2: verified mutations, incremental synchronization, recovery and operation journal.
- v0.3: administrative panel, domain and tunnel management.
- v0.4: service profiles, conflict detection and automations.
- v0.5: monitoring and DPN mode/reboot only after API research.
- v1.0: verified hardware compatibility, regression testing and stable release.

Each phase requires passing applicable tests and explicit maintainer approval for hardware writes and releases.