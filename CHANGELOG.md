# Changelog

## 0.1.0-alpha (proposed; unreleased)

### Independent-review fixes

- Allowlisted the two official AtomOS management aliases; filtered every `.local` DNS answer at connection time, rejected mixed/unsafe destinations and kept redirects/proxies disabled.
- Accepted checked pagination echoes, split missing/unknown/business/pagination/tunnel errors, and explicitly refused inventories whose completeness cannot be proved. Documented that upstream synthesizes `total`; hardware presence is unconfirmed.
- Added one serialized session recovery on protected HTTP 401/403, failed-credential latching, supported HA reauth and no blind login timeout retries.
- Used native password masking and nonsecret form suggestions; kept config-entry/entity IDs stable on reauth/reconfigure.
- Serialized per-device backup read/save/verification, drained cancellation, rejected shutdown saves and added an additive `operation_id` to format-1 snapshots to detect stale identical files. Existing snapshot fields and service response contracts are unchanged; no migration is required.
- Reused the initial verified snapshot through coordinator setup, eliminating duplicate startup inventory reads.
- Added native administrator-only HA diagnostics with value-free response shapes and safe cached evidence after failed setup; complete English/Russian error localization.
- Preserved all original regression tests; added security, concurrency, startup-count, backup failure and diagnostic privacy tests. Routing writes and restoration remain absent.

- Implemented read-only local AtomOS client, isolated authorization, bounded validated pagination and tunnel inventory.
- Added HA setup, reauthentication/reconfiguration, coordinator, domain/tunnel count sensors, multi-device isolation and clean unload.
- Added strict UTF-8 CSV parsing, normalized merge/exact previews and verified per-entry local inventory backups without secrets; administrator-only HA actions.
- Added English/Russian UI and installation/security/development documentation, synthetic regression tests and Ruff/pytest/Hassfest/HACS CI.
- Mock-tested baseline HA 2026.10.4 / Python 3.14. Hardware and firmware compatibility remain unverified. No routing writes, apply/restore actions, stable release or migration from another integration.

## Bootstrap

- Prepared project documentation, API evidence, development rules, roadmap and original branding.
