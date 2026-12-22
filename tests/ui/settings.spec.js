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

test.describe("SESSION_TIMEOUT_MINUTES without the dashboard", () => {
  test.use({ serverSettings: { SESSION_TIMEOUT_MINUTES: 0.05, FEATURES: { dashboard: false } } });
  test("any request after the session ended goes back to the login form", async ({ page, server }) => {
    await page.goto(server.base_url + "/");
    await page.getByLabel("Password").fill(server.password);
    await page.getByRole("button", { name: "Log in" }).click();
    await page.getByRole("link", { name: "Processes" }).first().click();
    await expect(page.locator(".sa-proc").first()).toBeVisible();
    await page.waitForTimeout(4000);
    await expect(page.getByLabel("Password")).toBeVisible({ timeout: 10000 });
    await expect(page.getByText("Your session ended. Log in again to continue.")).toBeVisible();
  });
});

test.describe("the session countdown", () => {
  // 2.1 minutes = 126 s: the countdown (at 120 s or less) appears about 6 s after the last request.
  test.use({ serverSettings: { SESSION_TIMEOUT_MINUTES: 2.1, IDLE_TIMEOUT_MINUTES: 0 } });
  test("warns before this browser is logged out, and Stay logged in keeps it", async ({ page, server }) => {
    await login(page, server);
    const toast = page.locator(".sa-idle-toast");
    await expect(toast).toBeVisible({ timeout: 15_000 });
    await expect(toast).toContainText(/You'll be logged out in (1:\d\d|2:00)/);
    await toast.getByRole("button", { name: "Stay logged in" }).click();
    await expect(toast).toBeHidden({ timeout: 3000 });
    await page.waitForTimeout(4000);
    await expect(toast).toBeHidden();
    await expect(page.getByRole("heading", { name: "Dashboard", level: 1 })).toBeVisible();
  });
});
