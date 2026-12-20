// Browser tests for the Files section and the editor, against the real server with a temporary
// FILE_ROOT that each test fills afresh.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { test, expect, login } from "./fixtures.js";

const ROOT = fs.mkdtempSync(path.join(os.tmpdir(), "sa-files-"));
const HOSTILE = "<img src=x onerror=alert(1)>.txt";

test.use({ serverSettings: { FILE_ROOT: ROOT } });

test.beforeEach(() => {
  for (const name of fs.readdirSync(ROOT)) fs.rmSync(path.join(ROOT, name), { recursive: true, force: true });
  fs.mkdirSync(path.join(ROOT, "docs"));
  fs.writeFileSync(path.join(ROOT, "docs", "notes.txt"), "line one\nline two\n");
  fs.writeFileSync(path.join(ROOT, "photo.bin"), Buffer.from([0, 1, 2, 3]));
  fs.writeFileSync(path.join(ROOT, HOSTILE), "x");
});

test.afterAll(() => fs.rmSync(ROOT, { recursive: true, force: true }));

async function openFiles(page, server) {
  await login(page, server);
  await page.locator(".sa-sidebar").getByRole("link", { name: "Files" }).click();
  await expect(page.getByRole("heading", { name: "Files", level: 1 })).toBeVisible();
  await expect(page.locator(".sa-file").first()).toBeVisible();
}

const rowOf = (page, name) => page.locator(`.sa-file[data-name="${name.replace(/"/g, '\\"')}"]`);
const names = (page) => page.locator(".sa-file").evaluateAll((els) => els.map((e) => e.dataset.name));

test("lists folders first, opens a folder and comes back by the breadcrumb", async ({ page, server, cspErrors }) => {
  await openFiles(page, server);
  expect(await names(page)).toEqual(["docs", HOSTILE, "photo.bin"]);
  await expect(rowOf(page, HOSTILE).locator(".sa-file-label")).toHaveText(HOSTILE);
  await expect(page.locator(".sa-files img")).toHaveCount(0);
  await expect(rowOf(page, "photo.bin").locator(".sa-file-meta")).toHaveText(/^4 B · .*\b\d{2}:\d{2}$/);
  await rowOf(page, "docs").getByRole("button", { name: "Open folder docs" }).click();
  await expect(page.locator(".sa-crumb-current")).toHaveText("docs");
  expect(await names(page)).toEqual(["notes.txt"]);
  await page.locator(".sa-crumbs").getByRole("button", { name: "Home" }).click();
  await expect(rowOf(page, "photo.bin")).toBeVisible();
  expect(cspErrors).toEqual([]);
});

test("new folder, rename and delete", async ({ page, server }) => {
  await openFiles(page, server);
  await page.getByRole("button", { name: "New folder" }).click();
  await page.getByLabel("Name").fill("made");
  await page.getByRole("button", { name: "Create" }).click();
  await expect(rowOf(page, "made")).toBeVisible();
  expect(fs.statSync(path.join(ROOT, "made")).isDirectory()).toBe(true);

  await rowOf(page, "photo.bin").getByRole("button", { name: "Actions for photo.bin" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Rename" }).click();
  const renameDialog = page.getByRole("dialog", { name: "Rename photo.bin" });
  await renameDialog.getByLabel("New name").fill("docs");
  await renameDialog.getByRole("button", { name: "Rename", exact: true }).click();
  await expect(renameDialog.getByText("Something with that name is already there.")).toBeVisible();
  await renameDialog.getByLabel("New name").fill("picture.bin");
  await renameDialog.getByRole("button", { name: "Rename", exact: true }).click();
  await expect(rowOf(page, "picture.bin")).toBeVisible();
  expect(fs.existsSync(path.join(ROOT, "picture.bin"))).toBe(true);

  await rowOf(page, "docs").getByRole("button", { name: "Actions for docs" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Delete" }).click();
  const confirm = page.getByRole("dialog", { name: "Delete folder docs" });
  await expect(confirm.getByText("Delete the folder docs and everything in it? This can't be undone.")).toBeVisible();
  await confirm.getByRole("button", { name: "Delete" }).click();
  await expect(rowOf(page, "docs")).toHaveCount(0);
  expect(fs.existsSync(path.join(ROOT, "docs"))).toBe(false);
});

test("upload several files, then replace one after asking", async ({ page, server }) => {
  await openFiles(page, server);
  await page.locator('.sa-files-page input[type="file"]').setInputFiles([
    { name: "a.txt", mimeType: "text/plain", buffer: Buffer.from("A") },
    { name: "b.txt", mimeType: "text/plain", buffer: Buffer.from("B") },
  ]);
  await expect(rowOf(page, "a.txt")).toBeVisible();
  await expect(rowOf(page, "b.txt")).toBeVisible();
  expect(fs.readFileSync(path.join(ROOT, "b.txt"), "utf8")).toBe("B");

  await page.locator('.sa-files-page input[type="file"]').setInputFiles([{ name: "a.txt", mimeType: "text/plain", buffer: Buffer.from("A2") }]);
  await expect(page.getByRole("heading", { name: "Replace a.txt?" })).toBeVisible();
  await page.getByRole("button", { name: "Replace" }).click();
  await expect.poll(() => fs.readFileSync(path.join(ROOT, "a.txt"), "utf8")).toBe("A2");
});

test("a file dropped on the list is uploaded to the open folder", async ({ page, server }) => {
  await openFiles(page, server);
  await rowOf(page, "docs").getByRole("button", { name: "Open folder docs" }).click();
  await expect(rowOf(page, "notes.txt")).toBeVisible();
  const data = await page.evaluateHandle(() => {
    const dt = new DataTransfer();
    dt.items.add(new File(["dropped"], "dropped.txt", { type: "text/plain" }));
    return dt;
  });
  for (const type of ["dragenter", "dragover", "drop"]) await page.locator(".sa-drop").dispatchEvent(type, { dataTransfer: data });
  await expect(rowOf(page, "dropped.txt")).toBeVisible();
  expect(fs.readFileSync(path.join(ROOT, "docs", "dropped.txt"), "utf8")).toBe("dropped");
});

test("download sends the file", async ({ page, server }) => {
  await openFiles(page, server);
  await rowOf(page, "photo.bin").getByRole("button", { name: "Actions for photo.bin" }).click();
  const [download] = await Promise.all([page.waitForEvent("download"), page.getByRole("link", { name: "Download" }).click()]);
  expect(download.suggestedFilename()).toBe("photo.bin");
  const saved = await download.path();
  expect([...fs.readFileSync(saved)]).toEqual([0, 1, 2, 3]);
});

test("edit and save a text file", async ({ page, server }) => {
  await openFiles(page, server);
  await rowOf(page, "docs").getByRole("button", { name: "Open folder docs" }).click();
  await rowOf(page, "notes.txt").locator(".sa-file-name").click();
  const editor = page.locator("dialog.sa-editor");
  const text = editor.getByLabel("Contents of notes.txt");
  await expect(text).toHaveValue("line one\nline two\n");
  await expect(editor.locator(".sa-ed-gutter")).toHaveText("1\n2\n3");
  await text.press("End");
  await text.type("!");
  await expect(editor.getByText("Unsaved changes")).toBeVisible();
  await page.keyboard.press(process.platform === "darwin" ? "Meta+s" : "Control+s");
  await expect(editor.locator(".sa-ed-status")).toHaveText("Saved");
  expect(fs.readFileSync(path.join(ROOT, "docs", "notes.txt"), "utf8")).toBe("line one!\nline two\n");
  await editor.getByRole("button", { name: "Close notes.txt" }).click();
  await expect(editor).toHaveCount(0);
});

test("a file changed on disk is not overwritten without asking", async ({ page, server }) => {
  await openFiles(page, server);
  await rowOf(page, HOSTILE).locator(".sa-file-name").click();
  const editor = page.locator("dialog.sa-editor");
  const text = editor.locator("textarea");
  await expect(text).toHaveValue("x");
  fs.writeFileSync(path.join(ROOT, HOSTILE), "changed elsewhere, longer");
  await text.fill("mine");
  await editor.getByRole("button", { name: "Save" }).click();
  await expect(page.getByRole("heading", { name: `${HOSTILE} changed on disk` })).toBeVisible();
  await page.getByRole("button", { name: "Cancel" }).click();
  expect(fs.readFileSync(path.join(ROOT, HOSTILE), "utf8")).toBe("changed elsewhere, longer");
  await editor.getByRole("button", { name: "Save" }).click();
  await page.getByRole("button", { name: "Overwrite" }).click();
  await expect.poll(() => fs.readFileSync(path.join(ROOT, HOSTILE), "utf8")).toBe("mine");
});

test("closing with unsaved changes asks, also on Esc", async ({ page, server }) => {
  await openFiles(page, server);
  await rowOf(page, HOSTILE).locator(".sa-file-name").click();
  const editor = page.locator("dialog.sa-editor");
  await expect(editor.locator("textarea")).toHaveValue("x");
  await editor.locator("textarea").fill("draft");
  await page.keyboard.press("Escape");
  await expect(page.getByRole("heading", { name: "Discard your changes?" })).toBeVisible();
  await page.getByRole("button", { name: "Keep editing" }).click();
  await expect(editor.locator("textarea")).toHaveValue("draft");
  await editor.getByRole("button", { name: `Close ${HOSTILE}` }).click();
  await page.getByRole("button", { name: "Discard" }).click();
  await expect(editor).toHaveCount(0);
  expect(fs.readFileSync(path.join(ROOT, HOSTILE), "utf8")).toBe("x");
});

test("a binary file can't be edited and offers a download", async ({ page, server }) => {
  await openFiles(page, server);
  await rowOf(page, "photo.bin").locator(".sa-file-name").click();
  const editor = page.locator("dialog.sa-editor");
  await expect(editor.getByText("This file can't be edited here")).toBeVisible();
  await expect(editor.getByRole("link", { name: "Download instead" })).toBeVisible();
});

test("no sideways scrolling on a phone, and the editor fills the screen", async ({ page, server }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await login(page, server);
  await page.locator('.sa-tab[data-section="files"]').click();
  await expect(rowOf(page, "photo.bin")).toBeVisible();
  const overflow = () => page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(await overflow()).toBeLessThanOrEqual(0);
  for (const b of await page.locator(".sa-file-more, .sa-file-name").all()) {
    // 44 px, allowing sub-pixel rounding (43.99998 has been measured).
    expect((await b.boundingBox()).height).toBeGreaterThanOrEqual(43.9);
  }
  await rowOf(page, HOSTILE).locator(".sa-file-name").click();
  // Measured once the opening animation (a slight scale) has finished.
  await expect.poll(async () => (await page.locator("dialog.sa-editor").boundingBox()).width).toBeGreaterThanOrEqual(370);
});

test.describe("editor turned off", () => {
  test.use({ serverSettings: { FILE_ROOT: ROOT, FEATURES: { editor: false } } });
  test("a file opens its actions, without Edit", async ({ page, server }) => {
    await openFiles(page, server);
    await rowOf(page, HOSTILE).locator(".sa-file-name").click();
    const dialog = page.getByRole("dialog");
    await expect(dialog.getByRole("link", { name: "Download" })).toBeVisible();
    await expect(dialog.getByRole("button", { name: "Edit" })).toHaveCount(0);
  });
});

test("a CRLF file opens clean and keeps its line endings", async ({ page, server }) => {
  fs.writeFileSync(path.join(ROOT, "win.txt"), "a\r\nb\r\n");
  await openFiles(page, server);
  await rowOf(page, "win.txt").locator(".sa-file-name").click();
  const editor = page.locator("dialog.sa-editor");
  const text = editor.locator("textarea");
  await expect(text).toHaveValue("a\nb\n");
  await expect(editor.getByRole("button", { name: "Save" })).toBeDisabled();
  await text.press("End");
  await text.type("!");
  await editor.getByRole("button", { name: "Save" }).click();
  await expect(editor.locator(".sa-ed-status")).toHaveText("Saved");
  expect(fs.readFileSync(path.join(ROOT, "win.txt"), "utf8")).toBe("a!\r\nb\r\n");
  await editor.getByRole("button", { name: "Close win.txt" }).click();
  await expect(editor).toHaveCount(0);
});

test("an upload over an existing name asks before sending anything", async ({ page, server }) => {
  await openFiles(page, server);
  const sent = [];
  page.on("request", (r) => { if (r.url().includes("/api/files/upload")) sent.push(r.url()); });
  await page.locator('.sa-files-page input[type="file"]').setInputFiles([{ name: "photo.bin", mimeType: "application/octet-stream", buffer: Buffer.from([9]) }]);
  await expect(page.getByRole("heading", { name: "Replace photo.bin?" })).toBeVisible();
  expect(sent).toEqual([]);
  await page.getByRole("button", { name: "Skip" }).click();
  await expect(page.getByRole("heading", { name: "Replace photo.bin?" })).toHaveCount(0);
  expect(sent).toEqual([]);
  expect([...fs.readFileSync(path.join(ROOT, "photo.bin"))]).toEqual([0, 1, 2, 3]);
});

test("the editor closes when the session ends", async ({ page, server }) => {
  await openFiles(page, server);
  await rowOf(page, HOSTILE).locator(".sa-file-name").click();
  await expect(page.locator("dialog.sa-editor textarea")).toHaveValue("x");
  await page.evaluate(() => fetch("/api/logout", { method: "POST", headers: { "X-SimpleAdmin": "1" } }));
  // The ended session (the stats stream closes) takes the app back to the login screen.
  await expect(page.getByLabel("Password")).toBeVisible();
  await expect(page.locator("dialog.sa-editor")).toHaveCount(0);
});

test("an editor that couldn't open the file offers Try again", async ({ page, server }) => {
  await openFiles(page, server);
  let fail = true;
  await page.route("**/api/files/text?*", (route) => (fail ? route.fulfill({ status: 500, contentType: "application/json", body: '{"error":"internal","message":"Boom."}' }) : route.continue()));
  await rowOf(page, HOSTILE).locator(".sa-file-name").click();
  const editor = page.locator("dialog.sa-editor");
  await expect(editor.getByText("Couldn't open the file")).toBeVisible();
  fail = false;
  await editor.getByRole("button", { name: "Try again" }).click();
  await expect(editor.locator("textarea")).toHaveValue("x");
});

test("a file with mixed line endings says so and is saved with LF", async ({ page, server }) => {
  fs.writeFileSync(path.join(ROOT, "mixed.txt"), "a\r\nb\nc\n");
  await openFiles(page, server);
  await rowOf(page, "mixed.txt").locator(".sa-file-name").click();
  const editor = page.locator("dialog.sa-editor");
  await expect(editor.getByText("This file mixes line endings; saving uses LF (\\n) throughout.")).toBeVisible();
  await expect(editor.getByRole("button", { name: "Save" })).toBeDisabled();
  await editor.locator("textarea").press("End");
  await editor.locator("textarea").type("!");
  await editor.getByRole("button", { name: "Save" }).click();
  await expect(editor.locator(".sa-ed-status")).toHaveText("Saved");
  expect(fs.readFileSync(path.join(ROOT, "mixed.txt"), "utf8")).toBe("a!\nb\nc\n");
});

test("a name that differs only in case: asked where the disk ignores case, else a new file", async ({ page, server }) => {
  await openFiles(page, server);
  const folds = await page.evaluate(async () => (await (await fetch("/api/files?path=")).json()).fold_case);
  const sent = [];
  page.on("request", (r) => { if (r.url().includes("/api/files/upload")) sent.push(r.url()); });
  await page.locator('.sa-files-page input[type="file"]').setInputFiles([{ name: "PHOTO.BIN", mimeType: "application/octet-stream", buffer: Buffer.from([9]) }]);
  if (folds) {
    await expect(page.getByRole("heading", { name: "Replace photo.bin?" })).toBeVisible();
    await page.getByRole("button", { name: "Skip" }).click();
    expect(sent).toEqual([]);
  } else {
    await expect(rowOf(page, "PHOTO.BIN")).toBeVisible();
    expect([...fs.readFileSync(path.join(ROOT, "photo.bin"))]).toEqual([0, 1, 2, 3]);
  }
});

test("file icons follow the extension and folder rows are shaded darker than file rows", async ({ page, server }) => {
  for (const name of ["a.jpg", "b.MP4", "c.mp3", "d.tar.gz", "e.py", "f.md", "g.csv", "h.sh", "i.pem", "j.unknownext", "Makefile"]) {
    fs.writeFileSync(path.join(ROOT, name), "x");
  }
  await openFiles(page, server);
  const iconOf = (name) => rowOf(page, name).locator(".sa-file-i");
  const want = { "a.jpg": "image", "b.MP4": "video", "c.mp3": "audio", "d.tar.gz": "box", "e.py": "code",
                 "f.md": "text", "g.csv": "sheet", "h.sh": "terminal", "i.pem": "key", "j.unknownext": "file",
                 Makefile: "file", docs: "folder" };
  for (const [name, kind] of Object.entries(want)) await expect(iconOf(name)).toHaveClass(new RegExp(`\\bsa-i-${kind}\\b`));

  // Every icon class has a mask that loads (a missing rule or file would draw a solid square).
  const urls = await page.locator(".sa-file-i").evaluateAll((els) => els.map((e) => getComputedStyle(e).getPropertyValue("--sa-icon")));
  for (const u of new Set(urls)) {
    const m = /url\("?([^")]+)"?\)/.exec(u);
    expect(m, `icon url in ${u}`).not.toBeNull();
    const status = await page.evaluate((href) => fetch(new URL(href, new URL("/assets/app.css", location.href))).then((r) => r.status), m[1]);
    expect(status, m[1]).toBe(200);
  }

  const bg = (name) => rowOf(page, name).evaluate((e) => getComputedStyle(e).backgroundColor);
  const alpha = (c) => { const m = /rgba?\(([^)]+)\)/.exec(c); const p = m[1].split(/[ ,/]+/).filter(Boolean); return p.length > 3 ? Number(p[3]) : 1; };
  const fileBg = await bg("e.py");
  const dirBg = await bg("docs");
  expect(alpha(fileBg)).toBeGreaterThan(0);
  expect(alpha(dirBg)).toBeGreaterThan(alpha(fileBg));
});

test("hidden files are hidden until the checkbox is ticked, and the choice is remembered", async ({ page, server }) => {
  fs.writeFileSync(path.join(ROOT, ".secret"), "x");
  fs.mkdirSync(path.join(ROOT, ".cache"));
  await openFiles(page, server);
  const box = page.getByRole("checkbox", { name: "Show hidden files" });
  await expect(box).not.toBeChecked();
  await expect(rowOf(page, ".secret")).toHaveCount(0);
  await expect(rowOf(page, ".cache")).toHaveCount(0);
  await expect(rowOf(page, "docs")).toBeVisible();
  await box.check();
  await expect(rowOf(page, ".secret")).toBeVisible();
  await expect(rowOf(page, ".cache")).toBeVisible();
  await page.reload();
  await page.locator(".sa-sidebar").getByRole("link", { name: "Files" }).click();
  await expect(page.getByRole("checkbox", { name: "Show hidden files" })).toBeChecked();
  await expect(rowOf(page, ".secret")).toBeVisible();
});

test("a folder with only hidden files says so", async ({ page, server }) => {
  fs.mkdirSync(path.join(ROOT, "only"));
  fs.writeFileSync(path.join(ROOT, "only", ".env.sample"), "x");
  await openFiles(page, server);
  await rowOf(page, "only").locator(".sa-file-name").click();
  await expect(page.getByText("Only hidden files here")).toBeVisible();
  await page.getByRole("checkbox", { name: "Show hidden files" }).check();
  await expect(rowOf(page, ".env.sample")).toBeVisible();
});

test("ticking Show hidden files after a folder failed to open doesn't bring back the old folder's rows", async ({ page, server }) => {
  await openFiles(page, server);
  await page.route("**/api/files?*", (route) => route.fulfill({ status: 500, contentType: "application/json", body: JSON.stringify({ error: "io_error", message: "Boom." }) }));
  await rowOf(page, "docs").locator(".sa-file-name").click();
  await expect(page.getByText("Couldn't open this folder")).toBeVisible();
  await page.getByRole("checkbox", { name: "Show hidden files" }).check();
  await expect(page.locator(".sa-file")).toHaveCount(0);
  await expect(page.getByText("Couldn't open this folder")).toBeVisible();
});

test("a new hidden folder says it is hidden instead of silently vanishing", async ({ page, server }) => {
  await openFiles(page, server);
  await page.getByRole("button", { name: "New folder" }).click();
  const dialog = page.getByRole("dialog", { name: "New folder" });
  await dialog.getByLabel("Name").fill(".config");
  await dialog.getByRole("button", { name: "Create" }).click();
  await expect(page.getByText("It's hidden. Tick Show hidden files to see it.")).toBeVisible();
  expect(fs.existsSync(path.join(ROOT, ".config"))).toBe(true);
});

test("an uploaded hidden file says it is hidden", async ({ page, server }) => {
  await openFiles(page, server);
  await page.locator('input[type="file"]').setInputFiles({ name: ".htaccess", mimeType: "text/plain", buffer: Buffer.from("x") });
  await expect(page.getByText("It's hidden. Tick Show hidden files to see it.")).toBeVisible();
});

for (const scheme of ["dark", "light"]) {
  test(`each file kind has its own icon colour (${scheme})`, async ({ page, server }) => {
    await page.emulateMedia({ colorScheme: scheme });
    const kinds = { "a.jpg": "image", "b.mp4": "video", "c.mp3": "audio", "d.zip": "box", "e.py": "code",
                    "f.md": "text", "g.csv": "sheet", "h.sh": "terminal", "i.pem": "key", "j.iso": "disk" };
    for (const name of Object.keys(kinds)) fs.writeFileSync(path.join(ROOT, name), "x");
    fs.writeFileSync(path.join(ROOT, "plain"), "x");
    await openFiles(page, server);
    const colour = (name) => rowOf(page, name).locator(".sa-file-i").evaluate((e) => getComputedStyle(e).color);
    const plain = await colour("plain");
    const seen = new Set();
    for (const name of Object.keys(kinds)) {
      const c = await colour(name);
      expect(c, name).not.toBe(plain);
      seen.add(c);
    }
    expect(seen.size).toBe(Object.keys(kinds).length);
  });
}
