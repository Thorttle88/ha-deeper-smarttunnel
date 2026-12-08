"""Check HACS default directory distribution has every runtime resource."""

import json
from pathlib import Path

root = Path("custom_components/deeper_smarttunnel")
for name in (
    "__init__.py",
    "api.py",
    "auth.py",
    "THIRD_PARTY_NOTICES.md",
    "errors.py",
    "network.py",
    "tls.py",
    "response.py",
    "diagnostics.py",
    "models.py",
    "inventory.py",
    "category_csv.py",
    "planning.py",
    "backup.py",
    "config_flow.py",
    "coordinator.py",
    "sensor.py",
    "const.py",
    "manifest.json",
    "strings.json",
    "translations/en.json",
    "translations/ru.json",
    "services.yaml",
    "brand/icon.png",
):
    assert (root / name).is_file(), name
for name in (
    "manifest.json",
    "strings.json",
    "translations/en.json",
    "translations/ru.json",
):
    json.loads((root / name).read_text())

assert (root / "THIRD_PARTY_NOTICES.md").read_bytes() == Path(
    "THIRD_PARTY_NOTICES.md"
).read_bytes()

print("Runtime distribution resources verified")
