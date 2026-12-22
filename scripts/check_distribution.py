"""Check HACS default directory distribution has every runtime resource."""

import hashlib
import json
import re
import xml.etree.ElementTree as ET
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
    "identity.py",
    "query.py",
    "inspector.py",
    "targets.py",
    "operational.py",
    "reinitialize.py",
    "category_csv.py",
    "planning.py",
    "backup.py",
    "history.py",
    "panel.py",
    "panel_data.py",
    "panel_privacy.py",
    "frontend/panel.js",
    "frontend/ui.js",
    "frontend/locales.js",
    "frontend/build.json",
    "frontend/country_names.json",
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

build = json.loads((root / "frontend/build.json").read_text())
for name, digest in build["modules"].items():
    assert (
        hashlib.sha256((root / "frontend" / name).read_bytes()).hexdigest() == digest
    ), name
for name, digest in build["resources"].items():
    assert hashlib.sha256((root / "frontend" / name).read_bytes()).hexdigest() == digest
assert set(build["modules"]) == {"panel.js", "locales.js", "ui.js"}
print("Runtime distribution resources verified, including frontend build hashes")

# All country assets are local, licensed and free of executable/external content.
flags = root / "frontend/flags"
index = json.loads((flags / "index.json").read_text())
assert index["license"] == "MIT" and index["version"] == "7.5.0"
assert len(index["codes"]) == len(set(index["codes"])) == 249
assert {p.stem.upper() for p in flags.glob("*.svg")} == set(index["codes"])
assert "Panayiotis Lipiridis" in (flags / "LICENSE").read_text()
for country in index["codes"]:
    assert re.fullmatch(r"[A-Z]{2}", country)
    path = flags / f"{country.lower()}.svg"
    svg = ET.fromstring(path.read_bytes())
    assert "@import" not in path.read_text()
    for element in svg.iter():
        assert element.tag.split("}")[-1] not in {"script", "foreignObject"}
        for key, value in element.attrib.items():
            assert not key.lower().startswith("on")
            if key.endswith("href"):
                assert value.startswith("#") or value.startswith("data:")
names = json.loads((root / "frontend/country_names.json").read_text())
assert set(names) == {"en", "ru"}
assert all(set(labels) == set(index["codes"]) for labels in names.values())
assert "UNICODE LICENSE" in (root / "frontend/COUNTRY_NAMES_LICENSE").read_text()
print("249 local ISO SVG flags, MIT and Unicode notices verified")
