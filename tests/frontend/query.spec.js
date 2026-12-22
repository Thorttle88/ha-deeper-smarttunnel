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
  await panel.evaluate((e) => {
    e.auditCategory = "smart_ip";
    e.navigate("inspector");
  });
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  return panel;
}

test("Native Query 4/9 consistency, filters, details, export, themes and RU", async ({
  page,
}) => {
  const panel = await open(page);
  await panel.locator('[data-action="audit_sample"]').click();
  await expect
    .poll(() => panel.evaluate((e) => e.auditReport?.state), { timeout: 30000 })
    .toBe("completed");
  await expect
    .poll(() =>
      panel
        .locator('[data-table="native-query-audit"] thead')
        .evaluate((e) => e.getBoundingClientRect().height),
    )
    .toBeLessThan(80);
  await expect(
    panel
      .locator('[data-table="native-query-audit"] [data-action="audit_single"]')
      .first()
      .locator(".button-label"),
  ).toBeVisible();
  const report = await panel.evaluate((e) => e.auditReport);
  expect(report.verification).toBe("unchanged");
  expect(report.counts.matching).toBe(4);
  expect(report.counts.mismatching).toBe(5);
  await expect(
    panel.locator('[data-audit-resource="192.0.2.5"]'),
  ).toContainText("Routing not found");
  await panel.locator('[data-focus="audit-search"]').fill("192.0.2.5");
  await expect(
    panel.locator('[data-table="native-query-audit"] tbody tr'),
  ).toHaveCount(1);
  await panel.locator('[data-audit-resource="192.0.2.5"] summary').click();
  await expect(
    panel.locator('[data-audit-resource="192.0.2.5"]'),
  ).toContainText("user=false");
  await expect
    .poll(() =>
      panel
        .locator('[data-audit-resource="192.0.2.5"] details')
        .evaluate((e) => e.getBoundingClientRect().height),
    )
    .toBeLessThanOrEqual(300);
  await panel.evaluate((e) => e.render());
  await expect(
    panel.locator('[data-audit-resource="192.0.2.5"] details'),
  ).toHaveJSProperty("open", true);
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    panel.locator('[data-action="audit_export"]').click(),
  ]);
  expect(download.suggestedFilename()).toBe("deeper-query-audit.json");
  await page.screenshot({
    path: "test-results/screenshots/native-query-consistency.png",
    fullPage: true,
  });
  await nativeLanguage(page, panel, "ru");
  await panel.evaluate((e) => e.navigate("inspector"));
  await expect(panel.locator("main")).toContainText(
    "Согласованность маршрутов",
  );
  await page.setViewportSize({ width: 390, height: 844 });
  await expect
    .poll(() => panel.evaluate((e) => e.getBoundingClientRect().width))
    .toBeLessThanOrEqual(390);
});

test("Native Query cancel preserves unchecked and edits invalidate late context", async ({
  page,
}) => {
  const panel = await open(page);
  await panel.locator('[data-action="audit_sample"]').click();
  await expect(panel.locator('[data-action="audit_cancel"]')).toBeVisible();
  await panel.locator('[data-action="audit_cancel"]').click();
  await expect
    .poll(() => panel.evaluate((e) => e.auditReport?.state))
    .toBe("cancelled");
  const report = await panel.evaluate((e) => e.auditReport);
  expect(report.counts.unchecked).toBeGreaterThan(0);
  expect(report.counts.matching).toBe(0);
  await panel
    .locator('[data-focus="inspector-text"]')
    .fill("service00000.example");
  await expect.poll(() => panel.evaluate((e) => e.auditReport)).toBe(null);
  await panel.locator('[data-action="audit_start"]').click();
  await expect
    .poll(() => panel.evaluate((e) => e.auditReport?.state), { timeout: 30000 })
    .toBe("completed");
  expect(await panel.evaluate((e) => e.auditReport.counts.matching)).toBe(1);
  await panel.evaluate((e) => {
    e.clearAudit();
    e.remove();
  });
  expect(await panel.count()).toBe(0);
});

test("Late audit start is cancelled at its original entry after context changes", async ({
  page,
}) => {
  const panel = await open(page);
  for (const change of ["input", "device", "disconnect"]) {
    const result = await panel.evaluate(async (e, change) => {
      const hass = e._hass,
        entry = e.entry,
        text = e.inspectorText;
      let release;
      const wait = new Promise((resolve) => (release = resolve));
      const calls = [];
      e._hass = {
        ...hass,
        callWS: async (msg) => {
          if (msg.action === "audit_start") {
            await wait;
            return { id: "a".repeat(32) };
          }
          if (msg.action === "audit_cancel") {
            calls.push(msg);
            return {};
          }
          return hass.callWS(msg);
        },
      };
      const request = e.startAudit("known.example");
      if (change === "input") e.inspectorText = "changed.example";
      if (change === "device") e.entry = "other-context";
      if (change === "disconnect") e.remove();
      e.invalidate();
      release();
      await request;
      const result = {
        id: e.auditId,
        cancelled: calls.length === 1 && calls[0].entry_id === entry,
      };
      e.entry = entry;
      e.inspectorText = text;
      e._hass = hass;
      return result;
    }, change);
    expect(result.id).toBe(null);
    expect(result.cancelled).toBe(true);
  }
});

test("P1a sequential batches keep input, progress and baseline on export", async ({
  page,
}) => {
  const panel = await open(page);
  const text = Array.from(
    { length: 21 },
    (_, i) => "batch" + i + ".example",
  ).join("\n");
  const input = panel.locator('[data-focus="inspector-text"]');
  await input.fill(text);
  await panel.locator('[data-action="inspect"]').click();
  await expect
    .poll(() =>
      panel.evaluate((e) => e.inspection?.diagnostic_snapshot?.snapshot_id),
    )
    .toBeTruthy();
  await panel.locator('[data-action="audit_start"]').click();
  await expect(panel.locator("[data-audit-progress]")).toContainText(
    "Batch 1/2",
  );
  await expect
    .poll(() => panel.evaluate((e) => e.auditReport?.state), { timeout: 45000 })
    .toBe("completed");
  await expect(panel.locator("[data-audit-progress]")).toContainText(
    "Batch 2/2",
  );
  await expect(input).toHaveValue(text);
  const download = page.waitForEvent("download");
  await panel.locator('[data-action="audit_export"]').click();
  const report = JSON.parse(
    readFileSync(await (await download).path(), "utf8"),
  );
  expect(report.batches.map((b) => b.size)).toEqual([20, 1]);
  expect(report.counts.checked).toBe(21);
  expect(report.before.snapshot_id).toHaveLength(64);
  expect(report.before.fingerprint).toBe(report.after.fingerprint);
  expect(new Set(report.rows.map((r) => r.resource)).size).toBe(21);
});
