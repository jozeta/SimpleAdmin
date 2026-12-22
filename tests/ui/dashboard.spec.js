import { test, expect, login, fetchReal } from "./fixtures.js";

test("login then dashboard shows three charts and system card", async ({ page, server }) => {
  await login(page, server);
  // Three chart cards; the GPU one may hold its empty state on a machine without a readable GPU.
  await expect(page.locator(".sa-chart-card")).toHaveCount(3);
  await expect(page.getByRole("heading", { name: "Disks", level: 2 })).toHaveCount(0);
  for (const name of ["CPU", "Memory", "GPU"]) {
    await expect(page.getByRole("heading", { name, level: 2 })).toBeVisible();
  }
  const card = page.locator(".sa-system");
  await expect(card).toBeVisible();
  for (const label of ["Hostname", "Operating system", "Uptime", "IP addresses"]) {
    await expect(card.getByText(label, { exact: true })).toBeVisible();
  }
  // Footer: version, hostname and the privilege badge.
  const footer = page.locator("footer");
  await expect(footer).toContainText(/Version \d+\.\d+\.\d+/);
  await expect(footer.locator(".sa-role")).toHaveText(/Administrator|Standard user/);
  // Every section is listed; the later ones say they are coming.
  for (const name of ["Files", "Processes", "Terminal", "Services", "Logs", "Updates", "Power"]) {
    await expect(page.locator(".sa-sidebar").getByRole("link", { name })).toBeVisible();
  }
});

test("stats update within 3 s", async ({ page, server }) => {
  await login(page, server);
  const dash = page.locator("[data-samples]");
  await expect(dash).toHaveAttribute("data-samples", /[1-9]/, { timeout: 4000 });
  const first = Number(await dash.getAttribute("data-samples"));
  await expect.poll(async () => Number(await dash.getAttribute("data-samples")), { timeout: 3000 })
    .toBeGreaterThan(first);
  await expect(page.locator(".sa-tile .sa-tile-value").first()).toHaveAttribute("aria-label", /\d/);
});

test("Stop shows the stopped state", async ({ page, server }) => {
  await login(page, server);
  await page.getByRole("button", { name: "Stop SimpleAdmin" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog).toBeVisible();
  await dialog.getByRole("button", { name: "Stop SimpleAdmin" }).click();
  await expect(page.getByText("SimpleAdmin has stopped. Start it again on the machine, then reload this page.")).toBeVisible({ timeout: 8000 });
});

test("server going away shows the stopped state", async ({ page, server }) => {
  await login(page, server);
  // Nothing listens on the port any more. Another test's server may bind the freed port at once and
  // answer "not logged in", so the page's check after the socket closes is refused here, as it would
  // be with the port closed.
  await page.route("**/api/session", (route) => route.abort("connectionrefused"));
  await server.stop();
  await expect(page.getByText("SimpleAdmin has stopped. Start it again on the machine, then reload this page.")).toBeVisible({ timeout: 8000 });
});

// Pass the real stats stream through with some fields replaced.
async function rewriteStats(page, change) {
  await page.routeWebSocket("**/ws/stats", (ws) => {
    const upstream = ws.connectToServer();
    upstream.onMessage((msg) => ws.send(JSON.stringify({ ...JSON.parse(msg), ...change })));
  });
}

const gpuCard = (page) => page.locator(".sa-chart-card").filter({ has: page.getByRole("heading", { name: "GPU", level: 2 }) });

test("no disks shows it in the Fullest disk tile", async ({ page, server }) => {
  await rewriteStats(page, { disks: [] });
  await login(page, server);
  await expect(page.locator(".sa-tile").filter({ hasText: "Fullest disk" })).toContainText("No disks found", { timeout: 4000 });
});

test("GPU card shows the empty state when gpu_pct is null", async ({ page, server }) => {
  await rewriteStats(page, { gpu_pct: null });
  await login(page, server);
  await expect(gpuCard(page).getByText("GPU usage isn't available on this machine")).toBeVisible({ timeout: 4000 });
  await expect(gpuCard(page).locator(".sa-chart")).toHaveCount(0);
});

test("GPU card draws a line when gpu_pct is a number", async ({ page, server }) => {
  await rewriteStats(page, { gpu_pct: 55 });
  await login(page, server);
  await expect(gpuCard(page).locator(".sa-chart svg")).toBeVisible({ timeout: 4000 });
  await expect(gpuCard(page).getByText("GPU usage isn't available on this machine")).toHaveCount(0);
});

test("percentage graphs keep a 0-100 % axis however quiet the machine is", async ({ page, server }) => {
  // A nearly idle machine: a 3 % blip must stay a small bump, not fill the chart.
  await rewriteStats(page, { cpu_pct: 3, gpu_pct: 3 });
  await login(page, server);
  for (const name of ["CPU", "Memory", "GPU"]) {
    const card = page.locator(".sa-chart-card").filter({ has: page.getByRole("heading", { name, level: 2 }) });
    const ticks = card.locator(".lg-chart-ytick");
    await expect(ticks.first()).toHaveText("0%", { timeout: 4000 });
    await expect(ticks.last()).toHaveText("100%");
  }
});

// ---- reachability lines in the system card ---------------------------------------------------
// Pass the real /api/system through with `reach` replaced (undefined removes it).
async function rewriteReach(page, reach) {
  await page.route("**/api/system", async (route) => {
    const response = await fetchReal(route);
    const body = await response.json();
    if (reach === undefined) delete body.reach; else body.reach = reach;
    await route.fulfill({ response, json: body });
  });
}
const reachRow = (page, label) => page.locator(".sa-system-kv").locator(
  `xpath=./dt[normalize-space(.)="${label}"]/following-sibling::dd[1]`);
const lan = (reachable, url) => ({ lan: { reachable, url }, internet: "blocked" });

test("Local network line shows the address when reachable", async ({ page, server }) => {
  await rewriteReach(page, lan(true, "https://192.168.0.195:8443"));
  await login(page, server);
  await expect(reachRow(page, "Local network")).toHaveText("Reachable at https://192.168.0.195:8443");
});

test("Local network line says only from this computer", async ({ page, server }) => {
  await rewriteReach(page, lan(false, null));
  await login(page, server);
  await expect(reachRow(page, "Local network")).toHaveText("Not reachable from other devices");
});

test("Local network line without an address", async ({ page, server }) => {
  await rewriteReach(page, lan(true, null));
  await login(page, server);
  await expect(reachRow(page, "Local network")).toHaveText("Reachable on your network");
});

for (const [state, text, cls] of [
  ["blocked", "Blocked by your settings", "sa-reach-good"],
  ["exposed", "Reachable: this computer has a public address", "sa-reach-warn"],
  ["port_forward_only", "Only through a port forward on your router", "sa-reach-neutral"],
]) {
  test(`Internet line: ${state}`, async ({ page, server }) => {
    await rewriteReach(page, { lan: { reachable: true, url: "https://10.0.0.5:8443" }, internet: state });
    await login(page, server);
    const row = reachRow(page, "Internet");
    await expect(row).toHaveText(text);
    await expect(row.locator(".sa-reach")).toHaveClass(new RegExp(cls));
    await expect(row.locator(".sa-reach .sa-i")).toBeVisible();
  });
}

test("a missing reach hides both lines", async ({ page, server }) => {
  await rewriteReach(page, undefined);
  await login(page, server);
  await expect(page.locator(".sa-system-kv").getByText("Uptime", { exact: true })).toBeVisible();
  await expect(page.locator(".sa-system-kv").getByText("Local network")).toHaveCount(0);
  await expect(page.locator(".sa-system-kv").getByText("Internet", { exact: true })).toHaveCount(0);
});

test("the longest address wraps at 375 px without sideways scroll", async ({ page, server }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await rewriteReach(page, lan(true, "https://[2001:0db8:85a3:0000:0000:8a2e:0370:7334]:8443"));
  await login(page, server);
  await expect(reachRow(page, "Local network")).toContainText("2001:0db8");
  const over = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(over).toBeLessThanOrEqual(0);
});

for (const scheme of ["light", "dark"]) {
  test(`exposed warning renders at 375 px (${scheme})`, async ({ page, server }) => {
    await page.emulateMedia({ colorScheme: scheme });
    await page.setViewportSize({ width: 375, height: 800 });
    await rewriteReach(page, { lan: { reachable: true, url: "https://192.168.0.195:8443" }, internet: "exposed" });
    await login(page, server);
    const row = reachRow(page, "Internet");
    await expect(row.locator(".sa-reach-warn .sa-i-alert")).toBeVisible();
    await page.locator(".sa-system").screenshot({ path: `test-results/reach-exposed-${scheme}-375.png` });
  });
}

test.describe("24-hour clock in a 12-hour locale", () => {
  test.use({ locale: "en-US" });
  test("the live line shows HH:MM:SS without AM/PM", async ({ page, server }) => {
    await login(page, server);
    const live = page.getByText(/^Live, updated /);
    await expect(live).toBeVisible({ timeout: 4000 });
    await expect(live).toHaveText(/^Live, updated \d{2}:\d{2}:\d{2}$/);
  });
});

test("a time chart always labels its newest point, so the right-hand time never blinks", async ({ page, server }) => {
  await login(page, server);
  const lastLabels = await page.evaluate(() => {
    const el = document.createElement("div");
    el.style.width = "400px";
    document.body.append(el);
    const t0 = Date.UTC(2026, 11, 20, 12, 0, 0);
    const fmt = (ms) => new Date(ms).toISOString().slice(11, 19);
    const window_ = (start) => Array.from({ length: 30 }, (_, i) => [t0 + (start + i) * 2000, 50]);
    const chart = LadaGlass.chart.line(el, { label: "t", series: [{ name: "A", points: window_(0) }], x: { type: "time", format: fmt } });
    const out = [];
    for (let k = 0; k < 6; k++) {
      chart.update({ series: [{ name: "A", points: window_(k) }] });
      const ticks = [...el.querySelectorAll(".lg-chart-xtick")].map((t) => t.textContent);
      out.push({ want: fmt(t0 + (k + 29) * 2000), last: ticks[ticks.length - 1] });
    }
    chart.destroy();
    el.remove();
    return out;
  });
  for (const { want, last } of lastLabels) expect(last).toBe(want);
});
