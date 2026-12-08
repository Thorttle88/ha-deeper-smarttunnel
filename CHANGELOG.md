# Changelog

## 0.1.0-alpha (proposed; unreleased)

### TLS, DNS and owner-observation completion

- Added the exact AtomOS hostname local.deeper.network and made https://local.deeper.network / strict the new-entry defaults; retained address filtering, per-device DNS pinning, SNI/Host, redirects/proxy rejection and short-TTL compatibility.
- Added per-entry strict, SHA-256 leaf-certificate fingerprint and explicitly confirmed insecure modes without global trust changes or automatic downgrade. Added safe TLS/DNS error categories and certificate renewal guidance.
- Added native conditional certificate/consent steps, TLS-preserving reauth/reconfigure and backward-compatible defaults for old entries; entry/entity IDs and CSV/backup/configuration-fingerprint contracts are unchanged.
- Added safe structural logging for failed initial setup before an entry exists, plus extra observed field types without values; no persistent pre-entry cache or fake entry.
- Recorded owner-reported whitelist/tunnels/401/DNS/TCP/certificate observations with separate evidence levels; interceptor isolation and HA Core hardware validation remain unconfirmed.
- Added real local HTTPS tests with ephemeral synthetic CA/certificates, including verification that pin mismatch sends no HTTP request with credentials. Existing regression guarantees remain intact.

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
