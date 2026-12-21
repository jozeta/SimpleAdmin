import { test, expect, login } from "./fixtures.js";

test("login with wrong password shows error text", async ({ page, server }) => {
  await page.goto(server.base_url + "/");
  await page.getByLabel("Password").fill("not-the-password");
  await page.getByRole("button", { name: "Log in" }).click();
  const alert = page.getByRole("alert");
  await expect(alert).toContainText("Wrong password");
  await expect(page.getByLabel("Password")).toBeFocused();
  await expect(page.getByLabel("Password")).toHaveValue("");
  await expect(page.getByRole("heading", { name: "Dashboard" })).toHaveCount(0);
});

test("no console CSP violations", async ({ page, server, cspErrors }) => {
  await login(page, server);
  // Wait for a chart that has drawn data (two frames make a line), not an empty one.
  await expect(page.locator(".sa-chart:not([data-lg-empty]) path.lg-chart-line").first()).toBeAttached({ timeout: 6000 });
  await page.getByRole("link", { name: "Files" }).first().click();
  await expect(page.getByRole("heading", { name: "Files", level: 1 })).toBeVisible();
  await page.getByRole("link", { name: "Processes" }).first().click();
  await expect(page.locator(".sa-proc").first()).toBeVisible();
  await page.getByRole("link", { name: "Terminal" }).first().click();
  await expect(page.locator(".sa-term-status")).toHaveText(/^Connected/, { timeout: 10000 });
  await page.getByRole("link", { name: "Services" }).first().click();
  await expect(page.getByRole("heading", { name: "Services", level: 1 })).toBeVisible();
  await page.getByRole("link", { name: "Logs" }).first().click();
  await expect(page.getByRole("heading", { name: "Logs", level: 1 })).toBeVisible();
  await page.getByRole("link", { name: "Updates" }).first().click();
  await expect(page.getByText("No update tool found")).toBeVisible();  // the fixture's stand-in check
  await page.getByRole("link", { name: "Power" }).first().click();
  await expect(page.getByRole("button", { name: "Restart…" })).toBeVisible();
  await page.getByRole("link", { name: "Dashboard" }).first().click();
  await page.waitForTimeout(2500);
  expect(cspErrors).toEqual([]);
});

test("no horizontal scroll at 375 px", async ({ page, server }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto(server.base_url + "/");
  await expect(page.getByLabel("Password")).toBeVisible();
  const noScroll = () => page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth);
  expect(await noScroll()).toBe(true);
  await login(page, server);
  await expect(page.locator(".sa-tile").first()).toBeVisible();
  await page.waitForTimeout(2500);
  expect(await noScroll()).toBe(true);
  // The bottom bar replaces the sidebar on phones.
  await expect(page.locator(".sa-tabbar")).toBeVisible();
  await expect(page.locator(".sa-sidebar")).toBeHidden();
});

test("bottom bar reaches all 10 sections at 375 px", async ({ page, server }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await login(page, server);
  const tabs = page.locator(".sa-tabbar a");
  await expect(tabs).toHaveCount(10);
  for (let i = 0; i < 10; i++) {
    const tab = tabs.nth(i);
    await tab.scrollIntoViewIfNeeded();   // ten 44 px buttons need 440 px: the bar scrolls inside itself
    await expect(tab).toBeVisible();
    await expect(tab).toHaveAttribute("aria-label", /\w/);
    const box = await tab.boundingBox();
    expect(box.x).toBeGreaterThanOrEqual(0);
    expect(box.x + box.width).toBeLessThanOrEqual(375);
    expect(box.width).toBeGreaterThanOrEqual(44);
    expect(box.height).toBeGreaterThanOrEqual(44);
  }
  const bar = page.locator(".sa-tabbar");
  // The bar may scroll inside itself, but never the page.
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);
  await expect(bar).toBeVisible();
  // Only the active section shows its text label.
  const labels = page.locator(".sa-tabbar .sa-nav-label");
  await expect(labels.filter({ visible: true })).toHaveCount(1);
  await expect(page.locator('.sa-tabbar a[aria-current="page"] .sa-nav-label')).toBeVisible();
  await page.getByRole("link", { name: "Services" }).last().click();
  await expect(page.locator('.sa-tabbar a[aria-current="page"]')).toHaveAttribute("aria-label", "Services");
  await expect(labels.filter({ visible: true })).toHaveCount(1);
});

test.describe("on a touch screen", () => {
  test.use({ isMobile: true, hasTouch: true, viewport: { width: 1024, height: 768 } });

  test("fields are 16 px (so iPhones don't zoom in) and the menu links are 44 px high", async ({ page, server }) => {
    await page.goto(server.base_url + "/");
    const size = (loc) => loc.evaluate((el) => parseFloat(getComputedStyle(el).fontSize));
    expect(await size(page.getByLabel("Password"))).toBeGreaterThanOrEqual(16);
    await login(page, server);
    await page.locator(".sa-sidebar").getByRole("link", { name: "Logs" }).click();
    expect(await size(page.getByRole("searchbox").first())).toBeGreaterThanOrEqual(16);
    for (const box of await page.locator(".sa-sidebar .sa-nav-link").evaluateAll((els) => els.map((e) => e.getBoundingClientRect().height))) {
      expect(box).toBeGreaterThanOrEqual(43.9);
    }
  });
});
