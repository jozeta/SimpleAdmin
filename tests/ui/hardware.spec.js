// The dashboard's Hardware and Temperatures cards (design E1 and E2).
import { test, expect, login, fetchReal } from "./fixtures.js";

const HW = {
  cpu: { model: "Test CPU 9000", cores: 4, threads: 8 },
  memory_total: 16_000_000_000,
  machine: { vendor: "Acme", model: "Box 3" },
  disks: [
    {
      name: "nvme0n1", model: "Fast Disk", size: 500_000_000_000, type: "nvme", removable: false,
      mounts: ["/", "/boot/efi"], smart: { health: "passed", temperature_c: 38, power_on_hours: 5123 }, smart_note: null,
    },
    {
      name: "sda", model: "Old Disk", size: 1_000_000_000_000, type: "hdd", removable: false,
      mounts: [], smart: { health: "failed", temperature_c: null, power_on_hours: null }, smart_note: null,
    },
    {
      name: "sdb", model: null, size: 32_000_000_000, type: "ssd", removable: true,
      mounts: ["/media/usb"], smart: null, smart_note: "Install smartmontools and run as root to see disk health.",
    },
  ],
  read_at: Date.UTC(2026, 11, 22, 14, 5) / 1000,
};

const hwCard = (page) => page.locator(".sa-hw");
const tempCard = (page) => page.locator(".sa-temps");

// Pass the real stats stream through with some fields replaced.
async function rewriteStats(page, change) {
  await page.routeWebSocket("**/ws/stats", (ws) => {
    const upstream = ws.connectToServer();
    upstream.onMessage((msg) => ws.send(JSON.stringify({ ...JSON.parse(msg), ...change })));
  });
}

// The real /api/system with some fields replaced.
async function rewriteSystem(page, change) {
  await page.route("**/api/system", async (route) => {
    const res = await fetchReal(route);
    route.fulfill({ response: res, json: { ...(await res.json()), ...change } });
  });
}

test("the Hardware card reads the real machine", async ({ page, server }) => {
  await login(page, server);
  const card = hwCard(page);
  await expect(card.getByRole("heading", { name: "Hardware", level: 2 })).toBeVisible();
  await expect(card.getByText("Processor", { exact: true })).toBeVisible({ timeout: 20_000 });
  await expect(card.getByText("Memory", { exact: true })).toBeVisible();
  await expect(card.getByText(/^Read at \d\d:\d\d$/)).toBeVisible();
  await expect(card.locator(".sa-disk, .lg-state-empty").first()).toBeVisible();
});

test("disks show type, size, mounts and health in words", async ({ page, server }) => {
  const asked = [];
  await page.route("**/api/hardware*", (route) => {
    asked.push(new URL(route.request().url()).search);
    route.fulfill({ json: HW });
  });
  await login(page, server);
  const card = hwCard(page);
  await expect(card.getByText("Test CPU 9000 · 4 cores, 8 threads")).toBeVisible();
  await expect(card.getByText("Acme Box 3")).toBeVisible();
  const disks = card.locator(".sa-disk");
  await expect(disks).toHaveCount(3);
  await expect(disks.nth(0)).toContainText("NVMe SSD · 500 GB");
  await expect(disks.nth(0).getByText("Healthy")).toBeVisible();
  await expect(disks.nth(0)).toContainText("38 °C");
  await expect(disks.nth(0).locator(".lg-tag")).toHaveText(["/", "/boot/efi"]);
  await expect(disks.nth(1).getByText("Failing: back it up now")).toBeVisible();
  await expect(disks.nth(1).getByText("Not mounted")).toBeVisible();
  await expect(disks.nth(2)).toContainText("SSD · 32.0 GB · Removable");
  await expect(disks.nth(2).getByText("Install smartmontools and run as root to see disk health.")).toBeVisible();
  await expect(card.getByText(/^Read at \d\d:\d\d$/)).toBeVisible();

  await card.getByRole("button", { name: "Refresh hardware information" }).click();
  await expect.poll(() => asked).toContain("?refresh=1");
  await expect(disks).toHaveCount(3);
});

test("no disks shows the empty state", async ({ page, server }) => {
  await page.route("**/api/hardware*", (route) => route.fulfill({ json: { ...HW, disks: [] } }));
  await login(page, server);
  await expect(hwCard(page).getByText("No disks found")).toBeVisible();
});

test("a failed read shows an error with Try again", async ({ page, server }) => {
  let fail = true;
  await page.route("**/api/hardware*", (route) => (fail
    ? route.fulfill({ status: 500, json: { error: "internal", message: "Something broke." } })
    : route.fulfill({ json: HW })));
  await login(page, server);
  const card = hwCard(page);
  await expect(card.getByText("Couldn't read the hardware")).toBeVisible();
  await expect(card.getByText("Something broke.")).toBeVisible();
  fail = false;
  await card.getByRole("button", { name: "Try again" }).click();
  await expect(card.locator(".sa-disk")).toHaveCount(3);
});

test("where it isn't available the card shows only the server's sentence", async ({ page, server }) => {
  await page.route("**/api/hardware*", (route) => route.fulfill({ status: 501, json: { error: "not_supported", message: "Not available on Windows yet." } }));
  await login(page, server);
  const card = hwCard(page);
  await expect(card.locator(".sa-hw-body")).toHaveText("Not available on Windows yet.");
  await expect(card.getByRole("button")).toHaveCount(0);
});

test("Temperatures shows the most worrying reading with a word, and every reading on expand", async ({ page, server }) => {
  await rewriteStats(page, {
    sensors: {
      temps: [
        { label: "coretemp Package id 0", c: 70, high: 84, crit: 100 },
        { label: "nvme Composite", c: 61.4, high: 60, crit: 85 },
        { label: "acpitz", c: 27.8, high: null, crit: null },
      ],
      fans: [{ label: "thinkpad 1", rpm: 2900 }, { label: "thinkpad 2", rpm: 0 }],
    },
  });
  await login(page, server);
  const card = tempCard(page);
  await expect(card.getByRole("heading", { name: "Temperatures", level: 2 })).toBeVisible({ timeout: 4000 });
  await expect(card.locator(".sa-temp-value")).toHaveText("61 °C");
  await expect(card.locator(".sa-temp-now")).toContainText("High");
  await expect(card.locator(".sa-temp-label")).toHaveText("nvme Composite");
  const summary = card.getByText("All readings (3 temperatures, 2 fans)");
  await summary.click();
  const rows = card.locator(".sa-temp-row");
  await expect(rows).toHaveCount(5);
  await expect(rows.nth(0)).toContainText("coretemp Package id 0");
  await expect(rows.nth(0)).toContainText("high at 84 °C, critical at 100 °C");
  await expect(rows.nth(0)).toContainText("Normal");
  await expect(rows.nth(3)).toContainText("2900 rpm");
  await expect(rows.nth(3)).toContainText("Spinning");
  await expect(rows.nth(4)).toContainText("Stopped");
});

test("a critical reading says Critical", async ({ page, server }) => {
  await rewriteStats(page, { sensors: { temps: [{ label: "cpu", c: 101, high: 84, crit: 100 }, { label: "gpu", c: 105, high: null, crit: null }], fans: [] } });
  await login(page, server);
  await expect(tempCard(page).locator(".sa-temp-now")).toContainText("Critical", { timeout: 4000 });
  await expect(tempCard(page).locator(".sa-temp-value")).toHaveText("101 °C");
});

test("no sensors on Linux hides the card without a note", async ({ page, server }) => {
  await rewriteSystem(page, { os: "Linux" });
  await rewriteStats(page, { sensors: null });
  await login(page, server);
  await expect(page.locator("[data-samples]")).toHaveAttribute("data-samples", /[1-9]/, { timeout: 4000 });
  await expect(tempCard(page)).toBeHidden();
  await expect(page.locator(".sa-temp-note")).toBeHidden();
});

test("no sensors on macOS shows a one-line note", async ({ page, server }) => {
  await rewriteSystem(page, { os: "macOS" });
  await rewriteStats(page, { sensors: null });
  await login(page, server);
  await expect(page.getByText("Temperatures and fans can't be read on macOS without administrator tools.")).toBeVisible({ timeout: 4000 });
  await expect(tempCard(page)).toBeHidden();
});

test("fits a 375 px phone with no sideways scrolling", async ({ page, server }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await page.route("**/api/hardware*", (route) => route.fulfill({ json: HW }));
  await rewriteStats(page, { sensors: { temps: [{ label: "a very long sensor label that goes on and on", c: 50, high: 80, crit: 90 }], fans: [] } });
  await login(page, server);
  await expect(hwCard(page).locator(".sa-disk")).toHaveCount(3);
  await expect(tempCard(page)).toBeVisible({ timeout: 4000 });
  await tempCard(page).locator("summary").click();
  const over = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(over).toBeLessThanOrEqual(0);
  const box = await hwCard(page).getByRole("button", { name: "Refresh hardware information" }).boundingBox();
  expect(box.height).toBeGreaterThanOrEqual(44);
});

test("Refresh keeps the keyboard focus while it reads, and ignores presses meanwhile", async ({ page, server }) => {
  const asked = [];
  let release;
  await page.route("**/api/hardware*", async (route) => {
    const search = new URL(route.request().url()).search;
    asked.push(search);
    if (search === "?refresh=1") await new Promise((r) => { release = r; });
    route.fulfill({ json: HW });
  });
  await login(page, server);
  const card = hwCard(page);
  await expect(card.locator(".sa-disk")).toHaveCount(3);
  const refresh = card.getByRole("button", { name: "Refresh hardware information" });
  await refresh.focus();
  await page.keyboard.press("Enter");
  await expect(refresh).toHaveAttribute("aria-busy", "true");
  await expect(refresh).toHaveAttribute("aria-disabled", "true");
  await expect(refresh).toBeFocused();
  expect(await refresh.evaluate((b) => b.disabled)).toBe(false);
  await page.keyboard.press("Enter");
  await expect.poll(() => release !== undefined).toBe(true);
  release();
  await expect(card.locator(".sa-disk")).toHaveCount(3);
  await expect(refresh).not.toHaveAttribute("aria-busy", "true");
  await expect(refresh).not.toHaveAttribute("aria-disabled", "true");
  await expect(refresh).toBeFocused();
  expect(asked.filter((s) => s === "?refresh=1")).toHaveLength(1);
});

test("a disk's mount points are a named group", async ({ page, server }) => {
  await page.route("**/api/hardware*", (route) => route.fulfill({ json: HW }));
  await login(page, server);
  await expect(hwCard(page).getByRole("group", { name: "Mounted at" })).toHaveCount(3);
});
