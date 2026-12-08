"""HA custom integration fixtures. No hardware connections."""

from importlib.util import find_spec

import pytest

# HA 2026.12 ships its official pytest plugin with an autoload entry point.
# Retain the original toolkit and all checks for the 2026.10 compatibility job.
pytest_plugins = (
    ("pytest_homeassistant_custom_component",)
    if find_spec("pytest_homeassistant") is None
    else ()
)


@pytest.fixture(autouse=True)
def custom_integrations(enable_custom_integrations):
    yield
