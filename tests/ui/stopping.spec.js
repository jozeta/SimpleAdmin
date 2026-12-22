// A request answered 503 "stopping" (it reached SimpleAdmin while it stopped) ends the page with
// the Stopped screen, whichever request it was.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { test, expect, login } from "./fixtures.js";

const STOPPED = "SimpleAdmin has stopped. Start it again on the machine, then reload this page.";
const STOPPING = { status: 503, json: { error: "stopping", message: "SimpleAdmin is stopping." } };

test("Stop answered 503 stopping shows the Stopped screen, not an error", async ({ page, server }) => {
  await page.route("**/api/stop", (route) => route.fulfill(STOPPING));
  await login(page, server);
  await page.getByRole("button", { name: "Stop SimpleAdmin" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Stop SimpleAdmin" }).click();
  await expect(page.getByText(STOPPED)).toBeVisible();
  await expect(page.getByText("Couldn't stop SimpleAdmin")).toHaveCount(0);
});

test("any request answered 503 stopping shows the Stopped screen", async ({ page, server }) => {
  await page.route("**/api/hardware*", (route) => route.fulfill(STOPPING));
  // logged in by hand: the Stopped screen may come before the Dashboard heading login() waits for
  await page.goto(server.base_url + "/");
  await page.getByLabel("Password").fill(server.password);
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByText(STOPPED)).toBeVisible();
  await expect(page.getByText("Your session ended")).toHaveCount(0);
});

test("loading this computer's details answered 503 stopping shows the Stopped screen", async ({ page, server }) => {
  await page.goto(server.base_url + "/");
  await page.getByLabel("Password").fill(server.password);
  await page.route("**/api/system", (route) => route.fulfill(STOPPING));
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByText(STOPPED)).toBeVisible();
  await expect(page.getByText("Couldn't load this computer's details")).toHaveCount(0);
});

test.describe("in Files", () => {
  const ROOT = fs.mkdtempSync(path.join(os.tmpdir(), "sa-stopping-"));
  test.use({ serverSettings: { FILE_ROOT: ROOT } });
  test.beforeEach(() => {
    for (const name of fs.readdirSync(ROOT)) fs.rmSync(path.join(ROOT, name), { recursive: true, force: true });
    fs.writeFileSync(path.join(ROOT, "notes.txt"), "line one\n");
  });
  const row = (page, name) => page.locator(`.sa-file[data-name="${name}"]`);
  async function openFiles(page, server) {
    await login(page, server);
    await page.locator(".sa-sidebar").getByRole("link", { name: "Files" }).click();
    await expect(row(page, "notes.txt")).toBeVisible();
  }

  test("a delete answered 503 stopping shows the Stopped screen and no error", async ({ page, server }) => {
    await openFiles(page, server);
    await page.route("**/api/files/delete", (route) => route.fulfill(STOPPING));
    await row(page, "notes.txt").locator(".sa-file-name").click({ button: "right" });
    await page.locator(".sa-files-menu").getByRole("menuitem", { name: "Delete", exact: true }).click();
    await page.getByRole("dialog", { name: /Delete/ }).getByRole("button", { name: "Delete" }).click();
    await expect(page.getByText(STOPPED)).toBeVisible();
    await expect(page.locator(".lg-toast")).toHaveCount(0);
    await expect(page.getByText(/Couldn't/)).toHaveCount(0);
  });

  test("unsaved editor text stays when a save is answered 503 stopping, then Stopped", async ({ page, server }) => {
    await openFiles(page, server);
    await row(page, "notes.txt").locator(".sa-file-name").click();
    const editor = page.locator("dialog.sa-editor");
    const text = editor.getByLabel("Contents of notes.txt");
    await expect(text).toHaveValue("line one\n");
    await text.press("End");
    await text.type(" precious");
    await page.route("**/api/**", (route) => route.fulfill(STOPPING));
    await editor.getByRole("button", { name: "Save" }).click();
    await expect(editor.getByText("SimpleAdmin has stopped, so your changes can't be saved.")).toBeVisible();
    await expect(text).toHaveValue(/precious/);
    await expect(page.locator(".lg-toast")).toHaveCount(0);
    await expect(page.getByText(STOPPED)).toHaveCount(0);
    await editor.getByRole("button", { name: "Close notes.txt" }).click();
    await page.getByRole("button", { name: "Discard" }).click();
    await expect(page.getByText(STOPPED)).toBeVisible();
  });

  test("unsaved editor text stays when SimpleAdmin goes away (no answer at all), then Stopped", async ({ page, server }) => {
    await openFiles(page, server);
    await row(page, "notes.txt").locator(".sa-file-name").click();
    const editor = page.locator("dialog.sa-editor");
    const text = editor.getByLabel("Contents of notes.txt");
    await expect(text).toHaveValue("line one\n");
    await text.press("End");
    await text.type(" precious");
    // nothing answers any more: the stats stream closes and the session check is refused
    await page.route("**/api/**", (route) => route.abort("connectionrefused"));
    await server.stop();
    await expect(editor.getByText("SimpleAdmin has stopped, so your changes can't be saved.")).toBeVisible();
    await expect(text).toHaveValue(/precious/);
    await expect(page.getByText(STOPPED)).toHaveCount(0);
    await editor.getByRole("button", { name: "Close notes.txt" }).click();
    await page.getByRole("button", { name: "Discard" }).click();
    await expect(page.getByText(STOPPED)).toBeVisible();
  });
});
