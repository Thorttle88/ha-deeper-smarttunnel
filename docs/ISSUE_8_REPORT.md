# Issue #8 research report

## Deliverables

- Exact revisioned request: specifications/issue-8-resource-packs.md.
- RESOURCE_PACKS_DESIGN.md: native App Relocator/appsData/ACL findings; source
  options and licenses; separate portable pack/device binding/ownership models;
  bounded JSON import/export, deduplication, revision/override diff; safe scoped
  Merge/Exact; privacy and consent; staged MVP and unresolved hardware questions.
- prototypes/resource-pack.schema.json and resource-pack.example.json: proposed
  schema and synthetic content only, not a HA service/runtime contract.
- prototypes/resource-packs.html: bilingual documentation-only UX, native
  expandable sections, no script/network/Apply. Desktop/mobile screenshots in
  the same folder show this **design prototype**, not shipped functionality.
- UPSTREAM_RESEARCH.md, ATOMOS_API.md, ATOMOS_FEATURE_MATRIX.md and ROADMAP.md:
  pinned audit, evidence distinctions, native sentinels and implementation gates.

## Findings and safeguards

ZZ Not Set and LL Direct belong to the native selector; never transfer them to
Smart rule tunnel IDs. appsData is a normalized upstream observation, not a
verified portable rule catalog. Cross-mechanism priority and nonempty rule schema
remain unknown. Exact pack cannot call full-category Exact with only pack rows;
shared/manual/unknown ownership is protected. No domain/IP lists for real apps,
vendor assets, collectors, requests, mutations or runtime files are added.
The project remains MIT; candidate GPL/generated source data is not incorporated.

## Verification

- Re-fetched primary Deeper heads/userscript and official App Relocator/ACL pages;
  source, tests, history, issue queries and licenses inspected, revisions/hashes
  recorded in UPSTREAM_RESEARCH.md. Additional MIT/GPL source comparison examines
  parser/tests/build transformations, rather than README alone.
- Draft 2020-12 JSON Schema and synthetic example validated using temporary
  jsonschema tooling; unsupported version, remote icon, extra device identity and
  empty rules negative cases rejected. This does not replace future backend
  semantic validation (explicitly documented).
- Actual Chromium rendering at 1440/390 px: expandable sections work, no page
  overflow, no external requests. Serve docs/prototypes with a local HTTP server;
  this environment's Chromium policy blocks file URLs. No policy/check disabled.
- Ruff lint/format, frontend format/build, distribution and git diff checks passed.
- Local unchanged Python suites: **381 passed** on HA 2026.10.4 and **385 passed**,
  86 existing warnings, on HA 2026.12.0.
- Full unchanged Python and frontend CI on both supported HA versions is required
  under this PR's Checks. Exact results are recorded in the PR/Issue after CI.
- Only documentation changes are permitted and verified against origin/main;
  runtime, version, tests, CI and dependencies remain unchanged. Temporary schema
  validation packages/lockfile are not included.

## Review, installation and rollback

Review the Markdown in GitHub; download the prototypes directory and serve it
locally with `python -m http.server 3001 --bind 127.0.0.1 --directory docs/prototypes`,
then open http://127.0.0.1:3001/resource-packs.html. No HA install/update is needed
for this documentation PR. Rollback is reverting its documentation changes;
existing config entries, entities, actions and backups are untouched.

Owner acceptance and open decisions are listed in RESOURCE_PACKS_DESIGN.md:
read-only anonymized native app schema/context research, source licensing,
ownership/shared conflict policy, Direct/cross-category semantics and explicit
future observation consent. No hardware testing, priority/completeness/ownership
claims or implementation promise is made. Separate approved functional tasks are
needed for registry/Preview, write executor and any collector. No merge/release/tag.
