// Browser tests for the Updates section. Every answer is faked with page.route, so no package
// tool on this computer runs.
import { test, expect, login } from "./fixtures.js";

const upd = (over) => ({ current: "1.0", available: "1.1", restart: false, security: false, ...over });
const CHECKED = {
  checking: false, checked_at: 1700000000, elevated: false, restart_needed: false,
  sources: [
    { id: "softwareupdate", name: "macOS (Software Update)", note: null, error: null, updates: [
      upd({ id: "macOS 27.3-26C62", name: "macOS 27.3", current: null, available: "27.3", restart: true }),
    ] },
    { id: "brew", name: "Homebrew", note: null, error: null, updates: [
      upd({ id: "bash", name: "bash", current: "5.3.15", available: "5.3.20" }),
      upd({ id: "x", name: "<img src=x onerror=alert(1)>", security: true }),
    ] },
    { id: "apt", name: "APT packages", note: "The package lists weren't refreshed.", error: "E: Could not open lock file", updates: [] },
  ],
};

async function fake(page, { first, after = CHECKED, checks = [] }) {
  let current = first;
  await page.route("**/api/updates", (route) => route.fulfill({ json: current }));
  await page.route("**/api/updates/check", (route) => {
    checks.push(route.request().method());
    current = after;
    return route.fulfill({ status: 202, json: { ...after, checking: true } });
  });
  return checks;
}

async function openUpdates(page, server) {
  await login(page, server);
  await page.locator(".sa-sidebar").getByRole("link", { name: "Updates" }).click();
  await expect(page.getByRole("heading", { name: "Updates", level: 1 })).toBeVisible();
}

test("lists what is waiting per tool, text stays text, 24-hour time", async ({ page, server, cspErrors }) => {
  const checks = await fake(page, { first: CHECKED });
  await openUpdates(page, server);
  const brew = page.locator('[data-source="brew"]');
  await expect(brew.getByRole("heading", { name: "Homebrew" })).toBeVisible();
  await expect(brew.getByText("2 waiting")).toBeVisible();
  await expect(brew.getByText("5.3.15 → 5.3.20")).toBeVisible();
  await expect(brew.getByText("<img src=x onerror=alert(1)>")).toBeVisible();
  await expect(brew.getByText("Security")).toBeVisible();
  await expect(page.locator('[data-source="softwareupdate"]').getByText("Restarts")).toBeVisible();
  const apt = page.locator('[data-source="apt"]');
  await expect(apt.getByText("E: Could not open lock file")).toBeVisible();
  await expect(apt.getByText("The package lists weren't refreshed.")).toBeVisible();
  await expect(page.locator(".sa-upd-summary")).toHaveText(/^3 updates waiting · Checked \d{2}:\d{2}$/);
  expect(checks).toEqual([]);  // checked before: no new check
  expect(cspErrors).toEqual([]);
});

test("never checked: the page asks for a check and follows it", async ({ page, server }) => {
  const checks = await fake(page, { first: { checking: false, checked_at: null, elevated: false, sources: [], restart_needed: false } });
  await openUpdates(page, server);
  await expect.poll(() => checks).toEqual(["POST"]);
  await expect(page.locator('[data-source="brew"]')).toBeVisible({ timeout: 10_000 });
  await expect(page.locator(".sa-upd-summary")).toContainText("3 updates waiting");
});

test("Check again, a restart waiting, and nothing found", async ({ page, server }) => {
  const checks = await fake(page, { first: { ...CHECKED, restart_needed: true }, after: { ...CHECKED, sources: [] } });
  await openUpdates(page, server);
  await expect(page.getByText("A restart is needed to finish installing updates.")).toBeVisible();
  await expect(page.getByRole("link", { name: "Power" }).last()).toHaveAttribute("href", "#/power");
  await page.getByRole("button", { name: "Check again" }).click();
  await expect.poll(() => checks).toEqual(["POST"]);
  await expect(page.getByText("No update tool found")).toBeVisible({ timeout: 10_000 });
});

test("a long list shows the first 25 until Show all", async ({ page, server }) => {
  const many = Array.from({ length: 40 }, (_, i) => upd({ id: `p${i}`, name: `pkg-${i}` }));
  await fake(page, { first: { ...CHECKED, sources: [{ id: "brew", name: "Homebrew", note: null, error: null, updates: many }] } });
  await openUpdates(page, server);
  await expect(page.locator(".sa-upd-row")).toHaveCount(25);
  await page.getByRole("button", { name: "Show all 40" }).click();
  await expect(page.locator(".sa-upd-row")).toHaveCount(40);
});

test("fits a phone", async ({ page, server }) => {
  await page.setViewportSize({ width: 375, height: 740 });
  await fake(page, { first: CHECKED });
  await login(page, server);
  await page.goto(`${server.base_url}/#/updates`);
  await expect(page.locator('[data-source="brew"]')).toBeVisible();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});
