"""Install version-matched native HA dependencies used by browser acceptance.

A Core wheel intentionally omits component requirements shipped in HA OS images.
Read the installed Core manifests instead of maintaining competing package pins.
This prepares only the synthetic development environment, never runtime installs.
"""

import json
import subprocess
import sys
from pathlib import Path

import homeassistant

COMPONENTS = (
    "ai_task",
    "assist_satellite",
    "camera",
    "ffmpeg",
    "hassio",
    "infrared",
    "radio_frequency",
)


def main():
    """Prepare imports required by native service descriptions and selectors."""
    root = Path(homeassistant.__file__).parent / "components"
    visited = set()
    requirements = set()

    def visit(domain):
        if domain in visited:
            return
        visited.add(domain)
        manifest = json.loads((root / domain / "manifest.json").read_text())
        requirements.update(manifest.get("requirements", []))
        for dependency in manifest.get("dependencies", []) + manifest.get(
            "after_dependencies", []
        ):
            visit(dependency)

    for domain in COMPONENTS:
        visit(domain)
    subprocess.run(
        [sys.executable, "-m", "pip", "install", *sorted(requirements)], check=True
    )


if __name__ == "__main__":
    main()
