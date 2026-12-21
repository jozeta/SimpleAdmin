// Browser tests for Processes' Ports view, the process tree and the details' new sections.
import os from "node:os";
import { test, expect, login } from "./fixtures.js";

const ME = os.userInfo().username;

const proc = (pid, name, ppid, extra = {}) => ({ pid, ppid, name, user: ME, cpu_pct: 1, mem: 1e6, command: `/opt/${name}`, start: String(pid), path: null, files_path: null, ...extra });
const PROCS = [proc(1, "init", 0, { user: "root" }), proc(500, "web", 1), proc(510, "worker", 500), proc(520, "helper", 500), proc(600, "db", 1)];
const port = (o) => ({ proto: "tcp", family: 4, local: "0.0.0.0", local_port: 80, remote: null, remote_port: null, state: "listen", pid: 500, name: "web", user: ME, ...o });
const PORTS = [
  port({}),
  port({ family: 6, local: "::1", local_port: 5432, pid: 600, name: "db" }),
  port({ proto: "udp", local_port: 5353, pid: null, name: null, user: "root" }),
  port({ local: "10.0.0.5", local_port: 80, remote: "10.0.0.9", remote_port: 54321, state: "established" }),
];
const INFO = {
  pid: 500, ppid: 1, parent: { pid: 1, name: "init" }, children: [{ pid: 510, name: "worker" }, { pid: 520, name: "helper" }],
  command: "/opt/web --serve", cwd: "/srv/web", cwd_files_path: "srv/web", started: 1766300000, user: ME, threads: 7,
  files: [{ fd: 0, path: "/dev/null" }, { fd: 3, path: "socket:[23456]" }], files_total: 2, files_note: null,
};

// Fake answers for the processes routes; info(pid) gives the details per PID.
async function fake(page, { ports = { ports: PORTS, complete: false }, info = () => INFO, processes = PROCS } = {}) {
  const asked = [];
  await page.route(/\/api\/processes(\/ports|\/info)?(\?.*)?$/, (route) => {
    const url = new URL(route.request().url());
    asked.push(url.pathname + url.search);
    if (url.pathname.endsWith("/ports")) return route.fulfill({ json: ports });
    if (url.pathname.endsWith("/info")) {
      const body = info(Number(url.searchParams.get("pid")));
      return route.fulfill(body.status ? { status: body.status, json: body.json } : { json: body });
    }
    return route.fulfill({ json: { me: ME, elevated: false, total_mem: 8e9, processes } });
  });
  return asked;
}

async function open(page, server, hash = "#/processes") {
  await login(page, server);
  await page.goto(`${server.base_url}/${hash}`);
  await expect(page.getByRole("heading", { name: "Processes", level: 1 })).toBeVisible();
}

test("Ports: listening only by default, a filter, the note, and the view kept in the address", async ({ page, server, cspErrors }) => {
  const asked = await fake(page);
  await open(page, server);
  await page.locator(".sa-proc-views").getByText("Ports", { exact: true }).click();
  await expect(page).toHaveURL(/#\/processes\?view=ports$/);
  const rows = page.locator(".sa-port");
  await expect(rows).toHaveCount(3);  // the established one is hidden
  await expect(page.getByText("Run as root to see which program owns every port.")).toBeVisible();
  await expect(rows.nth(1)).toContainText("[::1]:5432");
  await expect(rows.nth(2).locator(".sa-port-prog")).toHaveText("Unknown");
  await page.getByLabel("Listening only").uncheck();
  await expect(rows).toHaveCount(4);
  await expect(rows.nth(3)).toContainText("10.0.0.9:54321");
  await expect(rows.nth(3)).toContainText("Established");
  await page.getByRole("searchbox", { name: "Filter ports" }).fill("[::1]");
  await expect(rows).toHaveCount(1);
  await page.getByRole("searchbox", { name: "Filter ports" }).fill("nothing-like-it");
  await expect(page.getByText("No port matches")).toBeVisible();
  // the refresh asks with auto=1
  await expect.poll(() => asked.filter((u) => u === "/api/processes/ports?auto=1").length, { timeout: 8000 }).toBeGreaterThan(0);
  await page.reload();
  await expect(page.getByRole("radio", { name: "Ports" })).toBeChecked();
  await expect(page.locator(".sa-port").first()).toBeVisible();
  await page.locator(".sa-proc-views").getByText("Programs", { exact: true }).click();
  await expect(page).toHaveURL(/#\/processes$/);
  await expect(page.locator(".sa-proc")).toHaveCount(PROCS.length);
  expect(cspErrors).toEqual([]);
});

test("Ports: the program opens its details, and End asks first", async ({ page, server }) => {
  await fake(page);
  await open(page, server, "#/processes?view=ports");
  await page.locator(".sa-port").first().getByRole("button", { name: "Details of web, PID 500" }).click();
  const dialog = page.getByRole("dialog", { name: "web" });
  await expect(dialog.locator(".sa-proc-cmd-full")).toHaveText("/opt/web");
  await page.keyboard.press("Escape");
  await page.locator(".sa-port").first().getByRole("button", { name: "End web, PID 500" }).click();
  await expect(page.getByRole("dialog", { name: "End web?" })).toBeVisible();
});

test("Ports: an error and nothing listening each say so", async ({ page, server }) => {
  let fail = true;
  await page.route(/\/api\/processes\/ports(\?.*)?$/, (route) => (fail
    ? route.fulfill({ status: 503, json: { error: "busy", message: "The system took too long to answer. Try again." } })
    : route.fulfill({ json: { ports: [], complete: true } })));
  await open(page, server, "#/processes?view=ports");
  await expect(page.getByText("Couldn't load the ports")).toBeVisible();
  await expect(page.getByText("The system took too long to answer. Try again.")).toBeVisible();
  fail = false;
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.getByText("Nothing is listening on a port.")).toBeVisible();
  await expect(page.getByText("Run as root to see which program owns every port.")).toHaveCount(0);
});

test("Ports: the real server's own port is there", async ({ page, server }) => {
  const port = new URL(server.base_url).port;
  await open(page, server, "#/processes?view=ports");
  await page.getByRole("searchbox", { name: "Filter ports" }).fill(`:${port}`);
  const row = page.locator(".sa-port").filter({ hasText: `:${port}` }).first();
  await expect(row).toContainText("Listening");
  await expect(row.getByRole("button", { name: new RegExp(`^Details of .*, PID ${server.pid}$`) })).toBeVisible();
});

test("Tree: children under their parent, indented, sorted among siblings", async ({ page, server }) => {
  await fake(page);
  await open(page, server);
  await page.locator("th.sa-proc-name").getByRole("button").click();  // name, A to Z
  await page.getByLabel("Tree").check();
  const order = () => page.locator(".sa-proc").evaluateAll((rows) => rows.map((r) => `${r.dataset.depth}:${r.dataset.pid}`));
  await expect.poll(order).toEqual(["0:1", "1:600", "1:500", "2:520", "2:510"]);
  const indent = (pid) => page.locator(`.sa-proc[data-pid="${pid}"] .sa-proc-name-cell`).evaluate((el) => parseFloat(getComputedStyle(el).paddingLeft));
  expect(await indent(510)).toBeGreaterThan(await indent(500));
  await page.getByLabel("Tree").uncheck();
  await expect.poll(order).toEqual(["0:600", "0:520", "0:1", "0:500", "0:510"]);
});

test("Details: parent, children, working folder, open files and connections", async ({ page, server, cspErrors }) => {
  await fake(page, { info: (pid) => (pid === 500 ? INFO : { ...INFO, pid, ppid: 500, parent: { pid: 500, name: "web" }, children: [], files: [], files_total: 0, cwd: null, cwd_files_path: null }) });
  await open(page, server);
  await page.getByRole("button", { name: "Details of web, PID 500" }).click();
  const dialog = page.getByRole("dialog", { name: "web" });
  await expect(dialog.getByText("Started", { exact: true })).toBeVisible();
  await expect(dialog.locator("dd").filter({ hasText: /^7$/ })).toBeVisible();  // threads
  await expect(dialog.locator(".sa-pinfo-files li")).toHaveCount(2);
  await expect(dialog.locator(".sa-pinfo-files")).toContainText("socket:[23456]");
  await expect(dialog.getByText("2 open files")).toBeVisible();
  await expect(dialog.getByText("/srv/web")).toBeVisible();
  await expect(dialog.locator(".sa-pinfo-conns li")).toHaveCount(2);
  await expect(dialog.locator(".sa-pinfo-conns")).toContainText("10.0.0.9:54321");
  await expect(dialog.getByRole("button", { name: "Details of init, PID 1" })).toBeVisible();
  await dialog.getByRole("button", { name: "Details of worker, PID 510" }).click();
  const child = page.getByRole("dialog", { name: "worker" });
  await expect(child).toBeVisible();
  await expect(dialog).toHaveCount(0);
  await expect(child.getByText("No open files.")).toBeVisible();
  await expect(child.getByText(/^No network connections/)).toBeVisible();
  expect(cspErrors).toEqual([]);
});

test("Details: Go to the working folder opens Files there", async ({ page, server }) => {
  await fake(page, { info: () => ({ ...INFO, cwd: "/tmp", cwd_files_path: "tmp" }) });
  await open(page, server);
  await page.getByRole("button", { name: "Details of web, PID 500" }).click();
  await page.getByRole("dialog", { name: "web" }).getByRole("button", { name: "Go to the working folder" }).click();
  await expect(page.getByRole("heading", { name: "Files", level: 1 })).toBeVisible();
  await expect(page.locator('.sa-file[data-name="tmp"]')).toHaveClass(/sa-file-reveal/);
});

test("Details: another user's program says why its files are missing, and an error says so", async ({ page, server }) => {
  await fake(page, { info: (pid) => (pid === 1
    ? { ...INFO, pid: 1, ppid: 0, parent: null, children: [], cwd: null, cwd_files_path: null, files: [], files_total: null, files_note: "Run as root to see this program's open files." }
    : { status: 409, json: { error: "changed", message: "That process has ended and its number now belongs to another one. Refresh the list." } }) });
  await open(page, server);
  await page.getByRole("button", { name: "Details of init, PID 1" }).click();
  let dialog = page.getByRole("dialog", { name: "init" });
  await expect(dialog.getByText("Run as root to see this program's open files.")).toBeVisible();
  await page.keyboard.press("Escape");
  await page.getByRole("button", { name: "Details of db, PID 600" }).click();
  dialog = page.getByRole("dialog", { name: "db" });
  await expect(dialog.getByText("That process has ended and its number now belongs to another one.", { exact: false })).toBeVisible();
});

test("Details of a real process: its working folder and open files", async ({ page, server }) => {
  await open(page, server);
  await page.getByRole("searchbox", { name: "Search processes" }).fill(String(server.pid));
  await page.locator(`.sa-proc[data-pid="${server.pid}"]`).getByRole("button", { name: /^Details of / }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByText(/^\d+ open files?$/)).toBeVisible();
  await expect(dialog.locator(".sa-pinfo-conns li").first()).toContainText("Listening");
});

test("Ports fit a phone without sideways scrolling", async ({ page, server }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await fake(page);
  await open(page, server, "#/processes?view=ports");
  await page.getByLabel("Listening only").uncheck();
  await expect(page.locator(".sa-port")).toHaveCount(4);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  const box = await page.locator(".sa-port .sa-proc-end").first().boundingBox();
  expect(box.height).toBeGreaterThanOrEqual(43.9);
});

test("switching to Ports while the list is still loading loads the ports straight after", async ({ page, server }) => {
  let first = true;
  await page.route(/\/api\/processes(\/ports)?(\?.*)?$/, async (route) => {
    const url = new URL(route.request().url());
    if (url.pathname.endsWith("/ports")) return route.fulfill({ json: { ports: PORTS, complete: true } });
    if (first) {
      first = false;
      await new Promise((r) => setTimeout(r, 1200));
    }
    return route.fulfill({ json: { me: ME, elevated: false, total_mem: 8e9, processes: PROCS } });
  });
  await login(page, server);
  await page.goto(`${server.base_url}/#/processes`);
  await page.locator(".sa-proc-views").getByText("Ports", { exact: true }).click();
  // well before the next refresh (3 s after the slow load ends)
  await expect(page.locator(".sa-port").first()).toBeVisible({ timeout: 2500 });
});

test("switching to Programs while the first ports load fails shows the programs, without an error", async ({ page, server }) => {
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.route(/\/api\/processes(\/ports)?(\?.*)?$/, async (route) => {
    const url = new URL(route.request().url());
    if (url.pathname.endsWith("/ports")) {
      await new Promise((r) => setTimeout(r, 1000));
      return route.fulfill({ status: 503, json: { error: "timeout", message: "lsof took too long." } });
    }
    await new Promise((r) => setTimeout(r, 1000));
    return route.fulfill({ json: { me: ME, elevated: false, total_mem: 8e9, processes: PROCS } });
  });
  await login(page, server);
  await page.goto(`${server.base_url}/#/processes?view=ports`);
  await page.locator(".sa-proc-views").getByText("Programs", { exact: true }).click();
  await expect(page.locator(".sa-proc")).toHaveCount(PROCS.length, { timeout: 2800 });
  expect(errors).toEqual([]);
});

test("a refresh queued behind a running load still goes out as a refresh (auto=1)", async ({ page, server }) => {
  const asked = [];
  let first = true;
  await page.route(/\/api\/processes(\?.*)?$/, async (route) => {
    const url = new URL(route.request().url());
    asked.push(url.search);
    if (first) {
      first = false;
      await new Promise((r) => setTimeout(r, 1200));
    }
    return route.fulfill({ json: { me: ME, elevated: false, total_mem: 8e9, processes: PROCS } });
  });
  await login(page, server);
  await page.goto(`${server.base_url}/#/processes`);
  await expect.poll(() => asked.length).toBe(1);
  // the tab coming back asks for a refresh while the first load still runs
  await page.evaluate(() => document.dispatchEvent(new Event("visibilitychange")));
  await expect.poll(() => asked.length, { timeout: 2500 }).toBe(2);
  expect(asked[1]).toBe("?auto=1");
});
