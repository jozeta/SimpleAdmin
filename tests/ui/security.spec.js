// Browser tests for the Security section. Most stub /api/security with page.route; the first runs
// the real checks on this machine.
import { test, expect, login } from "./fixtures.js";

const SAMPLE = {
  checked_at: Date.UTC(2026, 11, 20, 17, 5, 9) / 1000,
  checks: [
    { id: "https", title: "HTTPS", state: "ok", detail: "Traffic to SimpleAdmin is encrypted.", how: "" },
    { id: "password", title: "Password", state: "ok", detail: "Signing in needs a password.", how: "" },
    { id: "firewall", title: "Firewall", state: "unknown", detail: "ufw's state can only be read as root.", how: "Run SimpleAdmin as root to check." },
    { id: "disk_encryption", title: "FileVault", state: "attention", detail: "<img src=x onerror=alert(1)>", how: "System Settings → Privacy & Security → FileVault." },
  ],
};

async function open(page, server) {
  await login(page, server);
  await page.locator(".sa-sidebar").getByRole("link", { name: "Security" }).click();
  await expect(page.getByRole("heading", { name: "Security", level: 1 })).toBeVisible();
}

test("the real checks load with a state word on every card", async ({ page, server, cspErrors }) => {
  await open(page, server);
  const items = page.locator(".sa-sec-item");
  await expect(items.first()).toBeVisible({ timeout: 10_000 });
  expect(await items.count()).toBeGreaterThanOrEqual(5);
  for (const id of ["https", "password", "network", "firewall", "disk_encryption"]) {
    await expect(page.locator(`[data-check="${id}"]`)).toHaveCount(1);
  }
  for (const badge of await items.locator(".lg-badge").allTextContents()) {
    expect(["OK", "Needs attention", "Can't tell"]).toContain(badge.trim());
  }
  await expect(page.locator(".sa-sec-summary")).toContainText(/\d+ OK/);
  expect(cspErrors).toEqual([]);
});

test("attention first, text stays text, 24-hour time", async ({ page, server }) => {
  await page.route("**/api/security", (route) => route.fulfill({ json: SAMPLE }));
  await open(page, server);
  const ids = await page.locator(".sa-sec-item").evaluateAll((els) => els.map((e) => e.dataset.check));
  expect(ids).toEqual(["disk_encryption", "firewall", "https", "password"]);
  const fv = page.locator('[data-check="disk_encryption"]');
  await expect(fv.locator(".sa-sec-detail")).toHaveText("<img src=x onerror=alert(1)>");
  await expect(fv.locator("img")).toHaveCount(0);
  await expect(fv.getByText("Needs attention")).toBeVisible();
  await expect(fv.locator(".sa-sec-how")).toHaveText("System Settings → Privacy & Security → FileVault.");
  await expect(page.locator('[data-check="https"] .sa-sec-how')).toHaveCount(0);
  await expect(page.locator(".sa-sec-summary")).toHaveText(/^1 needs attention · 2 OK · 1 can't tell · Checked \d{2}:\d{2}:\d{2}$/);
});

test("an error offers Try again, which recovers", async ({ page, server }) => {
  let fail = true;
  await page.route("**/api/security", (route) => (fail
    ? route.fulfill({ status: 500, json: { error: "internal", message: "Something broke." } })
    : route.fulfill({ json: SAMPLE })));
  await open(page, server);
  await expect(page.getByText("Couldn't run the checks")).toBeVisible();
  fail = false;
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.locator(".sa-sec-item")).toHaveCount(4);
});

test("where it isn't available the section shows only the server's sentence", async ({ page, server }) => {
  await page.route("**/api/security", (route) => route.fulfill({ status: 501, json: { error: "not_supported", message: "Not available on Windows yet." } }));
  await open(page, server);
  await expect(page.locator(".sa-security-page")).toHaveText("SecurityNot available on Windows yet.");
  await expect(page.locator(".sa-security-page").getByRole("button")).toHaveCount(0);
});

test("Check again asks the server again", async ({ page, server }) => {
  let calls = 0;
  await page.route("**/api/security", (route) => { calls += 1; return route.fulfill({ json: SAMPLE }); });
  await open(page, server);
  await expect(page.locator(".sa-sec-item")).toHaveCount(4);
  await page.getByRole("button", { name: "Check again" }).click();
  await expect.poll(() => calls).toBe(2);
  await expect(page.locator(".sa-sec-item")).toHaveCount(4);
});

test("no sideways scrolling on a phone", async ({ page, server }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await page.route("**/api/security", (route) => route.fulfill({ json: SAMPLE }));
  await login(page, server);
  await page.locator(".sa-tab[data-section=\"security\"]").click();
  await expect(page.locator(".sa-sec-item")).toHaveCount(4);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});

test.describe("turned off", () => {
  test.use({ serverSettings: { FEATURES: { security: false } } });
  test("the section isn't listed", async ({ page, server }) => {
    await login(page, server);
    await expect(page.locator(".sa-sidebar").getByRole("link", { name: "Users" })).toBeVisible();
    await expect(page.locator(".sa-sidebar").getByRole("link", { name: "Security" })).toHaveCount(0);
  });
});

test("every icon on the page has an image", async ({ page, server }) => {
  await page.route("**/api/security", (route) => route.fulfill({ json: SAMPLE }));
  await open(page, server);
  await expect(page.locator(".sa-sec-item")).toHaveCount(4);
  const missing = await page.locator(".sa-security-page .sa-i").evaluateAll((els) =>
    els.filter((e) => !getComputedStyle(e).getPropertyValue("--sa-icon").trim()).map((e) => e.className));
  expect(missing).toEqual([]);
});

test("the Updates item: a first look asks for a check and follows it to the end", async ({ page, server }) => {
  const item = { id: "updates", title: "Updates", how: "", state: "unknown" };
  let checked = false;
  let checks = 0;
  await page.route(/\/api\/security(\?.*)?$/, (route) => route.fulfill({ json: {
    checked_at: 1700000000,
    checks: [checked
      ? { ...item, state: "attention", detail: "3 updates are waiting (1 for security).", how: "See them, and install them, on the Updates page." }
      : { ...item, detail: checks ? "Checking for updates… this can take a minute." : "Updates haven't been checked yet." }],
    updates: { checking: checks > 0 && !checked, checked_at: checked ? 1700000000 : null },
  } }));
  await page.route("**/api/updates/check", (route) => {
    checks += 1;
    setTimeout(() => { checked = true; }, 500);
    return route.fulfill({ status: 202, json: { checking: true, checked_at: null, elevated: false, sources: [], restart_needed: false } });
  });
  await open(page, server);
  const card = page.locator('[data-check="updates"]');
  await expect(card.getByText("3 updates are waiting (1 for security).")).toBeVisible({ timeout: 15_000 });
  await expect(card.getByText("Needs attention")).toBeVisible();
  expect(checks).toBe(1);
  await page.getByRole("button", { name: "Check again" }).click();
  await expect.poll(() => checks).toBe(2);
});
