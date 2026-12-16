import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import { nativeLanguage } from "./native.js";

async function open(page) {
  const session = JSON.parse(
    readFileSync("/tmp/deeper-panel-session.json", "utf8"),
  );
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
    { token: session.access_token, url: session.url },
  );
  await page.goto("/deeper-smarttunnel");
  const panel = page.locator("deeper-smarttunnel-panel");
  await expect(panel).toBeVisible();
  const confirm = page.getByRole("button", { name: /^(Confirm|Подтвердить)$/ });
  await confirm.waitFor({ state: "visible", timeout: 3000 }).catch(() => {});
  if (await confirm.isVisible()) await confirm.click();
  await expect
    .poll(() => panel.evaluate((e) => !!e.data && !e.busy))
    .toBe(true);
  await nativeLanguage(page, panel, "en");
  return panel;
}
async function navigate(panel, view) {
  await panel.evaluate((e, view) => e.navigate(view), view);
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
}
async function retain(panel, selector) {
  return panel.evaluate((e, selector) => {
    const nodes = [...e.shadowRoot.querySelectorAll(selector)];
    e.testRetainedNodes = nodes;
    return nodes.length;
  }, selector);
}
async function unchanged(panel) {
  expect(
    await panel.evaluate((e) =>
      e.testRetainedNodes.every(
        (n) => n.isConnected && e.shadowRoot.contains(n),
      ),
    ),
  ).toBe(true);
}

// These are real production cache-poll handlers, not replacement render calls.
// Background timers remain enabled; inventory reads use the backend cache only.
test("All section controls and options survive repeated inventory polls", async ({
  page,
}) => {
  const panel = await open(page);
  for (const view of [
    "overview",
    "routing",
    "tunnels",
    "import",
    "inspector",
    "settings",
  ]) {
    await navigate(panel, view);
    if (view === "routing")
      await panel.evaluate((e) => {
        e.search = "service";
        e.page = 2;
        e.size = 50;
        e.sort = "domain";
        e.descending = true;
        return e.load();
      });
    const filters = await panel.evaluate((e) => [
      e.search,
      e.page,
      e.size,
      e.sort,
      e.descending,
      e.tunnel,
    ]);
    expect(
      await retain(
        panel,
        "select, option, input, textarea, main, nav, [data-table]",
      ),
    ).toBeGreaterThan(0);
    await panel.evaluate(async (e) => {
      for (let i = 0; i < 3; i++) await e.pollCache();
    });
    await unchanged(panel);
    expect(
      await panel.evaluate((e) => [
        e.search,
        e.page,
        e.size,
        e.sort,
        e.descending,
        e.tunnel,
      ]),
    ).toEqual(filters);
    const select = panel.locator("main select").first();
    if (await select.count()) {
      await select.focus();
      await page.keyboard.press("Alt+ArrowDown");
      const target = await select.elementHandle();
      await panel.evaluate(async (e) => {
        for (let i = 0; i < 3; i++) await e.pollCache();
      });
      expect(
        await target.evaluate(
          (n) => n.isConnected && n.getRootNode().activeElement === n,
        ),
      ).toBe(true);
      await page.keyboard.press("ArrowDown");
      await page.keyboard.press("Enter");
      expect(await target.evaluate((n) => n.isConnected)).toBe(true);
    }
  }
  // Backup compare dropdown is conditional on a selected local backup.
  await navigate(panel, "backups");
  await panel.locator('[data-action="create_backup"]').click();
  await expect
    .poll(() => panel.evaluate((e) => !e.busy && e.history.length > 0))
    .toBe(true);
  await panel.locator('[data-action="compare"]').first().click();
  const compare = panel.locator('select[data-control="compare"]');
  await expect(compare).toBeVisible();
  await retain(panel, "select");
  await panel.evaluate(async (e) => {
    for (let i = 0; i < 3; i++) await e.pollCache();
  });
  await unchanged(panel);
});

test("Native audit menus remain mounted during running and completed status ticks", async ({
  page,
}) => {
  const panel = await open(page);
  await navigate(panel, "inspector");
  await panel.evaluate((e) => {
    e.auditCategory = "smart_ip";
    e.render();
    const call = e._hass.callWS.bind(e._hass);
    e.testAuditTicks = 0;
    e._hass = {
      ...e._hass,
      callWS: async (msg) => {
        const r = await call(msg);
        if (msg.action === "audit_status") e.testAuditTicks++;
        return r;
      },
    };
  });
  await panel.locator('[data-action="audit_sample"]').click();
  await expect.poll(() => panel.evaluate((e) => !!e.auditReport)).toBe(true);
  await retain(
    panel,
    '[data-ui-region="audit"] select, [data-ui-region="audit"] option, [data-ui-region="audit"] input, [data-focus="inspector-text"], [data-dom-key="controls"] select',
  );
  const tunnel = panel.locator(
    '[data-dom-key="audit-controls"] select[data-control="tunnel"]',
  );
  await tunnel.click();
  await page.keyboard.press("Escape");
  await tunnel.focus();
  await page.keyboard.press("Alt+ArrowDown");
  const select = await tunnel.elementHandle();
  const ticks = await panel.evaluate((e) => e.testAuditTicks);
  await expect
    .poll(() => panel.evaluate((e) => e.testAuditTicks), { timeout: 10000 })
    .toBeGreaterThanOrEqual(ticks + 3);
  await unchanged(panel);
  expect(
    await select.evaluate((n) => n.getRootNode().activeElement === n),
  ).toBe(true);
  await page.keyboard.press("Escape");
  await expect
    .poll(() => panel.evaluate((e) => e.auditReport.state), { timeout: 30000 })
    .toBe("completed");
  await unchanged(panel);
  const status = panel.locator('[data-dom-key="audit-filters"] select');
  await status.focus();
  await page.keyboard.press("Alt+ArrowDown");
  const terminalTicks = await panel.evaluate((e) => e.testAuditTicks);
  await expect
    .poll(() => panel.evaluate((e) => e.testAuditTicks), { timeout: 10000 })
    .toBeGreaterThanOrEqual(terminalTicks + 3);
  await unchanged(panel);
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("Enter");
  expect(await status.evaluate((n) => n.isConnected)).toBe(true);
  await expect(status).toHaveValue("matching");
  expect(await panel.evaluate((e) => e.auditFilter)).toBe("matching");
  await page.screenshot({
    path: "test-results/screenshots/mounted-native-menus.png",
    fullPage: true,
  });
  // Commit a category choice with the native keyboard after terminal polling.
  const category = panel.locator(
    '[data-dom-key="audit-controls"] select[data-control="category"]',
  );
  await category.focus();
  await page.keyboard.press("Alt+ArrowDown");
  const categoryNode = await category.elementHandle();
  await panel.evaluate(async (e) => {
    for (let i = 0; i < 3; i++) await e.pollCache();
  });
  await page.keyboard.press("Home");
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("Enter");
  expect(await categoryNode.evaluate((n) => n.isConnected)).toBe(true);
  await expect(category).toHaveValue("smart_domain");
  expect(await panel.evaluate((e) => e.auditCategory)).toBe("smart_domain");
});

test("Caret, range, scroll, filter and details survive cache and terminal/cancelled ticks", async ({
  page,
}) => {
  const panel = await open(page);
  await navigate(panel, "inspector");
  await panel.evaluate((e) => {
    e.auditCategory = "smart_ip";
    e.render();
  });
  await panel.locator('[data-action="audit_sample"]').click();
  await expect
    .poll(() => panel.evaluate((e) => e.auditReport?.state), { timeout: 30000 })
    .toBe("completed");
  const detail = panel.locator('[data-audit-resource="192.0.2.5"] details');
  await detail.locator("summary").click();
  const input = panel.locator('[data-focus="audit-search"]');
  await input.fill("192.0.2");
  await input.focus();
  await input.evaluate((n) => n.setSelectionRange(2, 5));
  await panel.evaluate((e) => {
    const t = e.shadowRoot.querySelector('[data-table="native-query-audit"]');
    t.scrollLeft = 80;
    t.scrollTop = 70;
    e.testScroll = t;
    e.testScrollPoint = [t.scrollLeft, t.scrollTop];
  });
  await retain(
    panel,
    '[data-focus="audit-search"], [data-audit-resource="192.0.2.5"] details, [data-table="native-query-audit"]',
  );
  await panel.evaluate(async (e) => {
    for (let i = 0; i < 3; i++) await e.pollCache();
  });
  await unchanged(panel);
  expect(
    await input.evaluate((n) => [
      n.selectionStart,
      n.selectionEnd,
      n.getRootNode().activeElement === n,
    ]),
  ).toEqual([2, 5, true]);
  await expect(detail).toHaveJSProperty("open", true);
  expect(
    await panel.evaluate((e) => [
      e.testScroll.scrollLeft,
      e.testScroll.scrollTop,
    ]),
  ).toEqual(await panel.evaluate((e) => e.testScrollPoint));
  await expect(input).toHaveValue("192.0.2");
  // Cancel a new job and continue real status polling for its terminal report.
  await panel.locator('[data-action="audit_sample"]').click();
  await expect(panel.locator('[data-action="audit_cancel"]')).toBeVisible();
  await panel.locator('[data-action="audit_cancel"]').click();
  await expect
    .poll(() => panel.evaluate((e) => e.auditReport.state))
    .toBe("cancelled");
  await retain(panel, "select, option, input, textarea");
  await panel.evaluate((e) => {
    e.testCancelledTicks = 0;
    const update = e.updateAuditReport.bind(e);
    e.updateAuditReport = (report) => {
      update(report);
      if (report.state === "cancelled") e.testCancelledTicks++;
    };
  });
  await expect
    .poll(() => panel.evaluate((e) => e.testCancelledTicks), { timeout: 10000 })
    .toBeGreaterThanOrEqual(3);
  await unchanged(panel);
});

test("Multiline CSV and native options survive cache errors and recovery", async ({
  page,
}) => {
  const panel = await open(page);
  await navigate(panel, "import");
  const text = panel.locator("textarea");
  await text.fill("previous.example");
  const droppedNode = await text.elementHandle();
  await text.focus();
  await panel.evaluate((e) => {
    const transfer = new DataTransfer();
    transfer.items.add(
      new File(["dropped.example\n"], "routing.csv", { type: "text/csv" }),
    );
    e.shadowRoot
      .querySelector(".file")
      .dispatchEvent(
        new DragEvent("drop", {
          dataTransfer: transfer,
          bubbles: true,
          cancelable: true,
        }),
      );
  });
  await expect(text).toHaveValue("dropped.example\n");
  expect(
    await droppedNode.evaluate(
      (n) => n.isConnected && n.getRootNode().activeElement === n,
    ),
  ).toBe(true);
  const csv = Array.from(
    { length: 80 },
    (_, i) => `sample${i}.example,EUN,LV,LV`,
  ).join("\n");
  await text.fill(csv);
  await text.focus();
  await text.evaluate((n) => {
    n.setSelectionRange(10, 28);
    n.scrollTop = 90;
  });
  const original = await text.elementHandle();
  const top = await text.evaluate((n) => n.scrollTop);
  await retain(panel, "textarea, select, option");
  await panel.evaluate(async (e) => {
    const call = e._hass.callWS.bind(e._hass);
    e.testCacheFails = true;
    e._hass = {
      ...e._hass,
      callWS: (msg) => {
        if (msg.action === "inventory" && e.testCacheFails)
          return Promise.reject({ code: "connection_lost" });
        return call(msg);
      },
    };
    for (let i = 0; i < 3; i++) await e.pollCache();
  });
  await unchanged(panel);
  expect(
    await original.evaluate((n) => [
      n.selectionStart,
      n.selectionEnd,
      n.getRootNode().activeElement === n,
      n.scrollTop,
    ]),
  ).toEqual([10, 28, true, top]);
  await expect(text).toHaveValue(csv);
  await expect(panel.locator('[data-dom-key="cache-error"]')).toBeVisible();
  await panel.evaluate(async (e) => {
    e.testCacheFails = false;
    for (let i = 0; i < 3; i++) await e.pollCache();
  });
  await unchanged(panel);
  expect(
    await original.evaluate((n) => [
      n.selectionStart,
      n.selectionEnd,
      n.getRootNode().activeElement === n,
      n.scrollTop,
    ]),
  ).toEqual([10, 28, true, top]);
  await expect(text).toHaveValue(csv);
  await expect(panel.locator('[data-dom-key="cache-error"]')).toHaveCount(0);
});
