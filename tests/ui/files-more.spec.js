// Browser tests for Files' search, multi-select and permissions editor, against the real server
// with a temporary FILE_ROOT that each test fills afresh.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { test, expect, login, fetchReal } from "./fixtures.js";

const ROOT = fs.mkdtempSync(path.join(os.tmpdir(), "sa-files-more-"));
const HOSTILE = "<img src=x onerror=alert(1)>.txt";

test.use({ serverSettings: { FILE_ROOT: ROOT } });

test.beforeEach(() => {
  for (const name of fs.readdirSync(ROOT)) fs.rmSync(path.join(ROOT, name), { recursive: true, force: true });
  fs.mkdirSync(path.join(ROOT, "docs", "deep"), { recursive: true });
  fs.mkdirSync(path.join(ROOT, "dest"));
  fs.writeFileSync(path.join(ROOT, "docs", "notes.txt"), "line one\nthe needle is here\n");
  fs.writeFileSync(path.join(ROOT, "docs", "deep", "report.log"), "x");
  fs.writeFileSync(path.join(ROOT, "docs", ".secret-report"), "x");
  fs.writeFileSync(path.join(ROOT, "a.txt"), "A");
  fs.writeFileSync(path.join(ROOT, "b.txt"), "B");
  fs.writeFileSync(path.join(ROOT, "c.txt"), "C");
  fs.writeFileSync(path.join(ROOT, HOSTILE), "x");
  fs.chmodSync(path.join(ROOT, "a.txt"), 0o644);
});

test.afterAll(() => fs.rmSync(ROOT, { recursive: true, force: true }));

async function openFiles(page, server) {
  await login(page, server);
  await page.locator(".sa-sidebar, .sa-tabbar").getByRole("link", { name: "Files" }).filter({ visible: true }).click();
  await expect(page.getByRole("heading", { name: "Files", level: 1 })).toBeVisible();
  await expect(page.locator(".sa-file").first()).toBeVisible();
}

const rowOf = (page, name) => page.locator(`.sa-file[data-name="${name.replace(/"/g, '\\"')}"]`);
const names = (page) => page.locator(".sa-files .sa-file").evaluateAll((els) => els.map((e) => e.dataset.name));
const modKey = process.platform === "darwin" ? "Meta" : "Control";

test.describe("search", () => {
  test("finds names below the folder, hides hidden ones, opens a result and goes back", async ({ page, server, cspErrors }) => {
    await openFiles(page, server);
    const box = page.getByRole("searchbox", { name: "Search in this folder" });
    await box.fill("report");
    await box.press("Enter");
    const results = page.locator(".sa-results .sa-result");
    await expect(results).toHaveCount(1);
    await expect(results.first()).toHaveAttribute("data-path", "docs/deep/report.log");
    await expect(page.getByRole("status").filter({ hasText: "1 result for “report”" })).toBeVisible();
    await expect(page.getByText("1 hidden item not shown.")).toBeVisible();
    await page.getByLabel("Show hidden files").check();
    await expect(results).toHaveCount(2);
    await box.press("Escape");
    await expect(rowOf(page, "a.txt")).toBeVisible();
    await expect(box).toHaveValue("");

    await box.fill("*.log");
    await box.press("Enter");
    await results.first().getByRole("button").click();
    await expect(page.locator("dialog.sa-editor")).toBeVisible();
    expect(cspErrors).toEqual([]);
  });

  test("contents with a snippet; a folder result opens the folder", async ({ page, server }) => {
    await openFiles(page, server);
    const box = page.getByRole("searchbox", { name: "Search in this folder" });
    await page.getByLabel("Search contents too").check();
    await box.fill("NEEDLE");
    await box.press("Enter");
    const hit = page.locator('.sa-result[data-path="docs/notes.txt"]');
    await expect(hit.locator(".sa-result-snippet")).toHaveText("Line 2: the needle is here");
    await page.getByLabel("Search contents too").uncheck();
    await box.fill("deep");
    await box.press("Enter");
    await page.getByRole("button", { name: "Open folder docs/deep" }).click();
    await expect(page.locator(".sa-crumb-current")).toHaveText("deep");
    await expect(rowOf(page, "report.log")).toBeVisible();
    await expect(box).toHaveValue("");
  });

  test("nothing found, and a hostile name stays text", async ({ page, server }) => {
    await openFiles(page, server);
    const box = page.getByRole("searchbox", { name: "Search in this folder" });
    await box.fill("zzz-nothing");
    await box.press("Enter");
    await expect(page.getByText("Nothing matches “zzz-nothing”")).toBeVisible();
    await box.fill("onerror");
    await box.press("Enter");
    await expect(page.locator(".sa-result .sa-file-label")).toHaveText(HOSTILE);
    await expect(page.locator(".sa-files img")).toHaveCount(0);
    await page.getByRole("button", { name: "Back to the folder" }).click();
    await expect(rowOf(page, "a.txt")).toBeVisible();
  });

  test("a slow search can be cancelled, on the server too", async ({ page, server }) => {
    await openFiles(page, server);
    const ids = [];
    await page.route("**/api/files/search?*", (route) => ids.push(new URL(route.request().url()).searchParams.get("id")));  // never answers
    const cancels = [];
    await page.route("**/api/files/search/cancel", (route) => {
      cancels.push(route.request().postDataJSON());
      route.fulfill({ status: 204 });
    });
    const box = page.getByRole("searchbox", { name: "Search in this folder" });
    await box.fill("a");
    await box.press("Enter");
    await expect(page.getByText(/^Searching /)).toBeVisible();
    await page.getByRole("button", { name: "Cancel" }).click();
    await expect(rowOf(page, "a.txt")).toBeVisible();
    await expect.poll(() => cancels.length).toBe(1);
    expect(ids[0]).toMatch(/^[A-Za-z0-9_-]{8,64}$/);
    expect(cancels[0]).toEqual({ id: ids[0] });

    // leaving Files while a search runs cancels it too
    await box.fill("b");
    await box.press("Enter");
    await expect(page.getByText(/^Searching /)).toBeVisible();
    await page.locator(".sa-sidebar").getByRole("link", { name: "Dashboard" }).click();
    await expect.poll(() => cancels.length).toBe(2);
    expect(cancels[1]).toEqual({ id: ids[1] });
  });

  test("a finished search isn't cancelled when going back to the folder", async ({ page, server }) => {
    const cancels = [];
    await page.route("**/api/files/search/cancel", (route) => {
      cancels.push(1);
      route.fulfill({ status: 204 });
    });
    await openFiles(page, server);
    const box = page.getByRole("searchbox", { name: "Search in this folder" });
    await box.fill("a.txt");
    await box.press("Enter");
    await expect(page.locator(".sa-result")).toHaveCount(1);
    await box.press("Escape");
    await expect(rowOf(page, "a.txt")).toBeVisible();
    expect(cancels).toEqual([]);
  });
});

test.describe("multi-select", () => {
  test("ticks, Shift-click range, select all and Escape", async ({ page, server }) => {
    await openFiles(page, server);
    await expect(page.getByRole("toolbar", { name: "Selected items" })).toBeHidden();
    await rowOf(page, "a.txt").getByRole("checkbox", { name: "Select a.txt" }).check();
    const bar = page.getByRole("toolbar", { name: "Selected items" });
    await expect(bar).toContainText("1 item selected");
    await expect(page.getByRole("button", { name: "Upload" })).toBeHidden();
    await rowOf(page, "c.txt").getByRole("checkbox", { name: "Select c.txt" }).click({ modifiers: ["Shift"] });
    await expect(bar).toContainText("3 items selected");
    await expect(rowOf(page, "b.txt").getByRole("checkbox")).toBeChecked();
    await rowOf(page, "a.txt").locator(".sa-file-name").focus();
    await page.keyboard.press(`${modKey}+a`);
    await expect(bar).toContainText(`${(await names(page)).length} items selected`);
    await page.keyboard.press("Escape");
    await expect(bar).toBeHidden();
    await expect(page.getByRole("button", { name: "Upload" })).toBeVisible();
  });

  test("delete several asks with the count and names, then reports progress", async ({ page, server }) => {
    await openFiles(page, server);
    for (const n of ["a.txt", "b.txt", "c.txt"]) await rowOf(page, n).getByRole("checkbox").check();
    await page.getByRole("toolbar", { name: "Selected items" }).getByRole("button", { name: "Delete" }).click();
    const dialog = page.getByRole("dialog", { name: "Delete 3 items" });
    await expect(dialog.locator(".sa-batch-names li")).toHaveText(["a.txt", "b.txt", "c.txt"]);
    await dialog.getByRole("button", { name: "Delete" }).click();
    await expect(rowOf(page, "a.txt")).toHaveCount(0);
    await expect(rowOf(page, "c.txt")).toHaveCount(0);
    expect(fs.existsSync(path.join(ROOT, "b.txt"))).toBe(false);
    await expect(page.getByText("3 items deleted")).toBeVisible();
  });

  test("copy several into a folder, with a failure listed per item", async ({ page, server }) => {
    fs.writeFileSync(path.join(ROOT, "dest", "b.txt"), "already");
    await openFiles(page, server);
    for (const n of ["a.txt", "b.txt"]) await rowOf(page, n).getByRole("checkbox").check();
    await page.getByRole("toolbar", { name: "Selected items" }).getByRole("button", { name: "Copy to…" }).click();
    const picker = page.getByRole("dialog", { name: "Copy 2 items" });
    await picker.getByRole("button", { name: "dest" }).click();
    await expect(picker.locator(".sa-crumb-current")).toHaveText("dest");
    await picker.getByRole("button", { name: "Copy here" }).click();
    const report = page.getByRole("dialog", { name: "1 of 2 couldn't be copied" });
    await expect(report).toContainText("b.txt");
    await expect(report).toContainText("already there");
    expect(fs.readFileSync(path.join(ROOT, "dest", "a.txt"), "utf8")).toBe("A");
    expect(fs.readFileSync(path.join(ROOT, "dest", "b.txt"), "utf8")).toBe("already");
    await report.getByRole("button", { name: "Close" }).click();
    await expect(page.getByRole("toolbar", { name: "Selected items" })).toContainText("1 item selected");
  });

  test("move several", async ({ page, server }) => {
    await openFiles(page, server);
    for (const n of ["a.txt", "c.txt"]) await rowOf(page, n).getByRole("checkbox").check();
    await page.getByRole("toolbar", { name: "Selected items" }).getByRole("button", { name: "Move to…" }).click();
    const picker = page.getByRole("dialog", { name: "Move 2 items" });
    await picker.getByRole("button", { name: "dest" }).click();
    await expect(picker.locator(".sa-crumb-current")).toHaveText("dest");
    await picker.getByRole("button", { name: "Move here" }).click();
    await expect(page.getByText("2 items moved")).toBeVisible();
    expect(fs.readdirSync(path.join(ROOT, "dest")).sort()).toEqual(["a.txt", "c.txt"]);
  });
});

test.describe("permissions", () => {
  async function properties(page, name) {
    await rowOf(page, name).locator(".sa-file-name").click({ button: "right" });
    await page.locator(".sa-files-menu").getByRole("menuitem", { name: "Properties" }).click();
    return page.getByRole("dialog", { name });
  }

  test("edit read/write/execute with the octal value live", async ({ page, server }) => {
    await openFiles(page, server);
    const dialog = await properties(page, "a.txt");
    const value = dialog.locator(".sa-perm-value");
    await expect(value).toHaveText("0644 · rw-r--r--");
    await dialog.getByRole("checkbox", { name: "Owner can execute" }).check();
    await dialog.getByRole("checkbox", { name: "Others can read" }).uncheck();
    await expect(value).toHaveText("0740 · rwxr-----");
    await dialog.getByRole("button", { name: "Apply permissions" }).click();
    await expect(page.getByText("Permissions changed")).toBeVisible();
    expect(fs.statSync(path.join(ROOT, "a.txt")).mode & 0o7777).toBe(0o740);
  });

  test("everything inside asks first with the count", async ({ page, server }) => {
    await openFiles(page, server);
    const dialog = await properties(page, "docs");
    await dialog.getByRole("checkbox", { name: "Others can read" }).uncheck();
    await dialog.getByLabel("Also change everything inside").check();
    await dialog.getByRole("button", { name: "Apply permissions" }).click();
    await expect(dialog.getByText("Change 4 items inside docs too?")).toBeVisible();
    await dialog.getByRole("button", { name: "Change permissions" }).click();
    await expect(page.getByText("Permissions changed")).toBeVisible();
    expect(fs.statSync(path.join(ROOT, "docs", "notes.txt")).mode & 0o004).toBe(0);
  });

  test("owner change is locked without root", async ({ page, server }) => {
    test.skip(process.getuid && process.getuid() === 0, "runs as root");
    await openFiles(page, server);
    const dialog = await properties(page, "a.txt");
    await expect(dialog.getByLabel("Owner", { exact: true })).toHaveJSProperty("readOnly", true);
    const btn = dialog.getByRole("button", { name: "Change owner" });
    await expect(btn).toHaveAttribute("aria-disabled", "true");
    await btn.dispatchEvent("click");  // aria-disabled: Playwright won't click it, a person can
    await expect(page.getByText(/needs administrator rights/).first()).toBeVisible();
  });
});

test.describe("review fixes", () => {
  async function properties(page, name) {
    await rowOf(page, name).locator(".sa-file-name").click({ button: "right" });
    await page.locator(".sa-files-menu").getByRole("menuitem", { name: "Properties" }).click();
    return page.getByRole("dialog", { name });
  }

  test("a question asked is withdrawn when anything changes, so a later tick can't skip it", async ({ page, server }) => {
    // docs flagged as a system folder: Apply asks first
    await page.route("**/api/files/info?*", async (route) => {
      const res = await fetchReal(route);
      route.fulfill({ response: res, json: { ...(await res.json()), system: true } });
    });
    const sent = [];
    await page.route("**/api/files/chmod", (route) => {
      sent.push(route.request().postDataJSON());
      route.fulfill({ status: 200, json: { changed: 1, skipped: 0, hard_links: 0 } });
    });
    await openFiles(page, server);
    const dialog = await properties(page, "docs");
    await dialog.getByRole("checkbox", { name: "Others can read" }).uncheck();
    await dialog.getByRole("button", { name: "Apply permissions" }).click();
    await expect(dialog.getByText("docs is a system file or folder.", { exact: false })).toBeVisible();
    await dialog.getByLabel("Also change everything inside").check();
    await expect(dialog.getByRole("button", { name: "Change permissions" })).toHaveCount(0);
    await dialog.getByRole("button", { name: "Apply permissions" }).click();
    await expect(dialog.getByText("Change 4 items inside docs too?")).toBeVisible();
    await expect(dialog.getByText(/files get the read and write ones, and execute only where/)).toBeVisible();
    await dialog.getByRole("button", { name: "Change permissions" }).click();
    await expect.poll(() => sent.length).toBe(1);
    expect(sent[0]).toEqual({ path: "docs", mode: "0751", recursive: true });
  });

  test("a group change sends only the group, so owners inside stay", async ({ page, server }) => {
    await page.route("**/api/system", async (route) => {
      const res = await fetchReal(route);
      route.fulfill({ response: res, json: { ...(await res.json()), elevated: true } });
    });
    const sent = [];
    await page.route("**/api/files/chown", (route) => {
      sent.push(route.request().postDataJSON());
      route.fulfill({ status: 200, json: { changed: 5, skipped: 0, hard_links: 0 } });
    });
    await openFiles(page, server);
    const dialog = await properties(page, "docs");
    await dialog.getByLabel("Group", { exact: true }).fill("wheel");
    await dialog.getByLabel("Also change everything inside").check();
    await dialog.getByRole("button", { name: "Change owner" }).click();
    await dialog.getByRole("group", { name: "Confirm the change" }).getByRole("button", { name: "Change owner" }).click();
    await expect.poll(() => sent.length).toBe(1);
    expect(sent[0]).toEqual({ path: "docs", owner: "", group: "wheel", recursive: true });
  });

  test("folders left out on system or network disks are counted in the results", async ({ page, server }) => {
    await page.route("**/api/files/search?*", (route) => route.fulfill({ status: 200, json: {
      results: [{ path: "a.txt", kind: "file", size: 1, mtime: 1766400000, line: null, snippet: null }],
      truncated: false, reason: null, skipped: 2,
    } }));
    await openFiles(page, server);
    const box = page.getByRole("searchbox", { name: "Search in this folder" });
    await box.fill("a");
    await box.press("Enter");
    await expect(page.getByText("2 folders on a system or network disk were left out.")).toBeVisible();
  });
});

test.describe("read-only mode", () => {
  test.use({ serverSettings: { FILE_ROOT: ROOT, READ_ONLY: true } });

  test("search works; selection and permission changes are locked", async ({ page, server }) => {
    await openFiles(page, server);
    const box = page.getByRole("searchbox", { name: "Search in this folder" });
    await box.fill("a.txt");
    await box.press("Enter");
    await expect(page.locator(".sa-result")).toHaveCount(1);
    await box.press("Escape");
    await rowOf(page, "a.txt").getByRole("checkbox").check();
    const del = page.getByRole("toolbar", { name: "Selected items" }).getByRole("button", { name: "Delete" });
    await expect(del).toHaveAttribute("aria-disabled", "true");
    await rowOf(page, "a.txt").locator(".sa-file-name").click({ button: "right" });
    await page.locator(".sa-files-menu").getByRole("menuitem", { name: "Properties" }).click();
    const dialog = page.getByRole("dialog", { name: "a.txt" });
    await expect(dialog.getByRole("checkbox", { name: "Owner can read" })).toBeDisabled();
    await expect(dialog.getByRole("button", { name: "Apply permissions" })).toHaveAttribute("aria-disabled", "true");
  });
});

test.describe("on a phone", () => {
  test.use({ viewport: { width: 375, height: 740 }, hasTouch: true });

  test("search, the selection bar and the permissions fit 375 px with 44 px targets", async ({ page, server }) => {
    await openFiles(page, server);
    const wide = () => page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    const box = rowOf(page, "a.txt").getByRole("checkbox");
    await expect(box).toBeVisible();
    const target = await rowOf(page, "a.txt").locator(".sa-file-pick").boundingBox();
    expect(Math.min(target.width, target.height)).toBeGreaterThanOrEqual(44);
    await box.check();
    await expect(page.getByRole("toolbar", { name: "Selected items" })).toBeVisible();
    expect(await wide()).toBe(false);
    await page.keyboard.press("Escape");
    const search = page.getByRole("searchbox", { name: "Search in this folder" });
    await search.fill("txt");
    await search.press("Enter");
    await expect(page.locator(".sa-result").first()).toBeVisible();
    expect(await wide()).toBe(false);
    await search.press("Escape");
    await rowOf(page, "a.txt").locator(".sa-file-name").click({ button: "right" });
    await page.locator(".sa-files-menu").getByRole("menuitem", { name: "Properties" }).click();
    const dialog = page.getByRole("dialog", { name: "a.txt" });
    // measured once the dialog has finished scaling in
    await expect.poll(async () => {
      const cell = await dialog.locator(".sa-perm-cell").first().boundingBox();
      return Math.min(cell.width, cell.height);
    }).toBeGreaterThanOrEqual(44);
    const fits = await dialog.evaluate((d) => d.scrollWidth <= d.clientWidth + 1);
    expect(fits).toBe(true);
  });
});
