"""HA diagnostics: explicit allowlist, no config-entry serialization."""


async def async_get_config_entry_diagnostics(hass, entry):
    """Only categories and anonymized response shapes, never network/user data."""
    coordinator = getattr(entry, "runtime_data", None)
    if coordinator is None:
        from homeassistant.helpers.storage import Store

        from .const import DOMAIN

        data = await Store(
            hass, 1, f"{DOMAIN}.{entry.entry_id}.diagnostics", private=True
        ).async_load()
        return {"format": 1, "loaded": False, **sanitize_diagnostics(data)}
    from .inventory import Category, firmware_version

    return {
        "format": 1,
        "loaded": True,
        "identity": coordinator.identity.view(),
        "tunnel_operation": {
            "enabled": coordinator.reinitialize.enabled,
            "journal_fault": coordinator.reinitialize.fault,
            "latest_state": coordinator.reinitialize.records[-1]["state"]
            if coordinator.reinitialize.records
            else None,
        },
        "firmware": firmware_version(coordinator.data.firmware),
        "routing_sections": {
            c.value: {
                "state": coordinator.data.section(c).status,
                "error": sanitize_diagnostics(
                    {"last_error": coordinator.data.section(c).error}
                )["last_error"],
            }
            for c in Category
        },
        **sanitize_diagnostics(coordinator.client.diagnostics()),
    }


async def save_failed_diagnostics(hass, entry_id, client):
    """Retain only value-free evidence when HA clears failed runtime_data."""
    from homeassistant.helpers.storage import Store

    from .const import DOMAIN

    await Store(hass, 1, f"{DOMAIN}.{entry_id}.diagnostics", private=True).async_save(
        sanitize_diagnostics(client.diagnostics())
    )


def sanitize_diagnostics(data):
    """Treat cached diagnostic storage as untrusted; reconstruct an allowlist."""
    from .response import KNOWN_FIELDS

    if not isinstance(data, dict):
        return {}
    categories = {
        "unavailable",
        "device_unavailable",
        "authentication_error",
        "session_expired",
        "unknown_response",
        "missing_fields",
        "pagination_error",
        "completeness_unproven",
        "tunnel_format",
        "business_error",
        "unsafe_destination",
        "dns_error",
        "unsafe_dns_address",
        "dns_address_changed",
        "tls_error",
        "certificate_verification_error",
        "untrusted_certificate",
        "certificate_name_mismatch",
        "certificate_expired",
        "certificate_fingerprint_mismatch",
        "invalid_certificate_fingerprint",
        "invalid_tls_settings",
        "rsa_encryption_error",
        "rsa_key_error",
        "atomos_decryption_error",
        "login_request_error",
        "login_response_error",
    }
    types = {"object", "array", "null", "number", "boolean", "string", "non_json"}

    def enum(value, choices):
        return value if isinstance(value, str) and value in choices else None

    def shape(value, depth=0):
        if not isinstance(value, dict) or depth > 4:
            return {}
        result = {"type": enum(value.get("type"), types) or "unknown"}
        if isinstance(value.get("fields"), dict):
            result["fields"] = {
                key: shape(value["fields"][key], depth + 1)
                for key in sorted(value["fields"].keys() & KNOWN_FIELDS)
            }
        if "item" in value:
            result["item"] = shape(value["item"], depth + 1)
        if type(value.get("other_fields")) is int:
            result["other_fields"] = max(0, min(value["other_fields"], 100))
        return result

    from .api import NETWORK_EXCEPTION_NAMES

    shapes = data.get("response_shapes", {})
    return {
        "last_error": enum(data.get("last_error"), categories),
        "last_operation": enum(
            data.get("last_operation"),
            {
                "dns",
                "login",
                "whitelist",
                "tunnels",
                "direct_domain",
                "smart_ip",
                "direct_ip",
                "firmware",
                "tunnel_reinitialize",
            },
        ),
        "http_status": data.get("http_status")
        if type(data.get("http_status")) is int and 100 <= data["http_status"] <= 599
        else None,
        "network_exception": enum(
            data.get("network_exception"), NETWORK_EXCEPTION_NAMES | {"ClientError"}
        ),
        "last_auth_event": enum(data.get("last_auth_event"), categories),
        "reauth_required": data.get("reauth_required") is True,
        "session_recoveries": max(0, min(data.get("session_recoveries", 0), 1_000_000))
        if type(data.get("session_recoveries")) is int
        else 0,
        "business_error_code": enum(
            data.get("business_error_code"),
            {"DPN.CustomDomain.reachedMax", "decryptionError"},
        ),
        "response_shapes": {
            key: shape(shapes[key])
            for key in (
                "whitelist",
                "tunnels",
                "login",
                "direct_domain",
                "smart_ip",
                "direct_ip",
                "firmware",
                "tunnel_reinitialize",
            )
            if isinstance(shapes, dict) and key in shapes
        },
    }
