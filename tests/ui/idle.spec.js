import { test, expect, login } from "./fixtures.js";

// 2.1 minutes = 126 s: the countdown (shown at 120 s or less) appears about 6 s after the last request.
test.use({ serverSettings: { IDLE_TIMEOUT_MINUTES: 2.1 } });

test("idle countdown appears at 120 s and Keep running resets it", async ({ page, server }) => {
  await login(page, server);
  const toast = page.locator(".sa-idle-toast");
  await expect(toast).toBeVisible({ timeout: 15_000 });
  await expect(toast).toContainText(/SimpleAdmin stops in (1:\d\d|2:00)/);
  const keepalive = page.waitForRequest((r) => r.url().endsWith("/api/keepalive") && r.method() === "POST");
  await toast.getByRole("button", { name: "Keep running" }).click();
  const req = await keepalive;
  expect(req.headers()["x-simpleadmin"]).toBe("1");
  expect((await req.response()).status()).toBe(204);
  await expect(toast).toBeHidden({ timeout: 3000 });
  // The server's timer was reset too: frames now report about 126 s again, so it stays hidden.
  await page.waitForTimeout(4000);
  await expect(toast).toBeHidden();
});

test("a 401 on Keep running goes back to login", async ({ page, server }) => {
  await login(page, server);
  const toast = page.locator(".sa-idle-toast");
  await expect(toast).toBeVisible({ timeout: 15_000 });
  await page.route("**/api/keepalive", (route) => route.fulfill({
    status: 401, contentType: "application/json", body: JSON.stringify({ error: "not_logged_in", message: "Log in first." }),
  }));
  await toast.getByRole("button", { name: "Keep running" }).click();
  await expect(page.getByLabel("Password")).toBeVisible();
  await expect(page.getByText("Your session ended")).toBeVisible();
  await expect(toast).toHaveCount(0);
});
