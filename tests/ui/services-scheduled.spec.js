// Browser tests for Services' Scheduled view (read-only): the switch, the table, the details and
// Go to file. The listing is faked with page.route; one test reads the real listing.
import { test, expect, login } from "./fixtures.js";

const task = (o) => ({
  source: "launchd", schedule: "Hour 3, Minute 15", schedule_text: "every day at 03:15", next: 1797906900, last: null,
  last_result: null, command: "/usr/local/bin/sync --all", user: "me", file: null, files_path: null, enabled: true, off_reason: null, ...o,
});
const TASKS = {
  tasks: [
    task({ id: "launchd:/Users/me/Library/LaunchAgents/com.example.nightly.plist", name: "com.example.nightly", last_result: { ok: true, text: "Succeeded" },
      file: "/bin/sleep", files_path: "bin/sleep" }),
    task({ id: "systemd-timer:logrotate.timer", source: "systemd-timer", name: "logrotate", schedule: "*-*-* 06,18:00:00", schedule_text: null,
      last: 1797840000, last_result: { ok: false, text: "Exit status 1" }, user: "root", file: "/lib/systemd/system/logrotate.timer" }),
    task({ id: "cron:crontab-me:3", source: "cron", name: "<img src=x onerror=alert(1)>", schedule: "1,31 4-6 * * *", schedule_text: null, next: null }),
    task({ id: "launchd:/Library/LaunchDaemons/com.example.off.plist", name: "com.example.off", enabled: false, off_reason: "launchd hasn't loaded it.", next: null, user: null }),
    task({ id: "launchd:/System/Library/LaunchAgents/com.apple.cleanup.plist", name: "com.apple.cleanup" }),
  ],
  notes: ["Other accounts' crontabs need SimpleAdmin to run as root; only yours is listed."],
};
const SERVICES = { supported: true, manager: "launchd", elevated: false, services: [
  { id: "gui/501/com.example.agent", name: "com.example.agent", description: "", state: "running", detail: null, pid: 5, boot: null, scope: "user", needs_admin: false },
] };

async function fake(page, { tasks = TASKS, tasksDelay = 0, servicesDelay = 0, tasksStatus = 200 } = {}) {
  const asked = [];
  await page.route(/\/api\/services(\/scheduled)?$/, async (route) => {
    const scheduled = route.request().url().endsWith("/scheduled");
    asked.push(scheduled ? "scheduled" : "services");
    await new Promise((r) => setTimeout(r, scheduled ? tasksDelay : servicesDelay));
    if (scheduled && tasksStatus !== 200) return route.fulfill({ status: tasksStatus, json: { error: "failed", message: "systemctl went away" } });
    return route.fulfill({ json: scheduled ? tasks : SERVICES });
  });
  return asked;
}

async function open(page, server, hash = "#/services") {
  await login(page, server);
  await page.goto(`${server.base_url}/${hash}`);
  await expect(page.getByRole("heading", { name: "Services", level: 1 })).toBeVisible();
}
const rowOf = (page, name) => page.locator(".sa-sched-row").filter({ has: page.getByRole("button", { name: `Details of ${name}`, exact: true }) });

test("Scheduled: plain words or as written, results, Off, Apple's hidden, search, notes, the view in the address", async ({ page, server, cspErrors }) => {
  await fake(page);
  await open(page, server);
  await expect(page.locator(".sa-svc")).toHaveCount(1);
  await page.locator(".sa-svc-views").getByText("Scheduled", { exact: true }).click();
  await expect(page).toHaveURL(/#\/services\?view=scheduled$/);
  const rows = page.locator(".sa-sched-row");
  await expect(rows).toHaveCount(4);  // Apple's hidden
  await expect(page.locator(".sa-svc-count")).toHaveText("5 tasks, 4 shown");
  await expect(page.getByText("Other accounts' crontabs need SimpleAdmin to run as root")).toBeVisible();
  const nightly = rowOf(page, "com.example.nightly");
  await expect(nightly.locator(".sa-sched-when")).toHaveText("every day at 03:15");
  await expect(nightly.locator(".sa-sched-next")).toHaveText(/\d\d:\d\d/);
  await expect(nightly.locator(".sa-sched-next")).not.toHaveText(/AM|PM/);
  await expect(nightly.locator(".sa-sched-result")).toHaveText("Succeeded");
  const log = rowOf(page, "logrotate");
  await expect(log.locator(".sa-sched-raw")).toHaveText("*-*-* 06,18:00:00");
  await expect(log.locator(".sa-sched-result")).toHaveText("Exit status 1");
  await expect(log.locator(".sa-sched-source")).toHaveText("systemd timer");
  await expect(rowOf(page, "com.example.off").locator(".sa-sched-next")).toHaveText("Off");
  await expect(rowOf(page, "<img src=x onerror=alert(1)>")).toHaveCount(1);  // only ever text
  await expect(page.locator(".sa-sched img")).toHaveCount(0);
  await page.getByLabel("Show Apple's tasks").check();
  await expect(rows).toHaveCount(5);
  await page.getByRole("searchbox", { name: "Search scheduled tasks" }).fill("06,18");
  await expect(rows).toHaveCount(1);
  await page.getByRole("searchbox", { name: "Search scheduled tasks" }).fill("nothing-like-this");
  await expect(page.getByText("No scheduled task matches “nothing-like-this”.")).toBeVisible();
  await page.locator(".sa-svc-views").getByText("Services", { exact: true }).click();
  await expect(page).toHaveURL(/#\/services$/);
  await expect(page.locator(".sa-svc")).toHaveCount(1);
  await expect(page.getByRole("searchbox", { name: "Search scheduled tasks" })).toBeHidden();
  expect(cspErrors).toEqual([]);
});

test("the address opens Scheduled; a switch while a load runs loads the new view after it", async ({ page, server }) => {
  const asked = await fake(page, { servicesDelay: 800 });
  await open(page, server, "#/services?view=scheduled");
  await expect(page.locator(".sa-sched-row")).toHaveCount(4);
  await page.locator(".sa-svc-views").getByText("Services", { exact: true }).click();
  await expect(page.getByText("Loading services…")).toBeVisible();
  await page.locator(".sa-svc-views").getByText("Scheduled", { exact: true }).click();
  await page.locator(".sa-svc-views").getByText("Services", { exact: true }).click();
  await expect(page.locator(".sa-svc")).toHaveCount(1);
  await page.locator(".sa-svc-views").getByText("Scheduled", { exact: true }).click();
  await expect(page.locator(".sa-sched-row")).toHaveCount(4);
  expect(asked[0]).toBe("scheduled");
  expect(asked).toContain("services");
});

test.describe("details and Go to file", () => {
  test.use({ serverSettings: { FILE_ROOT: "/" } });
  test("the details show the command and the file; Go to file opens Files", async ({ page, server }) => {
    await fake(page);
    await open(page, server, "#/services?view=scheduled");
    await page.getByRole("button", { name: "Details of logrotate", exact: true }).click();
    let dialog = page.getByRole("dialog", { name: "logrotate" });
    await expect(dialog.getByText("/lib/systemd/system/logrotate.timer")).toBeVisible();
    await expect(dialog.getByText("Exit status 1")).toBeVisible();
    await expect(dialog.getByText("Outside the folder Files shows (FILE_ROOT).")).toBeVisible();
    await expect(dialog.getByRole("button", { name: "Go to file" })).toHaveCount(0);
    await expect(dialog.getByRole("button", { name: /run/i })).toHaveCount(0);  // no run now
    await dialog.getByRole("button", { name: "Close" }).click();
    await expect(page.getByRole("button", { name: "Details of logrotate", exact: true })).toBeFocused();
    await page.getByRole("button", { name: "Details of com.example.off", exact: true }).click();
    dialog = page.getByRole("dialog", { name: "com.example.off" });
    await expect(dialog.getByText("Off: launchd hasn't loaded it.")).toBeVisible();
    await expect(dialog.getByText("Each signed-in user")).toBeVisible();
    await dialog.getByRole("button", { name: "Close" }).click();
    await page.getByRole("button", { name: "Details of com.example.nightly", exact: true }).click();
    dialog = page.getByRole("dialog", { name: "com.example.nightly" });
    await expect(dialog.getByText("/usr/local/bin/sync --all")).toBeVisible();
    await expect(dialog.getByText("Hour 3, Minute 15")).toBeVisible();
    await dialog.getByRole("button", { name: "Go to file" }).click();
    await expect(page.getByRole("heading", { name: "Files", level: 1 })).toBeVisible();
    await expect(page).toHaveURL(/#\/files$/);
    await expect(page.locator('.sa-file[data-name="sleep"]')).toHaveClass(/sa-file-reveal/);
  });
});

test("empty and error states", async ({ page, server }) => {
  await fake(page, { tasks: { tasks: [], notes: [] } });
  await open(page, server, "#/services?view=scheduled");
  await expect(page.getByText("No scheduled tasks", { exact: true })).toBeVisible();
  await page.unrouteAll();
  await fake(page, { tasksStatus: 502 });
  await page.reload();
  await expect(page.getByText("The scheduled tasks couldn't be loaded")).toBeVisible();
  await expect(page.getByText("systemctl went away")).toBeVisible();
  await expect(page.getByRole("button", { name: "Try again" })).toBeVisible();
});

test("fits a phone without sideways scrolling", async ({ page, server }) => {
  await page.setViewportSize({ width: 375, height: 740 });
  await fake(page);
  await open(page, server, "#/services?view=scheduled");
  await expect(page.locator(".sa-sched-row").first()).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  // offsetHeight: the layout size, not a box scaled by the page's entrance animation
  expect(await page.getByRole("button", { name: "Details of logrotate", exact: true }).evaluate((el) => el.offsetHeight)).toBeGreaterThanOrEqual(44);
});

test("the real scheduled tasks of this computer load", async ({ page, server }) => {
  await open(page, server, "#/services?view=scheduled");
  await expect(page.locator(".sa-sched-row, .sa-svc-host .lg-state").first()).toBeVisible({ timeout: 15000 });
  await expect(page.getByText("The scheduled tasks couldn't be loaded")).toHaveCount(0);
});

// ---- accessibility and narrow-screen fixes ---------------------------------------------------------
for (const width of [375, 768, 1024, 1280]) {
  test(`Scheduled at ${width} px: the name keeps its room and isn't broken mid-word`, async ({ page, server }) => {
    await page.setViewportSize({ width, height: 900 });
    await fake(page);
    await open(page, server, "#/services?view=scheduled");
    const row = rowOf(page, "com.example.nightly");
    await expect(row).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    const name = row.getByRole("button", { name: "Details of com.example.nightly", exact: true });
    const box = await name.boundingBox();
    expect(box.width).toBeGreaterThanOrEqual(120);
    // one line: a 44 px target, no taller
    expect(await name.evaluate((el) => el.offsetHeight)).toBeLessThanOrEqual(48);
    await expect(row.locator(".sa-sched-name")).toHaveAttribute("data-label", "Name");
    await expect(row.locator(".sa-sched-result")).toHaveAttribute("data-label", "Result");
  });
}

test("the count is a status, and an empty search is announced through it", async ({ page, server }) => {
  await fake(page);
  await open(page, server, "#/services?view=scheduled");
  const count = page.locator(".sa-svc-count");
  await expect(count).toHaveAttribute("role", "status");
  await page.getByRole("searchbox", { name: "Search scheduled tasks" }).fill("nothing-like-it");
  await expect(count).toHaveText(/no task matches/i);
});

test("a task's name, schedule and command with control characters are shown written out", async ({ page, server }) => {
  const odd = task({ id: "cron:crontab-eve:1", source: "cron", name: "ev\x1b[1mil", schedule: "* * * * *\r", schedule_text: null, next: null,
    command: "echo hi\x1b[201~id\r", user: "eve" });
  await fake(page, { tasks: { tasks: [odd], notes: ["a note\x1b[1m"] } });
  await open(page, server, "#/services?view=scheduled");
  const name = page.getByRole("button", { name: "Details of ev\\x1b[1mil", exact: true });
  await expect(name).toHaveText("ev\\x1b[1mil");
  await expect(page.locator(".sa-sched-raw")).toHaveText("* * * * *\\x0d");
  await expect(page.locator(".sa-sched-notes li")).toHaveText("a note\\x1b[1m");
  await name.click();
  const dialog = page.getByRole("dialog", { name: "ev\\x1b[1mil" });
  await expect(dialog.locator("dd").filter({ hasText: "echo hi" })).toHaveText("echo hi\\x1b[201~id\\x0d");
});
