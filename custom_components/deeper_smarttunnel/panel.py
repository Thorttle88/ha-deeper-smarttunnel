"""Admin-only native HA panel and bounded, authenticated WebSocket operations."""

import asyncio
import json
from dataclasses import asdict
from pathlib import Path

import voluptuous as vol
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.websocket_api.messages import (
    message_to_json_bytes,
    result_message,
)
from homeassistant.loader import async_get_integration
from homeassistant.util import dt as dt_util

from .api import ApiError, AuthenticationError
from .backup import decode_backup
from .category_csv import export_category_csv, parse_category_csv, plan_category
from .const import DOMAIN
from .diagnostics import sanitize_diagnostics
from .errors import CsvValidationError, HistoryError, PreviewValidationError
from .history import (
    delete_history,
    history_limit,
    history_payload,
    history_summary,
    list_history,
    preserve_legacy,
    set_history_limit,
)
from .inspector import InspectorError, inspect, propose
from .inventory import Category
from .panel_data import compare_snapshots, difference, filtered_records, statistics
from .panel_privacy import RESPONSE_MARKER, install_panel_privacy
from .query import AuditError
from .reinitialize import ReinitializeError
from .targets import (
    TargetMetadataError,
    diagnostic_export,
    metadata_timestamp,
    proposal_context,
    target_options,
)

PANEL_PATH = "deeper-smarttunnel"
ASSET_PATH = "/deeper_smarttunnel/panel.js"
COMMAND = f"{DOMAIN}/panel"


async def setup_panel(hass):
    install_panel_privacy()
    state = hass.data.setdefault(DOMAIN, {})
    state.setdefault("panel_entries", set())
    state.setdefault("panel_registered", False)
    state["panel_ready"] = False
    state["version"] = (await async_get_integration(hass, DOMAIN)).manifest["version"]
    websocket_api.async_register_command(hass, panel_command)
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                "/deeper_smarttunnel_brand/icon.png",
                str(Path(__file__).parent / "brand" / "icon.png"),
                True,
            ),
            StaticPathConfig(
                "/deeper_smarttunnel", str(Path(__file__).parent / "frontend"), False
            ),
        ]
    )
    hass.data.setdefault(DOMAIN, {})["panel_entries"] = set()
    hass.data[DOMAIN]["panel_registered"] = False
    state["panel_ready"] = True


async def add_panel_entry(hass, entry_id):
    if not hass.data[DOMAIN].get("panel_ready"):
        return
    entries = hass.data[DOMAIN]["panel_entries"]
    if not entries:
        await panel_custom.async_register_panel(
            hass,
            frontend_url_path=PANEL_PATH,
            webcomponent_name="deeper-smarttunnel-panel",
            sidebar_title="Deeper SmartTunnel",
            sidebar_icon="mdi:routes",
            module_url=f"{ASSET_PATH}?v={hass.data[DOMAIN]['version']}",
            require_admin=True,
            config_panel_domain=DOMAIN,
        )
    hass.data[DOMAIN]["panel_registered"] = True
    entries.add(entry_id)


def remove_panel_entry(hass, entry_id):
    entries = hass.data[DOMAIN]["panel_entries"]
    entries.discard(entry_id)
    if not entries and hass.data[DOMAIN].get("panel_registered"):
        hass.data[DOMAIN]["panel_registered"] = False
        frontend.async_remove_panel(hass, PANEL_PATH, warn_if_unknown=False)


def strict_integer(value):
    if type(value) is not int:
        raise vol.Invalid("Expected an integer")
    return value


SCHEMA = {
    vol.Required("type"): COMMAND,
    vol.Required("action"): vol.In(
        [
            "audit_start",
            "audit_status",
            "audit_cancel",
            "audit_export",
            "inspect",
            "inspect_preview",
            "tunnel_state",
            "tunnel_configure",
            "tunnel_prepare",
            "tunnel_execute",
            "tunnel_reconcile",
            "devices",
            "inventory",
            "refresh",
            "preview",
            "export",
            "backups",
            "backup",
            "download",
            "compare",
            "delete",
            "settings",
            "diagnostics",
        ]
    ),
    vol.Optional("entry_id"): vol.All(str, vol.Length(min=1, max=128)),
    vol.Optional("category", default="smart_domain"): vol.In(
        [c.value for c in Category]
    ),
    vol.Optional("page", default=1): vol.All(
        strict_integer, vol.Range(min=1, max=100001)
    ),
    vol.Optional("size", default=50): vol.All(
        strict_integer, vol.Range(min=1, max=100)
    ),
    vol.Optional("search", default=""): vol.All(str, vol.Length(max=253)),
    vol.Optional("tunnel", default=""): vol.All(str, vol.Length(max=64)),
    vol.Optional("mode", default="merge"): vol.In(["merge", "exact"]),
    vol.Optional("audit_id"): vol.All(str, vol.Match(r"^[a-f0-9]{32}$")),
    vol.Optional("audit_category", default="all"): vol.In(
        ["all"] + [c.value for c in Category]
    ),
    vol.Optional("resources"): vol.All(str, vol.Length(max=30_000)),
    vol.Optional("csv"): vol.All(str, vol.Length(max=2_000_000)),
    vol.Optional("format", default="csv"): vol.In(["csv", "json"]),
    vol.Optional("sort", default="domain"): vol.In(
        ["domain", "region", "country", "tunnel", "ip", "route_type"]
    ),
    vol.Optional("descending", default=False): bool,
    vol.Optional("language"): vol.In(["en", "ru"]),
    vol.Optional("region", default=""): vol.All(str, vol.Length(max=64)),
    vol.Optional("country", default=""): vol.All(str, vol.Length(max=64)),
    vol.Optional("filtered", default=False): bool,
    vol.Optional("summary", default=False): bool,
    vol.Optional("limit"): vol.All(strict_integer, vol.Range(min=2, max=200)),
    vol.Optional("confirm", default=False): bool,
    vol.Optional("enabled"): bool,
    vol.Optional("confirmation"): vol.All(str, vol.Match(r"^[a-f0-9]{32}$")),
    vol.Optional("operation_id"): vol.All(str, vol.Match(r"^[a-f0-9]{32}$")),
    vol.Optional("other_id"): vol.All(str, vol.Match(r"^[a-f0-9]{32}$")),
    vol.Optional("backup_id"): vol.All(str, vol.Match(r"^[a-f0-9]{32}$")),
}


def encode_cached_response(msg_id, result):
    """Use HA's exact result encoder in executor, before the final send fence."""
    size = len(json.dumps(result, ensure_ascii=False).encode())
    encoded = message_to_json_bytes(
        result_message(msg_id, {**result, RESPONSE_MARKER: True})
    )
    return size, encoded


# Validate private payloads *inside* the handler: HA logs entire commands on
# registry-schema failures. Valid native envelopes must not log CSV contents.
@websocket_api.websocket_command({"type": COMMAND, vol.Optional(str): object})
@websocket_api.require_admin
@websocket_api.async_response
async def panel_command(hass, connection, msg):
    """Never serialize config-entry data or raw exception messages."""
    entry = None
    cache_guard = None
    try:
        msg = vol.Schema({vol.Required("id"): strict_integer, **SCHEMA})(msg)
    except vol.Invalid:
        connection.send_error(msg["id"], "invalid_format", "invalid_parameters")
        return
    try:
        action = msg["action"]
        if action == "devices":
            devices = []
            for item in hass.config_entries.async_entries(DOMAIN):
                coordinator = getattr(item, "runtime_data", None)
                if coordinator is not None:
                    devices.append(
                        {
                            "entry_id": item.entry_id,
                            "title": item.title or "Deeper SmartTunnel",
                            "reinitialize": coordinator.reinitialize.view(
                                coordinator.data.firmware
                            ),
                            "firmware": coordinator.data.firmware,
                            "last_success": coordinator.last_success.isoformat()
                            if coordinator.last_success
                            else None,
                            "available": coordinator.last_update_success,
                        }
                    )
            connection.send_result(
                msg["id"],
                {
                    "version": hass.data[DOMAIN]["version"],
                    "devices": devices,
                    RESPONSE_MARKER: True,
                },
            )
            return
        entry = hass.config_entries.async_get_entry(msg.get("entry_id", ""))
        if (
            entry is None
            or entry.domain != DOMAIN
            or getattr(entry, "runtime_data", None) is None
        ):
            raise ValueError("Entry unavailable")
        coordinator = entry.runtime_data
        if action.startswith("audit_"):
            manager = coordinator.audit
            if action == "audit_start":
                result = await manager.start(
                    connection.user.id,
                    msg.get("resources", ""),
                    msg["audit_category"],
                    msg["tunnel"],
                )
            elif action == "audit_cancel":
                result = await manager.cancel(msg["audit_id"], connection.user.id)
            else:
                result = await manager.status(msg["audit_id"], connection.user.id)
                cache_guard = (coordinator.data, metadata(coordinator))
                if action == "audit_export":
                    result = {
                        "content": await hass.async_add_executor_job(
                            lambda report=result: json.dumps(
                                report, ensure_ascii=False, indent=2
                            )
                        ),
                        "filename": "deeper-query-audit.json",
                        "mime": "application/json",
                    }
        elif action in {"inspect", "inspect_preview"}:
            snapshot = coordinator.data
            state = metadata(coordinator)
            cache_guard = (snapshot, state)
            stamp = await coordinator.audit.stamp(snapshot, state["last_success"])
            if action == "inspect_preview":
                if state["stale"]:
                    raise InspectorError("stale")
                result = await hass.async_add_executor_job(
                    propose,
                    snapshot,
                    msg["resources"],
                    Category(msg["category"]),
                    msg["tunnel"],
                    msg["region"],
                    msg["country"],
                )
                result["created"] = dt_util.utcnow().isoformat()
                result["provenance"] = {
                    "entry_id": entry.entry_id,
                    "snapshot_read_at": state["last_success"],
                    "source": "coordinator_cache",
                    "snapshot_id": stamp["snapshot_id"],
                }
            else:
                result = await hass.async_add_executor_job(
                    inspect, snapshot, msg["resources"]
                )
            if not metadata_matches(state, coordinator) or (
                action == "inspect_preview" and coordinator.data is not snapshot
            ):
                if action == "inspect_preview":
                    raise InspectorError("stale")
                state["stale"] = True
            result.update(state, diagnostic_snapshot=stamp)
        elif action.startswith("tunnel_"):
            manager = coordinator.reinitialize
            if action == "tunnel_state":
                result = manager.view(coordinator.data.firmware)
            elif action == "tunnel_configure":
                result = await manager.configure(msg["enabled"], msg["confirm"])
            elif action == "tunnel_prepare":
                result = await manager.prepare(msg["tunnel"], connection.user.id)
            elif action == "tunnel_execute":
                result = await manager.execute(
                    msg["tunnel"],
                    msg["confirmation"],
                    connection.user.id,
                    msg["confirm"],
                )
            else:
                result = await manager.reconcile(msg["operation_id"], msg["confirm"])
        elif action == "backup":
            result = await coordinator.backups.create(coordinator.client)
        elif action in {"backups", "download", "compare", "delete", "settings"}:
            async with coordinator.backups.lock:
                if coordinator.backups.closed:
                    raise ValueError("Entry unavailable")
                if action == "backups":
                    # Copy legacy files through the same cancellation-safe lock.
                    await drain(preserve_legacy(hass, entry.entry_id))
                    result = {
                        "items": await (
                            history_summary(hass, entry.entry_id)
                            if msg["summary"]
                            else list_history(hass, entry.entry_id)
                        ),
                        "summary": msg["summary"],
                        "limit": await history_limit(hass, entry.entry_id),
                    }
                elif action == "settings":
                    if "limit" in msg:
                        await drain(
                            set_history_limit(hass, entry.entry_id, msg["limit"])
                        )
                    result = {"limit": await history_limit(hass, entry.entry_id)}
                elif action == "delete":
                    if msg["confirm"] is not True:
                        raise HistoryError("confirmation_required")
                    await drain(delete_history(hass, entry.entry_id, msg["backup_id"]))
                    result = {"deleted": True}
                elif action == "compare":
                    before = await hass.async_add_executor_job(
                        decode_backup,
                        await history_payload(hass, entry.entry_id, msg["backup_id"]),
                    )
                    after = (
                        await hass.async_add_executor_job(
                            decode_backup,
                            await history_payload(
                                hass, entry.entry_id, msg["other_id"]
                            ),
                        )
                        if "other_id" in msg
                        else coordinator.data
                    )
                    if "other_id" not in msg and not coordinator.last_update_success:
                        raise ValueError("Current snapshot unavailable")
                    result = await hass.async_add_executor_job(
                        compare_snapshots, before, after
                    )
                else:
                    payload = await history_payload(
                        hass, entry.entry_id, msg["backup_id"]
                    )
                    if msg["format"] == "csv":
                        decoded = await hass.async_add_executor_job(
                            decode_backup, payload
                        )
                        section = decoded.section(Category(msg["category"]))
                        content = await hass.async_add_executor_job(
                            export_category_csv, section
                        )
                        mime = "text/csv;charset=utf-8"
                    else:
                        content = await hass.async_add_executor_job(
                            lambda: json.dumps(payload, ensure_ascii=False, indent=2)
                        )
                        mime = "application/json"
                    result = {
                        "filename": f"deeper-backup-{msg['backup_id']}.{msg['format']}",
                        "content": content,
                        "mime": mime,
                    }

        else:
            if action == "refresh":
                await coordinator.async_refresh()
            category = Category(msg["category"])
            if action in {"preview", "export"}:
                snapshot = await coordinator.client.read()
            else:
                snapshot = coordinator.data
            section = snapshot.section(category)
            if action in {"inventory", "refresh"}:
                state = metadata(coordinator)
                cache_guard = (snapshot, state)
            if action == "diagnostics":
                result = {
                    **sanitize_diagnostics(coordinator.client.diagnostics()),
                    **metadata(coordinator),
                    "tls_mode": entry.data.get("tls_mode", "strict"),
                    "update_interval": coordinator.update_interval.total_seconds(),
                    "categories": {
                        c.value: {
                            "status": snapshot.section(c).status,
                            "error": snapshot.section(c).error,
                        }
                        for c in Category
                    },
                }
            elif action == "preview":
                preview = await hass.async_add_executor_job(
                    lambda: plan_category(
                        snapshot,
                        parse_category_csv(
                            msg["csv"].encode(),
                            category,
                            allowed_tunnels=snapshot.tunnels,
                        ),
                        category,
                        mode=msg["mode"],
                    )
                )
                result = {
                    "category": category.value,
                    "mode": msg["mode"],
                    "fingerprint": preview.fingerprint,
                    "source_count": len(section.records),
                    "target_count": len(preview.target),
                    "created": dt_util.utcnow().isoformat(),
                    **(
                        await hass.async_add_executor_job(
                            difference, section.records, preview.target
                        )
                    ),
                }
                result["counts"] = {
                    key: len(result[key])
                    for key in ("additions", "deletions", "changes", "unchanged")
                }
            elif action == "export":
                if section.status != "available":
                    raise ValueError("Section unavailable")
                if msg["filtered"]:
                    from .inventory import Section

                    def filtered_section():
                        keys = {
                            tuple(row.items()) for row in filtered_records(section, msg)
                        }
                        return Section(
                            category,
                            "available",
                            tuple(
                                r
                                for r in section.records
                                if tuple(asdict(r).items()) in keys
                            ),
                        )

                    section = await hass.async_add_executor_job(filtered_section)
                if msg["format"] == "csv":
                    content = await hass.async_add_executor_job(
                        export_category_csv, section
                    )
                    mime = "text/csv;charset=utf-8"
                else:
                    content = await hass.async_add_executor_job(
                        lambda: json.dumps(
                            {
                                "category": category.value,
                                "records": [asdict(row) for row in section.records],
                            },
                            ensure_ascii=False,
                            indent=2,
                        )
                    )
                    mime = "application/json"
                result = {
                    "filename": f"deeper-{category.value}.{msg['format']}",
                    "content": content,
                    "mime": mime,
                }
            else:
                rows = await hass.async_add_executor_job(filtered_records, section, msg)
                start = (msg["page"] - 1) * msg["size"]
                result = {
                    "category": category.value,
                    "status": section.status,
                    "error": section.error,
                    "total": len(rows) if section.status == "available" else None,
                    "category_total": len(section.records)
                    if section.status == "available"
                    else None,
                    "rows": rows[start : start + msg["size"]],
                    "regions": sorted(
                        {r.region for r in section.records if hasattr(r, "region")}
                    ),
                    "countries": sorted(
                        {r.country for r in section.records if hasattr(r, "country")}
                    ),
                    **statistics(snapshot),
                    "diagnostic_snapshot": await coordinator.audit.stamp(
                        snapshot, state["last_success"]
                    ),
                    "merge_targets": await hass.async_add_executor_job(
                        target_options, snapshot
                    ),
                    "proposal_context": await hass.async_add_executor_job(
                        proposal_context, snapshot
                    ),
                    "operational": {
                        "dpn": asdict(snapshot.dpn),
                        "node_selection": asdict(snapshot.node_selection),
                        "tunnels": asdict(snapshot.tunnel_details),
                    },
                    **state,
                    "version": hass.data[DOMAIN]["version"],
                }
        if action in {"preview", "export", "download"}:
            result["export_capabilities"] = diagnostic_export(
                {
                    "preview": "diagnostic_diff",
                    "export": "current_configuration",
                    "download": "backup",
                }[action]
            )
        encoded = None
        if cache_guard is not None:
            response_size, encoded = await hass.async_add_executor_job(
                encode_cached_response, msg["id"], result
            )
        else:
            response_size = await hass.async_add_executor_job(
                lambda: len(json.dumps(result, ensure_ascii=False).encode())
            )
        if response_size > 8_000_000:
            connection.send_error(msg["id"], "response_too_large", "response_too_large")
            return
        if cache_guard is not None:
            captured, captured_state = cache_guard
            if (
                hass.config_entries.async_get_entry(entry.entry_id) is not entry
                or getattr(entry, "runtime_data", None) is not coordinator
                or coordinator.data is not captured
                or not metadata_matches(captured_state, coordinator)
            ):
                raise InspectorError("stale")
            if action in {"audit_status", "audit_export"}:
                manager._validate(msg["audit_id"], connection.user.id)
            if action == "inspect_preview" or any(
                target["available"] for target in result.get("merge_targets", ())
            ):
                metadata_timestamp(captured.tunnel_details)
        # Cached replies are already encoded by HA's encoder. No await or
        # serialization separates the final fence from synchronous byte enqueue.
        if encoded is not None:
            connection.send_message(encoded)
        else:
            connection.send_result(msg["id"], {**result, RESPONSE_MARKER: True})
    except AuthenticationError as err:
        if entry is not None:
            entry.async_start_reauth(hass)
        connection.send_error(msg["id"], err.category, "authentication_failed")
    except ApiError as err:
        connection.send_error(msg["id"], err.category, "device_read_failed")
    except CsvValidationError as err:
        connection.send_error(
            msg["id"],
            f"csv_{err.reason}",
            f"line:{err.line}" + (f";first:{err.first_line}" if err.first_line else ""),
        )
    except PreviewValidationError as err:
        connection.send_error(msg["id"], err.category, err.category)
    except AuditError as err:
        connection.send_error(msg["id"], err.category, err.category)
    except TargetMetadataError as err:
        connection.send_error(msg["id"], err.category, err.category)
    except InspectorError as err:
        connection.send_error(msg["id"], err.category, err.category)
    except ReinitializeError as err:
        connection.send_error(msg["id"], err.category, err.category)
    except HistoryError as err:
        connection.send_error(msg["id"], err.category, err.category)
    except OSError:
        connection.send_error(msg["id"], "backup_storage_error", "backup_storage_error")
    except (ValueError, KeyError):
        connection.send_error(msg["id"], "operation_failed", "operation_failed")
    except asyncio.CancelledError:
        raise


def metadata(coordinator):
    last = coordinator.last_success
    return {
        "reinitialize": coordinator.reinitialize.view(coordinator.data.firmware),
        "firmware": coordinator.data.firmware,
        "identity": coordinator.identity.view(),
        "last_success": last.isoformat() if last else None,
        "available": coordinator.last_update_success,
        "last_error": getattr(coordinator.last_exception, "translation_key", None)
        if not coordinator.last_update_success
        else None,
        "stale": any(
            row["state"] in {"pending", "unknown"}
            and not row["reconciled"]
            and not row["post_read"]
            and (last is None or row["started"] >= last.timestamp())
            for row in coordinator.reinitialize.records
        )
        or not coordinator.last_update_success
        or last is None
        or (dt_util.utcnow() - last).total_seconds() > 600,
    }


def metadata_matches(captured, coordinator):
    """Countdown ticks are presentation time, not a new configuration/state."""
    current = metadata(coordinator)

    def without_countdown(state):
        return {
            **state,
            "reinitialize": {
                key: value
                for key, value in state["reinitialize"].items()
                if key != "retry_after"
            },
        }

    return without_countdown(captured) == without_countdown(current)


async def drain(operation):
    """Keep the caller's lock until executor-backed storage has drained."""
    task = asyncio.create_task(operation)
    try:
        return await asyncio.shield(task)
    except asyncio.CancelledError:
        while not task.done():
            try:
                await asyncio.shield(task)
            except asyncio.CancelledError:
                continue
            except Exception:
                break
        if not task.cancelled():
            task.exception()
        raise
