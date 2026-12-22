// Browser tests for the Processes section, against the real server and this machine's processes.
import os from "node:os";
import { test, expect, login } from "./fixtures.js";

const ME = os.userInfo().username;

async function openProcesses(page, server) {
  await login(page, server);
  await page.getByRole("link", { name: "Processes" }).first().click();
  await expect(page.getByRole("heading", { name: "Processes", level: 1 })).toBeVisible();
  await expect(page.locator(".sa-proc").first()).toBeVisible();
}
// A sleep long and unlikely enough to be told apart from anything else running.
const nap = () => `sleep ${700000 + Math.floor(Math.random() * 99999)}`;
const search = (page) => page.getByRole("searchbox", { name: "Search processes" });

async function startCommand(page, command) {
  await page.getByRole("button", { name: "Start a command" }).click();
  const dialog = page.getByRole("dialog", { name: "Start a command" });
  await dialog.getByLabel("Command").fill(command);
  await dialog.getByRole("button", { name: "Start" }).click();
  await expect(dialog).toHaveCount(0);
  await expect(page.locator(".lg-toast").filter({ hasText: /^Started/ }).first()).toBeVisible();
}

test("lists processes, sorted by CPU, and sorts and searches", async ({ page, server, cspErrors }) => {
  await openProcesses(page, server);
  await expect(page.locator("th.sa-proc-cpu")).toHaveAttribute("aria-sort", "descending");
  const cpus = await page.locator("td.sa-proc-cpu").evaluateAll((els) => els.map((e) => parseFloat(e.textContent)));
  expect(cpus).toEqual([...cpus].sort((a, b) => b - a));
  await page.locator("th.sa-proc-pid").getByRole("button").click();
  await expect(page.locator("th.sa-proc-pid")).toHaveAttribute("aria-sort", "ascending");
  const pids = await page.locator("td.sa-proc-pid").evaluateAll((els) => els.map((e) => Number(e.textContent)));
  expect(pids).toEqual([...pids].sort((a, b) => a - b));
  // a process that lives as long as the test: the newest one in the list is often a tool that
  // has ended by the next refresh
  expect(pids).toContain(server.harness_pid);
  await search(page).fill(String(server.harness_pid));
  // the PID finds its process; other processes whose command line holds the same digits (a port or
  // an id on a busy machine) may be listed too
  await expect(page.locator(`.sa-proc[data-pid="${server.harness_pid}"]`)).toHaveCount(1);
  await expect(page.locator(".sa-proc-count")).toContainText(/\d+ shown/);
  await search(page).fill("no-such-process-anywhere");
  await expect(page.locator(".lg-state-title").getByText("No process matches")).toBeVisible();
  expect(cspErrors).toEqual([]);
});

test("start a command, then end it after a confirmation", async ({ page, server }) => {
  await openProcesses(page, server);
  const cmd = nap();
  await startCommand(page, cmd);
  await search(page).fill(cmd);
  const row = page.locator(".sa-proc").filter({ hasText: cmd });
  await expect(row).toHaveCount(1);
  await row.getByRole("button", { name: /^End sleep/ }).click();
  const dialog = page.getByRole("dialog", { name: "End sleep?" });
  await expect(dialog.getByText(cmd)).toBeVisible();
  await dialog.getByRole("button", { name: "End", exact: true }).click();
  await expect(page.locator(".lg-toast").filter({ hasText: "sleep was asked to end" })).toBeVisible();
  await expect(row).toHaveCount(0, { timeout: 8000 });
});

test("details show the full command, and Force end stops it", async ({ page, server }) => {
  await openProcesses(page, server);
  const cmd = nap();
  await startCommand(page, cmd);
  await search(page).fill(cmd);
  const row = page.locator(".sa-proc").filter({ hasText: cmd });
  await row.getByRole("button", { name: /^Details of sleep/ }).click();
  const details = page.getByRole("dialog", { name: "sleep" });
  await expect(details.getByText("Parent", { exact: true })).toBeVisible();
  await expect(details.locator(".sa-proc-cmd-full")).toHaveText(cmd);
  await details.getByRole("button", { name: /^End sleep/ }).click();
  await page.getByRole("dialog", { name: "End sleep?" }).getByRole("button", { name: "Force end" }).click();
  await expect(page.locator(".lg-toast").filter({ hasText: "sleep was stopped" })).toBeVisible();
  await expect(row).toHaveCount(0, { timeout: 8000 });
});

test("a command line is only ever text", async ({ page, server }) => {
  await openProcesses(page, server);
  const cmd = `import time; time.sleep(${nap().split(" ")[1]})`;
  await startCommand(page, `python3 -c "${cmd}" "<img src=x onerror=window.pwned=1>"`);
  await search(page).fill(cmd);
  await expect(page.locator(".sa-proc").filter({ hasText: "<img src=x" })).toHaveCount(1);
  await expect(page.locator(".sa-procs img")).toHaveCount(0);
  expect(await page.evaluate(() => window.pwned)).toBeUndefined();
  const row = page.locator(".sa-proc").filter({ hasText: "<img src=x" });
  await row.getByRole("button", { name: /^End / }).click();
  await page.getByRole("dialog", { name: /^End / }).getByRole("button", { name: "End", exact: true }).click();
  await expect(row).toHaveCount(0, { timeout: 8000 });
});

test("a command that doesn't exist says so in the dialog", async ({ page, server }) => {
  await openProcesses(page, server);
  await page.getByRole("button", { name: "Start a command" }).click();
  const dialog = page.getByRole("dialog", { name: "Start a command" });
  await dialog.getByLabel("Command").fill("no-such-program-sa-ui");
  await dialog.getByRole("button", { name: "Start" }).click();
  await expect(dialog.getByText("There is no program called no-such-program-sa-ui.")).toBeVisible();
  await expect(dialog.getByLabel("Command")).toHaveAttribute("aria-invalid", "true");
});

test("another user's process needs administrator rights", async ({ page, server }) => {
  test.skip(process.getuid && process.getuid() === 0, "root may end anything");
  await openProcesses(page, server);
  await page.getByRole("button", { name: "Pause" }).click();
  const pid = await page.locator(".sa-proc").evaluateAll((rows, me) => {
    const theirs = rows.find((r) => r.querySelector("td.sa-proc-user").textContent !== me && r.dataset.pid !== "1");
    return theirs && theirs.dataset.pid;
  }, ME);
  test.skip(!pid, "no other user's process here");
  const end = page.locator(`.sa-proc[data-pid="${pid}"] .sa-proc-end`);
  await expect(end).toHaveAttribute("aria-disabled", "true");
  await end.click({ force: true });  // aria-disabled: Playwright waits otherwise
  await expect(page.locator(".lg-toast").filter({ hasText: "administrator rights" })).toBeVisible();
  await expect(page.getByRole("dialog")).toHaveCount(0);
});

test("on Windows: End says what it does, an unknown owner is locked, and a command can be started", async ({ page, server }) => {
  const row = (o) => ({ ppid: 0, cpu_pct: 0, mem: 1e6, command: o.name, start: "1", path: null, files_path: null, ...o });
  await page.route("**/api/system", async (route) => {
    const body = await (await route.fetch()).json();
    await route.fulfill({ json: { ...body, os: "Windows", start_commands: true, features: { ...body.features, terminal: false } } });
  });
  await page.route("**/api/processes*", (route) => route.fulfill({ json: { me: "ann", elevated: false, total_mem: 8e9, processes: [
    row({ pid: 100, name: "notepad.exe", user: "ann" }), row({ pid: 200, name: "spoolsv.exe", user: null }),
  ] } }));
  await openProcesses(page, server);
  await expect(page.getByRole("button", { name: "Start a command" })).toBeVisible();
  const theirs = page.locator('tr[data-pid="200"]');
  await expect(theirs).toContainText("Unknown");
  await expect(theirs.locator(".sa-proc-end")).toHaveAttribute("aria-disabled", "true");
  await page.locator('tr[data-pid="100"] .sa-proc-end').click();
  await expect(page.getByRole("dialog")).toContainText("End asks its window to close");
});

test("refreshes by itself with auto=1, and Pause stops it", async ({ page, server }) => {
  const asks = [];
  page.on("request", (r) => { if (r.url().includes("/api/processes")) asks.push(r.url()); });
  await openProcesses(page, server);
  await expect.poll(() => asks.filter((u) => u.endsWith("?auto=1")).length, { timeout: 8000 }).toBeGreaterThan(0);
  await page.getByRole("button", { name: "Pause" }).click();
  await expect(page.getByRole("button", { name: "Resume" })).toHaveAttribute("aria-pressed", "true");
  const before = asks.length;
  await page.waitForTimeout(4000);
  expect(asks.length).toBe(before);
});

test.describe("with the terminal turned off", () => {
  test.use({ serverSettings: { FEATURES: { terminal: false } } });
  test("there is no Start a command", async ({ page, server }) => {
    await openProcesses(page, server);
    await expect(page.getByRole("button", { name: "Start a command" })).toHaveCount(0);
  });
});

test("fits a phone without sideways scrolling, and sorts there too", async ({ page, server }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await openProcesses(page, server);
  const sortBy = page.getByLabel("Sort by");
  await expect(sortBy).toBeVisible();
  await sortBy.selectOption("mem");
  const mems = await page.locator(".sa-proc").evaluateAll((rows) => rows.map((r) => r.dataset.mem).map(Number));
  expect(mems).toEqual([...mems].sort((a, b) => b - a));
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  const end = page.locator(".sa-proc-end").first();
  const box = await end.boundingBox();
  expect(box.height).toBeGreaterThanOrEqual(43.9);  // 44 px, give or take rounding
});

test("the details dialog: × in the corner, CPU and memory, copy the command", async ({ page, server, cspErrors }) => {
  await openProcesses(page, server);
  const cmd = nap();
  await startCommand(page, cmd);
  await search(page).fill(cmd);
  const row = page.locator(".sa-proc").filter({ hasText: cmd });
  const pid = await row.getAttribute("data-pid");
  await row.getByRole("button", { name: /^Details of sleep/ }).click();
  const details = page.getByRole("dialog", { name: "sleep" });
  await expect(details.getByRole("button", { name: "Close", exact: true })).toHaveCount(1);
  await expect(details.getByText("Close", { exact: true })).toHaveCount(0);  // no text button, only ×
  const x = await details.getByRole("button", { name: "Close", exact: true }).boundingBox();
  const box = await details.boundingBox();
  expect(x.x + x.width).toBeGreaterThan(box.x + box.width - 40);   // in the top-right corner
  expect(x.y).toBeLessThan(box.y + 40);
  // Layout size, not the box mid-way through the dialog's scale-in.
  const xSize = await details.getByRole("button", { name: "Close", exact: true }).evaluate((el) => [el.offsetWidth, el.offsetHeight]);
  expect(Math.min(...xSize)).toBeGreaterThanOrEqual(44);
  await expect(details.locator(".sa-proc-sub")).toHaveText(new RegExp(`PID ${pid}`));
  await expect(details.locator(".sa-proc-tile")).toHaveCount(2);
  await expect(details.locator(".sa-proc-tile").first()).toContainText("CPU");
  await expect(details.locator(".sa-proc-tile").last()).toContainText(/Memory[\s\S]*% of RAM/);
  await page.context().grantPermissions(["clipboard-read", "clipboard-write"]);
  await details.getByRole("button", { name: "Copy the command line" }).click();
  await expect(page.locator(".lg-toast").filter({ hasText: "Command line copied" })).toBeVisible();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(cmd);
  await details.getByRole("button", { name: "Close", exact: true }).click();
  await expect(details).toHaveCount(0);
  await row.getByRole("button", { name: /^Details of sleep/ }).click();
  await page.keyboard.press("Escape");
  await expect(details).toHaveCount(0);
  await row.getByRole("button", { name: /^End sleep/ }).click();
  await page.getByRole("dialog", { name: "End sleep?" }).getByRole("button", { name: "Force end" }).click();
  expect(cspErrors).toEqual([]);
});

test("the details dialog keeps CPU and memory up to date, and says when the process ends", async ({ page, server }) => {
  let round = 0;
  const proc = (cpu, mem) => ({ pid: 4242, ppid: 1, name: "busyapp", user: ME, cpu_pct: cpu, mem, command: "/opt/busyapp --run", start: "77" });
  await page.route("**/api/processes*", (route) => {
    round += 1;
    const processes = round <= 1 ? [proc(1.5, 100 * 1024 * 1024)] : round === 2 ? [proc(42.5, 512e6)] : [];
    return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ me: ME, elevated: false, total_mem: 8e9, processes }) });
  });
  await login(page, server);
  await page.getByRole("link", { name: "Processes" }).first().click();
  await page.getByRole("button", { name: "Details of busyapp, PID 4242" }).click();
  const dialog = page.getByRole("dialog", { name: "busyapp" });
  const cpu = dialog.locator(".sa-proc-tile").first();
  await expect(cpu.locator(".sa-proc-tile-value")).toHaveText("1.5 %");
  // The next refresh (every 3 s) shows in the open dialog.
  await expect(cpu.locator(".sa-proc-tile-value")).toHaveText("42.5 %", { timeout: 6000 });
  await expect(cpu.locator(".sa-proc-meter-fill")).toHaveAttribute("style", /width: 43%/);
  await expect(dialog.locator(".sa-proc-tile").nth(1).locator(".sa-proc-tile-value")).toHaveText("512 MB");
  await expect(dialog.locator(".sa-proc-tile").nth(1).locator(".sa-proc-tile-note")).toHaveText("6.4 % of RAM");
  // Then the process is gone: the dialog says so and End is off.
  await expect(dialog.getByText("This process has ended.")).toBeVisible({ timeout: 6000 });
  await expect(dialog.getByRole("button", { name: /End/ })).toBeDisabled();
});

test("a refresh that misses the process once doesn't leave the dialog saying it ended", async ({ page, server }) => {
  let round = 0;
  const proc = { pid: 4343, ppid: 1, name: "flicker", user: ME, cpu_pct: 3, mem: 1e6, command: "/opt/flicker", start: "88" };
  await page.route("**/api/processes*", (route) => {
    round += 1;
    const processes = round === 2 ? [] : [{ ...proc, cpu_pct: round }];
    return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ me: ME, elevated: false, total_mem: 8e9, processes }) });
  });
  await login(page, server);
  await page.getByRole("link", { name: "Processes" }).first().click();
  await page.getByRole("button", { name: "Details of flicker, PID 4343" }).click();
  const dialog = page.getByRole("dialog", { name: "flicker" });
  await expect(dialog.getByText("This process has ended.")).toBeVisible({ timeout: 6000 });
  await expect(dialog.locator(".sa-proc-tile-value").first()).toHaveText("3.0 %", { timeout: 6000 });
  await expect(dialog.getByText("This process has ended.")).toBeHidden();
  await expect(dialog.getByRole("button", { name: /End/ })).toBeEnabled();
});

test.describe("Go to file", () => {
  test.use({ serverSettings: { FILE_ROOT: "/" } });
  test("opens Files at the program's folder with the program marked", async ({ page, server }) => {
    await openProcesses(page, server);
    const cmd = nap();
    await startCommand(page, cmd);
    await search(page).fill(cmd);
    await page.locator(".sa-proc").filter({ hasText: cmd }).getByRole("button", { name: /^Details of sleep/ }).click();
    const details = page.getByRole("dialog", { name: "sleep" });
    await expect(details.getByText("Program", { exact: true })).toBeVisible();
    // the real program: /bin/sleep, or a shared one where sleep is a link to it (uutils coreutils
    // on newer Ubuntu)
    const program = details.locator('dt:text-is("Program") + dd');
    await expect(program).toHaveText(/^\/.*\/[^/]+$/);
    const parts = (await program.textContent()).trim().split("/");
    await details.getByRole("button", { name: "Go to file" }).click();
    await expect(page.getByRole("heading", { name: "Files", level: 1 })).toBeVisible();
    await expect(page).toHaveURL(/#\/files$/);
    await expect(page.locator(".sa-crumb-current")).toHaveText(parts[parts.length - 2]);
    const target = page.locator(`.sa-file[data-name="${parts[parts.length - 1]}"]`);
    await expect(target).toHaveClass(/sa-file-reveal/);
    await expect(target.locator(".sa-file-name")).toBeFocused();
  });
});

test.describe("Go to file outside FILE_ROOT", () => {
  test.use({ serverSettings: { FILE_ROOT: os.tmpdir() } });
  test("says why there is no Go to file", async ({ page, server }) => {
    await openProcesses(page, server);
    const cmd = nap();
    await startCommand(page, cmd);
    await search(page).fill(cmd);
    await page.locator(".sa-proc").filter({ hasText: cmd }).getByRole("button", { name: /^Details of sleep/ }).click();
    const details = page.getByRole("dialog", { name: "sleep" });
    await expect(details.getByText("Outside the folder Files shows (FILE_ROOT).")).toBeVisible();
    await expect(details.getByRole("button", { name: "Go to file" })).toHaveCount(0);
  });
});

test("when the focused process ends, the focus goes to the search box, not the page", async ({ page, server }) => {
  let round = 0;
  const proc = (pid, name) => ({ pid, ppid: 1, name, user: ME, cpu_pct: 1, mem: 1e6, command: name, start: String(pid) });
  await page.route("**/api/processes*", (route) => {
    round += 1;
    const processes = round <= 1 ? [proc(4242, "goneapp"), proc(4343, "stayapp")] : [proc(4343, "stayapp")];
    return route.fulfill({ json: { me: ME, elevated: false, total_mem: 8e9, processes } });
  });
  await login(page, server);
  await page.getByRole("link", { name: "Processes" }).first().click();
  await page.getByRole("button", { name: "Details of goneapp, PID 4242" }).focus();
  await expect(page.getByRole("button", { name: "Details of goneapp, PID 4242" })).toHaveCount(0, { timeout: 6000 });
  await expect(search(page)).toBeFocused();
});
