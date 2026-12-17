"""Read-only Deeper SmartTunnel Manager."""

import asyncio
import logging
from dataclasses import asdict

import voluptuous as vol
from homeassistant.const import CONF_PASSWORD, CONF_URL, CONF_USERNAME, Platform
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import (
    HomeAssistantError,
    Unauthorized,
)
from homeassistant.helpers import config_validation as cv

from .api import ApiError, AtomOSClient, AuthenticationError
from .category_csv import export_category_csv, parse_category_csv, plan_category
from .const import CONF_CERTIFICATE_FINGERPRINT, CONF_TLS_MODE, DOMAIN, TLS_STRICT
from .coordinator import InventoryCoordinator
from .diagnostics import save_failed_diagnostics
from .errors import CsvValidationError, PreviewValidationError
from .inventory import Category
from .panel import add_panel_entry, remove_panel_entry, setup_panel
from .targets import diagnostic_export

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.SENSOR]


async def async_setup(hass, config):
    """Register admin-only local preview and backup actions."""

    async def handle(call):
        user = (
            await hass.auth.async_get_user(call.context.user_id)
            if call.context.user_id
            else None
        )
        if user is None or not user.is_admin:
            raise Unauthorized()
        entry = hass.config_entries.async_get_entry(call.data["entry_id"])
        if (
            entry is None
            or entry.domain != DOMAIN
            or getattr(entry, "runtime_data", None) is None
        ):
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="not_loaded"
            )
        coordinator = entry.runtime_data
        try:
            if call.service == "backup":
                return await coordinator.backups.create(coordinator.client)
            snapshot = await coordinator.client.read()
            category = Category(call.data["category"])
            if call.service == "export":
                return {
                    "category": category.value,
                    "csv": export_category_csv(snapshot.section(category)),
                    "export_capabilities": diagnostic_export("current_configuration"),
                }
            preview = plan_category(
                snapshot,
                parse_category_csv(
                    call.data["csv"].encode(),
                    category,
                    allowed_tunnels=snapshot.tunnels,
                ),
                category,
                mode=call.data["mode"],
            )
            return {
                "category": category.value,
                "fingerprint": preview.fingerprint,
                "additions": [asdict(r) for r in preview.additions],
                "deletions": [asdict(r) for r in preview.deletions],
                "changes": [[asdict(a), asdict(b)] for a, b in preview.changes],
                "target_count": len(preview.target),
                "export_capabilities": diagnostic_export(),
            }
        except AuthenticationError as err:
            entry.async_start_reauth(hass)
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key=err.category
            ) from None
        except ApiError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key=err.category
            ) from None
        except CsvValidationError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key=f"csv_{err.reason}",
                translation_placeholders={"line": str(err.line)},
            ) from None
        except PreviewValidationError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key=err.category
            ) from None
        except (ValueError, OSError):
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="operation_failed"
            ) from None

    common = {vol.Required("entry_id"): cv.string}
    hass.services.async_register(
        DOMAIN,
        "backup",
        handle,
        schema=vol.Schema(common),
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        "export",
        handle,
        schema=vol.Schema(
            {
                **common,
                vol.Optional("category", default="smart_domain"): vol.In(
                    [c.value for c in Category]
                ),
            }
        ),
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        "preview",
        handle,
        schema=vol.Schema(
            {
                **common,
                vol.Required("csv"): vol.All(cv.string, vol.Length(max=2_000_000)),
                vol.Optional("category", default="smart_domain"): vol.In(
                    [c.value for c in Category]
                ),
                vol.Optional("mode", default="merge"): vol.In(["merge", "exact"]),
            }
        ),
        supports_response=SupportsResponse.ONLY,
    )
    hass.data.setdefault(DOMAIN, {}).setdefault("panel_entries", set())
    hass.data[DOMAIN].setdefault("panel_registered", False)
    try:
        await setup_panel(hass)
    except (ValueError, HomeAssistantError, OSError):
        logging.getLogger(__name__).error(
            "Panel setup failed; sensors and actions remain available"
        )
    return True


async def async_setup_entry(hass, entry):
    client = AtomOSClient(
        entry.data[CONF_URL],
        entry.data[CONF_USERNAME],
        entry.data[CONF_PASSWORD],
        expanded_inventory=True,
        operational_inventory=True,
        tls_mode=entry.data.get(CONF_TLS_MODE, TLS_STRICT),
        certificate_fingerprint=entry.data.get(CONF_CERTIFICATE_FINGERPRINT),
    )
    try:
        coordinator = InventoryCoordinator(hass, entry, client)
        await coordinator.async_config_entry_first_refresh()
        entry.runtime_data = coordinator
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
        try:
            await add_panel_entry(hass, entry.entry_id)
        except (ValueError, HomeAssistantError, OSError):
            logging.getLogger(__name__).error(
                "Panel registration failed; sensors remain available"
            )
    except asyncio.CancelledError:
        await client.close()
        raise
    except Exception:
        try:
            await save_failed_diagnostics(hass, entry.entry_id, client)
        except (OSError, HomeAssistantError):
            pass  # Diagnostics must not mask the original setup failure.
        finally:
            await client.close()
        raise
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def _reload(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    if await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        remove_panel_entry(hass, entry.entry_id)
        await entry.runtime_data.audit.close()
        await entry.runtime_data.reinitialize.close()
        await entry.runtime_data.identity.close()
        await entry.runtime_data.backups.close()
        await entry.runtime_data.client.close()
        entry.runtime_data = None
        return True
    return False
