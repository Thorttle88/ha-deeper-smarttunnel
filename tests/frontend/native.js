// Use the actual native HA language preference, not a transient replacement of
// panel.hass which the host legitimately overwrites on state updates.
import { expect } from "@playwright/test";
export async function nativeLanguage(page, panel, language) {
  const previous = await page.evaluate(() =>
    localStorage.getItem("selectedLanguage"),
  );
  if (previous === JSON.stringify(language)) return;
  await page.evaluate(
    (lang) => localStorage.setItem("selectedLanguage", JSON.stringify(lang)),
    language,
  );
  await page.reload();
  await panel.waitFor();
  const confirm = page.getByRole("button", { name: /^(Confirm|Подтвердить)$/ });
  await confirm.waitFor({ state: "visible", timeout: 1000 }).catch(() => {});
  if (await confirm.isVisible()) await confirm.click();
  await expect
    .poll(() => panel.evaluate((e) => !!e.data && !e.busy))
    .toBe(true);
  await expect
    .poll(() => panel.evaluate((e) => e._hass.language))
    .toBe(language);
}
