// Browser tests for the Terminal section, against the real server and a real shell.
import { test, expect, login } from "./fixtures.js";

async function openTerminal(page, server) {
  await login(page, server);
  await page.getByRole("link", { name: "Terminal" }).first().click();
  await expect(page.getByRole("heading", { name: "Terminal", level: 1 })).toBeVisible();
  await expect(page.locator(".sa-term-status")).toHaveText(/^Connected/, { timeout: 10000 });
}

const screen = (page) => page.locator(".sa-term-host .xterm-rows");

async function run(page, line) {
  await page.locator(".sa-term-host").click();
  await page.keyboard.type(line);
  await page.keyboard.press("Enter");
}

test("runs a shell, with true colour and no CSP violations", async ({ page, server, cspErrors }) => {
  await openTerminal(page, server);
  await run(page, "echo T$((40+2))");
  await expect(screen(page)).toContainText("T42");
  await run(page, "printf '\\033[38;2;200;30;30mRE''D\\033[0m\\n'");
  const red = screen(page).locator("span", { hasText: /^RED$/ });
  await expect(red).toHaveCount(1);
  // The true colour arrives as a style the CSP allows (the vendored xterm is patched for it).
  expect(await red.evaluate((el) => el.style.color)).not.toBe("");
  expect(cspErrors).toEqual([]);
});

test("keeps the shell while another section is open", async ({ page, server }) => {
  await openTerminal(page, server);
  await run(page, "SA_MARK=keep$((100+23))");
  await page.getByRole("link", { name: "Files" }).first().click();
  await expect(page.getByRole("heading", { name: "Files", level: 1 })).toBeVisible();
  await page.getByRole("link", { name: "Terminal" }).first().click();
  await expect(page.locator(".sa-term-status")).toHaveText(/^Connected/);
  await run(page, "echo $SA_MARK-ok");
  await expect(screen(page)).toContainText("keep123-ok");
});

test("says when the shell ends and starts a new one", async ({ page, server }) => {
  await openTerminal(page, server);
  await run(page, "exit 5");
  await expect(page.locator(".sa-term-status")).toHaveText("The shell ended (exit code 5).");
  await page.getByRole("button", { name: "Start a new shell" }).click();
  await expect(page.locator(".sa-term-status")).toHaveText(/^Connected/);
  await expect(page.getByRole("button", { name: "Start a new shell" })).toBeHidden();
  await run(page, "echo again$((1+1))");
  await expect(screen(page)).toContainText("again2");
});

test("follows the size of the page", async ({ page, server }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await openTerminal(page, server);
  await run(page, "echo C$(tput cols)C");
  await expect(screen(page)).toContainText(/C\d+C/);
  const wide = Number((await screen(page).textContent()).match(/C(\d+)C/)[1]);
  await page.setViewportSize({ width: 900, height: 800 });
  await page.waitForTimeout(400);
  await run(page, "clear; echo D$(tput cols)D");
  await expect(screen(page)).toContainText(/D\d+D/);
  const narrow = Number((await screen(page).textContent()).match(/D(\d+)D/)[1]);
  expect(narrow).toBeLessThan(wide);
  await expect(page.locator(".sa-term-keys")).toBeHidden();  // the phone keys are for phones
});

test("on a phone: fits, and the extra keys work", async ({ page, server }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await openTerminal(page, server);
  const keys = page.locator(".sa-term-keys");
  await expect(keys).toBeVisible();
  for (const box of await keys.getByRole("button").evaluateAll((els) => els.map((e) => e.getBoundingClientRect()))) {
    expect(box.height).toBeGreaterThanOrEqual(43.9);
    expect(box.width).toBeGreaterThanOrEqual(43.9);
  }
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  // Ctrl+C only once the command runs: one that arrives while the shell is still starting it
  // goes to the shell (which ignores it), and the sleep would then run its full 10 minutes.
  // The marker is printed by the process that then becomes the sleep, which a Ctrl+C ends.
  await run(page, "sh -c 'echo napping$((2+2)); exec sleep 600'");
  await expect(screen(page)).toContainText("napping4");
  const ctrl = keys.getByRole("button", { name: "Control (for the next key)" });
  await ctrl.click();
  await expect(ctrl).toHaveAttribute("aria-pressed", "true");
  await page.keyboard.type("c");
  await expect(ctrl).toHaveAttribute("aria-pressed", "false");
  await run(page, "echo after$((2+3))");
  await expect(screen(page)).toContainText("after5");
});

test("Ctrl+Shift+L leaves the terminal for the next control, and the page says so", async ({ page, server }) => {
  await openTerminal(page, server);
  await expect(page.locator(".sa-term-hint")).toContainText("Ctrl+Shift+L");
  await page.locator(".sa-term-host").click();
  await page.keyboard.press("Control+Shift+KeyL");
  const focused = await page.evaluate(() => {
    const el = document.activeElement;
    return { inTerminal: Boolean(el.closest(".sa-term-host")), body: el === document.body,
      after: Boolean(document.querySelector(".sa-term-host").compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING) };
  });
  expect(focused).toEqual({ inTerminal: false, body: false, after: true });
});

test("the terminal's own answers to queries aren't activity, typing is", async ({ page, server }) => {
  await openTerminal(page, server);
  const check = (samples) => page.evaluate(async (list) => {
    const { isTerminalReport } = await import("/assets/js/terminal.js");
    return list.map((x) => isTerminalReport(x));
  }, samples);
  // The same samples as the server's test (tests/py/test_terminal.py).
  expect(await check(["\x1b[12;40R", "\x1b[0n", "\x1b[?1;2c", "\x1b[>0;276;0c", "\x1b[I", "\x1b[O",
    "\x1b]11;rgb:0d0d/1111/1717\x1b\\", "\x1b]10;rgb:e6/ed/f3\x07", "\x1bP1$r0m\x1b\\", "\x1b[12;40R\x1b[0n", "\x1b[?12;40R",
    "\x1b[?1;2$y", "\x1b[4;0$y", "\x1b[8;24;80t", "\x1b[4;480;640t", "\x1b[6;16;8t", "\x1b[?2004;1$y\x1b[0n"])).toEqual(Array(17).fill(true));
  expect(await check(["x", "\x1b", "\x1b[A", "ls\r", "\x1b[12;40Rx", "", "\x03", "\x1b[<0;10;5M", "\x1b[200~text\x1b[201~",
    "\x1b[?1;2$yx", "\x1b[8;24;80tls\r",
    "\x1b]11;x\ry\x07", "\x1b]11;x\ny\x1b\\", "\x1bPx\ry\x1b\\", "\x1b]11;x\x9b201~\x07"])).toEqual(Array(15).fill(false));
});

test("a link printed in the terminal asks first and shows where it really goes", async ({ page, server }) => {
  await openTerminal(page, server);
  await page.evaluate(() => {
    window.__opened = [];
    window.open = (...args) => { window.__opened.push(args); return null; };
  });
  const call = (uri) => page.evaluate(async (u) => {
    const { openLink } = await import("/assets/js/terminal.js");
    return openLink(u) !== null;
  }, uri);
  expect(await call("javascript:alert(1)")).toBe(false);  // never anything but a web address
  expect(await call("file:///etc/passwd")).toBe(false);
  expect(await call("https://bank.example@evil.example/")).toBe(false);  // a user name hides the host
  expect(await call("not a url")).toBe(false);
  // What the dialog shows is parsed: the real host, hidden characters encoded.
  expect(await call("https://evil.example/\u202Egro.elpmaxe//:sptth")).toBe(true);
  const dialog = page.getByRole("dialog", { name: "Open this link?" });
  await expect(dialog.locator(".sa-term-link-host")).toHaveText("evil.example");
  await expect(dialog.locator(".sa-term-link-uri")).toHaveText("https://evil.example/%E2%80%AEgro.elpmaxe//:sptth");
  await dialog.getByRole("button", { name: "Cancel" }).click();
  await expect(dialog).toHaveCount(0);
  expect(await call("https://xn--pypal-4ve.example/")).toBe(true);
  await expect(dialog.locator(".sa-term-link-host")).toHaveText("xn--pypal-4ve.example");
  await page.keyboard.press("Escape");
  await expect(dialog).toHaveCount(0);
  expect(await call("https://pаypal.example/")).toBe(true);  // a Cyrillic а: shown as punycode
  await expect(dialog.locator(".sa-term-link-host")).toHaveText(/^xn--/);
  await dialog.getByRole("button", { name: "Cancel" }).click();
  await expect(dialog).toHaveCount(0);
  expect(await page.evaluate(() => window.__opened.length)).toBe(0);
  await call("https://example.org/");
  await dialog.getByRole("button", { name: "Open link" }).click();
  expect(await page.evaluate(() => window.__opened)).toEqual([["https://example.org/", "_blank", "noopener,noreferrer"]]);
});

test("after a link's dialog, typing goes to the terminal again", async ({ page, server }) => {
  await openTerminal(page, server);
  await run(page, "printf '\\033]8;;https://example.org/\\033\\\\LINKTEXT\\033]8;;\\033\\\\\\n'");
  const link = screen(page).getByText("LINKTEXT", { exact: true });
  await expect(link).toBeVisible();
  // xterm finds links under the real pointer (its screen layer covers the text).
  const box = await link.boundingBox();
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2, { steps: 4 });
  await page.waitForTimeout(300);
  await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
  const dialog = page.getByRole("dialog", { name: "Open this link?" });
  await expect(dialog.locator(".sa-term-link-host")).toHaveText("example.org");
  await dialog.getByRole("button", { name: "Cancel" }).click();
  await expect(dialog).toHaveCount(0);
  await expect(page.locator(".xterm-helper-textarea")).toBeFocused();
  await page.keyboard.type("echo F$((3+4))F");
  await page.keyboard.press("Enter");
  await expect(screen(page)).toContainText("F7F");
});
