"""Device setup, reconfiguration and supported reauthentication."""

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD, CONF_URL, CONF_USERNAME
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import ApiError, AtomOSClient, AuthenticationError, validate_url
from .const import DOMAIN

SCHEMA = vol.Schema(
    {
        vol.Required(CONF_URL): str,
        vol.Required(CONF_USERNAME, default="admin"): str,
        vol.Required(CONF_PASSWORD): TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        ),
    }
)


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """One config entry per normalized device origin."""

    VERSION = 1

    async def _configure(self, step, user_input):
        errors = {}
        suggestions = {}
        entry = None
        if step != "user":
            entry = (
                self._get_reauth_entry()
                if step == "reauth_confirm"
                else self._get_reconfigure_entry()
            )
            suggestions = {k: entry.data[k] for k in (CONF_URL, CONF_USERNAME)}
        if user_input is not None:
            client = None
            try:
                url = validate_url(user_input[CONF_URL])
                if entry is not None and url != entry.unique_id:
                    raise ValueError
                client = AtomOSClient(
                    url, user_input[CONF_USERNAME], user_input[CONF_PASSWORD]
                )
                await client.login()
            except ValueError:
                errors["base"] = "invalid_url"
            except AuthenticationError:
                errors["base"] = "invalid_auth"
            except ApiError as err:
                errors["base"] = (
                    "cannot_connect" if type(err) is ApiError else err.category
                )
            finally:
                if client:
                    await client.close()
            if not errors:
                data = {**user_input, CONF_URL: url}
                if entry is not None:
                    return self.async_update_reload_and_abort(entry, data_updates=data)
                await self.async_set_unique_id(url)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title="Deeper SmartTunnel", data=data)
        if user_input is not None:
            suggestions.update({k: user_input[k] for k in (CONF_URL, CONF_USERNAME)})
        return self.async_show_form(
            step_id=step,
            data_schema=self.add_suggested_values_to_schema(SCHEMA, suggestions),
            errors=errors,
        )

    async def async_step_user(self, user_input=None):
        return await self._configure("user", user_input)

    async def async_step_reconfigure(self, user_input=None):
        return await self._configure("reconfigure", user_input)

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        return await self._configure("reauth_confirm", user_input)
