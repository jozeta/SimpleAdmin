import { test, expect, login } from "./fixtures.js";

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
