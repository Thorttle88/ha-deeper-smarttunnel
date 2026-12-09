# AGENTS.md — Deeper SmartTunnel Manager

## Scope and identity
- Public, independent Home Assistant custom integration for local AtomOS management. Domain `deeper_smarttunnel`, repository `ha-deeper-smarttunnel`.
- HACS is the primary distribution path. Validate current official requirements before claiming support for other catalogs. Not a Supervisor add-on.
- MIT for original project code; retain upstream notices for any reused code. Credit lReDragol / Deeper Tools v4.1 (https://greasyfork.org/ru/scripts/527972-deeper-tools/code). Do not imply affiliation with Deeper Network or Home Assistant.
- English identifiers, English primary README and Russian README_RU; complete English and Russian UI translations. Respond to maintainer in Russian.

## Workflow
- GitHub is the durable source of requirements/review: read the assigned Issue and all comments, linked PR reviews/comments, this file, ROADMAP.md and applicable specifications before work; never assume chat history is available. Follow [GitHub workflow](docs/GITHUB_WORKFLOW.md). Record conflicts/scope changes in the Issue and its linked specification.
- Read relevant code, tests and applicable AGENTS.md before modifying. Check git status and preserve unrelated edits. Use the existing architecture and smallest coherent change; avoid gratuitous refactors.
- For nontrivial changes define acceptance criteria, implement, add regression tests, run relevant checks and inspect the diff. Do not stop at a plan when implementation is requested.
- Use task branches and PRs. Never force-push, merge to main, publish releases or change repository visibility without maintainer approval. Do not invent successful test results.
- Update CHANGELOG and relevant documentation when behavior changes. Preserve stable entity IDs, config-entry migrations, service contracts and backup formats. Explicitly document any breaking changes and migration path.
- Use ROADMAP.md for phases and ATOMOS_API.md for verified API contracts; keep AGENTS.md focused on persistent rules.

## Architecture
- Runtime resources under `custom_components/deeper_smarttunnel/`. Separate asynchronous transport, models, planning, execution, HA coordinator/entities and frontend. Use HA-supported APIs, config flow, config entries, device registry, DataUpdateCoordinator, storage and translations.
- No blocking I/O in HA event loop. Reuse an isolated session per device, bounded timeouts, clean unload and cancellation. Never share credentials or cookies between devices. Handle reauthentication through supported HA patterns.
- Keep full domain lists out of entity attributes and Recorder. Stable unique IDs; do not fabricate firmware, modes, availability or unsupported entities.
- Make multi-device operation explicit. No arbitrary global mutable state. No required MQTT, extra containers, external cloud or CDN.

## AtomOS API and evidence
- Save a separate consolidated task specification under docs/specifications for each functional iteration. Before every functional iteration, inspect current third-party Deeper Connect/AtomOS implementations; update docs/UPSTREAM_RESEARCH.md, docs/ATOMOS_FEATURE_MATRIX.md and docs/ATOMOS_API.md with sources, firmware context and distinct discovery/test/hardware evidence. Do not copy unsafe TLS, logging or retry practices.
- Known device endpoints are documented in ATOMOS_API.md. The maintainer verified v0.1.2 on HA 2026.12.0 / AtomOS 2.0.7.h2, including four-category reads (Direct lists empty), Smart IP export/Exact and complete v2 backup; distinguish this from new panel hardware acceptance and unverified nonempty Direct/native export formats. See docs/HARDWARE_ACCEPTANCE_0.1.3.md.
- Treat undocumented API as version-dependent. Do not invent endpoints or response success semantics. Validate authentication by accessing a protected endpoint. Detect HTML, unexpected JSON, HTTP errors and application errors.
- Read all pages, detect duplicates, repeated pages, incomplete totals and pagination bounds. Fail closed if completeness cannot be established. Do not treat malformed responses as an empty list.
- Do not infer fixed 1000/1024 rule limits. `DPN.CustomDomain.reachedMax` may reflect capacity or importer behavior; record exact errors safely. No firmware modification or exploitation.

## Domain rules and synchronization
- Parse CSV as four fields without header: domainName,regionCode,countryCode,tunnelCode. Support BOM, LF/CRLF, final line without newline. Validate domain syntax, IDNA, tunnel codes and conflicting duplicates. Do not silently drop malformed records.
- Normalize domains consistently; preserve existing routes unless explicitly changed. Never infer website origin from tunnel country. Do not assume parent-domain matching or remove subdomains automatically.
- Default import to merge (no deletions). Exact synchronization is explicit and requires confirmation of a preview showing additions, deletions and tunnel changes. Reject accidental empty replacement and invalid target tunnels.
- Before writes, acquire per-device lock, re-read configuration, verify plan fingerprint, persist and verify backup. Abort if any precondition fails. Apply deletes first, then edits, then additions; bounded batches, verified state after each phase. Stop on first unverified or failed mutation.
- Do not blindly retry POST after timeouts. Re-read state to resolve ambiguity. Report partial completion and remaining changes. Verify final full state against intended state. No promise of atomicity or guaranteed rollback; recovery is a separately approved plan from actual state and backup.
- Profile overlap must not delete shared or manually managed domains. Explicit tunnel selection, no random routing. Broad suffix rules require warning. Profile lists are versioned, sourced and not guaranteed until tested.

## Security and privacy
- All network communication local to configured device; no telemetry. Validate URL; reject embedded credentials, unexpected paths and redirects, especially cross-origin redirects. Do not send secrets to arbitrary targets. HTTPS verification on when supported; disclose HTTP limitations.
- Never commit actual exports, backups, logs, HARs, passwords, cookies, tokens, private addresses or HA config. Use synthetic fixtures; keep secrets out of diagnostics and exceptions. HA config entries are not an encrypted vault; document storage limitations.
- Admin-only write, backup export and configuration endpoints; enforce server-side authorization, validate payloads, limit sizes. Do not expose raw credentials to frontend. No unnecessary OS privileges.
- Never access live hardware in CI. Hardware mutations require explicit maintainer approval. Read-only alpha is default. No automatic reboot, failover or destructive cleanup.

## UI and usability
- Native HA look, light/dark theme, responsive full-width layout. Tables support pagination/virtualization, search, filters and bulk selection. Show real progress and partial failures. No fake controls or placeholder success states.
- Accessibility: keyboard navigation, visible focus, labels, meaningful status beyond color. All human-facing strings translated. Do not add a custom panel until its authorization, registration and unload behavior are tested.

## Tests and acceptance
- Use pytest, HA-compatible test tooling, Ruff and CI; select Python and HA versions from current verified documentation. Pin compatible dependencies; avoid unneeded packages.
- Cover login failure, session expiry, malformed responses, pagination of 1053 synthetic records, repeats, duplicate domains, CSV encodings, normalization, plan conflicts, stale plans, concurrency, partial writes, limit errors, recovery and redaction. Include 1053 -> 955 (110 deletions, 12 additions) planning regression.
- Test config flow, reload/unload, multiple devices, unavailable states and permissions for implemented functions. Mock API; do not claim hardware validation from mocks.
- CI: lint, format, tests, Hassfest and HACS validation where applicable. Do not disable checks to obtain a green build. Verify runtime files are included in distribution.
- Final task report: changes, tests/commands and actual results, limitations, hardware verification required, installation/testing steps and PR/branch status. If blocked, deliver useful partial work and report exact blocker.
