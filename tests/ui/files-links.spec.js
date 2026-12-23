// Browser tests for Files with links and odd times: a link is shown as a link and never opened
// in the editor, and a modification time outside the browser's date range doesn't stop a
// folder from listing.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { test, expect, login } from "./fixtures.js";

const ROOT = fs.mkdtempSync(path.join(os.tmpdir(), "sa-files-links-"));

test.use({ serverSettings: { FILE_ROOT: ROOT } });

test.beforeEach(() => {
  // afterAll can run before this worker's last test from this file, so make sure ROOT exists.
  fs.mkdirSync(ROOT, { recursive: true });
  for (const name of fs.readdirSync(ROOT)) fs.rmSync(path.join(ROOT, name), { recursive: true, force: true });
  fs.mkdirSync(path.join(ROOT, "docs"));
  fs.writeFileSync(path.join(ROOT, "docs", "notes.txt"), "line one\n");
  fs.writeFileSync(path.join(ROOT, "plain.txt"), "plain\n");
  fs.symlinkSync(path.join(ROOT, "docs", "notes.txt"), path.join(ROOT, "notes-link"));
});

test.afterAll(() => fs.rmSync(ROOT, { recursive: true, force: true }));

async function openFiles(page, server) {
  await login(page, server);
  await page.locator(".sa-sidebar").getByRole("link", { name: "Files" }).click();
  await expect(page.getByRole("heading", { name: "Files", level: 1 })).toBeVisible();
  await expect(page.locator(".sa-file").first()).toBeVisible();
}

const rowOf = (page, name) => page.locator(`.sa-file[data-name="${name}"]`);

test("a modification time out of the date range shows as unknown, and the folder still lists", async ({ page, server, cspErrors }) => {
  await page.route("**/api/files?*", async (route) => {
    const resp = await route.fetch();
    const body = await resp.json();
    for (const e of body.entries) if (e.name === "plain.txt") e.mtime = 1e14;  // past year 275 760
    await route.fulfill({ response: resp, json: body });
  });
  await openFiles(page, server);
  await expect(rowOf(page, "plain.txt")).toBeVisible();
  await expect(rowOf(page, "plain.txt").locator(".sa-file-meta")).toContainText("time unknown");
  await expect(rowOf(page, "docs")).toBeVisible();
  expect(cspErrors).toEqual([]);
});

test("a folder listed only in part says so", async ({ page, server, cspErrors }) => {
  let truncated = false;
  await page.route("**/api/files?*", async (route) => {
    const resp = await route.fetch();
    const body = await resp.json();
    body.truncated = truncated;
    await route.fulfill({ response: resp, json: body });
  });
  await openFiles(page, server);
  await expect(page.locator(".sa-files-note")).toHaveCount(0);
  truncated = true;
  await rowOf(page, "docs").locator(".sa-file-name").click();
  await expect(rowOf(page, "notes.txt")).toBeVisible();
  await expect(page.locator(".sa-files-note")).toContainText("only part of it is shown");
  expect(cspErrors).toEqual([]);
});

test("a link to a file is shown as a link, and opening it shows the file it points to instead of editing", async ({ page, server, cspErrors }) => {
  await openFiles(page, server);
  const link = rowOf(page, "notes-link");
  await expect(link.locator(".sa-file-meta")).toContainText("Link to");
  await expect(link.locator(".sa-file-meta")).toContainText("docs/notes.txt");
  await link.locator(".sa-file-name").click({ button: "right" });
  const menu = page.locator(".sa-files-menu");
  await expect(menu).toBeVisible();
  await expect(menu.getByRole("menuitem", { name: "Edit", exact: true })).toHaveCount(0);
  await page.keyboard.press("Escape");
  await link.locator(".sa-file-name").click();
  await expect(page.locator("dialog.sa-editor")).toHaveCount(0);
  await expect(rowOf(page, "notes.txt")).toBeVisible();  // now in docs, where the file is
  expect(cspErrors).toEqual([]);
});

test("a copy that left out hard-linked files says so", async ({ page, server, cspErrors }) => {
  await page.route("**/api/files/copy", (route) => route.fulfill({ status: 201, json: { hard_links: 2 } }));
  await openFiles(page, server);
  const menu = page.locator(".sa-files-menu");
  await rowOf(page, "docs").locator(".sa-file-name").click({ button: "right" });
  await menu.getByRole("menuitem", { name: "Copy", exact: true }).click();
  await page.locator(".sa-files-below").click({ button: "right" });
  await menu.getByRole("menuitem", { name: "Paste docs", exact: true }).click();
  await expect(page.getByText("2 files were left out: they have other names (hard links)", { exact: false })).toBeVisible();
  expect(cspErrors).toEqual([]);
});

test("Paste into on a link to a folder pastes into the folder it points to", async ({ page, server, cspErrors }) => {
  fs.symlinkSync(path.join(ROOT, "docs"), path.join(ROOT, "docs-link"));
  await openFiles(page, server);
  const menu = page.locator(".sa-files-menu");
  await rowOf(page, "plain.txt").locator(".sa-file-name").click({ button: "right" });
  await menu.getByRole("menuitem", { name: "Copy", exact: true }).click();
  await rowOf(page, "docs-link").locator(".sa-file-name").click({ button: "right" });
  await menu.getByRole("menuitem", { name: "Paste into", exact: true }).click();
  await expect(page.getByText("Copied plain.txt")).toBeVisible();
  await expect.poll(() => fs.existsSync(path.join(ROOT, "docs", "plain.txt"))).toBe(true);
  expect(cspErrors).toEqual([]);
});
