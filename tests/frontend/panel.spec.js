import { test, expect } from "@playwright/test";
import { readFileSync, mkdirSync } from "node:fs";
const RECORDS = Number(process.env.DEEPER_TEST_RECORDS || 10000);
const screenshots = "test-results/screenshots";
async function open(page, lang = "ru") {
  const s = JSON.parse(readFileSync("/tmp/deeper-panel-session.json", "utf8"));
  await page.addInitScript(
    ({ token, url }) =>
      localStorage.setItem(
        "hassTokens",
        JSON.stringify({
          hassUrl: url,
          access_token: token,
          token_type: "Bearer",
          expires_in: 1800,
          expires: Date.now() + 1800000,
        }),
      ),
    { token: s.access_token, url: s.url },
  );
  await page.goto("/deeper-smarttunnel");
  const panel = page.locator("deeper-smarttunnel-panel");
  await expect(panel).toBeVisible();
  await expect(panel.locator("header")).toContainText("0.1.4-alpha");
  const confirm = page.getByRole("button", { name: "Confirm", exact: true });
  await confirm.waitFor({ state: "visible", timeout: 3000 }).catch(() => {});
  if (await confirm.isVisible()) {
    await confirm.click();
    await expect(
      page.getByText("Confirm new HTTP server configuration", { exact: true }),
    ).toBeHidden();
  }
  await panel.evaluate((element, lang) => {
    element.hass = { ...element._hass, language: lang };
  }, lang);
  await expect(
    panel.getByRole("button", {
      name: lang === "ru" ? "Обновить" : "Refresh",
      exact: true,
    }),
  ).toBeEnabled();
  await expect(panel.locator("h1")).toContainText("Deeper SmartTunnel");
  await expect(panel.locator("header")).toContainText("0.1.4-alpha");
  return panel;
}
async function shot(page, name) {
  mkdirSync(screenshots, { recursive: true });
  await page.screenshot({
    path: `${screenshots}/${name}.png`,
    fullPage: true,
    animations: "disabled",
  });
}
async function nav(panel, name) {
  await panel.locator("nav").getByRole("button", { name, exact: true }).click();
  await expect(
    panel.getByRole("button", { name: "Обновить", exact: true }),
  ).toBeEnabled();
}
async function category(panel, name) {
  await panel.getByRole("tab", { name, exact: true }).click();
  await expect(
    panel.getByRole("button", { name: "Обновить", exact: true }),
  ).toBeEnabled();
}

test(`Native HA shell, four categories, ${RECORDS} rows, filtering sorting and pagination`, async ({
  page,
}) => {
  const panel = await open(page);
  await expect(panel.locator("main")).toContainText(String(RECORDS));
  await shot(page, "01-overview-light");
  await nav(panel, "Маршрутизация");
  await expect(panel.locator("tbody tr")).toHaveCount(50);
  await shot(page, `02-smart-domain-${RECORDS}`);
  await panel.getByRole("button", { name: "Вперёд", exact: true }).click();
  await expect(panel.locator("tbody")).toContainText("service00050.example");
  await panel
    .getByRole("textbox", { name: "Поиск", exact: true })
    .fill(`service${String(RECORDS - 1).padStart(5, "0")}`);
  await expect(panel.locator("tbody tr")).toHaveCount(1);
  await expect(panel.locator("tbody")).toContainText(
    `service${String(RECORDS - 1).padStart(5, "0")}.example`,
  );
  await panel.getByRole("textbox", { name: "Поиск", exact: true }).fill("");
  await expect(panel.locator("tbody tr")).toHaveCount(50);
  await panel
    .getByRole("combobox", { name: "Туннель", exact: true })
    .selectOption("LV");
  await expect(panel.locator("tbody tr")).toHaveCount(50);
  await category(panel, "Домены напрямую");
  await expect(panel.locator("tbody tr")).toHaveCount(7);
  await shot(page, "03-direct-domain");
  await category(panel, "IP через DPN");
  await expect(panel.locator("tbody tr")).toHaveCount(9);
  await shot(page, "04-smart-ip");
  await category(panel, "IP напрямую");
  await expect(panel.locator("main")).toContainText("Список пуст");
  await shot(page, "05-direct-ip-empty");
  await nav(panel, "Туннели");
  await expect(panel.locator("[data-tunnels] tbody tr")).toHaveCount(4);
  await shot(page, "06-tunnels");
});

test("CSV file, validation, Merge and Exact previews and real downloads", async ({
  page,
}) => {
  const panel = await open(page);
  await nav(panel, "Импорт и экспорт");
  await category(panel, "Домены напрямую");
  await panel.locator("input[type=file]").setInputFiles({
    name: "synthetic.csv",
    mimeType: "text/csv",
    buffer: Buffer.from("\ufeffnew.example\n"),
  });
  await panel
    .getByRole("button", { name: "Рассчитать изменения", exact: true })
    .click();
  await expect(panel.locator("[data-preview]")).toBeVisible();
  await expect(panel.locator("[data-preview]")).toContainText("Добавления: 1");
  await expect(panel.locator("[data-preview] th")).toContainText(["Домен"]);
  await expect(panel.locator("[data-preview] td").first()).toContainText(
    "new.example",
  );
  await expect(panel.locator("[data-preview] td").first()).not.toContainText(
    '{"domain"',
  );
  await shot(page, "07-preview-merge");
  await panel
    .getByRole("combobox", { name: "Режим предварительного расчёта" })
    .selectOption("exact");
  await expect(panel.locator("[data-preview]")).toHaveCount(0);
  await panel
    .getByRole("button", { name: "Рассчитать изменения", exact: true })
    .click();
  await expect(panel.locator("[data-preview]")).toContainText("Удаления: 7");
  await shot(page, "08-preview-exact");
  const report = page.waitForEvent("download");
  await panel
    .getByRole("button", { name: "Скачать отчёт о различиях", exact: true })
    .click();
  await expect(await report).toBeTruthy();
  await panel
    .getByRole("textbox", {
      name: "Содержимое CSV (можно вставить из буфера)",
      exact: true,
    })
    .fill("invalid");
  await expect(panel.locator("[data-preview]")).toHaveCount(0);
  await panel
    .getByRole("button", { name: "Рассчитать изменения", exact: true })
    .click();
  await expect(panel.getByRole("alert")).toContainText("домен");
  await shot(page, "09-csv-validation");
  await nav(panel, "Маршрутизация");
  const file = page.waitForEvent("download");
  await panel.getByRole("button", { name: "Скачать CSV", exact: true }).click();
  expect((await file).suggestedFilename()).toContain("direct_domain.csv");
});

test("Real backup history, comparison, download and confirmed local deletion", async ({
  page,
}) => {
  const panel = await open(page);
  await nav(panel, "Резервные копии");
  await panel
    .getByRole("button", { name: "Создать копию", exact: true })
    .click();
  await expect(panel.locator("tbody tr")).not.toHaveCount(0);
  await shot(page, "10-backup-history");
  await panel
    .getByRole("button", { name: "Посмотреть содержимое", exact: true })
    .first()
    .click();
  await expect(panel.locator("dialog[open]")).toBeVisible();
  await expect(panel.locator("dialog")).toContainText('"format": 2');
  await panel
    .locator("dialog")
    .getByRole("button", { name: "Отмена", exact: true })
    .click();
  await panel
    .getByRole("button", { name: "Сравнить", exact: true })
    .first()
    .click();
  await panel
    .getByRole("button", { name: "Сравнить", exact: true })
    .last()
    .click();
  await expect(panel.locator("main")).toContainText("Добавления: 0");
  await shot(page, "11-backup-compare");
  const download = page.waitForEvent("download");
  await panel
    .getByRole("button", { name: "Скачать JSON", exact: true })
    .first()
    .click();
  expect((await download).suggestedFilename()).toContain("deeper-backup");
  const count = await panel.locator("tbody").first().locator("tr").count();
  await panel
    .getByRole("button", { name: "Удалить локально", exact: true })
    .first()
    .click();
  await expect(panel.locator("dialog")).toBeVisible();
  await panel.getByRole("button", { name: "Отмена", exact: true }).click();
  expect(await panel.locator("tbody").first().locator("tr").count()).toBe(
    count,
  );
  await panel
    .getByRole("button", { name: "Удалить локально", exact: true })
    .first()
    .click();
  await panel
    .getByRole("button", { name: "Подтвердить удаление", exact: true })
    .click();
  await expect(panel.locator("tbody").first().locator("tr")).toHaveCount(
    count - 1,
  );
});

test("English, dark theme, mobile layout and device isolation", async ({
  page,
}) => {
  const panel = await open(page, "en");
  await expect(panel.locator("main")).toContainText("Read only");
  await page.emulateMedia({ colorScheme: "dark" });
  await page.waitForTimeout(300);
  await shot(page, "12-dark-english");
  await page.setViewportSize({ width: 390, height: 844 });
  await shot(page, "13-mobile");
  expect(
    await panel.evaluate(
      (el) =>
        el.shadowRoot.querySelector("main").scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  const device = panel.getByRole("combobox", { name: "Device", exact: true });
  await device.selectOption({ index: 1 });
  await expect(
    panel.getByRole("button", { name: "Refresh", exact: true }),
  ).toBeEnabled();
  await expect(panel.locator("header")).toContainText("Second device");
});

test("Stale unavailable state is explicit, never a false zero", async ({
  page,
}) => {
  const panel = await open(page);
  await panel.evaluate((element) => {
    element.data = { ...element.data, stale: true, available: false };
    element.render();
  });
  await expect(panel.locator("main")).toContainText("Устаревшие данные");
  await expect(panel.locator("header")).toContainText("Недоступно");
  await expect(panel.locator("main")).toContainText(String(RECORDS));
  await shot(page, "14-unavailable-cached");
});

test("Untrusted field values are text, not executable markup", async ({
  page,
}) => {
  const panel = await open(page);
  await nav(panel, "Маршрутизация");
  await panel.evaluate((element) => {
    element.data.rows = [
      {
        domain: '<img src=x onerror="window.xss=true">',
        region: "<script>window.xss=true</script>",
        country: "",
        tunnel: "LV",
      },
    ];
    element.render();
  });
  expect(await page.evaluate(() => window.xss)).toBeUndefined();
  await expect(panel.locator("tbody img")).toHaveCount(0);
  await expect(panel.locator("tbody")).toContainText("<img");
});

test("Unavailable category stays unknown and request generations discard older reads", async ({
  page,
}) => {
  const panel = await open(page);
  await nav(panel, "Маршрутизация");
  await panel.evaluate(async (element) => {
    const original = element._hass.callWS;
    element._hass = {
      ...element._hass,
      callWS: async (message) => {
        const result = await original(message);
        if (message.search === "service00001")
          await new Promise((resolve) => setTimeout(resolve, 300));
        return result;
      },
    };
    element.search = "service00001";
    const older = element.load();
    element.search = "service00002";
    const newer = element.load();
    await Promise.all([older, newer]);
  });
  await expect(panel.locator("tbody")).toContainText("service00002.example");
  await panel.evaluate((element) => {
    element.category = "smart_ip";
    element.data = {
      ...element.data,
      status: "unavailable",
      rows: [],
      total: null,
      category_total: null,
      counts: { ...element.data.counts, smart_ip: null },
    };
    element.render();
  });
  await expect(panel.locator("main")).toContainText("Категория недоступна");
  await expect(panel.locator("tbody")).toHaveCount(0);
  await shot(page, "15-category-unavailable");
});

test("Settings, real clipboard and CSV drop remain usable", async ({
  page,
  context,
}) => {
  const panel = await open(page);
  await nav(panel, "Настройки и диагностика");
  const limit = panel.getByRole("spinbutton", {
    name: "Хранить новых копий (2–200)",
    exact: true,
  });
  await limit.fill("3");
  await panel
    .getByRole("button", { name: "Сохранить локально", exact: true })
    .click();
  await nav(panel, "Обзор");
  await nav(panel, "Настройки и диагностика");
  await expect(limit).toHaveValue("3");
  await expect(panel.locator("main")).toContainText("Доступно");
  await shot(page, "16-settings");
  await nav(panel, "Маршрутизация");
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await panel
    .getByRole("button", {
      name: "Копировать service00000.example",
      exact: true,
    })
    .click();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(
    "service00000.example",
  );
  await nav(panel, "Импорт и экспорт");
  await category(panel, "Домены напрямую");
  const transfer = await page.evaluateHandle(() => {
    const transfer = new DataTransfer();
    transfer.items.add(
      new File(["dropped.example\n"], "drop.csv", { type: "text/csv" }),
    );
    return transfer;
  });
  await panel
    .locator(".file")
    .dispatchEvent("drop", { dataTransfer: transfer });
  await expect(panel.locator("textarea")).toHaveValue("dropped.example\n");
});

async function coordinator(page, panel, state) {
  const session = JSON.parse(
    readFileSync("/tmp/deeper-panel-session.json", "utf8"),
  );
  const entry_id = await panel.evaluate((e) => e.entry);
  const response = await page.request.post("/deeper-test-coordinator", {
    headers: { Authorization: `Bearer ${session.access_token}` },
    data: { entry_id, state },
  });
  expect(response.ok()).toBeTruthy();
  return (await response.json()).network_calls;
}

test("Coordinator cache changes propagate automatically without device reads or lost inputs", async ({
  page,
}) => {
  const panel = await open(page, "en");
  await panel.evaluate((e) => {
    e.pollDelay = 100;
    e.schedulePoll(0);
  });
  const before = await panel.evaluate((e) => e.data.last_success);
  const calls = await coordinator(page, panel, "unavailable");
  await expect(panel.locator("header")).toContainText("Unavailable");
  await expect(panel.locator("main")).toContainText("Stale data");
  await coordinator(page, panel, "available");
  await expect
    .poll(() => panel.evaluate((e) => e.data.counts.smart_domain))
    .toBe(7);
  expect(await panel.evaluate((e) => e.data.last_success)).not.toBe(before);
  await panel
    .locator("nav")
    .getByRole("button", { name: "Import and export", exact: true })
    .click();
  await expect(
    panel.getByRole("button", { name: "Refresh", exact: true }),
  ).toBeEnabled();
  const csv = panel.locator("textarea");
  await csv.fill("keep.example,EUN,LV,LV\n");
  await panel.evaluate((e) =>
    e.dialog(document.createTextNode("synthetic-dialog")),
  );
  await coordinator(page, panel, "restore");
  await expect
    .poll(() => panel.evaluate((e) => e.data.counts.smart_domain))
    .toBe(RECORDS);
  await expect(csv).toHaveValue("keep.example,EUN,LV,LV\n");
  await expect(panel.locator("dialog[open]")).toContainText("synthetic-dialog");
  expect(await coordinator(page, panel, "restore")).toBe(calls);
  await panel
    .locator("dialog")
    .getByRole("button", { name: "Cancel", exact: true })
    .click();
  await panel
    .locator("nav")
    .getByRole("button", { name: "Routing", exact: true })
    .click();
  await expect(
    panel.getByRole("button", { name: "Refresh", exact: true }),
  ).toBeEnabled();
  await panel.evaluate((e) => {
    e.search = "service";
    e.sort = "domain";
    e.descending = true;
    e.page = 2;
  });
  await expect
    .poll(() => panel.evaluate((e) => e.data.rows[0]?.domain))
    .toBe(`service${String(RECORDS - 51).padStart(5, "0")}.example`);
  expect(
    await panel.evaluate((e) => [e.search, e.sort, e.descending, e.page]),
  ).toEqual(["service", "domain", true, 2]);
  expect(
    await panel.evaluate((e) => {
      e.disconnectedCallback();
      e.connectedCallback();
      e.connectedCallback();
      return !!e.pollTimer;
    }),
  ).toBeTruthy();
  await expect.poll(() => panel.evaluate((e) => e.haConnected)).toBeTruthy();
});

async function holdResponse(panel, action) {
  await panel.evaluate((e, action) => {
    const original = e._hass.callWS.bind(e._hass);
    e.releaseResponse = null;
    e._hass = {
      ...e._hass,
      callWS: async (msg) => {
        const response = await original(msg);
        if (msg.action === action)
          await new Promise((resolve) => {
            e.releaseResponse = resolve;
          });
        return response;
      },
    };
  }, action);
}

test("Late Preview, file reads and comparison responses cannot overwrite changed contexts", async ({
  page,
}) => {
  const panel = await open(page);
  await nav(panel, "Импорт и экспорт");
  await category(panel, "Домены напрямую");
  await panel.locator("textarea").fill("old.example\n");
  await holdResponse(panel, "preview");
  await panel
    .getByRole("button", { name: "Рассчитать изменения", exact: true })
    .click();
  await expect
    .poll(() => panel.evaluate((e) => typeof e.releaseResponse))
    .toBe("function");
  await panel.locator("textarea").fill("newer.example\n");
  await panel.evaluate((e) => e.releaseResponse());
  await expect(
    panel.getByRole("button", { name: "Рассчитать изменения", exact: true }),
  ).toBeEnabled();
  await expect(panel.locator("[data-preview]")).toHaveCount(0);
  await panel.evaluate((e) => {
    e.file({
      size: 4,
      arrayBuffer: () =>
        new Promise((resolve) => {
          e.releaseFile = () =>
            resolve(new TextEncoder().encode("late.example\n").buffer);
        }),
    });
    e.csv = "newest.example\n";
    e.invalidate();
    e.releaseFile();
  });
  await expect(panel.locator("textarea")).toHaveValue("newer.example\n");
  expect(await panel.evaluate((e) => e.csv)).toBe("newest.example\n");
  await panel.evaluate(async (e) => {
    const task = e.file({
      size: 4,
      arrayBuffer: () =>
        new Promise((resolve) => {
          e.releaseFile = () =>
            resolve(new TextEncoder().encode("late.example\n").buffer);
        }),
    });
    e.disconnectedCallback();
    e.releaseFile();
    await task;
    e.connectedCallback();
  });
  expect(await panel.evaluate((e) => e.csv)).toBe("newest.example\n");
  await nav(panel, "Резервные копии");
  await panel
    .getByRole("button", { name: "Создать копию", exact: true })
    .click();
  await expect(panel.locator("tbody tr")).not.toHaveCount(0);
  await panel
    .getByRole("button", { name: "Сравнить", exact: true })
    .first()
    .click();
  await holdResponse(panel, "compare");
  await panel
    .getByRole("button", { name: "Сравнить", exact: true })
    .last()
    .click();
  await expect
    .poll(() => panel.evaluate((e) => typeof e.releaseResponse))
    .toBe("function");
  await panel.evaluate((e) => {
    e.category = "direct_ip";
    e.invalidate();
    e.releaseResponse();
  });
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  expect(await panel.evaluate((e) => e.comparison)).toBeNull();
});

test("HA transport failure marks retained data stale and reconnect restores cache", async ({
  page,
}) => {
  const panel = await open(page, "en");
  await panel.evaluate(async (e) => {
    e.originalCallWS = e._hass.callWS;
    e._hass = {
      ...e._hass,
      callWS: async () => {
        throw { code: "connection_lost" };
      },
    };
    await e.pollCache();
  });
  await expect(panel.locator("header")).toContainText(
    "Home Assistant connection unavailable",
  );
  await expect(panel.locator("main")).toContainText("Stale data");
  expect(await panel.evaluate((e) => e.data.counts.smart_domain)).toBe(RECORDS);
  await panel.evaluate((e) => {
    e._hass = { ...e._hass, callWS: e.originalCallWS };
    e.connection.socket.close();
  });
  await expect
    .poll(() => panel.evaluate((e) => e.haConnected), { timeout: 30000 })
    .toBe(true);
  await expect(panel.locator("header")).toContainText("Connected");
  await panel.evaluate((e) => {
    e.disconnectedCallback();
  });
  expect(await panel.evaluate((e) => e.pollTimer)).toBeNull();
});

for (const change of ["mode", "entry", "disconnect"]) {
  test(`Pending Preview is ignored after ${change} changes`, async ({
    page,
  }) => {
    const panel = await open(page);
    await nav(panel, "Импорт и экспорт");
    await category(panel, "Домены напрямую");
    await panel.locator("textarea").fill("context.example\n");
    await holdResponse(panel, "preview");
    await panel
      .getByRole("button", { name: "Рассчитать изменения", exact: true })
      .click();
    await expect
      .poll(() => panel.evaluate((e) => typeof e.releaseResponse))
      .toBe("function");
    await panel.evaluate((e, change) => {
      if (change === "mode") e.mode = "exact";
      if (change === "entry")
        e.entry = e.devices.find((d) => d.entry_id !== e.entry).entry_id;
      if (change === "disconnect") {
        const parent = e.parentNode;
        e.remove();
        e.releaseResponse();
        parent.append(e);
        return;
      }
      e.invalidate();
      e.releaseResponse();
    }, change);
    await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
    expect(await panel.evaluate((e) => e.preview)).toBeNull();
  });
}

test("Delayed drag-and-drop file cannot cross device boundaries", async ({
  page,
}) => {
  const panel = await open(page);
  await nav(panel, "Импорт и экспорт");
  const other = await panel.evaluate(
    (e) => e.devices.find((d) => d.entry_id !== e.entry).entry_id,
  );
  await panel.evaluate((e) => {
    e.originalReader = File.prototype.arrayBuffer;
    File.prototype.arrayBuffer = function () {
      if (this.name !== "delayed.csv") return e.originalReader.call(this);
      return new Promise((resolve) => {
        e.releaseDrop = () =>
          resolve(new TextEncoder().encode("late.example\n").buffer);
      });
    };
    const transfer = new DataTransfer();
    transfer.items.add(new File(["late.example\n"], "delayed.csv"));
    e.shadowRoot.querySelector(".file").dispatchEvent(
      new DragEvent("drop", {
        dataTransfer: transfer,
        bubbles: true,
        cancelable: true,
      }),
    );
  });
  await expect
    .poll(() => panel.evaluate((e) => typeof e.releaseDrop))
    .toBe("function");
  await panel
    .getByRole("combobox", { name: "Устройство", exact: true })
    .selectOption(other);
  await panel.evaluate((e) => {
    e.releaseDrop();
    File.prototype.arrayBuffer = e.originalReader;
  });
  await expect(panel.locator("textarea")).toHaveValue("");
  expect(await panel.evaluate((e) => e.entry)).toBe(other);
});

test("Newer Preview request ID supersedes an older request with identical inputs", async ({
  page,
}) => {
  const panel = await open(page);
  await panel.evaluate(async (e) => {
    e.category = "direct_domain";
    e.csv = "request.example\n";
    const original = e._hass.callWS.bind(e._hass);
    e.responses = [];
    e._hass = {
      ...e._hass,
      callWS: async (msg) => {
        const response = await original(msg);
        if (msg.action === "preview")
          await new Promise((resolve) => e.responses.push(resolve));
        return response;
      },
    };
    e.first = e.request("preview", { csv: e.csv, mode: e.mode }).then(
      () => "accepted",
      (error) => (error.stale ? "stale" : "error"),
    );
    e.second = e.request("preview", { csv: e.csv, mode: e.mode }).then(
      () => "accepted",
      () => "error",
    );
  });
  await expect.poll(() => panel.evaluate((e) => e.responses.length)).toBe(2);
  const results = await panel.evaluate(async (e) => {
    e.responses.forEach((resolve) => resolve());
    return Promise.all([e.first, e.second]);
  });
  expect(results).toEqual(["stale", "accepted"]);
});

test("AtomOS read failure stays stale until a newer successful read, not a cache response", async ({
  page,
}) => {
  const panel = await open(page, "en");
  await panel.evaluate(async (e) => {
    const original = e._hass.callWS.bind(e._hass);
    e._hass = {
      ...e._hass,
      callWS: async (msg) => {
        if (msg.action === "preview")
          throw { code: "device_unavailable", message: "device_read_failed" };
        return original(msg);
      },
    };
    await e
      .request("preview", { csv: "test.example,EUN,LV,LV" })
      .catch((error) => e.fail(error));
    await e.pollCache();
  });
  await expect(panel.locator("header")).toContainText("Unavailable");
  expect(await panel.evaluate((e) => e.haConnected)).toBe(true);
  await expect(panel.locator("main")).toContainText("Stale data");
  await coordinator(page, panel, "restore");
  await panel.evaluate((e) => e.pollCache());
  await expect(panel.locator("header")).toContainText("Connected");
  expect(await panel.evaluate((e) => e.data.stale)).toBe(false);
});

test("Filtered download cannot complete into a changed filter context", async ({
  page,
}) => {
  const panel = await open(page);
  await holdResponse(panel, "export");
  await panel.evaluate((e) => {
    e.savedDownloads = 0;
    e.save = () => {
      e.savedDownloads++;
    };
    e.pendingDownload = e.download("export", { filtered: true }).then(
      () => "saved",
      (error) => (error.stale ? "stale" : "error"),
    );
  });
  await expect
    .poll(() => panel.evaluate((e) => typeof e.releaseResponse))
    .toBe("function");
  const result = await panel.evaluate(async (e) => {
    e.search = "changed-filter";
    e.releaseResponse();
    return e.pendingDownload;
  });
  expect(result).toBe("stale");
  expect(await panel.evaluate((e) => e.savedDownloads)).toBe(0);
});

test("Operational DPN and actual active IP counts are separate from routing counts", async ({
  page,
}) => {
  const panel = await open(page, "en");
  await expect(panel.locator("[data-operational]")).toContainText("Smart");
  await expect(panel.locator("[data-operational]")).toContainText(
    "Domain-aware",
  );
  await panel
    .locator("nav")
    .getByRole("button", { name: "Tunnels", exact: true })
    .click();
  await expect(
    panel.getByRole("button", { name: "Refresh", exact: true }),
  ).toBeEnabled();
  await expect(panel.locator("[data-tunnels]")).toContainText("192.0.2.1");
  await expect(panel.locator("[data-tunnels] tbody tr")).toHaveCount(4);
  await panel.getByRole("textbox", { name: "Search", exact: true }).fill("JP");
  await expect(panel.locator("[data-tunnels] tbody tr")).toHaveCount(1);
  await expect(
    panel.getByRole("button", { name: /reinitialize/i }),
  ).toHaveCount(0);
  await page.screenshot({
    path: "test-results/screenshots/19-operational-tunnels.png",
    fullPage: true,
    animations: "disabled",
  });
});

test("Operational failure changes cached view without erasing routing or inventing defaults", async ({
  page,
}) => {
  const panel = await open(page, "en");
  await panel.evaluate((e) => {
    e.pollDelay = 100;
    e.schedulePoll(0);
  });
  const count = await panel.evaluate((e) => e.data.counts.smart_domain);
  await coordinator(page, panel, "operational_unavailable");
  await expect(panel.locator("[data-operational]")).toContainText(
    "Unavailable",
  );
  await expect(panel.locator("[data-operational]")).toContainText("Stale data");
  expect(await panel.evaluate((e) => e.data.counts.smart_domain)).toBe(count);
  await coordinator(page, panel, "restore");
  await expect
    .poll(() => panel.evaluate((e) => e.data.operational.dpn.status))
    .toBe("available");
});

test("Local flags, monograms and accessible actions never contact route domains", async ({
  page,
}) => {
  const external = [];
  page.on("request", (request) => {
    if (
      !request.url().startsWith("http://127.0.0.1:3000/") &&
      !request.url().startsWith("ws://127.0.0.1:3000/")
    )
      external.push(request.url());
  });
  const panel = await open(page, "en");
  await panel.evaluate((e) => e.navigate("routing"));
  await expect(panel.locator("tbody tr")).toHaveCount(50);
  await expect(panel.locator(".monogram").first()).toBeVisible();
  await expect(panel.locator("img.flag").first()).toBeVisible();
  await expect
    .poll(() =>
      panel
        .locator("img.flag")
        .first()
        .evaluate((e) => e.naturalWidth),
    )
    .toBeGreaterThan(0);
  await expect(panel.locator("tbody")).toContainText("Latvia");
  await expect(panel.locator(".country-label").first()).toHaveAttribute(
    "title",
    "Latvia (LV)",
  );
  expect(await panel.evaluate((e) => e.countryCell("ZZ"))).toBe("ZZ");
  expect(await panel.evaluate((e) => e.countryCell("<script>"))).toBe(
    "<script>",
  );
  const copy = panel
    .getByRole("button", { name: "Copy service00000.example", exact: true })
    .first();
  await expect(copy).toHaveAttribute("title", "Copy");
  // focus() does not wait for enabled controls while cached navigation refreshes.
  await expect(copy).toBeEnabled();
  await copy.focus();
  await expect(copy).toBeFocused();
  await page.keyboard.press("Tab");
  expect(external).toEqual([]);
});

for (const missing of ["smart_domain", "smart_ip"]) {
  test(`Distribution marks ${missing} unknown without a false full share`, async ({
    page,
  }) => {
    const panel = await open(page, "en");
    await expect(panel.locator(".distribution-track")).toHaveCount(4);
    await expect(panel.locator(".distribution")).toContainText("%");
    await expect(panel.locator(".distribution")).toContainText("Latvia");
    await panel.evaluate((e, missing) => {
      e.data.counts[missing] = null;
      e.data.distribution[missing] = null;
      e.render();
    }, missing);
    await expect(panel.locator("[data-distribution-partial]")).toContainText(
      "unknown",
    );
    await expect(panel.locator(".distribution-track")).toHaveCount(0);
    await expect(panel.locator(".distribution")).not.toContainText("%");
    await expect(panel.locator(".distribution")).toContainText("Unknown");
  });
}

test("Tunnel navigation clears stale filters and invalidates dependent results", async ({
  page,
}) => {
  const panel = await open(page, "en");
  for (const category of ["smart_domain", "smart_ip"]) {
    await panel.evaluate((e) => e.navigate("tunnels"));
    await expect(panel.locator("[data-tunnels] tbody tr")).toHaveCount(4);
    await panel.evaluate((e) => {
      e.search = "no-match.example";
      e.region = "OLD";
      e.country = "XX";
      e.page = 3;
      e.preview = { old: true };
      e.comparison = { old: true };
    });
    const label =
      category === "smart_domain" ? "Domains through DPN" : "IPs through DPN";
    await panel
      .locator("[data-tunnels] tbody tr")
      .filter({ hasText: "Latvia" })
      .getByRole("button", { name: label, exact: true })
      .click();
    await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
    expect(
      await panel.evaluate((e) => [
        e.view,
        e.category,
        e.tunnel,
        e.search,
        e.region,
        e.country,
        e.page,
        e.preview,
        e.comparison,
      ]),
    ).toEqual(["routing", category, "LV", "", "", "", 1, null, null]);
    await expect(panel.locator("tbody tr").first()).toBeVisible();
  }
});
