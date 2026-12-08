"""Exercise native HA image serving, not just the presence of a brand file."""

from collections import deque
from pathlib import Path
from unittest.mock import patch

import pytest
from aiohttp.test_utils import make_mocked_request
from homeassistant.components import brands
from homeassistant.components.http import KEY_AUTHENTICATED

from custom_components.deeper_smarttunnel.const import DOMAIN

# Marketplace view is new in HA 2026.12; the compatibility job exercises the
# integration image endpoint. No existing checks are skipped or replaced.
VIEWS = [brands.BrandsIntegrationView]
if hasattr(brands, "BrandsMarketplaceView"):
    VIEWS.append(brands.BrandsMarketplaceView)


@pytest.mark.parametrize("view_class", VIEWS)
@pytest.mark.parametrize(
    "image", ["icon.png", "logo.png", "dark_icon.png", "icon@2x.png"]
)
async def test_local_brand_image_and_fallback_served_without_cdn(
    hass, view_class, image
):
    hass.data["brands"] = deque(["synthetic-brand-token"], maxlen=2)
    request = make_mocked_request(
        "GET", f"/api/brands/integration/{DOMAIN}/{image}?placeholder=no"
    )
    request[KEY_AUTHENTICATED] = True
    view = view_class(hass)
    with patch.object(
        view,
        "_fetch_and_cache",
        side_effect=AssertionError("Local image must not use CDN"),
    ):
        result = await view.get(request, DOMAIN, image)
    assert result.status == 200
    assert result.content_type == "image/png"
    assert (
        result.body
        == Path("custom_components/deeper_smarttunnel/brand/icon.png").read_bytes()
    )
