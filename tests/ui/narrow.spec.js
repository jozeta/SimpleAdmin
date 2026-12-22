// The phone layout's frame: toasts clear the bottom tab bar, and the bar shows when it scrolls further.
import { test, expect, login } from "./fixtures.js";

test.use({ viewport: { width: 375, height: 740 } });

test.describe("read-only mode", () => {
  test.use({ serverSettings: { READ_ONLY: true } });

  test("a toast sits above the bottom tab bar", async ({ page, server }) => {
    await login(page, server);
    await page.locator(".sa-tabbar").getByRole("link", { name: "Files" }).click();
    await expect(page.getByRole("heading", { name: "Files", level: 1 })).toBeVisible();
    await page.getByRole("button", { name: "New folder" }).click({ force: true });
    const toast = page.locator(".lg-toast").filter({ hasText: "Read-only mode" });
    await expect(toast).toBeVisible();
    const bar = await page.locator(".sa-tabbar").boundingBox();
    // the toast's layout box (no slide-in transform): offsetTop within the fixed toaster
    const bottom = await toast.evaluate((el) => {
      const host = el.offsetParent.getBoundingClientRect();
      return host.top + el.offsetTop + el.offsetHeight;
    });
    expect(bottom).toBeLessThanOrEqual(bar.y + 0.5);
  });
});

test("the tab bar fades at the edge it can still scroll to", async ({ page, server }) => {
  await login(page, server);
  const bar = page.locator(".sa-tabbar");
  await expect(bar).toBeVisible();
  const can = await bar.evaluate((el) => el.scrollWidth > el.clientWidth + 1);
  test.skip(!can, "all sections fit");
  await expect(bar).toHaveAttribute("data-more", "end");
  const fade = () => bar.evaluate((el) => getComputedStyle(el, "::after").display !== "none" && getComputedStyle(el, "::after").content !== "none");
  expect(await fade()).toBe(true);
  await bar.evaluate((el) => { el.scrollLeft = el.scrollWidth; });
  await expect(bar).toHaveAttribute("data-more", "start");
  expect(await fade()).toBe(false);
  expect(await bar.evaluate((el) => getComputedStyle(el, "::before").display !== "none" && getComputedStyle(el, "::before").content !== "none")).toBe(true);
});
