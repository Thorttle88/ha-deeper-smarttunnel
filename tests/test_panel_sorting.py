"""Issue #16: typed full-dataset ordering, stable ties and old WS contracts."""

from dataclasses import replace
from ipaddress import ip_address

import pytest
import test_panel

from custom_components.deeper_smarttunnel.inventory import (
    Category,
    DirectDomain,
    DirectIP,
    Section,
    SmartIP,
)
from custom_components.deeper_smarttunnel.models import Route
from custom_components.deeper_smarttunnel.panel_data import filtered_records

panel_entry = test_panel.panel_entry
ws_request = test_panel.ws_request


@pytest.mark.parametrize("category", list(Category))
@pytest.mark.parametrize("descending", [False, True])
def test_full_category_typed_sort_and_filter(category, descending):
    domain = category in {Category.SMART_DOMAIN, Category.DIRECT_DOMAIN}
    smart = category in {Category.SMART_DOMAIN, Category.SMART_IP}
    records = []
    for i in reversed(range(1053)):
        value = (
            f"service{i:05}.example"
            if domain
            else str(ip_address(int(ip_address("2001:db8::")) + i))
        )
        records.append(
            Route(value, "EUN", "LV", "LV")
            if domain and smart
            else DirectDomain(value)
            if domain
            else SmartIP(value, "LV")
            if smart
            else DirectIP(value)
        )
    section = Section(category, "available", tuple(records))
    field = "domain" if domain else "ip"
    fields = [field] + (
        ["region", "country", "tunnel"]
        if domain and smart
        else ["tunnel"]
        if smart
        else ["route_type"]
    )
    for key in fields:
        result = filtered_records(section, {"sort": key, "descending": descending})
        assert len(result) == 1053
        assert result == filtered_records(
            Section(category, "available", tuple(reversed(records))),
            {"sort": key, "descending": descending},
        )
        if key == field:
            actual = [r[field] if domain else int(ip_address(r[field])) for r in result]
            assert actual == sorted(actual, reverse=descending)
    narrowed = filtered_records(
        section,
        {
            "sort": field,
            "search": "service00" if domain else "2001:db8::1",
            "descending": descending,
        },
    )
    assert 0 < len(narrowed) < 1053
    assert filtered_records(
        section, {"sort": "domain", "descending": descending}
    ) == filtered_records(section, {"sort": field, "descending": descending})


@pytest.mark.parametrize("descending", [False, True])
def test_unknown_region_is_last_with_deterministic_ties(descending):
    records = (
        Route("b.example", "EUN", "LV", "LV"),
        Route("unknown.example", "", "LV", "LV"),
        Route("a.example", "EUN", "LV", "LV"),
    )
    rows = filtered_records(
        Section(Category.SMART_DOMAIN, "available", records),
        {"sort": "region", "descending": descending},
    )
    assert [r["domain"] for r in rows] == ["a.example", "b.example", "unknown.example"]


def test_ip_sort_numeric_families():
    values = ["2001:db8::10", "192.0.2.10", "2001:db8::2", "192.0.2.2"]
    rows = filtered_records(
        Section(Category.DIRECT_IP, "available", tuple(DirectIP(v) for v in values)),
        {"sort": "ip"},
    )
    assert [r["ip"] for r in rows] == [
        "192.0.2.2",
        "192.0.2.10",
        "2001:db8::2",
        "2001:db8::10",
    ]


@pytest.mark.parametrize("descending", [False, True])
async def test_ws_orders_complete_filtered_set_before_page(
    hass, panel_entry, hass_ws_client, descending
):
    entry, client = panel_entry
    coordinator = entry.runtime_data
    records = tuple(
        SmartIP(str(ip_address(int(ip_address("2001:db8::")) + i)), "LV")
        for i in reversed(range(1053))
    )
    snapshot = replace(
        coordinator.data,
        sections=tuple(
            Section(s.category, "available", records)
            if s.category == Category.SMART_IP
            else s
            for s in coordinator.data.sections
        ),
    )
    coordinator.async_set_updated_data(snapshot)
    before = client.read.call_count
    ws = await hass_ws_client(hass)
    result = await ws_request(
        ws,
        "inventory",
        entry.entry_id,
        category="smart_ip",
        sort="ip",
        descending=descending,
        page=2,
        size=25,
        search="2001:db8:",
    )
    assert result["success"]
    expected = sorted(
        (r.ip for r in records), key=lambda v: int(ip_address(v)), reverse=descending
    )[25:50]
    assert [r["ip"] for r in result["result"]["rows"]] == expected
    assert result["result"]["total"] == 1053 and client.read.call_count == before
    await ws.close()


@pytest.mark.parametrize(
    "language,expected",
    [
        ("en", ["LV", "VC", "GB", "US"]),
        ("ru", ["GB", "LV", "VC", "US"]),
        (None, ["GB", "LV", "US", "VC"]),
    ],
)
@pytest.mark.parametrize("descending", [False, True])
async def test_localized_country_full_set_order_and_legacy_ws(
    hass, panel_entry, hass_ws_client, language, expected, descending
):
    entry, client = panel_entry
    coordinator = entry.runtime_data
    codes = ["US", "VC", "LV", "GB"]
    records = tuple(
        Route(f"country{i:05}.example", "EUN", codes[i % 4], "LV")
        for i in reversed(range(1053))
    )
    coordinator.async_set_updated_data(replace(coordinator.data, routes=records))
    before = client.read.call_count
    ws = await hass_ws_client(hass)
    options = {"language": language} if language else {}
    result = await ws_request(
        ws,
        "inventory",
        entry.entry_id,
        sort="country",
        descending=descending,
        page=2,
        size=100,
        search="country",
        **options,
    )
    assert result["success"]
    ordered_codes = list(reversed(expected)) if descending else expected
    expected_rows = sorted(
        records, key=lambda r: (ordered_codes.index(r.country), r.domain)
    )
    assert [r["domain"] for r in result["result"]["rows"]] == [
        r.domain for r in expected_rows[100:200]
    ]
    assert result["result"]["total"] == 1053
    assert client.read.call_count == before
    await ws.close()


@pytest.mark.parametrize("language", ["de", "../../secrets", 1])
async def test_country_language_schema_rejects_unsupported_values(
    hass, panel_entry, hass_ws_client, language
):
    entry, _ = panel_entry
    ws = await hass_ws_client(hass)
    result = await ws_request(ws, "inventory", entry.entry_id, language=language)
    assert not result["success"]
    await ws.close()
