"""Native staged TLS forms, compatibility, stable entities and safe initial errors."""

import json
from unittest.mock import patch

import pytest
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry
from test_ha import DATA, mock_client
from test_tls_policy import SYNTHETIC_PIN

from custom_components.deeper_smarttunnel.const import (
    CONF_CERTIFICATE_FINGERPRINT as PIN,
)
from custom_components.deeper_smarttunnel.const import (
    CONF_TLS_MODE as MODE,
)
from custom_components.deeper_smarttunnel.const import (
    DEFAULT_URL,
    DOMAIN,
)
from custom_components.deeper_smarttunnel.errors import CertificateFingerprintMismatch
from custom_components.deeper_smarttunnel.response import response_shape

HTTPS_DATA = {**DATA, "url": DEFAULT_URL}


async def test_new_flow_defaults_and_conditional_pin(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    fields = {
        key.schema: (key, value) for key, value in result["data_schema"].schema.items()
    }
    assert fields["url"][0].description["suggested_value"] == DEFAULT_URL
    assert fields[MODE][0].description["suggested_value"] == "strict"
    assert fields["username"][0].description["suggested_value"] == "admin"
    assert fields["password"][1].config["type"] == "password"
    assert PIN not in fields
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**HTTPS_DATA, MODE: "fingerprint"}
    )
    assert result["step_id"] == "certificate"
    assert [key.schema for key in result["data_schema"].schema] == [PIN]
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {PIN: "bad-pin"}
    )
    assert result["errors"]["base"] == "invalid_certificate_fingerprint"


async def test_fingerprint_entry_creation_and_no_extra_probe(hass):
    client = mock_client()
    with (
        patch(
            "custom_components.deeper_smarttunnel.config_flow.AtomOSClient",
            return_value=client,
        ) as factory,
        patch(
            "custom_components.deeper_smarttunnel.async_setup_entry", return_value=True
        ),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "user"}, data={**HTTPS_DATA, MODE: "fingerprint"}
        )
        factory.assert_not_called()
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {PIN: ":".join(["AB"] * 32)}
        )
        assert result["type"] == "create_entry"
        assert result["data"][PIN] == SYNTHETIC_PIN
        assert factory.call_args.kwargs == {
            "tls_mode": "fingerprint",
            "certificate_fingerprint": SYNTHETIC_PIN,
        }
        client.login.assert_awaited_once()
        client.close.assert_awaited_once()
        await hass.async_block_till_done()


async def test_insecure_requires_unchecked_confirmation(hass):
    client = mock_client()
    with (
        patch(
            "custom_components.deeper_smarttunnel.config_flow.AtomOSClient",
            return_value=client,
        ) as factory,
        patch(
            "custom_components.deeper_smarttunnel.async_setup_entry", return_value=True
        ),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "user"}, data={**HTTPS_DATA, MODE: "insecure"}
        )
        assert result["step_id"] == "confirm_insecure"
        factory.assert_not_called()
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"confirm_insecure": False}
        )
        assert result["errors"]["base"] == "insecure_confirmation_required"
        factory.assert_not_called()
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"confirm_insecure": True}
        )
        assert result["data"][MODE] == "insecure"
        assert "confirm_insecure" not in result["data"]
        assert factory.call_args.kwargs["tls_mode"] == "insecure"
        await hass.async_block_till_done()


@pytest.mark.parametrize("mode", ["strict", "fingerprint", "insecure"])
async def test_reauth_retains_previous_tls_policy(hass, mode):
    data = {**HTTPS_DATA, MODE: mode}
    if mode == "fingerprint":
        data[PIN] = SYNTHETIC_PIN
    entry = MockConfigEntry(domain=DOMAIN, data=data, unique_id=DEFAULT_URL)
    entry.add_to_hass(hass)
    with (
        patch(
            "custom_components.deeper_smarttunnel.config_flow.AtomOSClient",
            return_value=mock_client(),
        ) as factory,
        patch.object(hass.config_entries, "async_reload", return_value=True),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "reauth", "entry_id": entry.entry_id}, data=data
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], HTTPS_DATA
        )
        assert result["reason"] == "reauth_successful"
        assert factory.call_args.kwargs["tls_mode"] == mode
        assert factory.call_args.kwargs["certificate_fingerprint"] == data.get(PIN)
        assert entry.data[MODE] == mode


@pytest.mark.parametrize(
    "previous,target",
    [
        ("strict", "fingerprint"),
        ("fingerprint", "strict"),
        ("strict", "insecure"),
        ("fingerprint", "fingerprint"),
    ],
)
async def test_reconfigure_changes_tls_without_replacing_entities(
    hass, previous, target
):
    data = {**HTTPS_DATA, MODE: previous}
    if previous == "fingerprint":
        data[PIN] = "cd" * 32
    entry = MockConfigEntry(domain=DOMAIN, data=data, unique_id=DEFAULT_URL)
    entry.add_to_hass(hass)
    with patch(
        "custom_components.deeper_smarttunnel.AtomOSClient",
        side_effect=[mock_client(), mock_client()],
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        registry = er.async_get(hass)
        before = [
            (e.entity_id, e.unique_id)
            for e in er.async_entries_for_config_entry(registry, entry.entry_id)
        ]
        with patch(
            "custom_components.deeper_smarttunnel.config_flow.AtomOSClient",
            return_value=mock_client(),
        ):
            result = await hass.config_entries.flow.async_init(
                DOMAIN,
                context={"source": "reconfigure", "entry_id": entry.entry_id},
                data={**HTTPS_DATA, MODE: target},
            )
            if target == "fingerprint":
                result = await hass.config_entries.flow.async_configure(
                    result["flow_id"], {PIN: SYNTHETIC_PIN}
                )
            elif target == "insecure":
                result = await hass.config_entries.flow.async_configure(
                    result["flow_id"], {"confirm_insecure": True}
                )
            assert result["reason"] == "reconfigure_successful"
        await hass.async_block_till_done()
        assert entry.data[MODE] == target
        assert entry.data.get(PIN) == (
            SYNTHETIC_PIN if target == "fingerprint" else None
        )
        assert [
            (e.entity_id, e.unique_id)
            for e in er.async_entries_for_config_entry(registry, entry.entry_id)
        ] == before
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_initial_tls_failure_logs_only_safe_structure(hass, caplog):
    client = mock_client()
    client.login.side_effect = CertificateFingerprintMismatch()
    client.diagnostics.return_value = {
        "last_error": "certificate_fingerprint_mismatch",
        "response_shapes": {
            "tunnels": response_shape(
                [
                    {
                        "activeIp": "private-address",
                        "addedByUser": True,
                        "domainName": "private-domain.example",
                        "certificate_fingerprint": SYNTHETIC_PIN,
                    }
                ]
            )
        },
        "password": DATA["password"],
        "url": DEFAULT_URL,
        "token": "private-token",
    }
    with patch(
        "custom_components.deeper_smarttunnel.config_flow.AtomOSClient",
        return_value=client,
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "user"}, data={**HTTPS_DATA, MODE: "fingerprint"}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {PIN: SYNTHETIC_PIN}
        )
    assert result["errors"]["base"] == "certificate_fingerprint_mismatch"
    assert "Initial connection diagnostic:" in caplog.text
    assert "certificate_fingerprint_mismatch" in caplog.text
    for secret in (
        DATA["password"],
        DEFAULT_URL,
        SYNTHETIC_PIN,
        "private-token",
        "private-address",
        "private-domain.example",
    ):
        assert secret not in caplog.text
    assert not hass.config_entries.async_entries(DOMAIN)
    client.close.assert_awaited_once()


@pytest.mark.parametrize("mode", ["fingerprint", "insecure"])
async def test_http_rejects_contradictory_tls_modes(hass, mode):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}, data={**DATA, MODE: mode}
    )
    assert result["errors"]["base"] == "invalid_tls_settings"


async def test_old_entries_and_multi_device_tls_passed_at_runtime(hass):
    configurations = [
        DATA,
        {**HTTPS_DATA, MODE: "fingerprint", PIN: SYNTHETIC_PIN},
        {**HTTPS_DATA, "url": "https://other.local", MODE: "insecure"},
    ]
    with patch(
        "custom_components.deeper_smarttunnel.AtomOSClient",
        side_effect=[mock_client() for _ in configurations],
    ) as factory:
        for data in configurations:
            entry = MockConfigEntry(domain=DOMAIN, data=data, unique_id=data["url"])
            entry.add_to_hass(hass)
            assert await hass.config_entries.async_setup(entry.entry_id)
            await hass.async_block_till_done()
            assert factory.call_args.kwargs["tls_mode"] == data.get(MODE, "strict")
            assert factory.call_args.kwargs["certificate_fingerprint"] == data.get(PIN)
            assert await hass.config_entries.async_unload(entry.entry_id)


def test_tls_warning_translations_and_http_disclosure():
    from pathlib import Path

    for lang in ("en", "ru"):
        data = json.loads(
            Path(
                f"custom_components/deeper_smarttunnel/translations/{lang}.json"
            ).read_text()
        )
        assert data["config"]["step"]["confirm_insecure"]["description"]
        assert "HTTP" in data["config"]["step"]["user"]["description"]
        assert set(data["selector"]["tls_mode"]["options"]) == {
            "strict",
            "fingerprint",
            "insecure",
        }
