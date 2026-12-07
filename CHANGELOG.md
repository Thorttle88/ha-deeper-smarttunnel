# Changelog

## 0.1.0-alpha (proposed; unreleased)

- Implemented read-only local AtomOS client, isolated authorization, bounded validated pagination and tunnel inventory.
- Added HA setup, reauthentication/reconfiguration, coordinator, domain/tunnel count sensors, multi-device isolation and clean unload.
- Added strict UTF-8 CSV parsing, normalized merge/exact previews and verified per-entry local inventory backups without secrets; administrator-only HA actions.
- Added English/Russian UI and installation/security/development documentation, synthetic regression tests and Ruff/pytest/Hassfest/HACS CI.
- Mock-tested baseline HA 2026.10.4 / Python 3.14. Hardware and firmware compatibility remain unverified. No routing writes, apply/restore actions, stable release or migration from another integration.

## Bootstrap

- Prepared project documentation, API evidence, development rules, roadmap and original branding.
