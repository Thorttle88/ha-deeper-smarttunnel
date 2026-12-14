import { test, expect } from "@playwright/test";
import { readFileSync, mkdirSync } from "node:fs";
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
  return { panel, session };
}

test("Inspector real HA cache, mixed resources and scoped Merge", async ({
  page,
}) => {
  const { panel } = await open(page);
  await panel.evaluate((e) => e.navigate("inspector"));
  await expect(panel.locator("main h2")).toHaveText("Route diagnostics");
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  await panel
    .locator('[data-focus="inspector-text"]')
    .fill("SERVICE00000.EXAMPLE.\n192.0.2.99\nnew.example");
  await panel
    .getByRole("button", { name: "Inspect cached configuration", exact: true })
    .click();
  await expect(
    panel.locator('[data-resource="service00000.example"]'),
  ).toContainText("Exact rule configured");
  await expect(panel.locator("main")).toContainText(
    "logs collection is disabled",
  );
  await panel.evaluate((e) => {
    e.inspectorTunnel = e.data.tunnels[0];
    e.render();
  });
  await panel
    .getByRole("button", {
      name: "Calculate scoped Merge Preview",
      exact: true,
    })
    .click();
  await expect
    .poll(() => panel.evaluate((e) => !!e.inspectorPreview))
    .toBe(true);
  expect(await panel.evaluate((e) => e.inspectorPreview.deletions)).toEqual([]);
  expect(await panel.evaluate((e) => e.inspectorPreview.excluded)).toBe(1);
  await page.screenshot({
    path: "test-results/screenshots/inspector-merge.png",
    fullPage: true,
  });
  await nativeLanguage(page, panel, "ru");
  await panel.evaluate((e) => e.navigate("inspector"));
  await expect(panel.locator("main h2")).toHaveText("Диагностика маршрутов");
  await page.setViewportSize({ width: 390, height: 844 });
  await expect
    .poll(() => panel.evaluate((e) => e.getBoundingClientRect().width))
    .toBeLessThanOrEqual(390);
});

test("Inspector errors, late responses, device switch and disconnect", async ({
  page,
}) => {
  const { panel } = await open(page);
  await panel.evaluate((e) => e.navigate("inspector"));
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  await panel
    .locator('[data-focus="inspector-text"]')
    .fill("https://private.example/path\n999.0.0.1");
  await panel
    .getByRole("button", { name: "Inspect cached configuration", exact: true })
    .click();
  await expect(panel.locator("main")).toContainText(
    "Invalid resource on line: 1",
  );
  for (const field of [
    "inspectorText",
    "inspectorCategory",
    "inspectorTunnel",
    "inspectorRegion",
    "inspectorCountry",
    "entry",
    "epoch",
  ]) {
    const result = await panel.evaluate(async (e, field) => {
      const original = e._hass.callWS.bind(e._hass);
      const before = e[field];
      let release;
      const delayed = new Promise((resolve) => (release = resolve));
      e._hass = {
        ...e._hass,
        callWS: async (msg) => {
          if (msg.action === "inspect") await delayed;
          return { rows: [], errors: [] };
        },
      };
      const request = e.request("inspect", { resources: "new.example" }).then(
        () => "accepted",
        (err) => (err.stale ? "stale" : "error"),
      );
      e[field] = field === "epoch" ? before + 1 : String(before) + "changed";
      release();
      const result = await request;
      e[field] = before;
      e._hass = { ...e._hass, callWS: original };
      return result;
    }, field);
    expect(result).toBe("stale");
  }
  await panel
    .locator('[data-focus="inspector-text"]')
    .fill("<img src=x onerror=alert(1)>");
  await panel
    .getByRole("button", { name: "Inspect cached configuration", exact: true })
    .click();
  await expect(panel.locator("main img")).toHaveCount(0);
});

test("Inspector rejects delayed file after edits and marks old report stale", async ({
  page,
}) => {
  const { panel } = await open(page);
  await panel.evaluate((e) => e.navigate("inspector"));
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  await panel.evaluate((e) => {
    e.originalFileText = File.prototype.text;
    File.prototype.text = function () {
      if (this.name !== "delayed.txt") return e.originalFileText.call(this);
      return new Promise(
        (resolve) => (e.releaseResourceFile = () => resolve("late.example")),
      );
    };
  });
  await panel.locator('input[type="file"]').setInputFiles({
    name: "delayed.txt",
    mimeType: "text/plain",
    buffer: Buffer.from("late.example"),
  });
  await panel.locator('[data-focus="inspector-text"]').fill("owner.example");
  await panel.evaluate((e) => {
    e.releaseResourceFile();
    File.prototype.text = e.originalFileText;
  });
  await expect(panel.locator('[data-focus="inspector-text"]')).toHaveValue(
    "owner.example",
  );
  await panel
    .getByRole("button", { name: "Inspect cached configuration", exact: true })
    .click();
  await expect(panel.locator('[data-resource="owner.example"]')).toBeVisible();
  await panel.evaluate((e) => {
    e.data = { ...e.data, stale: true, available: false };
    e.render();
  });
  await expect(
    panel.getByRole("button", {
      name: "Calculate scoped Merge Preview",
      exact: true,
    }),
  ).toBeDisabled();
  await expect(panel.locator("main")).toContainText("Stale data");
});
