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
async function fixture(page, panel, session, state, outcome = "acknowledged") {
  const entry_id = await panel.evaluate((e) => e.entry);
  const result = await page.request.post("/deeper-test-coordinator", {
    headers: { Authorization: `Bearer ${session.access_token}` },
    data: { entry_id, state, outcome },
  });
  expect(result.ok()).toBeTruthy();
  await panel.evaluate((e) => e.load());
  return result.json();
}
async function ready(page, panel, session, outcome) {
  const counts = await fixture(page, panel, session, "reinit_mock", outcome);
  await panel.evaluate((e) => e.navigate("settings"));
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  await panel
    .getByRole("button", { name: "Enable for this device", exact: true })
    .click();
  const dialog = panel.locator("dialog");
  await dialog.getByRole("checkbox").check();
  await dialog
    .getByRole("button", { name: "Send one request", exact: true })
    .click();
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  await panel.evaluate((e) => e.navigate("tunnels"));
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  return counts;
}
async function prepare(panel) {
  await panel
    .locator('[data-table="tunnels"] tbody tr')
    .filter({ has: panel.page().locator("td.col-tunnel", { hasText: /^DE$/ }) })
    .getByRole("button", { name: "Reinitialize tunnel", exact: true })
    .click();
  // Preparation deliberately performs a fresh device read before showing consent.
  await expect
    .poll(() => panel.evaluate((e) => e.busy), { timeout: 30000 })
    .toBe(false);
  const dialog = panel.locator("dialog");
  await expect(dialog).toContainText("Germany");
  await expect(dialog).toContainText("DE");
  await expect(dialog).toContainText("Connections may break");
  return dialog;
}
test.afterEach(async ({ page }) => {
  const panel = page.locator("deeper-smarttunnel-panel");
  if (!(await panel.count())) return;
  const ids = await panel.evaluate((e) => e.devices.map((d) => d.entry_id));
  const s = JSON.parse(readFileSync("/tmp/deeper-panel-session.json", "utf8"));
  for (const entry_id of ids)
    await page.request.post("/deeper-test-coordinator", {
      headers: { Authorization: `Bearer ${s.access_token}` },
      data: { entry_id, state: "reinit_reset" },
    });
});
for (const lang of ["en", "ru"])
  test(`Firmware gate is locked by default (${lang})`, async ({ page }) => {
    const { panel } = await open(page);
    await nativeLanguage(page, panel, lang);
    await panel.evaluate((e) => e.navigate("tunnels"));
    await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
    await expect(panel.locator("[data-reinitialize]")).toContainText(
      lang === "en" ? "Firmware contract" : "Контракт прошивки",
    );
    await expect(panel.locator('[data-table="tunnels"]')).toBeVisible();
    await expect(
      panel.locator('[data-table="tunnels"]').getByRole("button", {
        name:
          lang === "en"
            ? "Reinitialize tunnel"
            : "Переинициализировать туннель",
        exact: true,
      }),
    ).toHaveCount(0);
    mkdirSync("test-results/screenshots", { recursive: true });
    await panel.screenshot({
      path: `test-results/screenshots/reinitialize-locked-${lang}.png`,
    });
  });
for (const outcome of ["acknowledged", "failed"])
  test(`Explicit confirmation sends one request and displays ${outcome} without health claims`, async ({
    page,
  }) => {
    const { panel, session } = await open(page);
    const before = await ready(page, panel, session, outcome);
    const dialog = await prepare(panel);
    await expect(
      dialog.getByRole("button", { name: "Send one request", exact: true }),
    ).toBeDisabled();
    // Backend cache polling leaves the same explicit unchecked confirmation open.
    await panel.evaluate((e) => e.pollCache());
    await expect(dialog).toBeVisible();
    await dialog.getByRole("checkbox").check();
    await panel.evaluate((e) => e.pollCache());
    await expect(dialog.getByRole("checkbox")).toBeChecked();
    await dialog
      .getByRole("button", { name: "Send one request", exact: true })
      .click();
    await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
    await expect(panel.locator("[data-reinitialize]")).toContainText(
      outcome === "acknowledged"
        ? "Device acknowledged"
        : "Device reported rejection",
    );
    await expect(panel.locator("[data-reinitialize]")).toContainText(
      "Actual tunnel data re-read",
    );
    expect(
      await panel.evaluate((e) => e.data.reinitialize.records.at(-1).state),
    ).toBe(outcome);
    const state = await fixture(page, panel, session, "restore");
    expect(state.mutation_calls - before.mutation_calls).toBe(1);
    await expect(
      panel
        .locator('[data-table="tunnels"]')
        .getByRole("button", { name: "Reinitialize tunnel", exact: true }),
    ).toHaveCount(0);
    mkdirSync("test-results/screenshots", { recursive: true });
    await panel.screenshot({
      path: `test-results/screenshots/reinitialize-${outcome}.png`,
    });
  });
test("Unknown request blocks repeat and explicit review preserves unknown status", async ({
  page,
}) => {
  const { panel, session } = await open(page);
  const before = await ready(page, panel, session, "timeout");
  const dialog = await prepare(panel);
  await dialog.getByRole("checkbox").check();
  await dialog
    .getByRole("button", { name: "Send one request", exact: true })
    .click();
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  await expect(panel.locator("[data-reinitialize]")).toContainText(
    "Outcome unknown",
  );
  const state = await fixture(page, panel, session, "restore");
  expect(state.mutation_calls - before.mutation_calls).toBe(1);
  await panel
    .getByRole("button", { name: "Review unknown outcome", exact: true })
    .click();
  const review = panel.locator("dialog");
  await expect(review).toContainText("does not replay");
  await review.getByRole("checkbox").check();
  await review
    .getByRole("button", { name: "Send one request", exact: true })
    .click();
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  await expect(panel.locator("[data-reinitialize]")).toContainText(
    "Unknown outcome explicitly reviewed",
  );
  expect(
    await panel.evaluate((e) => e.data.reinitialize.records.at(-1).state),
  ).toBe("unknown");
  const after = await fixture(page, panel, session, "restore");
  expect(after.mutation_calls - before.mutation_calls).toBe(1);
});
for (const change of ["entry", "reconnect"])
  test(`Confirmation is invalidated after ${change}, never dispatched`, async ({
    page,
  }) => {
    const { panel, session } = await open(page);
    const before = await ready(page, panel, session, "acknowledged");
    const dialog = await prepare(panel);
    await dialog.getByRole("checkbox").check();
    if (change === "entry") {
      await panel.evaluate((e) => {
        e.invalidate();
        e.entry = e.devices.find((d) => d.entry_id !== e.entry).entry_id;
        e.navigate("tunnels");
      });
      await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
    } else {
      await panel.evaluate((e) => {
        e.reconnected = false;
        const connection = e.connection;
        const ready = () => {
          e.reconnected = true;
          connection.removeEventListener("ready", ready);
        };
        connection.addEventListener("ready", ready);
        connection.socket.close();
      });
      await expect
        .poll(() => panel.evaluate((e) => e.reconnected), { timeout: 30000 })
        .toBe(true);
    }
    await expect(dialog).toContainText("connection changed");
    await expect(
      dialog.getByRole("button", { name: "Send one request", exact: true }),
    ).toBeDisabled();
    await dialog.getByRole("button", { name: "Cancel", exact: true }).click();
    const after = await fixture(page, panel, session, "restore");
    expect(after.mutation_calls - before.mutation_calls).toBe(0);
  });
