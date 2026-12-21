# Development

Read [AGENTS.md](AGENTS.md), [FIRST_TASK.md](FIRST_TASK.md) and [ATOMOS_API.md](ATOMOS_API.md). Work in task branches; never merge or release without approval. Use synthetic data only.

## GitHub task workflow

Requirements and reports live in GitHub; begin with the assigned Issue/comments,
linked PR reviews, AGENTS.md, ROADMAP.md and applicable specifications.
[Workflow and templates](docs/GITHUB_WORKFLOW.md) define the single-source process.
Short instructions are sufficient:

- `Выполни Issue #N, создай PR, не объединяй`.
- `Исправь замечания PR #N, обнови PR`.

## Reproducible checks

Baseline: Python 3.14, Home Assistant 2026.10.4, pytest-homeassistant-custom-component 0.13.375, Ruff 0.14.10. Direct development dependencies are pinned in requirements-dev.txt; the HA test plugin pins HA and its test tools. This is a mock-tested baseline, not a promise of firmware compatibility or support for untested HA versions.

```sh
python3.14 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/pytest -q
.venv/bin/python scripts/check_distribution.py
# Optional local equivalent of the official Hassfest action (requires Docker):
docker run --rm -v "$PWD:/github/workspace" ghcr.io/home-assistant/hassfest
```

GitHub Actions runs Ruff lint/format, pytest, runtime distribution checks, official Hassfest and HACS validation on push/PR. The HACS action also validates repository metadata and branding; a check failure must be investigated, not suppressed. Runtime distribution follows HACS's default `custom_components/deeper_smarttunnel` layout; no release ZIP or stable release is required or produced. Tests mock device APIs or use isolated loopback HTTPS with ephemeral synthetic certificates; they never access hardware.

## Architecture and acceptance

- `api.py`: bounded isolated aiohttp sessions, local-origin validation, login then protected inventory, strict schema and full pagination, no routing mutation methods.
- `models.py`, `planning.py`: immutable normalized routes, strict CSV, deterministic merge/exact preview with initial-state fingerprint. Fingerprints are informational in this read-only alpha; there is no stale-plan execution path.
- `coordinator.py`, `config_flow.py`, `sensor.py`, `__init__.py`: HA lifecycle, reauth/reconfigure, per-entry runtime state, availability, counts and administrator-only response actions.
- `backup.py`, `history.py`: verified v1/v2 compatibility and retained private per-entry history/journal, cancellation drain and safe retention. Not a full HA backup; no device restore/Apply.
- Native HA forms/actions and bundled admin panel with EN/RU resources; see docs/MANAGEMENT_PANEL.md and docs/BACKUP_HISTORY_RECOVERY.md. No execution layer or fake controls.

Acceptance includes the synthetic 1053 → 955 regression (943 retained, 110 deleted, 12 added), encoding/normalization/conflicts, malformed/HTML/error responses, authentication/session expiry, repeated pages and inconsistent totals, timeout without retry, isolated devices and serialized reads, flow errors, reauth/reconfigure, reload/unload, unavailable states, admin permissions and backup verification/redaction. Partial writes, mutation capacity errors and recovery execution belong to v0.2; the alpha exposes no write execution to test. Exact preview is explicit and nonempty but cannot be confirmed into execution.

## Official sources checked

Checked 2026-12-07:

- [HA manifest](https://developers.home-assistant.io/docs/creating_integration_manifest/): domain/name, codeowners, config flow, documentation, local polling and custom-integration version.
- [HA config entries](https://developers.home-assistant.io/docs/config_entries_index/) and [reauth/reconfigure](https://contributors.home-assistant.io/core/integrations/reauth-reconfigure/): supported lifecycle patterns.
- [HACS integration requirements](https://www.hacs.xyz/docs/publish/integration/): one integration, all runtime files under its domain directory, manifest metadata, local brand icon; releases optional. Existing `assets/logo.svg` is rendered at 256×256 into the runtime `brand/icon.png`; no upload to another repository.
- [HA test plugin metadata](https://pypi.org/project/pytest-homeassistant-custom-component/0.13.375/): requires Python ≥3.14 and pins HA 2026.10.4.

Do not infer AtomOS success codes, firmware versions or device capacity from these sources. Extend schemas only with sanitized evidence and regression tests. Before hardware validation, compare the documented expected response shape with actual firmware. All hardware mutations require explicit maintainer approval; v0.1 cannot perform them. See READMEs for the HAOS installation/checklist and ROADMAP for later phases.

For allowed hostname connections the first validated DNS address set is pinned for the lifetime of that client. New addresses, even another private address, are rejected before sending credentials. If the device legitimately changes its address (e.g. DHCP), reload the entry to create a new verified session. This cannot authenticate the first DNS answer or replace trusted HTTPS.

## Review acceptance and invariants

The owner has supplied GitHub Topics; the previous metadata prerequisite is resolved. HACS validation remains fully enabled (no ignored checks). See the current PR runs for actual validation results.

- `network.py`: exact `local.deeper.network`, RFC1918/ULA and the two official AtomOS aliases; allowed hostname answers checked inside aiohttp's resolver, no DNS cache, no second name lookup after validation, no environment proxy or redirects. Network routing and local DNS/device trust remain the user's responsibility.
- `response.py` / `errors.py`: known field types, checked pagination echoes and category-specific failures. `list` is required. Upstream can synthesize `total`; the owner now observed it without confirmed interceptor isolation. Absent totals fail as `completeness_unproven`; short-page heuristics are not claimed to prove firmware behavior. Unknown status-code success semantics are never invented.
- API operation lock serializes complete reads and the sole automatic login recovery. Helpers never reacquire it. Rejected credentials are latched until explicit login/new session; network/format failures do not falsely demand a new password. Recovery discards partial inventory and restarts from page 1. Login POST timeouts are not retried.
- Coordinator `_async_setup` obtains the login snapshot and the first `_async_update_data` consumes it once. Startup with 1053 records uses 14 transport requests (1 login, 12 whitelist pages including sentinel, 1 tunnels), without the former duplicate inventory pass.
- `BackupManager` owns a second per-entry lock, acquired before the API lock. It spans re-read, persistence and verification; unload drains it. Cancellation waits for executor persistence before releasing ownership. The latest-only format-1 backup gains an additive random `operation_id`, so an unchanged previous file cannot falsely verify a new write. The existing fields, key, fingerprint and action response stay compatible; no migration is needed. History is mandatory before v0.2 writes (ROADMAP).
- `diagnostics.py` exports only explicit safe fields and bounded schema descriptions, without user/device network data. Unknown JSON keys are counted; scalar values are never exported. Failed setup retains the same sanitized data in a separate private HA Store, so unknown firmware schemas can be investigated. Native HA diagnostics enforces admin access and adds its standard system/integration wrapper.
- Config Flow uses `TextSelectorType.PASSWORD`; only URL/username suggestions are populated. Reauth and reconfigure retain entry/entity IDs and never suggest the saved password.

All original 54 tests remain; the HA mock helper now uses `spec=AtomOSClient` to model synchronous diagnostics alongside asynchronous network methods. New tests exercise actual connector DNS rejection before any TCP connection, rebinding, one login under concurrency, rejected credentials, cancellation, optional metadata, distinct error categories, native masking/ID stability, startup request counts, backup false-success prevention and diagnostics redaction. Tests never access hardware.


## TLS/DNS alpha completion

- `tls.py`: validated per-client immutable strict/fingerprint/insecure settings; no global SSL context or CA modifications. Optional entry fields default to strict; no migration is needed. HTTP rejects nonneutral TLS modes/pins. Certificate SHA-256 normalization is bounded and separate from planning.fingerprint.
- `config_flow.py`: native main form defaults to https://local.deeper.network/admin/strict. A separate certificate step is shown only for fingerprint; insecure uses an unchecked consent form. Reauth preserves its entry's TLS policy/pin; reconfigure replaces/removes pins while keeping entry/entity IDs. Existing credential masking and origin restrictions remain.
- Initial connection failure before entry creation shows localized errors and emits `Initial connection diagnostic` with only sanitized structure/category, no raw exception or network/secrets. No persistent pre-entry diagnostics cache or fake entry exists. Existing-entry failure diagnostics remains available through its private HA Store.
- Error categories distinguish DNS failure, unsafe answer, pinned-address change, generic TLS error, certificate verification, supported trust/name/expiry reasons, pin mismatch and invalid pin/settings. Verification codes are used only when the library supplies them; no speculative parsing of exception text.
- All requests inherit the same connector policy, including login/session recovery/backup/preview. No extra TLS discovery/probe or automatic fallback is made. The 1053-record startup remains 14 requests.
- `tests/test_tls_transport.py` generates a complete ephemeral test CA and signed leaf certificates with cryptography (already supplied by the pinned HA test environment). Its HTTPS server is isolated in a test thread. Only test transport substitutes DNS with loopback and trusts its synthetic CA for strict tests; production URL/DNS/SSL policies and HA trust stores stay unchanged. Real TLS tests assert successful strict/pinning, chain/name/expiry rejection and **zero HTTP handler requests on pin mismatch**. TLS server/client threads/sessions are drained at teardown; no checks are disabled to hide expected handshake failures.
- Owner observations are classified in ATOMOS_API.md: total/pagination/tunnels/401/DNS/TCP/browser certificate state are level-2 reports; interceptor-free and HA Core validation remain pending. No UI semantics are invented for extra tunnel fields.

Official TLS reference checked: [aiohttp SSL control and certificate fingerprints](https://docs.aiohttp.org/en/stable/client_advanced.html#ssl-control-for-tcp-sockets), including connector-level SSL policy, DER-certificate fingerprints and exception classes. Native staged HA config flows/selectors and current HACS integration validation remain in use. No new runtime or development dependencies were required.


## v0.1.1 authentication/DNS and HA 2026.12 test matrix

`auth.py` implements the owner-confirmed RSA/OAEP wire contract with cryptography (already a mandatory, pinned dependency of each supported HA Core baseline). No competing cryptography version is forced through manifest.json. The library public key is constant protocol data; the helper's optional explicit key boundary supports future verified sources/testing, not automatic discovery. Runtime calls use asyncio.to_thread; no custom crypto primitives or plaintext fallback exist.

`network.py` selects ThreadedResolver explicitly. Resolver closing, full answer validation, address pinning and connector use_dns_cache=False remain unchanged. Safe diagnostics adds stage/status/allowlisted exception class and decryptionError; the login success boolean is endpoint-scoped, protected response schemas stay strict.

Two full pytest jobs run in CI with Python 3.14:

- `requirements-dev.txt`: original pytest-homeassistant-custom-component 0.13.375 / HA 2026.10.4.
- `requirements-ha2026.12.txt`: official **pytest-homeassistant 2026.12.0**, which pins **HA Core 2026.12.0**, aiohttp 3.14.5 through Core dependencies, and compatible fixtures. The published old custom-component plugin uses removed private APIs on 2026.12 and must not be forced onto it. Tests select the equivalent MockConfigEntry helper from the installed supported toolkit; assertions and cleanup remain enabled.

```sh
python3.14 -m venv .venv-ha2026.12
.venv-ha2026.12/bin/pip install -r requirements-ha2026.12.txt
.venv-ha2026.12/bin/pytest -q
```

All original tests are retained. Positive mock login bodies now model confirmed success:true instead of the formerly assumed empty object. Real HTTPS servers use a separate ephemeral RSA login key and decrypt captured synthetic ciphertext; production key/URL/DNS/TLS rules are not weakened. New tests cover OAEP randomness/hash/MGF/label/size, malformed keys, no plaintext request, login response categories, cookies, rejection latches, log privacy and native image-serving fallback. The Marketplace image-view tests run additionally where that API exists (2026.12); the integration image view runs on both baselines. Third-party deprecation warnings are reported, not hidden.

See [branding investigation](docs/BRANDING.md) for verified endpoints versus legacy HACS CDN rendering. The owner authorized an external draft, but the GitHub App refused fork creation with 403; the patch is prepared and no external upload was made. README_RU.md is this repository's Russian README (there is no separate README.ru.md).


## v0.1.2 routing inventory (current architecture)

Before every functional iteration, refresh the upstream source audit and the
feature/API matrices under docs/. Source discovery, synthetic tests and hardware
verification are separate evidence levels. Do not copy upstream fixtures or raw
vendor bundles into this distribution.

inventory.py defines the four category models/statuses; api._read_section is the
single paginated reader. HA enables expanded inventory; legacy Python transport
callers default to Smart Domain only. The original 1053-row startup test (14
requests) still covers that contract; expanded HA startup adds one firmware read
and at least one request per new category (18 when the three new lists are empty).
The coordinator consumes the verified initial snapshot once. Optional sections
fail independently, but authorization/security failures propagate. softwareVersion
is contextual metadata, never a speculative firmware support map.

Category CSV previews are pure and scoped; no executor for device mutations
exists. The export action is local/admin-only. CSV errors carry safe reason/line
fields and are translated in HA. New local CSV layouts do not claim native AtomOS
file compatibility. Sensor IDs for domains/tunnels remain unchanged; three new
counts can be unavailable individually without losing the old inventory.

Backup v2 supersedes the earlier current-backup description above. A distinct
storage key preserves v1. The backup lock covers fresh reads, non-destructive
migration, persistence and verification; the shielded task drains both migration
and saving on cancellation. Decoders reject checksums/completeness contradictions.
Unknown/unavailable categories yield a partial snapshot, not an empty full backup.
Only latest v2 storage exists; retained backup history is still a v0.2 prerequisite.
CI retains both full HA baselines, Ruff, distribution, Hassfest and HACS checks.


### Deterministic pytest plugin initialization

Run `.venv/bin/python scripts/run_tests.py -q` (or the HA 2026.12 venv equivalent).
The launcher explicitly loads the official HA bootstrap with pytest's supported
`-p pytest_homeassistant` option before other plugin discovery, after pytest has
installed its assertion-rewriting hook. Core 2026.12
installs httpx2/probatio compatibility aliases in its package initializer; loading
respx before that initializer imports legacy httpx and raises RuntimeError. The
first push CI exposed this while another runner's different plugin order passed.
The launcher fixes import order without disabling plugin autoload, fixtures,
assertions or either HA job. The explicit `-p respx` test run verifies the formerly
problematic plugin can load first after HA initialization. Direct `pytest -q`
may remain installation-order dependent on 2026.12.


## v0.1.3 native panel and visual testing

Read docs/specifications/v0.1.3-alpha.md and docs/MANAGEMENT_PANEL.md before changing
panel behavior. The production panel ships local, dependency-free ES modules.
Dev-only pinned Playwright/Prettier dependencies are in package-lock.json. Native
HA frontend wheels match each baseline's own frontend manifest; no competing runtime
frontend requirement is installed by this integration.

```sh
npm ci
npm run format:check
npm run build
.venv/bin/python scripts/check_distribution.py
.venv/bin/python scripts/run_tests.py -q
.venv-ha2026.12/bin/python scripts/run_tests.py -q
npx playwright install chromium
UV_CACHE_DIR=/tmp/uv-cache npm test
# Installed Chromium can be selected locally:
UV_CACHE_DIR=/tmp/uv-cache CHROMIUM_PATH=/usr/bin/chromium npm test
# Other supported baseline / inventory size:
UV_CACHE_DIR=/tmp/uv-cache HA_PYTHON=.venv/bin/python DEEPER_TEST_RECORDS=1053 npm test
```

The browser runner starts real HA on loopback:3000 with a disposable synthetic
config, real admin authentication, WebSocket handlers and storage. It waits for a
fixture-only readiness route after the temporary token is written, preventing old
token/startup races. A native HA HTTP-config confirmation is handled in the browser
where applicable. The token file is private and never committed/uploaded. Only the
AtomOS transport is synthetic; no production URL/DNS/TLS code is weakened.
Frontend tests cover real navigation, downloads, storage/history/comparison/deletion,
light/dark/mobile/RU/EN, XSS-safe text, stale/unavailable presentation and request
ordering. Default renders 10000 synthetic rows in bounded table pages. CI covers
both baselines and 1053/10000 records (four browser combinations) alongside all
existing Python, Ruff, Hassfest/HACS and distribution checks.

Build verifies ES syntax/local module imports and emits deterministic hashes;
runtime distribution validation checks every module/hash. Backend exception
translations are synchronized into frontend errors by the build. No Node runtime
or CDN is required by the installed integration. CI also verifies no uncommitted
frontend build difference. Screenshots are actual browser captures; see
 docs/screenshots/v0.1.3-alpha/README.md. Dependency/HTTP compatibility warnings are
reported rather than filtered. The optional camera turbojpeg warning in a minimal
HA fixture does not exercise or affect the routing panel.

The native browser fixture additionally needs component dependencies omitted from the Core wheel. Before `npm test`, run `python scripts/prepare_panel_demo.py` with the selected HA environment. It installs exact requirements read from that Core version’s manifests (AI task, assist satellite, camera, FFmpeg, Supervisor, infrared and radio-frequency selectors, recursively including their dependencies). These are development-only dependencies, not integration runtime requirements. The readiness endpoint is enabled only after native service descriptions have loaded successfully.

Reliability regressions: `tests/test_history_recovery.py` uses real private HA Store files (including raw JSON corruption), while original memory-storage tests remain. `scripts/benchmark_history.py` measures 20/200 snapshots at 1053/10000 synthetic routes and a 10 ms heartbeat; both Python CI environments publish its JSONL artifact. Browser tests include coordinator updates via a development-only admin-authenticated fixture and delayed response/file races; no control endpoint is distributed. See docs/BACKUP_HISTORY_RECOVERY.md.

Issue #16 browser regressions: tests/frontend/issue16.spec.js (sorting and 100% width/theme/language sweep). Country labels regenerate explicitly with node scripts/update_country_names.mjs; never implicitly in CI builds. See docs/ISSUE_16_REPORT.md.

## v0.1.5 tunnel executor

See docs/TUNNEL_REINITIALIZATION.md and ISSUE_6_V015_REPORT.md. Run tests/test_reinitialize_regressions.py, tests/test_reinitialize_ws.py and tests/frontend/reinitialize.spec.js plus the full existing CI matrices. Firmware-policy injection is confined to synthetic tests/dev-only demo; never use it on hardware. Build rejects duplicate frontend methods. No hardware enabling is authorized by this implementation.

Issue #22: `identity.py` is optional read-only observation plus hass-scoped private binding registry. Use synthetic IDs only. Synthetic executor fixtures explicitly substitute identity policy; production firmware gate stays empty and single-controller gate cannot be enabled. See docs/PHYSICAL_IDENTITY.md.
Issue #23 adds executor-only `inspector.py` and native HA browser tests; offline metadata comparer/tests reused unchanged from PR #20. See docs/SMART_ROUTING_INSPECTOR.md.

Native Query/audit tests: tests/test_query.py and tests/frontend/query.spec.js; synthetic only. Query transport is mocked in the native HA demo. No live hardware/externally submitted domains are contacted in CI. See docs/NATIVE_QUERY.md and revisioned Issue #27 specification.

P0 target resolver and wire additions: [architecture / test / acceptance](docs/P0_TARGET_METADATA.md). General development requirements are pinned under docs/specifications/project-development-2026-12-17.md. Runtime ZIPs contain the actual tested checkout SHA in the filename and SHA256SUMS; PR merge checkout and push head can differ, compare tree.

Both HA test environments pin habluetooth 7.2.2: their existing Bluetooth fixture
patches `habluetooth.util.recover_adapter`, removed by unbounded 10.x resolution.
This is a test-only reproducibility constraint, not a runtime integration dependency.
Do not disable the fixture/plugin or warnings to bypass this incompatibility.
