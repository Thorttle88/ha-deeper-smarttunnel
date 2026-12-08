"""Real HA storage benchmark: cold/warm history and event-loop heartbeat.

Synthetic snapshots only. Hardlinks avoid storing 200 identical test payloads;
all 200 logical entries are independently loaded/decoded on a cold metadata cache.
Run with a selected supported HA Python, from the repository root.
"""

import asyncio
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from homeassistant.core import HomeAssistant  # noqa: E402
from homeassistant.helpers.storage import Store  # noqa: E402

from custom_components.deeper_smarttunnel.api import Snapshot  # noqa: E402
from custom_components.deeper_smarttunnel.backup import encode_backup  # noqa: E402
from custom_components.deeper_smarttunnel.history import (  # noqa: E402
    _commit,
    history_store,
    history_summary,
    list_history,
    preserve_legacy,
)
from custom_components.deeper_smarttunnel.inventory import (  # noqa: E402
    Category,
    Section,
)
from custom_components.deeper_smarttunnel.models import Route  # noqa: E402


async def case(records, copies):
    with tempfile.TemporaryDirectory(prefix="deeper-history-benchmark-") as root:
        hass = HomeAssistant(root)
        payload = await hass.async_add_executor_job(
            lambda: encode_backup(
                Snapshot(
                    tuple(
                        Route(f"service{i}.example", "EUN", "LV", "LV")
                        for i in range(records)
                    ),
                    ("LV",),
                    tuple(
                        Section(c, "available", ())
                        for c in Category
                        if c != Category.SMART_DOMAIN
                    ),
                )
            )
        )
        ids = [uuid4().hex for _ in range(copies)]
        payload["operation_id"] = ids[0]
        await history_store(hass, "benchmark", ids[0]).async_save(payload)
        await Store(
            hass, 2, "deeper_smarttunnel.benchmark.backup_v2", private=True
        ).async_save(payload)
        source = history_store(hass, "benchmark", ids[0]).path

        # Resolve HA Store paths on the event loop (Store constructor is an HA
        # callback); the executor only performs filesystem operations.
        paths = [history_store(hass, "benchmark", i).path for i in ids[1:]]
        await hass.async_add_executor_job(lambda: [os.link(source, p) for p in paths])
        rows = [
            {
                "id": i,
                "created": None,
                "format": 2,
                "complete": True,
                "fingerprint": payload["fingerprint"],
                "source": "panel",
            }
            for i in ids
        ]
        await _commit(hass, "benchmark", {"format": 1, "items": rows, "deleted": []})
        gaps = []
        running = True

        async def heartbeat():
            previous = time.perf_counter()
            while running:
                await asyncio.sleep(0.01)
                now = time.perf_counter()
                gaps.append(max(0, now - previous - 0.01))
                previous = now

        beat = asyncio.create_task(heartbeat())
        overview_start = time.perf_counter()
        await preserve_legacy(hass, "benchmark")
        overview = await history_summary(hass, "benchmark")
        overview_seconds = time.perf_counter() - overview_start
        assert len(overview) == copies and all(
            r["status"] == "unknown" for r in overview
        )
        measurements = []
        for _ in range(2):
            start = time.perf_counter()
            await preserve_legacy(hass, "benchmark")
            result = await list_history(hass, "benchmark")
            measurements.append(time.perf_counter() - start)
            assert len(result) == copies and all(r["complete"] for r in result)
        running = False
        await beat
        result = {
            "records": records,
            "copies": copies,
            "overview_seconds": round(overview_seconds, 4),
            "cold_seconds": round(measurements[0], 4),
            "warm_seconds": round(measurements[1], 4),
            "max_loop_lag_seconds": round(max(gaps, default=0), 4),
        }
        await hass.async_stop()
        return result


async def main():
    for records in (1053, 10000):
        for copies in (20, 200):
            print(json.dumps(await case(records, copies)), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
