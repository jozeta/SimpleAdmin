import { test, expect, login } from "./fixtures.js";

test("login with wrong password shows error text", async ({ page, server }) => {
  await page.goto(server.base_url + "/");
  await page.getByLabel("Password").fill("not-the-password");
  await page.getByRole("button", { name: "Log in" }).click();
  const alert = page.getByRole("alert");
  await expect(alert).toContainText("Wrong password");
  await expect(page.getByLabel("Password")).toBeFocused();
  await expect(page.getByRole("heading", { name: "Dashboard" })).toHaveCount(0);
});

test("no console CSP violations", async ({ page, server, cspErrors }) => {
  await login(page, server);
  await expect(page.locator(".sa-chart[data-lg-empty], .sa-chart svg path.lg-chart-line, .sa-chart circle.lg-chart-marker").first()).toBeAttached();
  await page.getByRole("link", { name: "Files" }).first().click();
  await expect(page.getByText("Coming in a later version")).toBeVisible();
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
