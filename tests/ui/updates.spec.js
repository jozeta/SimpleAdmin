// Browser tests for the Updates section. Every answer is faked with page.route, so no package
// tool on this computer runs.
import { test, expect, login, fetchReal } from "./fixtures.js";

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
  await page.route(/\/api\/updates(\?.*)?$/, (route) => route.fulfill({ json: current }));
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
  await expect(page.locator(".sa-upd-summary")).toHaveText(/^3 updates waiting · APT packages couldn't be checked · Checked \d{2}:\d{2}$/);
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

test("no tool could be checked: the summary says so, and a skipped tool isn't up to date", async ({ page, server }) => {
  await fake(page, { first: { ...CHECKED, sources: [
    { id: "apt", name: "APT packages", note: null, error: "E: Could not open lock file", updates: [] },
    { id: "brew", name: "Homebrew", note: "Homebrew refuses to run as root.", error: null, skipped: true, updates: [] },
  ] } });
  await openUpdates(page, server);
  await expect(page.locator(".sa-upd-summary")).toHaveText(/^Couldn't be checked · Checked \d{2}:\d{2}$/);
  const brew = page.locator('[data-source="brew"]');
  await expect(brew.getByText("Not checked")).toBeVisible();
  await expect(brew.getByText("Up to date")).toHaveCount(0);
});

test("some tools failed: the summary names them", async ({ page, server }) => {
  await fake(page, { first: CHECKED });
  await openUpdates(page, server);
  await expect(page.locator(".sa-upd-summary")).toHaveText(/^3 updates waiting · APT packages couldn't be checked · Checked \d{2}:\d{2}$/);
});

test("a first check that can't start says so, and Try again asks again", async ({ page, server }) => {
  let posts = 0;
  await page.route("**/api/updates", (route) => route.fulfill({ json: { checking: false, checked_at: null, elevated: false, sources: [], restart_needed: false } }));
  await page.route("**/api/updates/check", (route) => {
    posts += 1;
    return posts === 1
      ? route.fulfill({ status: 500, json: { error: "internal", message: "Something went wrong on the server." } })
      : route.fulfill({ status: 202, json: CHECKED });
  });
  await openUpdates(page, server);
  await expect(page.getByText("The check couldn't be started")).toBeVisible();
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.locator('[data-source="brew"]')).toBeVisible();
});

test("looking again while a check runs is marked as the page's own (not activity)", async ({ page, server }) => {
  const urls = [];
  let looks = 0;
  await page.route("**/api/updates*", (route) => {
    const url = route.request().url();
    if (url.includes("/check")) return route.fallback();
    urls.push(url);
    looks += 1;
    return route.fulfill({ json: { ...CHECKED, checking: looks < 3 } });
  });
  await openUpdates(page, server);
  await expect.poll(() => urls.length, { timeout: 15_000 }).toBeGreaterThanOrEqual(3);
  expect(urls[0]).not.toContain("auto=1");
  for (const url of urls.slice(1)) expect(url).toContain("auto=1");
});

test("a skipped tool is named in the summary, not counted as up to date", async ({ page, server }) => {
  await fake(page, { first: { ...CHECKED, sources: [
    { id: "softwareupdate", name: "macOS (Software Update)", note: null, error: null, updates: [] },
    { id: "brew", name: "Homebrew", note: "Homebrew refuses to run as root.", error: null, skipped: true, updates: [] },
  ] } });
  await openUpdates(page, server);
  await expect(page.locator(".sa-upd-summary")).toHaveText(/^Up to date · Homebrew couldn't be checked · Checked \d{2}:\d{2}$/);
});

// ---- installing ----------------------------------------------------------------------------

const job = (over) => ({ id: 1, source: "brew", name: "Homebrew", ids: ["bash"], state: "running", started: 1700000100, ended: null, code: null, ...over });
const INSTALLABLE = {
  checking: false, checked_at: 1700000000, elevated: false, restart_needed: false, job: null,
  sources: [
    { id: "brew", name: "Homebrew", note: null, error: null, can_select: true, needs_root: false, updates: [
      upd({ id: "bash", name: "bash", current: "5.3.15", available: "5.3.20" }),
      upd({ id: "git", name: "git" }),
    ] },
    { id: "apt", name: "APT packages", note: null, error: null, can_select: true, needs_root: true, updates: [upd({ id: "tzdata", name: "tzdata" })] },
    { id: "pacman", name: "pacman packages", note: null, error: null, can_select: false, needs_root: true, updates: [upd({ id: "linux", name: "linux" })] },
  ],
};

// The install and its job, faked: answers come from `steps` in turn, the last one repeated.
async function fakeInstall(page, { status = INSTALLABLE, steps = [], posts = [] } = {}) {
  let current = status;
  await page.route(/\/api\/updates(\?.*)?$/, (route) => route.fulfill({ json: current }));
  await page.route("**/api/updates/install", (route) => {
    posts.push(route.request().postDataJSON());
    current = { ...status, job: job() };
    return route.fulfill({ status: 202, json: { job: job() } });
  });
  let i = 0;
  await page.route(/\/api\/updates\/job\?/, (route) => {
    const answer = steps[Math.min(i, steps.length - 1)];
    i += 1;
    if (answer.job.state !== "running") current = { ...status, job: answer.job };
    return route.fulfill({ json: answer });
  });
  return posts;
}

test("installs the selected updates after a confirmation, and shows the output as it comes", async ({ page, server, cspErrors }) => {
  const posts = await fakeInstall(page, { steps: [
    { job: job(), lines: [{ seq: 1, text: "==> Upgrading bash" }], next: 1, dropped: 0 },
    { job: job({ state: "done", code: 0, ended: 1700000160 }), lines: [{ seq: 2, text: "<b>poured</b>" }], next: 2, dropped: 0 },
  ] });
  await openUpdates(page, server);
  const brew = page.locator('[data-source="brew"]');
  const selected = brew.getByRole("button", { name: /Install selected/ });
  await expect(selected).toHaveAttribute("aria-disabled", "true");  // nothing chosen yet
  await brew.getByRole("checkbox", { name: "bash" }).check();
  await expect(selected).toHaveText("Install selected (1)");
  await selected.click();
  const dialog = page.getByRole("dialog", { name: "Install 1 update from Homebrew?" });
  await expect(dialog).toBeVisible();
  await expect(dialog).toContainText("keeps running if you close this page");
  await dialog.getByRole("button", { name: "Install" }).click();
  await expect.poll(() => posts).toEqual([{ source: "brew", ids: ["bash"] }]);
  const out = page.locator(".sa-upd-job");
  await expect(out.getByRole("log")).toContainText("==> Upgrading bash");
  await expect(out.getByRole("log")).toContainText("<b>poured</b>");
  await expect(out.getByRole("heading", { name: "Updates from Homebrew installed" })).toBeVisible();
  expect(cspErrors).toEqual([]);
});

test("a checkbox sits level with its update's name", async ({ page, server }) => {
  await fakeInstall(page);
  await openUpdates(page, server);
  const row = page.locator('[data-source="brew"] .sa-upd-row').first();
  const box = await row.locator(".sa-upd-check").boundingBox();
  const name = await row.locator(".sa-upd-name").boundingBox();
  expect(Math.abs((box.y + box.height / 2) - (name.y + name.height / 2))).toBeLessThan(3);
});

test("a ticked update gone from a new check is no longer selected", async ({ page, server }) => {
  const posts = await fakeInstall(page, { steps: [{ job: job({ state: "done", code: 0 }), lines: [], next: 0, dropped: 0 }] });
  const after = { ...INSTALLABLE, sources: INSTALLABLE.sources.map((s) => (s.id === "brew" ? { ...s, updates: s.updates.filter((u) => u.id !== "bash") } : s)) };
  await page.route("**/api/updates/check", (route) => route.fulfill({ status: 202, json: after }));
  await openUpdates(page, server);
  const brew = page.locator('[data-source="brew"]');
  await brew.getByRole("checkbox", { name: "bash" }).check();
  await brew.getByRole("checkbox", { name: "git" }).check();
  await expect(brew.getByRole("button", { name: /Install selected/ })).toHaveText("Install selected (2)");
  await page.getByRole("button", { name: "Check again" }).click();
  await expect(brew.getByRole("checkbox", { name: "bash" })).toHaveCount(0);
  await expect(brew.getByRole("button", { name: /Install selected/ })).toHaveText("Install selected (1)");
  await brew.getByRole("button", { name: /Install selected/ }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Install" }).click();
  await expect.poll(() => posts).toEqual([{ source: "brew", ids: ["git"] }]);
});

test("Install all asks first, and Cancel installs nothing", async ({ page, server }) => {
  const posts = await fakeInstall(page);
  await openUpdates(page, server);
  await page.locator('[data-source="brew"]').getByRole("button", { name: "Install all" }).click();
  const dialog = page.getByRole("dialog", { name: "Install all 2 updates from Homebrew?" });
  await dialog.getByRole("button", { name: "Cancel" }).click();
  await expect(dialog).toHaveCount(0);
  expect(posts).toEqual([]);
});

test("tools that need root are locked without it, and pacman installs only all", async ({ page, server }) => {
  const posts = await fakeInstall(page);
  await openUpdates(page, server);
  const apt = page.locator('[data-source="apt"]');
  const all = apt.getByRole("button", { name: "Install all" });
  await expect(all).toHaveAttribute("aria-disabled", "true");
  await expect(all.locator(".sa-lock")).toHaveCount(1);
  await all.click({ force: true });
  await expect(page.getByText(/needs administrator rights/)).toBeVisible();
  const pacman = page.locator('[data-source="pacman"]');
  await expect(pacman.getByRole("checkbox")).toHaveCount(0);
  await expect(pacman.getByRole("button", { name: /Install selected/ })).toHaveCount(0);
  await expect(pacman.getByText(/installs all its updates at once/)).toBeVisible();
  expect(posts).toEqual([]);
});

test("an install already running is followed when the page opens, and installing waits for it", async ({ page, server }) => {
  const running = { ...INSTALLABLE, elevated: true, job: job({ ids: [] }) };
  await fakeInstall(page, { status: running, steps: [
    { job: job({ ids: [] }), lines: [{ seq: 1, text: "Fetching bash" }], next: 1, dropped: 0 },
  ] });
  await openUpdates(page, server);
  const out = page.locator(".sa-upd-job");
  await expect(out.getByRole("heading", { name: "Installing updates from Homebrew…" })).toBeVisible();
  await expect(out.getByRole("log")).toContainText("Fetching bash");
  const all = page.locator('[data-source="apt"]').getByRole("button", { name: "Install all" });
  await expect(all).toHaveAttribute("aria-disabled", "true");
  await all.click({ force: true });
  await expect(page.getByText("Updates are being installed: wait for them to finish.")).toBeVisible();
});

test("a failed install says so, with what the tool printed", async ({ page, server }) => {
  await fakeInstall(page, { steps: [
    { job: job({ state: "failed", code: 1, ended: 1700000130 }), lines: [{ seq: 1, text: "Error: bash: no bottle" }], next: 1, dropped: 3 },
  ] });
  await openUpdates(page, server);
  await page.locator('[data-source="brew"]').getByRole("button", { name: "Install all" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Install" }).click();
  const out = page.locator(".sa-upd-job");
  await expect(out.getByRole("heading", { name: "Installing updates from Homebrew failed (code 1)" })).toBeVisible();
  await expect(out.getByRole("log")).toContainText("Error: bash: no bottle");
  await expect(out).toContainText("3 earlier lines aren't kept");
});

test("a long install shows only its newest 5000 lines", async ({ page, server }) => {
  const lines = (from, n) => Array.from({ length: n }, (_, i) => ({ seq: from + i, text: `line ${from + i}` }));
  await fakeInstall(page, { steps: [
    { job: job(), lines: lines(1, 4000), next: 4000, dropped: 0 },
    { job: job({ state: "done", code: 0 }), lines: lines(4001, 2000), next: 6000, dropped: 0 },
  ] });
  await openUpdates(page, server);
  await page.locator('[data-source="brew"]').getByRole("button", { name: "Install all" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Install" }).click();
  const out = page.locator(".sa-upd-job");
  await expect(out.getByRole("heading", { name: "Updates from Homebrew installed" })).toBeVisible();
  expect(await out.getByRole("log").evaluate((el) => el.childNodes.length)).toBe(5000);
  await expect(out).toContainText("1000 earlier lines aren't kept");
});

test("on Windows the history opens on demand, in 24-hour time", async ({ page, server }) => {
  await page.route("**/api/system", async (route) => {
    const res = await fetchReal(route);
    await route.fulfill({ response: res, json: { ...(await res.json()), os: "Windows" } });
  });
  let asked = 0;
  await page.route("**/api/updates/history", (route) => {
    asked += 1;
    return route.fulfill({ json: { entries: [
      { time: 1700000000, name: "<b>KB1</b>", action: "install", result: "installed", code: null },
      { time: 1699990000, name: "KB2", action: "install", result: "failed", code: "0x80240017" },
    ] } });
  });
  await fake(page, { first: CHECKED });
  await openUpdates(page, server);
  expect(asked).toBe(0);
  await page.getByText("Windows Update history").click();
  const rows = page.locator(".sa-upd-history .sa-upd-row");
  await expect(rows).toHaveCount(2);
  await expect(rows.first()).toContainText("<b>KB1</b>");
  await expect(rows.first()).toContainText(/2023-11-1\d \d{2}:\d{2}/);
  await expect(rows.last()).toContainText("Failed (0x80240017)");
});

test("on Windows the installed apps open on demand and can be searched", async ({ page, server }) => {
  await page.route("**/api/system", async (route) => {
    const res = await fetchReal(route);
    await route.fulfill({ response: res, json: { ...(await res.json()), os: "Windows" } });
  });
  let asked = 0;
  await page.route("**/api/updates/apps", (route) => {
    asked += 1;
    return route.fulfill({ json: { apps: [
      { name: "<i>Editor</i>", version: "1.2", publisher: "Someone", installed: "2026-12-21", size: 2097152, scope: "computer" },
      { name: "Player", version: null, publisher: null, installed: null, size: null, scope: "user" },
    ] } });
  });
  await fake(page, { first: CHECKED });
  await openUpdates(page, server);
  expect(asked).toBe(0);
  await page.getByText("Installed apps", { exact: true }).click();
  const rows = page.locator(".sa-upd-history .sa-upd-row");
  await expect(rows).toHaveCount(2);
  await expect(rows.first()).toContainText("<i>Editor</i>");
  await expect(rows.first()).toContainText("2026-12-21");
  await expect(rows.last()).toContainText("Only this account");
  await page.getByRole("searchbox", { name: "Search installed apps" }).fill("some");
  await expect(rows).toHaveCount(1);
  await page.getByRole("searchbox", { name: "Search installed apps" }).fill("zzz");
  await expect(page.getByText("No app matches")).toBeVisible();
});
