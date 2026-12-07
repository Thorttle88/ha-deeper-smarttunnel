# Development

Read [AGENTS.md](AGENTS.md), [FIRST_TASK.md](FIRST_TASK.md) and [ATOMOS_API.md](ATOMOS_API.md). Work in task branches; never merge or release without approval. Use synthetic data only.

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

GitHub Actions runs Ruff lint/format, pytest, runtime distribution checks, official Hassfest and HACS validation on push/PR. The HACS action also validates repository metadata and branding; a check failure must be investigated, not suppressed. Runtime distribution follows HACS's default `custom_components/deeper_smarttunnel` layout; no release ZIP or stable release is required or produced. Tests mock all device transport and never access hardware.

## Architecture and acceptance

- `api.py`: bounded isolated aiohttp sessions, local-origin validation, login then protected inventory, strict schema and full pagination, no routing mutation methods.
- `models.py`, `planning.py`: immutable normalized routes, strict CSV, deterministic merge/exact preview with initial-state fingerprint. Fingerprints are informational in this read-only alpha; there is no stale-plan execution path.
- `coordinator.py`, `config_flow.py`, `sensor.py`, `__init__.py`: HA lifecycle, reauth/reconfigure, per-entry runtime state, availability, counts and administrator-only response actions.
- `backup.py`: version-1 per-entry HA Store snapshot, read-back verification, no credentials. It is not a full HA backup; no restore/apply implementation exists.
- Native HA forms/actions with complete English/Russian resources. No custom frontend, global device state, execution layer or fake controls.

Acceptance includes the synthetic 1053 → 955 regression (943 retained, 110 deleted, 12 added), encoding/normalization/conflicts, malformed/HTML/error responses, authentication/session expiry, repeated pages and inconsistent totals, timeout without retry, isolated devices and serialized reads, flow errors, reauth/reconfigure, reload/unload, unavailable states, admin permissions and backup verification/redaction. Partial writes, mutation capacity errors and recovery execution belong to v0.2; the alpha exposes no write execution to test. Exact preview is explicit and nonempty but cannot be confirmed into execution.

## Official sources checked

Checked 2026-12-07:

- [HA manifest](https://developers.home-assistant.io/docs/creating_integration_manifest/): domain/name, codeowners, config flow, documentation, local polling and custom-integration version.
- [HA config entries](https://developers.home-assistant.io/docs/config_entries_index/) and [reauth/reconfigure](https://developers.home-assistant.io/docs/config_entries_config_flow_handler/): supported lifecycle patterns.
- [HACS integration requirements](https://www.hacs.xyz/docs/publish/integration/): one integration, all runtime files under its domain directory, manifest metadata, local brand icon; releases optional. Existing `assets/logo.svg` is rendered at 256×256 into the runtime `brand/icon.png`; no upload to another repository.
- [HA test plugin metadata](https://pypi.org/project/pytest-homeassistant-custom-component/0.13.375/): requires Python ≥3.14 and pins HA 2026.10.4.

Do not infer AtomOS success codes, firmware versions or device capacity from these sources. Extend schemas only with sanitized evidence and regression tests. Before hardware validation, compare the documented expected response shape with actual firmware. All hardware mutations require explicit maintainer approval; v0.1 cannot perform them. See READMEs for the HAOS installation/checklist and ROADMAP for later phases.

## Repository metadata prerequisite

HACS also checks GitHub repository topics. The initial validation passed 9/10 checks and failed only because this repository had no topics. Adding topics via the task's GitHub credential returned HTTP 403 (`Resource not accessible by integration`); the owner must set a topic such as `home-assistant` in GitHub **About → Topics**, then rerun the HACS job. This is repository metadata, not a runtime or test failure. No checks are ignored. The manifest category is `computers_network.routers_network`, following the current official category reference.
