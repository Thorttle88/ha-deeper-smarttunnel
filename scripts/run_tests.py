"""Load HA's official bootstrap before other auto-discovered pytest plugins.

Core 2026.12 aliases httpx2/probatio before plugins such as respx import legacy
names. Use pytest's supported -p option after it installs assertion rewriting;
keep all plugin autoload, fixtures and assertions enabled on both HA baselines.
"""

import sys
from importlib.util import find_spec

import pytest


def main():
    args = sys.argv[1:] or ["-q"]
    if find_spec("pytest_homeassistant") is not None:
        args = ["-p", "pytest_homeassistant", *args]
    return pytest.main(args)


if __name__ == "__main__":
    raise SystemExit(main())
