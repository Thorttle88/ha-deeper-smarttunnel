"""Redact this panel's payloads from native HA WebSocket traffic logging.

HA logs incoming frames before command validation and serialized replies after
handling. A domain-specific filter preserves records/severity and unrelated HA
traffic, without changing logger levels, handlers, framework code or validation.
"""

import logging

from .const import DOMAIN

RESPONSE_MARKER = "_deeper_smarttunnel_response"
PRIVACY_FILTER = f"{DOMAIN}_panel_privacy"
TRAFFIC_LOGGER = "homeassistant.components.websocket_api.http.connection"


class PanelPrivacyFilter(logging.Filter):
    def __init__(self):
        super().__init__(PRIVACY_FILTER)

    def filter(self, record):
        def safe(value):
            if isinstance(value, dict) and value.get("type") == f"{DOMAIN}/panel":
                return {
                    "id": value.get("id") if type(value.get("id")) is int else None,
                    "type": f"{DOMAIN}/panel",
                    "payload": "[redacted]",
                }
            if isinstance(value, (bytes, str)):
                marker = (
                    RESPONSE_MARKER.encode()
                    if isinstance(value, bytes)
                    else RESPONSE_MARKER
                )
                if marker in value:
                    return "[Deeper SmartTunnel response redacted]"
            if (
                isinstance(value, dict)
                and isinstance(value.get("result"), dict)
                and value["result"].get(RESPONSE_MARKER) is True
            ):
                return "[Deeper SmartTunnel response redacted]"
            return value

        if isinstance(record.args, tuple):
            record.args = tuple(safe(value) for value in record.args)
        elif isinstance(record.args, dict):
            record.args = safe(record.args)
        return True


def install_panel_privacy():
    logger = logging.getLogger(TRAFFIC_LOGGER)
    if not any(item.name == PRIVACY_FILTER for item in logger.filters):
        logger.addFilter(PanelPrivacyFilter())
