// Browser tests for the web app, run against the built Python server (dist/simpleadmin.py).
// Each test starts its own server through tests/contract/harness.py (see tests/ui/fixtures.js).
import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "tests/ui",
  testMatch: "**/*.spec.js",
  timeout: 60_000,
  expect: { timeout: 5_000 },
  fullyParallel: true,
  workers: process.env.CI ? 2 : 4,
  reporter: process.env.CI ? "line" : "list",
  use: {
    ...devices["Desktop Chrome"],
    ignoreHTTPSErrors: true,   // the server's certificate is self-signed
    trace: "retain-on-failure",
  },
});
