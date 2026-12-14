import { nativeLanguage } from "./native.js";
import { test, expect } from "@playwright/test";
import { readFileSync, mkdirSync } from "node:fs";

test("Visual acceptance sweep: six sections, languages, themes and viewport sizes", async ({
  page,
}) => {
  test.setTimeout(180000);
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
  const confirm = page.getByRole("button", { name: "Confirm", exact: true });
  await confirm.waitFor({ state: "visible", timeout: 3000 }).catch(() => {});
  if (await confirm.isVisible()) {
    await confirm.click();
    await expect(
      page.getByText("Confirm new HTTP server configuration", { exact: true }),
    ).toBeHidden();
  }
  await expect
    .poll(() => panel.evaluate((e) => !!e.data && !e.busy))
    .toBe(true);
  await panel.evaluate(async (e) => {
    await e.request("backup");
  });
  const output = process.env.UI_VISUAL_OUTPUT || "test-results/visual";
  mkdirSync(output, { recursive: true });
  const configurations = [
    {
      name: "desktop-ru-light",
      width: 1440,
      height: 1000,
      lang: "ru",
      theme: "light",
    },
    {
      name: "wide-en-dark",
      width: 1920,
      height: 1080,
      lang: "en",
      theme: "dark",
    },
    {
      name: "mobile-ru-light",
      width: 390,
      height: 844,
      lang: "ru",
      theme: "light",
    },
    {
      name: "tablet-en-dark",
      width: 820,
      height: 1180,
      lang: "en",
      theme: "dark",
    },
  ];
  for (const c of configurations) {
    await page.setViewportSize({ width: c.width, height: c.height });
    await page.emulateMedia({ colorScheme: c.theme });
    await nativeLanguage(page, panel, c.lang);
    for (const view of [
      "overview",
      "routing",
      "tunnels",
      "import",
      "backups",
      "settings",
    ]) {
      await panel.evaluate(
        (e, { view, lang }) => {
          e.hass = { ...e._hass, language: lang };
          e.navigate(view);
        },
        { view, lang: c.lang },
      );
      await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
      if (view === "import")
        await panel.evaluate(async (e) => {
          e.csv = "preview.example,EUN,LV,LV";
          e.preview = await e.request("preview", { csv: e.csv, mode: "merge" });
          e.render();
        });
      await page.evaluate(() => document.fonts.ready);
      expect(
        await panel.evaluate(
          (e) =>
            e.shadowRoot.querySelector("main").scrollWidth <=
            e.shadowRoot.querySelector("main").clientWidth + 1,
        ),
      ).toBeTruthy();
      await page.screenshot({
        path: `${output}/${c.name}-${view}.png`,
        fullPage: true,
        animations: "disabled",
      });
    }
  }
});
