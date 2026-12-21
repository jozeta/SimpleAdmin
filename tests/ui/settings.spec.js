// Browser tests for settings from the config block that change what the page does.
import { test, expect, login } from "./fixtures.js";

test.describe("PROCESSES_REFRESH_SECONDS", () => {
  test.use({ serverSettings: { PROCESSES_REFRESH_SECONDS: 1 } });
  test("the Processes list refreshes as often as the setting says", async ({ page, server }) => {
    let autos = 0;
    page.on("request", (r) => { if (r.url().includes("/api/processes?auto=1")) autos += 1; });
    await login(page, server);
    await page.getByRole("link", { name: "Processes" }).first().click();
    await expect(page.locator(".sa-proc").first()).toBeVisible();
    await page.waitForTimeout(3500);
    expect(autos).toBeGreaterThanOrEqual(2);  // at the default 3 s it would be one
  });
});

test.describe("SESSION_TIMEOUT_MINUTES", () => {
  test.use({ serverSettings: { SESSION_TIMEOUT_MINUTES: 0.05 } });  // 3 s
  test("a browser left alone is logged out and asked to log in again", async ({ page, server }) => {
    await login(page, server);
    await expect(page.getByLabel("Password")).toBeVisible({ timeout: 15000 });
    await expect(page.getByText("Your session ended. Log in again to continue.")).toBeVisible();
  });
});

test.describe("FEATURES", () => {
  test.use({ serverSettings: { FEATURES: { terminal: false, services: false } } });
  test("a section switched off is not in the menu", async ({ page, server }) => {
    await login(page, server);
    await expect(page.getByRole("link", { name: "Processes" }).first()).toBeVisible();
    await expect(page.getByRole("link", { name: "Terminal" })).toHaveCount(0);
    await expect(page.getByRole("link", { name: "Services" })).toHaveCount(0);
  });
});
