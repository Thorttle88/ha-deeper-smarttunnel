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

test("Duplicate aliases in real HA settings, RU/EN, no telemetry", async ({
  page,
}) => {
  const { panel } = await open(page);
  await panel.evaluate((e) => e.navigate("settings"));
  await expect(panel.locator("[data-identity]")).toContainText(
    "Duplicate device aliases",
  );
  await expect(panel.locator("[data-identity]")).toContainText(
    "all device writes remain blocked",
  );
  // Settings loads diagnostics itself; wait for its request before issuing a
  // second request with the same freshness scope. Mounted content may already
  // be visible while that load is still in flight.
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  const response = await panel.evaluate((e) => e.request("diagnostics"));
  expect(response.identity.status).toBe("duplicate");
  const serialized = JSON.stringify(response);
  expect(serialized).not.toContain("deviceId");
  expect(serialized).not.toContain("physical_binding_v1");
  expect(serialized).not.toContain("cpuCount");
  expect(serialized).not.toContain("tempInCelsius");
  await nativeLanguage(page, panel, "ru");
  await panel.evaluate((e) => e.navigate("settings"));
  await expect(panel.locator("[data-identity]")).toContainText(
    "Привязка физического устройства",
  );
  await page.screenshot({
    path: "test-results/screenshots/identity-readonly.png",
    fullPage: true,
  });
});

test("Unified 0.1.6 keeps Inspector usable while alias writes are quarantined", async ({
  page,
}) => {
  const { panel } = await open(page);
  await expect(panel.locator("header")).toContainText("0.1.9-alpha");
  await panel.evaluate((e) => e.navigate("settings"));
  await expect(panel.locator("[data-identity]")).toContainText(
    "Duplicate device aliases",
  );
  await panel.evaluate((e) => e.navigate("inspector"));
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  await panel
    .locator('[data-focus="inspector-text"]')
    .fill("service00000.example\nnew.example");
  await panel
    .getByRole("button", { name: "Inspect cached configuration", exact: true })
    .click();
  await expect(
    panel.locator('[data-resource="service00000.example"]'),
  ).toContainText("Exact rule configured");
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
  const gate = await panel.evaluate((e) => e.request("tunnel_state"));
  expect(gate.firmware_verified).toBe(false);
  expect(gate.blocked).toBe("reinit_firmware_unverified");
  await panel.evaluate((e) => e.navigate("settings"));
  await expect(panel.locator("[data-identity]")).toContainText(
    "Duplicate device aliases",
  );
  await page.screenshot({
    path: "test-results/screenshots/unified-inspector-identity.png",
    fullPage: true,
  });
});
