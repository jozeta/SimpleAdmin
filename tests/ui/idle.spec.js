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

test("the countdown takes the keyboard focus, and gives it back after Keep running", async ({ page, server }) => {
  await login(page, server);
  const files = page.locator(".sa-sidebar").getByRole("link", { name: "Files" });
  await files.focus();
  const button = page.locator(".sa-idle-toast").getByRole("button", { name: "Keep running" });
  await expect(button).toBeFocused({ timeout: 15_000 });
  await page.keyboard.press("Enter");
  await expect(page.locator(".sa-idle-toast")).toBeHidden({ timeout: 3000 });
  await expect(files).toBeFocused();
});

test("the countdown leaves the focus in a text field someone is typing in", async ({ page, server }) => {
  await login(page, server);
  await page.locator(".sa-sidebar").getByRole("link", { name: "Processes" }).click();
  const search = page.getByRole("searchbox", { name: "Search processes" });
  await search.focus();
  await expect(page.locator(".sa-idle-toast")).toBeVisible({ timeout: 15_000 });
  await expect(search).toBeFocused();
});

test("the focus comes back to the same control after a list was redrawn under the countdown", async ({ page, server }) => {
  await login(page, server);
  await page.locator(".sa-sidebar").getByRole("link", { name: "Processes" }).click();
  const sort = page.locator("th.sa-proc-pid").getByRole("button");
  await sort.focus();
  const button = page.locator(".sa-idle-toast").getByRole("button", { name: "Keep running" });
  await expect(button).toBeFocused({ timeout: 15_000 });
  // the list is redrawn every 3 s, which replaces the control that had the focus
  await page.waitForTimeout(3500);
  await page.keyboard.press("Enter");
  await expect(page.locator(".sa-idle-toast")).toBeHidden({ timeout: 3000 });
  await expect(sort).toBeFocused();
});

for (const width of [375, 1280]) {
  test(`at ${width} px a toast raised during the countdown sits above it, not over Keep running`, async ({ page, server }) => {
    await page.setViewportSize({ width, height: 800 });
    await login(page, server);
    const idle = page.locator(".sa-idle-toast");
    await expect(idle).toBeVisible({ timeout: 15_000 });
    await page.evaluate(() => LadaGlass.toast("Something happened", { type: "info", description: "A second line of text, so it is a tall toast.", duration: 0 }));
    const toast = page.locator(".lg-toaster .lg-toast").filter({ hasText: "Something happened" });
    await expect(toast).toBeVisible();
    // the layout boxes, once the entrance animations have finished
    const boxes = () => page.evaluate(() => {
      const t = [...document.querySelectorAll(".lg-toaster .lg-toast")].find((el) => el.textContent.includes("Something happened"));
      const host = t.offsetParent.getBoundingClientRect();
      const i = document.querySelector(".sa-idle-toast");
      return { toastBottom: host.top + t.offsetTop + t.offsetHeight, idleTop: window.innerHeight - parseFloat(getComputedStyle(i).bottom) - i.offsetHeight };
    });
    await expect.poll(async () => { const b = await boxes(); return b.toastBottom <= b.idleTop + 0.5; }).toBe(true);
    const keepalive = page.waitForRequest((r) => r.url().endsWith("/api/keepalive") && r.method() === "POST");
    await idle.getByRole("button", { name: "Keep running" }).click({ trial: true });   // nothing on top of it
    await idle.getByRole("button", { name: "Keep running" }).click();
    await keepalive;
    await expect(idle).toBeHidden({ timeout: 3000 });
  });
}
