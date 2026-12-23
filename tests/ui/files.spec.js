// Browser tests for the Files section and the editor, against the real server with a temporary
// FILE_ROOT that each test fills afresh.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { test, expect, login } from "./fixtures.js";

const ROOT = fs.mkdtempSync(path.join(os.tmpdir(), "sa-files-"));
// Windows allows no < or > in a name
const HOSTILE = process.platform === "win32" ? "&lt;img src=x onerror=alert(1)&gt;.txt" : "<img src=x onerror=alert(1)>.txt";

test.use({ serverSettings: { FILE_ROOT: ROOT } });

test.beforeEach(() => {
  // afterAll can run before this worker's last test from this file, so make sure ROOT exists.
  fs.mkdirSync(ROOT, { recursive: true });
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
const menu = (page) => page.locator(".sa-files-menu");
// Right-clicks a row (or the empty part of the list) and picks an item from its menu.
async function pick(page, name, item) {
  await (name === null ? page.locator(".sa-files-below") : rowOf(page, name).locator(".sa-file-name")).click({ button: "right" });
  await expect(menu(page)).toBeVisible();
  await menu(page).getByRole("menuitem", { name: item, exact: true }).click();
}
const names = (page) => page.locator(".sa-file").evaluateAll((els) => els.map((e) => e.dataset.name));

test("lists folders first, opens a folder and comes back by the breadcrumb", async ({ page, server, cspErrors }) => {
  await openFiles(page, server);
  expect(await names(page)).toEqual(["docs", HOSTILE, "photo.bin"]);
  await expect(rowOf(page, HOSTILE).locator(".sa-file-label")).toHaveText(HOSTILE);
  await expect(page.locator(".sa-files img")).toHaveCount(0);
  await expect(rowOf(page, "photo.bin").locator(".sa-file-meta")).toHaveText(/^4 B · .*\b\d{2}:\d{2}$/);
  await rowOf(page, "docs").getByRole("button", { name: "Open folder docs" }).click();
  await expect(page.locator(".sa-crumb-current")).toHaveText("docs");
  await expect(page.locator(".sa-crumbs")).not.toContainText("Home");
  expect(await names(page)).toEqual(["notes.txt"]);
  await page.locator(".sa-crumbs").getByRole("button", { name: path.basename(ROOT), exact: true }).click();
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

  await pick(page, "photo.bin", "Rename");
  const renameDialog = page.getByRole("dialog", { name: "Rename photo.bin" });
  await renameDialog.getByLabel("New name").fill("docs");
  await renameDialog.getByRole("button", { name: "Rename", exact: true }).click();
  await expect(renameDialog.getByText("Something with that name is already there.")).toBeVisible();
  await renameDialog.getByLabel("New name").fill("picture.bin");
  await renameDialog.getByRole("button", { name: "Rename", exact: true }).click();
  await expect(rowOf(page, "picture.bin")).toBeVisible();
  expect(fs.existsSync(path.join(ROOT, "picture.bin"))).toBe(true);

  await pick(page, "docs", "Delete");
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
  const [download] = await Promise.all([page.waitForEvent("download"), pick(page, "photo.bin", "Download")]);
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

test.describe("editor colours and position", () => {
  async function openFile(page, server, name, body) {
    fs.writeFileSync(path.join(ROOT, name), body);
    await openFiles(page, server);
    await rowOf(page, name).locator(".sa-file-name").click();
    const editor = page.locator("dialog.sa-editor");
    await expect(editor.locator("textarea")).toHaveValue(body);
    return editor;
  }
  const hl = (editor, kind) => editor.locator(`.sa-ed-hl .sa-hl-${kind}`);

  test("the file's name lines up with the status under it", async ({ page, server }) => {
    const editor = await openFile(page, server, "lined.txt", "x\n");
    // where the text itself starts (a box would include the padding)
    const textX = (loc) => loc.evaluate((el) => {
      const range = document.createRange();
      range.selectNodeContents(el);
      return range.getBoundingClientRect().x;
    });
    await expect(editor.locator(".sa-ed-status")).not.toHaveText("");
    // the dialog scales in: measure both once it has settled, not at two moments of the animation
    await editor.evaluate((d) => Promise.all(d.getAnimations().map((a) => a.finished)));
    const title = await textX(editor.locator(".lg-modal-title"));
    expect(Math.abs(title - await textX(editor.locator(".sa-ed-status")))).toBeLessThan(1);
  });

  test("a Python file is coloured under the text, and the colours follow typing", async ({ page, server, cspErrors }) => {
    const body = "# note\ndef f(x):\n    return \"hi\" + 42  # end\n";
    const editor = await openFile(page, server, "tool.py", body);
    await expect(hl(editor, "comment").first()).toHaveText("# note");
    await expect(hl(editor, "keyword")).toContainText(["def", "return"]);
    await expect(hl(editor, "string")).toHaveText(['"hi"']);
    await expect(hl(editor, "number")).toHaveText(["42"]);
    await expect(editor.locator(".sa-ed-hl")).toHaveText(body);
    await editor.locator("textarea").type("import os\n");
    await expect(hl(editor, "keyword").first()).toHaveText("import");
    await expect(editor.locator(".sa-ed-hl")).toHaveText("import os\n" + body);
    expect(cspErrors).toEqual([]);
  });

  test("text from the file is only ever text in the colour layer", async ({ page, server }) => {
    const body = '<img src=x onerror="window.pwned=1"><script>window.pwned=2</script>\n';
    const editor = await openFile(page, server, "page.html", body);
    await expect(hl(editor, "tag").first()).toBeVisible();
    await expect(editor.locator(".sa-ed-hl img, .sa-ed-hl script")).toHaveCount(0);
    expect(await page.evaluate(() => window.pwned)).toBeUndefined();
  });

  test("a file of no known kind stays plain", async ({ page, server }) => {
    const editor = await openFile(page, server, "notes.weird", "def x = 1 # not code\n");
    await expect(editor.locator(".sa-ed-hl [class^='sa-hl-']")).toHaveCount(0);
  });

  test("a script without an extension is told by its first line", async ({ page, server }) => {
    const editor = await openFile(page, server, "run", "#!/bin/bash\necho \"$HOME\"\n");
    await expect(hl(editor, "variable")).toHaveText(["$HOME"]);
  });

  test("the status says the line and column", async ({ page, server }) => {
    const editor = await openFile(page, server, "conf.ini", "[main]\nkey = value\nother = 1\n");
    const where = editor.locator(".sa-ed-where");
    await expect(where).toHaveText("Line 1 of 4, column 1");
    await editor.locator("textarea").press("ArrowDown");
    for (let i = 0; i < 3; i += 1) await editor.locator("textarea").press("ArrowRight");
    await expect(where).toHaveText("Line 2 of 4, column 4");
    await expect(hl(editor, "key")).toContainText(["key", "other"]);
  });

  test("a file of many small pieces is still coloured, and a first empty line is column 1", async ({ page, server }) => {
    const body = "\n[" + "1,".repeat(90000) + "1]\n";
    const editor = await openFile(page, server, "data.json", body);
    await expect(editor.locator(".sa-ed-where")).toHaveText("Line 1 of 3, column 1");
    await expect(hl(editor, "number").first()).toHaveText("1");
    expect(await editor.locator(".sa-ed-hl").evaluate((el) => el.textContent.length)).toBe(body.length + 1);
  });

  test("a big file is shown without colours and says so", async ({ page, server }) => {
    const editor = await openFile(page, server, "big.js", "let a = 1;\n".repeat(25000));
    await expect(editor.getByText("Colours are off for files over 200 KB")).toBeVisible();
    await expect(editor.locator(".sa-ed-hl [class^='sa-hl-']")).toHaveCount(0);
  });
});

test("the colouring returns the text exactly, for every language", async ({ page, server }) => {
  await login(page, server);
  const result = await page.evaluate(async () => {
    const { languageFor, tokens } = await import("/assets/js/highlight.js");
    const samples = {
      "a.py": "x = 'it''s' \"\"\"doc\n\"\"\" # c\n@dec\nclass A: pass",
      "a.ts": "const x = `t${1}` // c\n/* b */ let y = /re/g; true",
      "a.json": '{"k": [1, -2.5e3, true, null, "s\\"q"]}',
      "a.sh": "for f in *; do echo \"$f\" ${HOME} # c\ndone",
      "a.ps1": "$x = Get-Item 'a' # c\n<# block #>\nif ($x) { Write-Host \"$x\" }",
      "a.yaml": "key: value # c\n- item: 'q'\nn: 12\n",
      "a.toml": "[t]\nk = \"v\" # c\nn = 1_000\n",
      "a.ini": "; c\n[s]\nk=v\n",
      "a.md": "# Title\nsome `code` and\n```\nblock\n```\n",
      "a.css": ".a > b { color: #fff; /* c */ }",
      "a.sql": "SELECT 'x' FROM t -- c\nWHERE n = 3;",
      "a.xml": "<?xml version=\"1.0\"?><a b='c'><!-- c --></a>",
      "unterminated.py": "s = 'never closed\n\"\"\" also open",
    };
    const out = {};
    for (const [name, text] of Object.entries(samples)) {
      const lang = languageFor(name, text.split("\n")[0]);
      out[name] = { lang, same: tokens(text, lang).map((t) => t[1]).join("") === text };
    }
    const t0 = performance.now();
    tokens("**a `b [c ".repeat(20000), "markdown");
    tokens("'a \"b /*c ".repeat(20000), "js");
    tokens("a=1,".repeat(50000), "ini");
    tokens("k: [" + "x, ".repeat(60000) + "]", "yaml");
    tokens("k = [" + "1, ".repeat(60000) + "]", "toml");
    out.slow = performance.now() - t0;
    out.lookbehind = /\(\?<[=!]/.test(await (await fetch("/assets/js/highlight.js")).text());
    out.none = languageFor("a.bin", "x");
    out.shebang = languageFor("tool", "#!/usr/bin/env python3");
    return out;
  });
  for (const [name, r] of Object.entries(result)) {
    if (["none", "shebang", "slow", "lookbehind"].includes(name)) continue;
    expect(r.lang, name).toBeTruthy();
    expect(r.same, name).toBe(true);
  }
  expect(result.none).toBeNull();
  expect(result.shebang).toBe("python");
  // A guard against runaway regular expressions, which would take seconds to minutes on these
  // 200 000-character inputs; the margin is for a machine busy with the whole suite.
  expect(result.slow).toBeLessThan(2000);
  expect(result.lookbehind).toBe(false);  // Safari before 16.4 would fail to load the app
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
  for (const b of await page.locator(".sa-file-name").all()) {
    // 44 px, allowing sub-pixel rounding (43.99998 has been measured).
    expect((await b.boundingBox()).height).toBeGreaterThanOrEqual(43.9);
  }
  await rowOf(page, HOSTILE).locator(".sa-file-name").click();
  // Measured once the opening animation (a slight scale) has finished.
  await expect.poll(async () => (await page.locator("dialog.sa-editor").boundingBox()).width).toBeGreaterThanOrEqual(370);
});

test.describe("editor turned off", () => {
  test.use({ serverSettings: { FILE_ROOT: ROOT, FEATURES: { editor: false } } });
  test("a file opens its menu, without Edit", async ({ page, server }) => {
    await openFiles(page, server);
    await rowOf(page, HOSTILE).locator(".sa-file-name").click();
    await expect(menu(page).getByRole("menuitem", { name: "Download" })).toBeVisible();
    await expect(menu(page).getByRole("menuitem", { name: "Edit" })).toHaveCount(0);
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


test.describe("the file manager", () => {
  test("a file's menu has the usual actions, and a folder's its own", async ({ page, server }) => {
    await openFiles(page, server);
    await expect(page.locator(".sa-file-more")).toHaveCount(0);
    await rowOf(page, HOSTILE).locator(".sa-file-name").click({ button: "right" });
    const items = () => menu(page).getByRole("menuitem").allTextContents();
    expect(await items()).toEqual(["Open", "Edit", "Download", "Cut", "Copy", "Rename", "Move to…", "Copy to…", "Properties", "Delete"]);
    await page.keyboard.press("Escape");
    await expect(menu(page)).toBeHidden();
    await rowOf(page, "docs").locator(".sa-file-name").click({ button: "right" });
    expect(await items()).toEqual(["Open", "Cut", "Copy", "Rename", "Move to…", "Copy to…", "Properties", "Delete"]);
    await page.keyboard.press("Escape");
    await page.locator(".sa-files-below").click({ button: "right" });
    expect(await items()).toEqual(["New file", "New folder", "Upload", "Refresh"]);
  });

  test("Shift+F10 opens the menu from the keyboard and Esc puts focus back", async ({ page, server }) => {
    await openFiles(page, server);
    await rowOf(page, "photo.bin").locator(".sa-file-name").focus();
    await page.keyboard.press("Shift+F10");
    await expect(menu(page)).toBeVisible();
    await expect(menu(page).getByRole("menuitem").first()).toBeFocused();
    await page.keyboard.press("Escape");
    await expect(rowOf(page, "photo.bin").locator(".sa-file-name")).toBeFocused();
  });

  test("press and hold on a touch screen opens the menu, and the lift doesn't open the file", async ({ page, server }) => {
    await openFiles(page, server);
    const target = rowOf(page, HOSTILE).locator(".sa-file-name");
    const box = await target.boundingBox();
    const at = { clientX: box.x + 20, clientY: box.y + 10, pointerType: "touch", isPrimary: true, bubbles: true };
    await target.dispatchEvent("pointerdown", at);
    await page.waitForTimeout(800);
    await target.dispatchEvent("pointerup", at);
    await target.dispatchEvent("click", at);
    await expect(menu(page)).toBeVisible();
    await expect(page.locator("dialog.sa-editor")).toHaveCount(0);
  });

  test("new file creates an empty file and opens it in the editor", async ({ page, server }) => {
    await openFiles(page, server);
    await page.getByRole("button", { name: "New file" }).click();
    const dialog = page.getByRole("dialog", { name: "New file" });
    await dialog.getByLabel("Name").fill("todo.md");
    await dialog.getByRole("button", { name: "Create" }).click();
    await expect(page.locator("dialog.sa-editor")).toBeVisible();
    expect(fs.readFileSync(path.join(ROOT, "todo.md"), "utf8")).toBe("");
    await expect(rowOf(page, "todo.md")).toHaveCount(1);
  });

  test("copy, then paste in another folder and again with Keep both", async ({ page, server }) => {
    await openFiles(page, server);
    await rowOf(page, "docs").getByRole("button", { name: "Open folder docs" }).click();
    await pick(page, "notes.txt", "Copy");
    await page.locator(".sa-crumbs").getByRole("button", { name: path.basename(ROOT), exact: true }).click();
    await page.getByRole("button", { name: "Paste notes.txt" }).click();
    await expect(rowOf(page, "notes.txt")).toBeVisible();
    expect(fs.readFileSync(path.join(ROOT, "notes.txt"), "utf8")).toBe("line one\nline two\n");
    await pick(page, null, "Paste notes.txt");
    const ask = page.getByRole("dialog", { name: "notes.txt is already here" });
    await ask.getByRole("button", { name: "Keep both" }).click();
    await expect(rowOf(page, "notes copy.txt")).toBeVisible();
    expect(fs.existsSync(path.join(ROOT, "docs", "notes.txt"))).toBe(true);
  });

  test("cut dims the row, and paste moves it", async ({ page, server }) => {
    await openFiles(page, server);
    await pick(page, "photo.bin", "Cut");
    await expect(rowOf(page, "photo.bin")).toHaveClass(/sa-file-cut/);
    await pick(page, "docs", "Paste into");
    await expect(rowOf(page, "photo.bin")).toHaveCount(0);
    expect(fs.existsSync(path.join(ROOT, "docs", "photo.bin"))).toBe(true);
    await expect(page.getByRole("button", { name: /^Paste / })).toHaveCount(0);
  });

  test("keyboard: Ctrl or Cmd+C and V copy into the same folder as a copy", async ({ page, server }) => {
    await openFiles(page, server);
    await rowOf(page, "photo.bin").locator(".sa-file-name").focus();
    await page.keyboard.press("ControlOrMeta+c");
    await page.keyboard.press("ControlOrMeta+v");
    await expect(rowOf(page, "photo copy.bin")).toBeVisible();
  });

  test("F2 renames and Delete asks to delete", async ({ page, server }) => {
    await openFiles(page, server);
    await rowOf(page, "photo.bin").locator(".sa-file-name").focus();
    await page.keyboard.press("F2");
    await expect(page.getByRole("dialog", { name: "Rename photo.bin" })).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.getByRole("dialog")).toHaveCount(0);
    await rowOf(page, "photo.bin").locator(".sa-file-name").focus();
    await page.keyboard.press("Delete");
    await expect(page.getByRole("dialog", { name: "Delete photo.bin" })).toBeVisible();
  });

  test("Move to… picks a folder in a small browser", async ({ page, server }) => {
    await openFiles(page, server);
    await pick(page, "photo.bin", "Move to…");
    const dialog = page.getByRole("dialog", { name: "Move photo.bin" });
    await dialog.getByRole("button", { name: "docs" }).click();
    await expect(dialog.locator(".sa-crumb-current")).toHaveText("docs");
    await dialog.getByRole("button", { name: "Move here" }).click();
    await expect(rowOf(page, "photo.bin")).toHaveCount(0);
    expect(fs.existsSync(path.join(ROOT, "docs", "photo.bin"))).toBe(true);
  });

  test("Copy to… into the folder itself is refused with a clear message", async ({ page, server }) => {
    await openFiles(page, server);
    await pick(page, "docs", "Copy to…");
    const dialog = page.getByRole("dialog", { name: "Copy docs" });
    await dialog.getByRole("button", { name: "docs" }).click();
    await dialog.getByRole("button", { name: "Copy here" }).click();
    await expect(page.getByText("A folder can't go inside itself.")).toBeVisible();
  });

  test("Properties shows size, items, permissions and times", async ({ page, server }) => {
    fs.chmodSync(path.join(ROOT, "photo.bin"), 0o640);
    await openFiles(page, server);
    await pick(page, "photo.bin", "Properties");
    const dialog = page.getByRole("dialog", { name: "photo.bin" });
    await expect(dialog.getByText("4 B")).toBeVisible();
    await expect(dialog.locator(".sa-perm-value")).toHaveText("0640 · rw-r-----");
    await expect(dialog.getByText(/\b\d{2}:\d{2}\b/).first()).toBeVisible();
    await dialog.getByRole("button", { name: "Close" }).click();
    await pick(page, "docs", "Properties");
    await expect(page.getByRole("dialog", { name: "docs" }).getByText("1 item")).toBeVisible();
    await expect(page.getByRole("dialog", { name: "docs" }).getByText(path.basename(ROOT), { exact: true })).toBeVisible();
  });
});

test("a real touch press and hold keeps the menu open after the finger lifts", async ({ page, server, browserName }) => {
  test.skip(browserName !== "chromium", "touch is driven through the Chromium DevTools protocol");
  await openFiles(page, server);
  const cdp = await page.context().newCDPSession(page);
  await cdp.send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 1 });
  const box = await rowOf(page, "photo.bin").locator(".sa-file-name").boundingBox();
  const point = [{ x: box.x + 30, y: box.y + box.height / 2 }];
  await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: point });
  await page.waitForTimeout(800);
  await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
  await page.waitForTimeout(300);
  await expect(menu(page)).toBeVisible();
  await expect(menu(page).getByRole("menuitem", { name: "Rename" })).toBeVisible();
});

test("typing in the editor counts as activity, at most once a minute", async ({ page, server }) => {
  await openFiles(page, server);
  await rowOf(page, "docs").getByRole("button", { name: "Open folder docs" }).click();
  await rowOf(page, "notes.txt").locator(".sa-file-name").click();
  const text = page.locator("dialog.sa-editor").getByLabel("Contents of notes.txt");
  await expect(text).toHaveValue("line one\nline two\n");
  let keepalives = 0;
  page.on("request", (r) => { if (r.url().endsWith("/api/keepalive") && r.method() === "POST") keepalives += 1; });
  await text.press("End");
  await text.type("typing for a while");
  await page.waitForTimeout(500);
  expect(keepalives).toBe(1);
});

test("when the session ends with unsaved changes the editor keeps them until Log in again", async ({ page, server }) => {
  await page.clock.install();
  await openFiles(page, server);
  await rowOf(page, "docs").getByRole("button", { name: "Open folder docs" }).click();
  await rowOf(page, "notes.txt").locator(".sa-file-name").click();
  const editor = page.locator("dialog.sa-editor");
  const text = editor.getByLabel("Contents of notes.txt");
  await expect(text).toHaveValue("line one\nline two\n");
  await text.press("End");
  await text.type(" precious");
  // The session ends: from now on every request is answered "not logged in".
  await page.route("**/api/**", (route) => route.fulfill({ status: 401, contentType: "application/json", body: '{"error":"not_logged_in","message":"Log in first."}' }));
  await editor.getByRole("button", { name: "Save" }).click();
  await expect(editor.getByText("Your session ended. Copy your changes now")).toBeVisible();
  await expect(text).toHaveValue(/precious/);
  await expect(editor.getByText("within 10 minutes")).toBeVisible();
  await expect(page.getByLabel("Password")).toHaveCount(0);
  // Only the editor stays: the rest of SimpleAdmin is gone from the page behind it.
  await expect(page.locator("nav a", { hasText: "Processes" })).toHaveCount(0);
  await expect(page.locator(".sa-file-name")).toHaveCount(0);
  await page.unroute("**/api/**");
  await editor.getByRole("button", { name: "Log in again" }).click();
  await expect(page.getByLabel("Password")).toBeVisible();
});

test("a held editor gives way to the login form after 10 minutes", async ({ page, server }) => {
  await page.clock.install();
  await openFiles(page, server);
  await rowOf(page, "docs").getByRole("button", { name: "Open folder docs" }).click();
  await rowOf(page, "notes.txt").locator(".sa-file-name").click();
  const editor = page.locator("dialog.sa-editor");
  const text = editor.getByLabel("Contents of notes.txt");
  await expect(text).toHaveValue("line one\nline two\n");
  await text.press("End");
  await text.type(" more");
  await page.route("**/api/**", (route) => route.fulfill({ status: 401, contentType: "application/json", body: '{"error":"not_logged_in","message":"Log in first."}' }));
  await editor.getByRole("button", { name: "Save" }).click();
  await expect(editor.getByText("Your session ended. Copy your changes now")).toBeVisible();
  await page.unroute("**/api/**");
  await page.clock.runFor(9 * 60_000);
  await expect(editor).toBeVisible();
  await page.clock.runFor(61_000);
  await expect(page.getByLabel("Password")).toBeVisible();
  await expect(editor).toHaveCount(0);
});

test("an editor closed without saving doesn't hold the page when the session later ends", async ({ page, server }) => {
  await openFiles(page, server);
  await rowOf(page, "docs").getByRole("button", { name: "Open folder docs" }).click();
  await rowOf(page, "notes.txt").locator(".sa-file-name").click();
  const editor = page.locator("dialog.sa-editor");
  const text = editor.getByLabel("Contents of notes.txt");
  await expect(text).toHaveValue("line one\nline two\n");
  await text.press("End");
  await text.type(" dropped");
  await editor.getByRole("button", { name: "Close notes.txt" }).click();
  await page.getByRole("button", { name: "Discard" }).click();
  await expect(editor).toHaveCount(0);
  await page.route("**/api/**", (route) => route.fulfill({ status: 401, contentType: "application/json", body: '{"error":"not_logged_in","message":"Log in first."}' }));
  await page.getByRole("link", { name: "Processes" }).first().click();
  await expect(page.getByLabel("Password")).toBeVisible();
});

test("closing a held editor goes on to the login form", async ({ page, server }) => {
  await openFiles(page, server);
  await rowOf(page, "docs").getByRole("button", { name: "Open folder docs" }).click();
  await rowOf(page, "notes.txt").locator(".sa-file-name").click();
  const editor = page.locator("dialog.sa-editor");
  const text = editor.getByLabel("Contents of notes.txt");
  await expect(text).toHaveValue("line one\nline two\n");
  await text.press("End");
  await text.type(" copied");
  await page.route("**/api/**", (route) => route.fulfill({ status: 401, contentType: "application/json", body: '{"error":"not_logged_in","message":"Log in first."}' }));
  await editor.getByRole("button", { name: "Save" }).click();
  await expect(editor.getByText("Your session ended. Copy your changes now")).toBeVisible();
  await page.unroute("**/api/**");
  await editor.getByRole("button", { name: "Close notes.txt" }).click();
  await page.getByRole("button", { name: "Discard" }).click();
  await expect(page.getByLabel("Password")).toBeVisible();
});

test("a name with control characters is shown written out, and actions still use the real name", async ({ page, server }) => {
  // Any local user names their own files: ESC and BEL included.
  const odd = "ev\x1b[1mil\x07";
  const shown = "ev\\x1b[1mil\\x07";
  fs.mkdirSync(path.join(ROOT, odd));
  fs.writeFileSync(path.join(ROOT, odd, "in.txt"), "x");
  await openFiles(page, server);
  const row = rowOf(page, odd);
  await expect(row.locator(".sa-file-label")).toHaveText(shown);
  await expect(row.getByRole("button", { name: `Open folder ${shown}` })).toBeVisible();
  await row.locator(".sa-file-name").click();
  await expect(page.locator(".sa-crumb-current")).toHaveText(shown);
  await expect(rowOf(page, "in.txt")).toBeVisible();
  await page.locator(".sa-crumb").first().click();
  await pick(page, odd, "Delete");
  const dialog = page.getByRole("dialog", { name: `Delete folder ${shown}` });
  await expect(dialog).toContainText(`Delete the folder ${shown} and everything in it?`);
  await dialog.getByRole("button", { name: "Delete" }).click();
  await expect(page.locator(".lg-toast", { hasText: `${shown} deleted` })).toBeVisible();
  expect(fs.existsSync(path.join(ROOT, odd))).toBe(false);
});

test("names inside a folder with control characters: the editor, Properties, paste and Keep both show them written out", async ({ page, server }) => {
  const dir = "ev\x1b[1mil\x07";
  const dirShown = "ev\\x1b[1mil\\x07";
  const file = "n\x1bte.txt";
  const fileShown = "n\\x1bte.txt";
  fs.mkdirSync(path.join(ROOT, dir));
  fs.writeFileSync(path.join(ROOT, dir, file), "hello\n");
  await openFiles(page, server);
  await rowOf(page, dir).locator(".sa-file-name").click();
  // The editor's title.
  await rowOf(page, file).locator(".sa-file-name").click();
  const editor = page.locator("dialog.sa-editor");
  await expect(editor.locator(".lg-modal-title")).toHaveText(fileShown);
  await expect(editor.getByLabel(`Contents of ${fileShown}`)).toHaveValue("hello\n");
  await editor.getByRole("button", { name: `Close ${fileShown}` }).click();
  await expect(editor).toHaveCount(0);
  // Properties: Where.
  await pick(page, file, "Properties");
  const props = page.getByRole("dialog", { name: fileShown });
  await expect(props.locator("dd").filter({ hasText: "ev" })).toHaveText(`${path.basename(ROOT)}/${dirShown}`);
  await props.getByRole("button", { name: "Close" }).click();
  // Copy, paste in another folder (the toast), and again there (Keep both).
  await pick(page, file, "Copy");
  await page.locator(".sa-crumbs").getByRole("button", { name: path.basename(ROOT), exact: true }).click();
  await expect(rowOf(page, dir)).toBeVisible();  // the other folder is open before pasting
  await page.getByRole("button", { name: `Paste ${fileShown}` }).click();
  await expect(page.locator(".lg-toast", { hasText: `Copied ${fileShown}` })).toBeVisible();
  expect(fs.readFileSync(path.join(ROOT, file), "utf8")).toBe("hello\n");
  await pick(page, null, `Paste ${fileShown}`);
  const ask = page.getByRole("dialog", { name: `${fileShown} is already here` });
  await expect(ask).toContainText(`Something called ${fileShown} is already in this folder.`);
  await ask.getByRole("button", { name: "Keep both" }).click();
  await expect.poll(() => fs.existsSync(path.join(ROOT, "n\x1bte copy.txt"))).toBe(true);
});
