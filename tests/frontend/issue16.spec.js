import { nativeLanguage } from "./native.js";
import { test, expect } from "@playwright/test";
import { readFileSync, mkdirSync } from "node:fs";
async function open(page) {
  const s = JSON.parse(readFileSync("/tmp/deeper-panel-session.json", "utf8"));
  await page.addInitScript(
    ({ token, url }) =>
      localStorage.setItem(
        "hassTokens",
        JSON.stringify({
          hassUrl: url,
          access_token: token,
          token_type: "Bearer",
          expires_in: 3600,
          expires: Date.now() + 3600000,
        }),
      ),
    { token: s.access_token, url: s.url },
  );
  await page.goto("/deeper-smarttunnel");
  const panel = page.locator("deeper-smarttunnel-panel");
  await expect(panel).toBeVisible();
  const confirm = page.getByRole("button", { name: "Confirm", exact: true });
  await confirm.waitFor({ state: "visible", timeout: 3000 }).catch(() => {});
  if (await confirm.isVisible()) await confirm.click();
  await expect
    .poll(() => panel.evaluate((e) => !!e.data && !e.busy))
    .toBe(true);
  await panel.evaluate((e) => {
    e.hass = { ...e._hass, language: "en" };
  });
  return { panel, session: s };
}
async function state(page, panel, session, value) {
  const entry_id = await panel.evaluate((e) => e.entry);
  const response = await page.request.post("/deeper-test-coordinator", {
    headers: { Authorization: `Bearer ${session.access_token}` },
    data: { entry_id, state: value },
  });
  expect(response.ok()).toBeTruthy();
  await panel.evaluate((e) => e.load());
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
}
async function header(panel, table, key) {
  await panel
    .locator(`[data-table="${table}"] th[data-column="${key}"] button`)
    .click();
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
}

test("Routing headers sort the complete cached inventory, reset page, retain filters/polling and isolate scope", async ({
  page,
}) => {
  test.setTimeout(120000);
  const { panel, session } = await open(page);
  await state(page, panel, session, "rich_inventory");
  for (const category of [
    "smart_domain",
    "direct_domain",
    "smart_ip",
    "direct_ip",
  ]) {
    await panel.evaluate((e, c) => e.navigate("routing", c), category);
    await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
    expect(await panel.evaluate((e) => e.data.total)).toBeGreaterThan(1000);
    const fields = await panel
      .locator('[data-table="routing"] th[data-column]')
      .evaluateAll((els) => els.map((e) => e.dataset.column));
    for (const key of fields) {
      await header(panel, "routing", key);
      await expect(
        panel.locator(`[data-table="routing"] th[data-column="${key}"]`),
      ).toHaveAttribute("aria-sort", /ascending|descending/);
      const first = await panel.evaluate((e) => JSON.stringify(e.data.rows));
      await header(panel, "routing", key);
      const second = await panel.evaluate((e) => JSON.stringify(e.data.rows));
      if (["domain", "ip"].includes(key)) expect(second).not.toBe(first);
    }
    const key = category.endsWith("ip") ? "ip" : "domain";
    await header(panel, "routing", key);
    await panel.evaluate((e) => {
      e.page = 2;
      return e.load();
    });
    await header(panel, "routing", key);
    expect(await panel.evaluate((e) => e.page)).toBe(1);
    const saved = await panel.evaluate((e) => [e.sort, e.descending]);
    await panel.evaluate((e) => {
      e.search = e.category.endsWith("ip") ? "2001:db8:" : "example";
      return e.load();
    });
    await panel.evaluate((e) => e.pollCache());
    expect(await panel.evaluate((e) => [e.sort, e.descending])).toEqual(saved);
    await header(panel, "routing", key);
    await header(panel, "routing", key);
    expect(await panel.evaluate((e) => [e.sort, e.descending])).toEqual(saved);

    expect(await panel.evaluate((e) => e.search)).toBe(
      category.endsWith("ip") ? "2001:db8:" : "example",
    );
  }
  await panel.evaluate((e) => e.navigate("routing", "smart_domain"));
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  expect(await panel.evaluate((e) => e.sort)).toBe("domain");
  expect(await panel.evaluate((e) => e.descending)).toBe(true);
  const saved = await panel.evaluate((e) => [e.sort, e.descending]);
  const device = panel.getByRole("combobox", { name: "Device", exact: true });
  const ids = await device
    .locator("option")
    .evaluateAll((els) => els.map((e) => e.value));
  await device.selectOption(ids[1]);
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  expect(await panel.evaluate((e) => e.descending)).toBe(false);
  await device.selectOption(ids[0]);
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  expect(await panel.evaluate((e) => [e.sort, e.descending])).toEqual(saved);
  await state(page, panel, session, "restore");
});

test("All local table headers use raw numeric, IP, percent and date values with unknown last", async ({
  page,
}) => {
  const { panel } = await open(page);
  const ties = await panel.evaluate((e) => {
    const rows = [
      { id: "b", count: 2 },
      { id: "a", count: 2 },
      { id: "z", count: null },
      { id: "zero", count: 0 },
    ];
    return [false, true].map((descending) =>
      e.sortedRows(rows, { key: "count", descending }).map((r) => r.id),
    );
  });
  expect(ties).toEqual([
    ["zero", "a", "b", "z"],
    ["a", "b", "zero", "z"],
  ]);
  await panel.evaluate((e) => {
    const rows = [
      {
        id: "a",
        active_ips: 10,
        active_ip: "2001:db8::10",
        share: "10%",
        created: "localized 3",
        backup_size: "10 KiB",
        _sort: {
          share: 10,
          created: "2024-01-03T00:00:00Z",
          backup_size: 10240,
        },
      },
      {
        id: "b",
        active_ips: 2,
        active_ip: "2001:db8::2",
        share: "2%",
        created: "localized 2",
        backup_size: "2 KiB",
        _sort: { share: 2, created: "2024-01-02T00:00:00Z", backup_size: 2048 },
      },
      {
        id: "c",
        active_ips: 0,
        active_ip: "192.0.2.10",
        share: "0%",
        created: "localized 1",
        backup_size: "0 B",
        _sort: { share: 0, created: "2024-01-01T00:00:00Z", backup_size: 0 },
      },
      {
        id: "d",
        active_ips: "Unknown",
        active_ip: "Unknown",
        share: "Unknown",
        created: "Unknown",
        backup_size: "Unknown",
        _sort: {
          active_ips: null,
          active_ip: null,
          share: null,
          created: null,
          backup_size: null,
        },
      },
    ];
    e.dialog(
      e.table(
        rows,
        ["active_ips", "active_ip", "share", "created", "backup_size"],
        null,
        { id: "typed-test" },
      ),
    );
  });
  for (const key of [
    "active_ips",
    "active_ip",
    "share",
    "created",
    "backup_size",
  ]) {
    const th = panel.locator(
      `[data-table="typed-test"] th[data-column="${key}"]`,
    );
    await th.getByRole("button").focus();
    await page.keyboard.press("Enter");
    await expect(th).toHaveAttribute("aria-sort", "ascending");
    const rows = panel.locator('[data-table="typed-test"] tbody tr');
    await expect(rows.last()).toContainText("Unknown");
    if (key === "active_ip")
      await expect(rows.first()).toContainText("192.0.2.10");
    else await expect(rows.first()).toContainText("0 B");
    await th.getByRole("button").click();
    await expect(th).toHaveAttribute("aria-sort", "descending");
    await expect(rows.last()).toContainText("Unknown");
    await expect(rows.first()).toContainText("10 KiB");
  }
  await expect(panel.locator("dialog[open]")).toBeVisible();
});

test("Preview and backup comparison sort the complete result before pagination", async ({
  page,
}) => {
  const { panel } = await open(page);
  await panel.evaluate((e) => {
    e.view = "import";
    e.category = "direct_ip";
    e.previewKind = "additions";
    e.preview = {
      additions: Array.from({ length: 1053 }, (_, i) => ({
        ip: `2001:db8::${(i + 1).toString(16)}`,
      })),
      counts: { additions: 1053 },
    };
    e.previewPage = 3;
    e.render();
  });
  const th = panel.locator('[data-preview] th[data-column="ip"]');
  await th.getByRole("button").click();
  expect(await panel.evaluate((e) => e.previewPage)).toBe(1);
  await expect(panel.locator("[data-preview] tbody tr").first()).toContainText(
    "2001:db8::1",
  );
  await th.getByRole("button").click();
  await expect(panel.locator("[data-preview] tbody tr").first()).toContainText(
    "2001:db8::41d",
  );
  await panel.evaluate((e) => {
    e.previewPage = 2;
    e.render();
  });
  await expect(panel.locator("[data-preview] tbody tr").first()).toContainText(
    "2001:db8::3eb",
  );
  await panel.evaluate((e) => {
    e.view = "backups";
    e.compareId = "synthetic";
    e.previewPage = 1;
    e.comparison = {
      sections: {
        direct_ip: {
          comparable: true,
          additions: e.preview.additions,
          deletions: [],
          changes: [],
          unchanged: [],
        },
      },
      tunnels: { additions: [], deletions: [] },
    };
    e.render();
  });
  const diff = panel.locator('th[data-column="ip"]');
  await diff.getByRole("button").click();
  await diff.getByRole("button").click();
  await expect(
    panel.locator('[data-table^="diff:"] tbody tr').first(),
  ).toContainText("2001:db8::41d");
});

test("Real tunnel, history, diagnostics and backup-content tables expose sortable non-action headers", async ({
  page,
}) => {
  const { panel } = await open(page);
  await panel.evaluate((e) => e.request("backup"));
  for (const view of ["tunnels", "backups", "settings"]) {
    await panel.evaluate((e, v) => e.navigate(v), view);
    await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
    const keys = await panel
      .locator("main th[data-column]")
      .evaluateAll((els) => els.map((e) => e.dataset.column));
    for (const key of keys) {
      const th = panel.locator(`main th[data-column="${key}"]`).first();
      await th.getByRole("button").click();
      await expect(th).toHaveAttribute("aria-sort", "ascending");
      await th.getByRole("button").click();
      await expect(th).toHaveAttribute("aria-sort", "descending");
    }
    await expect(panel.locator("th:not([data-column]) button")).toHaveCount(0);
    if (view === "backups") {
      await panel
        .getByRole("button", { name: "View content", exact: true })
        .first()
        .click();
      for (const key of ["category", "status", "count", "checksum"]) {
        const th = panel.locator(`dialog th[data-column="${key}"]`);
        await th.getByRole("button").click();
        await expect(th).toHaveAttribute("aria-sort", "ascending");
      }
      await panel
        .locator("dialog")
        .getByRole("button", { name: "Cancel", exact: true })
        .click();
    }
  }
});

test("DPN summary distinguishes Smart, Full, Disabled, saved metadata and stale read status", async ({
  page,
}) => {
  const { panel, session } = await open(page);
  await state(page, panel, session, "rich_inventory");
  const summary = panel.locator("[data-dpn-summary]");
  await expect(summary).toContainText("Smart routing (Smart)");
  await expect(summary).toContainText("United Kingdom");
  await expect(summary).toContainText("Read successfully");
  await expect(summary).not.toContainText("US");
  await expect(summary).not.toContainText("Connected");
  await panel.evaluate((e) => {
    e.data.operational.dpn.value.mode = "full";
    e.render();
  });
  await expect(summary).toContainText("Full Route target");
  await expect(summary).toContainText("United States");
  await panel.evaluate((e) => {
    e.data.operational.dpn.value.mode = "disabled";
    e.data.operational.dpn.status = "unavailable";
    e.data.operational.dpn.stale = true;
    e.render();
  });
  await expect(summary).not.toContainText("Full Route target");
  await expect(panel.locator("[data-operational]")).toContainText("Stale data");
  await state(page, panel, session, "restore");
});

test("100% scale visual acceptance, long labels and no overlap at six widths in RU/EN light/dark", async ({
  page,
}) => {
  test.setTimeout(240000);
  const { panel, session } = await open(page);
  await state(page, panel, session, "rich_inventory");
  await panel.evaluate((e) => e.request("backup"));
  const validatedPreview = await panel.evaluate((e) =>
    e.request("preview", {
      category: "smart_ip",
      csv: "192.0.2.200,LV",
      mode: "merge",
    }),
  );
  const output = process.env.ISSUE16_VISUAL_OUTPUT || "test-results/issue16";
  mkdirSync(output, { recursive: true });
  for (const width of [390, 768, 1440, 1920, 2560, 3440])
    for (const lang of ["ru", "en"])
      for (const theme of ["light", "dark"]) {
        await page.setViewportSize({ width, height: 1000 });
        await page.emulateMedia({ colorScheme: theme });
        await nativeLanguage(page, panel, lang);
        expect(await page.evaluate(() => window.visualViewport.scale)).toBe(1);
        for (const view of [
          "overview",
          "routing",
          "tunnels",
          "backups",
          "settings",
          "import",
        ]) {
          await panel.evaluate(
            (e, { view, lang }) => {
              e.hass = { ...e._hass, language: lang };
              return e.navigate(
                view,
                view === "import" ? "smart_ip" : "smart_domain",
              );
            },
            { view, lang },
          );
          await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
          if (view === "import")
            await panel.evaluate((e, report) => {
              e.csv = "192.0.2.200,LV";
              e.preview = report;
              e.render();
            }, validatedPreview);
          const problems = await panel.evaluate((e) => {
            const main = e.shadowRoot.querySelector("main"),
              bad = [];
            if (main.scrollWidth > main.clientWidth + 1)
              bad.push("page overflow");
            for (const cell of e.shadowRoot.querySelectorAll(
              ".country-label",
            )) {
              const flag = cell.querySelector("img"),
                text = cell.querySelector(".country-name");
              if (flag && text) {
                const a = flag.getBoundingClientRect(),
                  b = text.getBoundingClientRect();
                if (a.right > b.left + 1) bad.push("flag/text overlap");
                if (a.width < 21) bad.push("shrunk flag");
              }
            }
            for (const metric of e.shadowRoot.querySelectorAll(
              ".metric[data-category]",
            )) {
              const style = getComputedStyle(metric);
              if (
                style.borderInlineStartStyle !== "solid" ||
                style.borderInlineStartWidth !== "4px"
              )
                bad.push("metric border");
            }
            for (const pager of e.shadowRoot.querySelectorAll(".pager")) {
              const a = pager.getBoundingClientRect();
              for (const table of e.shadowRoot.querySelectorAll(
                ".table-wrap",
              )) {
                const b = table.getBoundingClientRect();
                if (
                  a.left < b.right &&
                  a.right > b.left &&
                  a.top < b.bottom - 1 &&
                  a.bottom > b.top + 1
                )
                  bad.push("pager overlaps table");
              }
            }
            for (const label of e.shadowRoot.querySelectorAll(
              "td .country-label,td .domain-label",
            )) {
              const a = label.getBoundingClientRect(),
                b = label.closest("td").getBoundingClientRect();
              if (a.left < b.left - 1 || a.right > b.right + 1)
                bad.push("label exceeds cell");
            }
            return bad;
          });
          expect(problems).toEqual([]);
          if (view === "overview") {
            await expect(panel.locator(".distribution")).toContainText(
              lang === "ru" ? "Великобритания" : "United Kingdom",
            );
            await expect(panel.locator(".distribution")).toContainText(
              lang === "ru" ? "Гренадины" : "Grenadines",
            );
            const colors = await panel
              .locator(".metric[data-category]")
              .evaluateAll((els) =>
                els.map((e) => getComputedStyle(e).borderInlineStartColor),
              );
            expect(new Set(colors).size).toBe(4);
          }

          if (
            ((width === 390 || width === 1440 || width === 3440) &&
              ["overview", "routing", "tunnels"].includes(view)) ||
            (width === 1440 && lang === "ru" && theme === "light")
          )
            await page.screenshot({
              path: `${output}/${width}-${lang}-${theme}-${view}.png`,
              fullPage: true,
              animations: "disabled",
            });
        }
      }
  await state(page, panel, session, "restore");
});

test("DPN disclosure remembers open and closed state per device/view through cache polling and reconnect", async ({
  page,
}) => {
  const { panel, session } = await open(page);
  await state(page, panel, session, "rich_inventory");
  const details = panel.locator('[data-disclosure="dpn"]');
  await expect(details).not.toHaveAttribute("open");
  await details.locator("summary").click();
  await expect(details).toHaveAttribute("open");
  // Exercise the real lifecycle-owned cache timer and native connection events.
  await panel.evaluate((e) => {
    e.rendersObserved = 0;
    const refresh = e.refreshView.bind(e);
    e.refreshView = () => {
      e.rendersObserved++;
      refresh();
    };
    e.pollDelay = 100;
    e.schedulePoll(0);
  });
  await expect
    .poll(() => panel.evaluate((e) => e.rendersObserved))
    .toBeGreaterThan(1);
  await expect(details).toHaveAttribute("open");
  await panel.evaluate((e) => {
    const connection = e.connection;
    e.reconnectObserved = false;
    const ready = () => {
      e.reconnectObserved = true;
      connection.removeEventListener("ready", ready);
    };
    connection.addEventListener("ready", ready);
    connection.socket.close();
  });
  await expect
    .poll(() => panel.evaluate((e) => e.reconnectObserved), { timeout: 30000 })
    .toBe(true);
  await expect(details).toHaveAttribute("open");
  await panel.evaluate((e) => {
    e.pollDelay = 15000;
    e.schedulePoll();
    e.navigate("tunnels");
  });
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  await expect(details).not.toHaveAttribute("open");
  await panel.evaluate((e) => e.navigate("overview"));
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  await expect(details).toHaveAttribute("open");
  const device = panel.getByRole("combobox", { name: "Device", exact: true });
  const ids = await device
    .locator("option")
    .evaluateAll((els) => els.map((e) => e.value));
  await device.selectOption(ids[1]);
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  await expect(details).not.toHaveAttribute("open");
  await device.selectOption(ids[0]);
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  await expect(details).toHaveAttribute("open");
  // A close immediately followed by disconnect must not depend on queued toggle.
  await panel.evaluate((e) => {
    e.shadowRoot.querySelector('[data-disclosure="dpn"]').open = false;
    const parent = e.parentNode;
    e.remove();
    parent.append(e);
  });
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  await expect(details).not.toHaveAttribute("open");
  await panel.evaluate((e) => e.pollCache());
  await expect(details).not.toHaveAttribute("open");
  await state(page, panel, session, "restore");
});

test("Visible localized country order and tunnel search survive polling, category and HA language changes", async ({
  page,
}) => {
  const { panel, session } = await open(page);
  await nativeLanguage(page, panel, "en");
  await state(page, panel, session, "rich_inventory");
  await panel.evaluate((e) => e.navigate("routing", "smart_domain"));
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  await header(panel, "routing", "country");
  expect(await panel.evaluate((e) => e.data.total)).toBeGreaterThan(1000);
  expect(await panel.evaluate((e) => e.data.rows[0].country)).toBe("LV");
  await expect(panel.locator(".country-name").first()).toHaveText("Latvia");
  await panel.evaluate((e) => {
    e.page = 3;
    return e.load();
  });
  const saved = await panel.evaluate((e) => e.data.rows.map((r) => r.domain));
  await panel.evaluate((e) => e.pollCache());
  expect(await panel.evaluate((e) => e.data.rows.map((r) => r.domain))).toEqual(
    saved,
  );
  await panel.evaluate((e) => e.navigate("routing", "smart_ip"));
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  await panel.evaluate((e) => e.navigate("routing", "smart_domain"));
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  expect(await panel.evaluate((e) => [e.sort, e.data.rows[0].country])).toEqual(
    ["country", "LV"],
  );
  // HA propagates a new hass.language without reconstructing the panel.
  await panel.evaluate((e) => {
    e._hass.language = "ru";
    e.hass = e._hass;
  });
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  expect(
    await panel.evaluate((e) => [e.lang, e.sort, e.data.rows[0].country]),
  ).toEqual(["ru", "country", "GB"]);
  await expect(panel.locator(".country-name").first()).toHaveText(
    "Великобритания",
  );
  await panel.evaluate((e) => e.pollCache());
  expect(await panel.evaluate((e) => e.data.rows[0].country)).toBe("GB");
  await panel.evaluate((e) => e.navigate("tunnels"));
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  // Dynamic table identifier is deliberately derived by the shared table factory.
  const tunnelTable = panel.locator(".table-wrap").first();
  await tunnelTable.locator('th[data-column="country"] button').click();
  const countries = async () =>
    tunnelTable.locator("td.col-country").allTextContents();
  expect(await countries()).toEqual([
    "Великобритания",
    "Латвия",
    "Сент-Винсент и Гренадины",
    "Соединенные Штаты",
    "Неизвестно",
  ]);
  await panel.locator('[data-focus="tunnel-search"]').fill("Великобритания");
  await expect(tunnelTable.locator("tbody tr")).toHaveCount(1);
  await expect(tunnelTable).toContainText("GB");
  await panel.locator('[data-focus="tunnel-search"]').fill("");
  await panel.evaluate((e) => {
    e._hass.language = "en";
    e.hass = e._hass;
  });
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  expect(await countries()).toEqual([
    "Latvia",
    "St. Vincent & Grenadines",
    "United Kingdom",
    "United States",
    "Unknown",
  ]);
  await panel.evaluate((e) => e.pollCache());
  expect((await countries())[0]).toBe("Latvia");
  await panel.locator('[data-focus="tunnel-search"]').fill("United Kingdom");
  await expect(tunnelTable.locator("tbody tr")).toHaveCount(1);
  await expect(tunnelTable).toContainText("GB");
  await state(page, panel, session, "restore");
});
