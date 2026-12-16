"""Native staged setup: credentials, optional certificate pin/consent, validation."""

import json
import logging

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD, CONF_URL, CONF_USERNAME
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import ApiError, AtomOSClient, AuthenticationError, validate_url
from .const import (
    CONF_CERTIFICATE_FINGERPRINT,
    CONF_TLS_MODE,
    DEFAULT_URL,
    DOMAIN,
    TLS_FINGERPRINT,
    TLS_INSECURE,
    TLS_STRICT,
)
from .diagnostics import sanitize_diagnostics
from .errors import InvalidCertificateFingerprint, SessionExpired
from .identity import FIELD, registry
from .tls import TlsSettings, normalize_certificate_fingerprint

_LOGGER = logging.getLogger(__name__)


def main_schema(mode=TLS_STRICT):
    """No saved password defaults or fingerprint field outside its dedicated step."""
    return vol.Schema(
        {
            vol.Required(CONF_URL, default=DEFAULT_URL): str,
            vol.Required(CONF_USERNAME, default="admin"): str,
            vol.Required(CONF_PASSWORD): TextSelector(
                TextSelectorConfig(type=TextSelectorType.PASSWORD)
            ),
            vol.Optional(CONF_TLS_MODE, default=mode): SelectSelector(
                SelectSelectorConfig(
                    options=[TLS_STRICT, TLS_FINGERPRINT, TLS_INSECURE],
                    mode=SelectSelectorMode.DROPDOWN,
                    translation_key="tls_mode",
                )
            ),
        }
    )


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """One origin per entry, immutable identity across credentials/TLS changes."""

    VERSION = 1

    def __init__(self):
        self._pending = None
        self._origin_step = "user"
        self._entry = None
        self._last_diagnostic = None

    def _log_failure(self, error, client=None):
        # Before an entry exists HA cannot offer its diagnostics download. Emit
        # one bounded, allowlisted structure per distinct failure, no exc_info.
        evidence = sanitize_diagnostics(client.diagnostics()) if client else {}
        diagnostic = json.dumps(
            {"category": error, "structure": evidence}, sort_keys=True
        )
        if diagnostic != self._last_diagnostic:
            message = (
                "Диагностика подключения: %s"
                if self.hass.config.language == "ru"
                else "Initial connection diagnostic: %s"
            )
            _LOGGER.warning(message, diagnostic)
            self._last_diagnostic = diagnostic

    def _main_form(self, errors=None, suggestions=None):
        values = {
            CONF_URL: DEFAULT_URL,
            CONF_USERNAME: "admin",
            CONF_TLS_MODE: TLS_STRICT,
        }
        if self._entry is not None:
            values.update({k: self._entry.data[k] for k in (CONF_URL, CONF_USERNAME)})
            values[CONF_TLS_MODE] = self._entry.data.get(CONF_TLS_MODE, TLS_STRICT)
        if suggestions:
            values.update({k: suggestions[k] for k in values if k in suggestions})
        return self.async_show_form(
            step_id=self._origin_step,
            description_placeholders={"recommended_url": DEFAULT_URL},
            data_schema=self.add_suggested_values_to_schema(
                main_schema(values[CONF_TLS_MODE]), values
            ),
            errors=errors or {},
        )

    async def _configure(self, step, user_input):
        self._origin_step = step
        self._entry = (
            self._get_reauth_entry()
            if step == "reauth_confirm"
            else self._get_reconfigure_entry()
            if step == "reconfigure"
            else None
        )
        if user_input is None:
            return self._main_form()
        try:
            url = validate_url(user_input[CONF_URL])
            if (
                self._entry is not None
                and url != self._entry.data[CONF_URL]
                and (step != "reconfigure" or not self._entry.data.get(FIELD))
            ):
                raise ValueError
        except ValueError:
            return self._main_form({"base": "invalid_url"}, user_input)
        previous_mode = (
            self._entry.data.get(CONF_TLS_MODE, TLS_STRICT)
            if self._entry
            else TLS_STRICT
        )
        mode = user_input.get(CONF_TLS_MODE, previous_mode)
        self._pending = {
            CONF_URL: url,
            CONF_USERNAME: user_input[CONF_USERNAME],
            CONF_PASSWORD: user_input[CONF_PASSWORD],
            CONF_TLS_MODE: mode,
        }
        # Reauth uses the exact existing TLS policy unless explicitly changed.
        same_reauth = step == "reauth_confirm" and mode == previous_mode
        if mode == TLS_FINGERPRINT and url.startswith("https://"):
            if same_reauth and self._entry.data.get(CONF_CERTIFICATE_FINGERPRINT):
                self._pending[CONF_CERTIFICATE_FINGERPRINT] = self._entry.data[
                    CONF_CERTIFICATE_FINGERPRINT
                ]
            else:
                return await self.async_step_certificate()
        elif mode == TLS_INSECURE and url.startswith("https://") and not same_reauth:
            return await self.async_step_confirm_insecure()
        return await self._connect()

    async def async_step_certificate(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                self._pending[CONF_CERTIFICATE_FINGERPRINT] = (
                    normalize_certificate_fingerprint(
                        user_input.get(CONF_CERTIFICATE_FINGERPRINT)
                    )
                )
            except InvalidCertificateFingerprint as err:
                errors["base"] = err.category
                self._log_failure(err.category)
            else:
                return await self._connect()
        return self.async_show_form(
            step_id="certificate",
            errors=errors,
            data_schema=vol.Schema({vol.Required(CONF_CERTIFICATE_FINGERPRINT): str}),
        )

    async def async_step_confirm_insecure(self, user_input=None):
        errors = {}
        if user_input is not None:
            if user_input.get("confirm_insecure") is True:
                return await self._connect()
            errors["base"] = "insecure_confirmation_required"
        return self.async_show_form(
            step_id="confirm_insecure",
            errors=errors,
            data_schema=vol.Schema(
                {vol.Required("confirm_insecure", default=False): bool}
            ),
        )

    async def _connect(self):
        client = None
        try:
            settings = TlsSettings.for_url(
                self._pending[CONF_URL],
                self._pending[CONF_TLS_MODE],
                self._pending.get(CONF_CERTIFICATE_FINGERPRINT),
            )
            client = AtomOSClient(
                self._pending[CONF_URL],
                self._pending[CONF_USERNAME],
                self._pending[CONF_PASSWORD],
                tls_mode=settings.mode,
                certificate_fingerprint=settings.certificate_fingerprint,
            )
            await client.login()
            digest = None
            try:
                digest = await client.identify()
            except ApiError:
                pass  # Optional identity cannot break older firmware reads.
            state = await registry(self.hass).check_flow(
                self._entry, digest, self.flow_id
            )
            # Quarantine restricts write authority and address changes, not
            # credential recovery at an existing origin. Keep the old binding.
            same_origin = (
                self._entry is not None
                and self._pending[CONF_URL] == self._entry.data[CONF_URL]
            )
            if state in {"duplicate", "identity_changed"} and not same_origin:
                return self._main_form(
                    {
                        "base": "identity_duplicate"
                        if state == "duplicate"
                        else "identity_changed"
                    },
                    self._pending,
                )
            if (
                self._entry is not None
                and self._pending[CONF_URL] != self._entry.data[CONF_URL]
                and state != "verified"
            ):
                return self._main_form({"base": "identity_unknown"}, self._pending)
            if state == "verified":
                self._pending[FIELD] = digest
        except ApiError as err:
            error = (
                "invalid_auth"
                if type(err) in (AuthenticationError, SessionExpired)
                else ("cannot_connect" if type(err) is ApiError else err.category)
            )
            self._log_failure(err.category, client)
            return self._main_form({"base": error}, self._pending)
        finally:
            if client:
                await client.close()
        data, self._pending = self._pending, None
        if self._entry is not None:
            updated = {**self._entry.data, **data}
            if data[CONF_TLS_MODE] != TLS_FINGERPRINT:
                updated.pop(CONF_CERTIFICATE_FINGERPRINT, None)
            return self.async_update_reload_and_abort(self._entry, data=updated)
        await self.async_set_unique_id(data[CONF_URL])
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title="Deeper SmartTunnel", data=data)

    async def async_step_user(self, user_input=None):
        return await self._configure("user", user_input)

    async def async_step_reconfigure(self, user_input=None):
        return await self._configure("reconfigure", user_input)

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        return await self._configure("reauth_confirm", user_input)
