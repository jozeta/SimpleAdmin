// The Sessions dialog in the sidebar footer: every signed-in browser, this one marked, and signing
// out one or all others after a confirmation.
import { test, expect, login } from "./fixtures.js";

async function openSessions(page) {
  await page.getByRole("button", { name: "Sessions" }).click();
  const dialog = page.getByRole("dialog", { name: "Sessions" });
  await expect(dialog).toBeVisible();
  return dialog;
}

test("only this browser: marked, and nothing to sign out", async ({ page, server, cspErrors }) => {
  await login(page, server);
  const dialog = await openSessions(page);
  await expect(dialog.getByText("This browser", { exact: true })).toBeVisible();
  await expect(dialog.getByText("No other browser is signed in")).toBeVisible();
  await expect(dialog.getByRole("button", { name: /^Sign out/ })).toHaveCount(0);
  await expect(dialog.getByText(/signed in \d\d:\d\d · last active \d\d:\d\d/)).toBeVisible();
  await dialog.getByRole("button", { name: "Close" }).click();
  await expect(dialog).toHaveCount(0);
  expect(cspErrors).toEqual([]);
});

test("sign out another browser after a confirmation", async ({ page, server, browser }) => {
  const other = await browser.newContext({ ignoreHTTPSErrors: true });
  const otherPage = await other.newPage();
  await login(otherPage, server);
  await login(page, server);
  const dialog = await openSessions(page);
  const end = dialog.getByRole("button", { name: /^Sign out .+ at / });
  await expect(end).toHaveCount(1);
  await end.click();
  const confirm = page.getByRole("dialog").filter({ hasText: "is signed out at once" });
  await confirm.getByRole("button", { name: "Cancel" }).click();
  await expect(end).toHaveCount(1);
  await end.click();
  await page.getByRole("dialog").filter({ hasText: "is signed out at once" }).getByRole("button", { name: "Sign out" }).click();
  await expect(dialog.getByText("No other browser is signed in")).toBeVisible();
  // The other browser goes back to the login form by itself (its stats stream closes).
  await expect(otherPage.getByText("Your session ended. Log in again to continue.")).toBeVisible();
  await other.close();
});

test("sign out all others", async ({ page, server, browser }) => {
  const contexts = [];
  for (let i = 0; i < 2; i++) {
    const ctx = await browser.newContext({ ignoreHTTPSErrors: true });
    contexts.push(ctx);
    await login(await ctx.newPage(), server);
  }
  await login(page, server);
  const dialog = await openSessions(page);
  await expect(dialog.getByRole("listitem")).toHaveCount(3);
  await dialog.getByRole("button", { name: "Sign out all others" }).click();
  await page.getByRole("dialog").filter({ hasText: "Every browser but this one" }).getByRole("button", { name: "Sign out all others" }).click();
  await expect(page.getByText("2 other browsers signed out")).toBeVisible();
  await expect(dialog.getByRole("listitem")).toHaveCount(1);
  await expect(dialog).not.toContainText("null");
  for (const ctx of contexts) await ctx.close();
});

test("a phone: the dialog fits and its buttons are touch-sized", async ({ page, server, browser }) => {
  const other = await browser.newContext({ ignoreHTTPSErrors: true });
  await login(await other.newPage(), server);
  await page.setViewportSize({ width: 375, height: 740 });
  await login(page, server);
  const dialog = await openSessions(page);
  const end = dialog.getByRole("button", { name: /^Sign out .+ at / });
  await expect(end).toBeVisible();
  // polled: the dialog grows into place when it opens
  await expect.poll(async () => (await end.boundingBox()).height).toBeGreaterThanOrEqual(44);
  const width = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(width).toBeLessThanOrEqual(375);
  await other.close();
});
