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
  for (const action of ["inspect", "inspect_preview"])
    for (const field of [
      "inspectorText",
      "inspectorCategory",
      "inspectorTunnel",
      "entry",
      "epoch",
    ]) {
      const result = await panel.evaluate(
        async (e, { field, action }) => {
          const original = e._hass.callWS.bind(e._hass);
          const before = e[field];
          let release;
          const delayed = new Promise((resolve) => (release = resolve));
          e._hass = {
            ...e._hass,
            callWS: async (msg) => {
              if (msg.action === action) await delayed;
              return { rows: [], errors: [] };
            },
          };
          const request = e.request(action, { resources: "new.example" }).then(
            () => "accepted",
            (err) => (err.stale ? "stale" : "error"),
          );
          e[field] =
            field === "epoch" ? before + 1 : String(before) + "changed";
          release();
          const result = await request;
          e[field] = before;
          e._hass = { ...e._hass, callWS: original };
          return result;
        },
        { field, action },
      );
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

test("P0 one authoritative target, diagnostic export and stable mounted controls", async ({
  page,
}) => {
  const { panel } = await open(page);
  await panel.evaluate((e) => e.navigate("inspector"));
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  await panel
    .locator('[data-focus="inspector-text"]')
    .fill("new-target.example");
  const target = panel
    .locator("main select")
    .filter({ has: page.locator('option[value="US"]') })
    .last();
  await target.selectOption("US");
  await expect(panel.locator("[data-target-tuple]")).toContainText(
    "AMN / US / US",
  );
  await expect(
    panel.locator(
      'input[data-focus="inspectorRegion"], input[data-focus="inspectorCountry"]',
    ),
  ).toHaveCount(0);
  await panel
    .getByRole("button", {
      name: "Calculate scoped Merge Preview",
      exact: true,
    })
    .click();
  await expect
    .poll(() => panel.evaluate((e) => e.inspectorPreview?.additions?.length))
    .toBe(1);
  const report = await panel.evaluate((e) => e.inspectorPreview);
  expect(report.additions[0]).toEqual({
    domain: "new-target.example",
    region: "AMN",
    country: "US",
    tunnel: "US",
  });
  expect(report.export_capabilities.import_ready).toBe(false);
  expect(report.export_capabilities.native_lossless).toBe(false);
  expect(report.provenance.source).toBe("coordinator_cache");
  const downloadEvent = page.waitForEvent("download");
  await panel
    .getByRole("button", { name: "Download difference report", exact: true })
    .click();
  const downloaded = JSON.parse(
    readFileSync(await (await downloadEvent).path(), "utf8"),
  );
  expect(downloaded.export_capabilities.import_ready).toBe(false);
  expect(downloaded.target_metadata).toEqual(report.target_metadata);

  await expect(panel.locator("main")).toContainText(
    "Native AtomOS import is blocked",
  );
  await target.evaluate((e) => (e.p0ControlIdentity = "kept"));
  for (let i = 0; i < 3; i++) {
    await panel.evaluate(async (e) => {
      await e.pollCache();
    });
    expect(await target.evaluate((e) => e.p0ControlIdentity)).toBe("kept");
  }
  await page.screenshot({
    path: "test-results/screenshots/p0-target-metadata.png",
    fullPage: true,
  });
  await nativeLanguage(page, panel, "ru");
  await panel.evaluate((e) => e.navigate("inspector"));
  await expect(panel.locator("main")).toContainText(
    "Импорт в AtomOS заблокирован",
  );
});

test("P0 stale metadata disables proposal and backend independently rejects forged targets", async ({
  page,
}) => {
  const { panel } = await open(page);
  await panel.evaluate((e) => e.navigate("inspector"));
  await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
  await panel
    .locator('[data-focus="inspector-text"]')
    .fill("new-target.example");
  const forged = await panel.evaluate(async (e) => {
    try {
      await e._hass.callWS({
        type: "deeper_smarttunnel/panel",
        action: "inspect_preview",
        entry_id: e.entry,
        resources: "new-target.example",
        category: "smart_domain",
        tunnel: "US",
        country: "LV",
      });
      return "accepted";
    } catch (err) {
      return err.code;
    }
  });
  expect(forged).toBe("target_metadata_inconsistent");
  await panel.evaluate((e) => {
    e.inspectorTunnel = "US";
    e.data = {
      ...e.data,
      merge_targets: e.data.merge_targets.map((t) => ({
        ...t,
        available: false,
        error: "target_metadata_stale",
      })),
    };
    e.render();
  });
  await expect(
    panel.getByRole("button", {
      name: "Calculate scoped Merge Preview",
      exact: true,
    }),
  ).toBeDisabled();
  await expect(panel.locator("main")).toContainText(
    "Fresh, complete tunnel metadata is required",
  );
  await panel.evaluate(async (e) => {
    await e.pollCache();
  });
  await expect(
    panel.getByRole("button", {
      name: "Calculate scoped Merge Preview",
      exact: true,
    }),
  ).toBeEnabled();
});

for (const reason of ["context", "expiry", "transport", "cache_error"]) {
  test(`P0 stale Preview UI and downloaded JSON agree: ${reason}`, async ({
    page,
  }) => {
    const { panel } = await open(page);
    await panel.evaluate((e) => e.navigate("inspector"));
    await expect.poll(() => panel.evaluate((e) => e.busy)).toBe(false);
    await panel
      .locator('[data-focus="inspector-text"]')
      .fill("stale-preview.example");
    await panel.evaluate((e) => {
      e.inspectorTunnel = "US";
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
    // Export has to check time/context at click, even without a render tick.
    const downloadEvent = page.waitForEvent("download");
    const state = await panel.evaluate((e, reason) => {
      e.reviewSnapshot = e.data;
      if (reason === "context")
        e.data = { ...e.data, proposal_context: "different-typed-snapshot" };
      if (reason === "expiry")
        e.inspectorPreview.target_metadata.observed_at = new Date(
          Date.now() - 301000,
        ).toISOString();
      if (reason === "transport") e.haConnected = false;
      if (reason === "cache_error") e.cacheError = "inspector_stale";
      const expected = {
        context: "proposal_context_changed",
        expiry: "target_metadata_expired",
        transport: "ha_transport_unavailable",
        cache_error: "cached_inventory_error",
      }[reason];
      // Same JS turn: no timer/WS reply can repair the injected stale state
      // between the click-time check and serialization. Polling stays enabled.
      e.shadowRoot.querySelector('[data-action="report"]').click();
      e.render();
      return {
        expected,
        staleNotice: e.shadowRoot.querySelector("[data-preview-stale]")
          ?.textContent,
      };
    }, reason);
    const report = JSON.parse(
      readFileSync(await (await downloadEvent).path(), "utf8"),
    );
    expect(report.stale).toBe(true);
    expect(report.freshness.stale).toBe(true);
    expect(report.freshness.reasons).toContain(state.expected);
    if (reason === "cache_error")
      expect(report.freshness.reasons).not.toContain(
        "ha_transport_unavailable",
      );
    expect(report.freshness.scope).toBe("cached_inventory_and_local_clock");
    expect(report.export_capabilities.import_ready).toBe(false);
    expect(report.additions[0].domain).toBe("stale-preview.example");
    expect(state.staleNotice).toContain("Stale data");
    // An unchanged observed refresh is not itself a content change.
    const recovered = await panel.evaluate((e) => {
      e.data = e.reviewSnapshot;
      e.haConnected = true;
      e.cacheError = "";
      e.data = { ...e.data, last_success: new Date().toISOString() };
      e.render();
      return e.diagnosticReport(e.inspectorPreview);
    });
    expect(recovered.stale).toBe(reason === "expiry");
    if (reason === "expiry") {
      expect(recovered.freshness.reasons).toEqual(["target_metadata_expired"]);
      // A newer cache timestamp must not renew old evidence. Explicitly
      // recalculate against the current cache; no device read is added.
      await panel
        .getByRole("button", {
          name: "Calculate scoped Merge Preview",
          exact: true,
        })
        .click();
      await expect
        .poll(() =>
          panel.evaluate(
            (e) => e.inspectorPreviewFreshness(e.inspectorPreview).stale,
          ),
        )
        .toBe(false);
    } else {
      expect(recovered.freshness.reasons).toEqual([]);
    }
    await expect(panel.locator("[data-preview-stale]")).toHaveCount(0);
  });
}
