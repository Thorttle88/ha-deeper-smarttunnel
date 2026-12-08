import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests/frontend",
  workers: 1,
  timeout: 60000,
  use: {
    headless: true,
    baseURL: "http://127.0.0.1:3000",
    viewport: { width: 1440, height: 1000 },
    launchOptions: process.env.CHROMIUM_PATH
      ? { executablePath: process.env.CHROMIUM_PATH }
      : {},
    screenshot: "only-on-failure",
  },
  webServer: {
    command: `${process.env.HA_PYTHON || ".venv-ha2026.12/bin/python"} scripts/panel_demo.py --records ${process.env.DEEPER_TEST_RECORDS || 10000}`,
    url: "http://127.0.0.1:3000/deeper-test-ready",
    reuseExistingServer: !process.env.CI,
    timeout: 120000,
  },
});
