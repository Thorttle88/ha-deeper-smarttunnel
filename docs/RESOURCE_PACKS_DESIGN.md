# Resource packs: research and proposed architecture (Issue #8)

Status: design proposal, 2026-12-09; **no runtime implementation or real resource
catalog**. This document does not authorize writes, network collection or an
AtomOS App Relocator endpoint. Existing four-category services remain unchanged.
Requirements: [source snapshot](specifications/issue-8-resource-packs.md).
Sources/revisions: [audit](UPSTREAM_RESEARCH.md#issue-8-resource-pack-audit--2026-12-09).

## Findings and boundaries

Native **App Relocator** is a vendor-maintained application assignment mechanism.
A **resource pack** proposed here is a local, versioned set of explicitly sourced
rules, compiled into the existing four routing categories. They are different
namespaces and must not silently import one another's assignments or sentinels.

| Finding | Evidence | Consequence / uncertainty |
| --- | --- | --- |
| Native App Relocator works with Smart Route mode; vendor describes curated categories/search/tunnel selection | Official App Relocator page, retrieved 2026-12-09 | Not proof of full/disabled/per-client precedence or complete application coverage |
| `GET /api/appRelocator/apps` returns category/subcategory/application lists | Vendor state.BMZevs80.js and upstream sample | Native catalog shape; not our pack manifest |
| `GET /api/appRelocator/appsData` has `apps`, `categories`, `meta`; app includes `app`, `defaultTunnel`, `inactive`, `lockedTunnels`, `recommendedTunnels`, `rules`, `tunnel`, `website`; meta has totals/timestamp | Upstream probe/catalog and normalized sample | Hardware-upstream discovery, not integration hardware validation. Sample rules empty: do not infer a rule schema or completeness |
| Native selector maps **ZZ → Not Set**, **LL → Direct** | Vendor TunnelSelect.BFqgByhs.js translation keys and add/del call sites | Scoped to this selector. Never send these strings as Smart rule tunnel IDs or infer them from geography |
| Not Set path invokes `delApp`; assignment invokes `addApp` | Same selector/state code | These POSTs are mutations, not safe read helpers; none added/called |
| Access Control has global switch and per-client mode/filter/bypass policy | Official page, actions.CDXTKKH4.js, upstream list/switch samples | Separate privacy-sensitive client layer. Do not flatten MAC/IP client policy into domain packs |
| Smart/Direct category reads exist, but cross-mechanism priority is unproved | Existing API matrix/owner evidence | App assignment, manual Smart rules, Direct rules, global DPN and ACL conflicts block a future Apply until resolved/tested |

Source snapshots concern research firmware 2.0.6.h2/h3. Owner 2.0.7.h2 read-only
routing evidence does not validate native appsData, ACL precedence or packs.
No fixed app/tunnel count, route suffix semantics or application ownership is
inferred. Vendor marketing connection quality claims are not measured health.

## Source options and costs

| Source | Strength / cost | Trust, licensing and update policy |
| --- | --- | --- |
| Small curated static pack | Reviewable, cheap to load; high ongoing maintenance and regional drift | Every rule needs provenance, license/permission, review date and confidence. Staleness is visible; no completeness promise |
| User-authored local JSON | Private, explicit and editable; user must validate dependencies | Local/private origin, no public redistribution by default; unknown provenance labelled, never upgraded automatically |
| Open rules import, e.g. v2fly/domain-list-community or Loyalsoldier/v2ray-rules-dat | Large established inputs but broad categories, suffixes, geosite/geolocation semantics and generated transformations | Research candidates, **not approved sources**. Inspected roots: domain-list-community MIT; v2ray-rules-dat GPL v3, generated from multiple sources. Pin exact revision, inspect per-file/generated-data licenses, attribution, transitive provenance and parser semantics before any reuse. This task copies no lists; no claim that repository license covers every resource |
| Explicit local DNS observation | Helps discover candidates; potentially very sensitive and noisy | Separate consent, bounded time/client scope, local-only retention and deletion; observed does not mean owned or necessary |
| Manual addition plus controlled verification | Precise and auditable, but labour intensive and incomplete | Record reason, observer/date, test conditions and side effects; no automatic fetch of submitted domains |
| Native vendor catalog | Existing UI and recommendations | Proprietary vendor metadata/assets not redistributed. appsData discovery does not grant catalog/icon licensing or guarantee rule meaning |

Recommended first MVP: **local user-authored JSON + manually reviewed small
synthetic fixtures**, Merge preview only. No bundled Gemini/Google AI/video domain
catalog is supplied here. Candidate upstream lists are not fetched at runtime;
future import needs a separately reviewed, license-specific adapter.

DNS answers do not prove application ownership: shared CDNs, CNAME chains,
analytics/auth dependencies, browser prefetch and background traffic cause false
attribution. DoH/DoT, cache and another resolver cause missing observations.
Wildcard/suffix rules can capture unrelated tenants; do not broaden exact names
or infer all subdomains. IPv6 and rotating/shared IPs make frozen IP rules risky.
TTL is not a license or a stable resource lifetime. IP-to-domain ownership and
website origin cannot be derived from a tunnel country.

## Proposed data model (not a runtime contract)

A portable pack has **no config entry, credentials, device address or tunnel
assignment**. See [draft JSON schema](prototypes/resource-pack.schema.json) and
[synthetic example](prototypes/resource-pack.example.json). Schema version 1 is a
proposal; do not use it as an existing HA service request.

| Object | Proposed fields / invariant |
| --- | --- |
| Pack identity | `schema_version`, immutable namespaced `id`, localized `name`/`description`, `category`, semantic `version`, local `icon`, `checked_at`, source records with URL/revision/license |
| Rule | Stable local `id`, explicit `type` (`domain_exact` or `ip_literal` in MVP), canonical `value`, provenance references/notes, qualitative `confidence` (`candidate`, `reviewed`, `verified`), per-rule `checked_at` |
| Exclusions | Typed exact keys excluded from this pack, with reason. No suffix expansion. Conflict with inclusion blocks validation |
| Overrides | Per-installation disabled rule IDs, explicit additions and reviewed source-version pin. Separate from upstream content; exports disclose overrides and exclude private evidence unless requested |
| Device binding | Local `entry_id + pack_id + pack_version`, **typed** `target.kind = tunnel/direct/unassigned`; explicit tunnel code only for tunnel kind; category mapping, ownership ledger, source fingerprint and override revision |
| Provenance evidence | Source ID/revision, method (manual/documentation/observation), scope/date, confidence reason; private raw observations stored separately, never exported by default |

Portable rule content is deduplicated by `(type, normalized value)` using the
existing IDNA/IP normalizers. Do not collapse parent/subdomains or equate domain
and resolved IP. An identical rule with multiple sources retains all provenance;
conflicting targets, exclusions or canonical duplicates with incompatible metadata
must be surfaced, not silently last-wins. No confidence score is a guarantee.

The local icon is a reviewed bundled asset identifier, never URL, path traversal,
remote SVG/HTML or a file-system path. Unknown icon → original local monogram.
Future assets need license/author/source evidence; never infer permission from a
favicon or fetch arbitrary pack-provided source/icon URLs. Sources are citations,
not instructions for an HTTP client. JSON import is an explicit local file action.

Backend import must limit bytes/depth/rule count/strings, reject unknown schema
versions and properties, duplicate JSON keys/IDs and unsupported syntax, validate
ISO timestamps/semantic versions and canonical values, then report row/field-safe
errors. JSON Schema alone does **not** prove domain/IP correctness, licensing,
trusted URL, ID uniqueness, content hashes or eligibility for writes. Suggested
initial bounds: 1 MiB manifest, 10000 rules, depth 12, 253-character DNS name,
128-character ID; tune with profiling before implementation. These are local
resource-safety proposals, not AtomOS capacity claims. Existing CSV limits stay.

Local storage proposal: per-installation pack registry with atomic validated
readback/versioned revisions; per-entry bindings/ledger isolated by HA config entry.
Use executor for expensive validation/hash/file operations, per-entry locks for
future planning and no arbitrary filesystem API. Admin-only HA WebSocket wrapper
returns bounded pages. Portable exports are explicit JSON downloads; private
observation evidence, credentials and client identities are excluded.

## Safe update and ownership semantics

1. Import new content as a candidate revision; retain installed revision and local
   overrides. Verify schema/provenance/license and canonical content fingerprint.
2. Show version diff: added/removed/changed rules, source/license changes, weakened
   confidence, new broad claims and override conflicts. No automatic application.
3. Three-way merge original pack, new pack and local overrides. Ambiguity blocks
   activation; removed upstream rules do not silently delete local/manual rules.
4. Store reviewed revision atomically only after successful readback. A failure
   preserves old content/bindings. Separate pack deletion from device rule deletion.

Ownership ledger is essential before any write: canonical key → pack references,
manual baseline, last verified device state and applied provenance. If ownership
is unknown, treat as manual/shared and protect it. Two packs requiring the same
key/target may share a rule; different targets produce an explicit conflict.
Removing one pack's reference must not remove another pack's or a manual rule.
A locally edited device rule invalidates the plan until re-read and reconciled.

**Merge pack**: candidate additions/target changes are previewed against a complete
selected category; unrelated existing keys remain. **Exact pack**: only the
verified exclusively owned footprint may have deletions, with explicit scope and
ownership proof. **Exact category**: existing full-category CSV semantics, separate
UI/confirmation, never silently selected by pack workflow. Current CSV Engine's
Exact is not a pack ownership engine; do not call it with only a pack's rows.
Empty pack must never become an empty Exact replacement. Other categories are
outside the plan. Smart↔Direct moves span categories and are deferred from MVP;
no LL/ZZ sentinels. Missing/unavailable categories are unknown, not empty.
Unknown/unavailable tunnels block planning; no random replacement. `unassigned`
means no assignment, not Direct or delete-all. Direct uses typed Direct models.

Proposed pipeline:

```mermaid
flowchart LR
  P[Local pack revision and device binding] --> V[Backend validation and ownership]
  V --> R[Fresh complete routing snapshot]
  R --> D[Scoped Merge or Exact pack Preview]
  D --> B[Future verified retained backup]
  B --> G[Separate approved write implementation]
```

This iteration ends at design. Future execution must lock device, re-read all
involved categories, compare plan/ownership/source fingerprints, persist and verify
backup, acquire explicit approval for exact scoped changes and use a separately
implemented verified executor. Never blindly retry ambiguous POST. Retain the
existing read-only defaults; backup completeness is not an atomic transaction.
No future Apply button or pseudo-success is introduced now.

## UX prototype and localization

Serve docs/prototypes locally with `python -m http.server 3001 --bind
127.0.0.1 --directory docs/prototypes` and open
http://127.0.0.1:3001/resource-packs.html. See the [prototype source](prototypes/resource-packs.html),
[desktop](prototypes/resource-packs-desktop.png) and
[mobile](prototypes/resource-packs-mobile.png) design screenshots. It has bilingual RU/EN explanatory text, a synthetic card, a local
monogram, revision/source/confidence, explicit device binding and Merge/Exact
scope discussion, conflict and version diff examples. Expandable sections work
with native HTML; no script, fetch, CDN or AtomOS connection. It is an annotated
proposal, **not a functioning HA panel** and not a screenshot of shipped features.

Proposed production journey: Catalog → Source/details → Select device and explicit
tunnel/Direct → Local overrides → Backend validation → Scope/Preview → Download
report. Candidate/unavailable/stale states are text as well as colour. Apply is
absent in the read-only UI. Pack filter/search uses local metadata; no website
lookup. Preview shows additions/deletions/changes/unchanged and protected/shared
keys with clear reasons; old/new source revisions and source-category fingerprint.

Examples (synthetic): pack A and pack B both own `shared.example` on LV, so
removing A keeps B's reference. An existing `manual.example` is never removed.
If B requires DE instead, block rather than guess. Source v2 removes
`media.example`; with unknown ledger history it becomes an unresolved candidate,
not a confirmed deletion. These examples exercise ownership, not actual routing.

## Consent, privacy and possible observation architectures

| Candidate observation location | Feasibility / cost | Guardrails and unresolved questions |
| --- | --- | --- |
| HA with explicitly imported resolver log | Feasible offline candidate extraction; format-specific parser and CPU/storage cost | User selects/redacts bounded log; no background subscription, client identity retention or external upload by default |
| Existing router/resolver log integration | Possible only if router exposes supported, consented local log API | Vendor-specific permissions, retention, encrypted DNS gaps and HA load; assess separately, no arbitrary device scanner |
| HA host packet capture | Not recommended MVP: elevated privileges, incomplete visibility, container/network limits | No capture/TLS interception implemented; do not request promiscuous mode or privilege escalation |
| AtomOS DNS/log endpoint | Catalog discovery alone does not establish suitable complete event stream | Need documented field types/limits/client identifiers/privacy and read-only behaviour before any adapter |

Consent must specify purpose, exact source/client scope, duration and retention,
with start/stop, local deletion and audit metadata. It cannot be inferred from
installing the integration. No automatic DNS/domain transfer to third parties,
reverse lookup, TLS interception, probing or background scanning. Observation is
candidate generation; manual controlled verification remains separate. Public
reports contain only synthetic structures/counts, never real domains, MACs, IP
clients, log/HAR/session data. Future automatic feed fetching would require a
separate networking/privacy decision and fixed reviewed source allowlist, not
manifest-directed HTTP/SSRF.

## Trust gates, MVP and acceptance

1. Approve this design and choose ownership/Direct policy and source licensing.
2. Implement local JSON registry, validation, version diff and per-entry binding
   with synthetic fixtures only; preserve four-category services and history.
3. Add admin-only read-only pack Preview with safe Merge; Exact pack remains
   disabled until ledger ownership is independently tested. No collector required.
4. Separate, approved write iteration only after history/recovery owner acceptance
   and complete backend/precondition/concurrency/ambiguity tests. Nothing here
   authorizes live mutations, native App Relocator writes or release.
5. Optional consented observations only as a separate task and privacy review.

Future regression cases: schema/size/duplicate/IDNA/IP errors, source tampering,
unknown tunnel, Direct/unassigned separation, manual/shared/conflicting ownership,
three-way overrides, stale preview and source revision, unavailable category,
empty Exact, per-device isolation, admin auth, XSS/path traversal, cancellation,
crash-safe revision storage and no network/mutation calls. Test both supported HA
versions and 1053/10000 synthetic rows. Public examples use .example/documentation
IPs. Add keyboard/theme/mobile RU/EN native panel acceptance when implemented.

Owner hardware research (read-only, private): compare existing app assignments
and apps/appsData shapes, observed firmware and unavailable/Direct/Not Set cases
already present; do not change assignments to manufacture cases. Record only
anonymized field names/types. Verify ACL/global/Smart-mode context without
publishing clients. Cross-mechanism priority remains **unknown** until separately
approved controlled tests; no routing changes authorized by this plan.

Open decisions: preferred source licenses/update workflow; whether portable
packs may include IP literals before firmware capability proof; strict policy for
shared manually managed keys; cross-category Direct move semantics; ownership
ledger migration; expiry/confidence policy; supported router log adapters and
consent/storage limits. These do not block delivery of this research document.
