// Browser tests for the Terminal's tools (design D): preferences and saved commands. The shell is a
// stand-in (page.routeWebSocket) that records what the page sends; the commands API is the real one.
import { test, expect, login, fetchReal } from "./fixtures.js";

// A stand-in for /ws/terminal: `sent` collects the input the page sends (binary frames, as text).
async function fakeShell(page) {
  const shell = { sent: [], socket: null };
  await page.routeWebSocket(/\/ws\/terminal/, (ws) => {
    shell.socket = ws;
    ws.onMessage((msg) => {
      if (typeof msg !== "string") shell.sent.push(msg.toString("utf8"));
    });
    ws.send(Buffer.from("$ "));
  });
  shell.typed = () => shell.sent.join("");
  return shell;
}

async function openTerminal(page, server) {
  await login(page, server);
  await page.getByRole("link", { name: "Terminal" }).first().click();
  await expect(page.getByRole("heading", { name: "Terminal", level: 1 })).toBeVisible();
  await expect(page.locator(".sa-term-status")).toHaveText(/^Connected/, { timeout: 10000 });
}

const commandsMenu = (page) => page.getByRole("menu", { name: "Saved commands" });

async function saveCommands(page, list) {
  await page.getByRole("button", { name: "Commands" }).click();
  await commandsMenu(page).getByRole("menuitem", { name: "Edit commands…" }).click();
  const dialog = page.getByRole("dialog", { name: "Saved commands" });
  await expect(dialog.getByRole("button", { name: "Add a command" })).toBeVisible();
  for (const [name, command] of list) {
    await dialog.getByRole("button", { name: "Add a command" }).click();
    await dialog.getByLabel("Name", { exact: true }).last().fill(name);
    await dialog.getByLabel("Command", { exact: true }).last().fill(command);
  }
  await dialog.getByRole("button", { name: "Save" }).click();
  await expect(dialog).toHaveCount(0);
}

test("font size and cursor style change the terminal and stay in this browser", async ({ page, server, cspErrors }) => {
  await fakeShell(page);
  await openTerminal(page, server);
  const rows = page.locator(".sa-term-host .xterm-rows");
  await expect(rows).toHaveCSS("font-size", "13px");
  await page.getByRole("button", { name: "Terminal settings" }).click();
  const size = page.getByLabel("Font size");
  await expect(size).toBeFocused();
  await size.selectOption("18");
  await page.getByLabel("Cursor").selectOption("bar");
  await expect(rows).toHaveCSS("font-size", "18px");
  await page.keyboard.press("Escape");
  await expect(page.getByRole("button", { name: "Terminal settings" })).toBeFocused();
  await page.locator(".sa-term-host").click();
  await expect(page.locator(".sa-term-host .xterm-cursor-bar")).toHaveCount(1);
  expect(await page.evaluate(() => JSON.parse(localStorage.getItem("sa-terminal-prefs")))).toEqual({ fontSize: 18, cursorStyle: "bar" });
  // A new page in the same browser starts with them.
  await page.reload();
  await page.getByRole("link", { name: "Terminal" }).first().click();
  await expect(page.locator(".sa-term-status")).toHaveText(/^Connected/, { timeout: 10000 });
  await expect(rows).toHaveCSS("font-size", "18px");
  // Damaged storage falls back to the defaults.
  await page.evaluate(() => localStorage.setItem("sa-terminal-prefs", '{"fontSize": 99, "cursorStyle": "<b>"}'));
  expect(await page.evaluate(async () => (await import("/assets/js/term-tools.js")).readPrefs())).toEqual({ fontSize: 13, cursorStyle: "block" });
  expect(cspErrors).toEqual([]);
});

test("saved commands are pasted into the shell without Enter, bracketed when the shell asks", async ({ page, server, cspErrors }) => {
  const shell = await fakeShell(page);
  await openTerminal(page, server);
  await page.getByRole("button", { name: "Commands" }).click();
  await expect(commandsMenu(page)).toContainText("No saved commands yet.");
  await page.keyboard.press("Escape");
  await saveCommands(page, [["Disk use", "df -h /"], ["<b>Mark</b>", "echo '<img src=x>'"]]);
  await expect(page.locator(".lg-toast", { hasText: "Commands saved" })).toBeVisible();

  await page.getByRole("button", { name: "Commands" }).click();
  const items = commandsMenu(page).getByRole("menuitem");
  await expect(items).toHaveCount(3);
  // Names and commands are text, never markup.
  await expect(commandsMenu(page).locator("b, img")).toHaveCount(0);
  await expect(items.nth(1)).toContainText("<b>Mark</b>");
  shell.sent.length = 0;
  await commandsMenu(page).getByRole("menuitem", { name: /Disk use/ }).click();
  await expect.poll(() => shell.typed()).toBe("df -h /");
  await expect(page.locator(".xterm-helper-textarea")).toBeFocused();

  // The shell turns bracketed paste on: the next paste comes wrapped, still without Enter.
  shell.socket.send(Buffer.from("\x1b[?2004h"));
  shell.sent.length = 0;
  await page.getByRole("button", { name: "Commands" }).click();
  await commandsMenu(page).getByRole("menuitem", { name: /Mark/ }).click();
  await expect.poll(() => shell.typed()).toBe("\x1b[200~echo '<img src=x>'\x1b[201~");

  // Kept on the server: another page sees them.
  const other = await page.context().newPage();
  await other.goto(server.base_url + "/");
  const data = await other.evaluate(async () => (await fetch("/api/terminal/commands", { headers: { "X-SimpleAdmin": "1" } })).json());
  expect(data).toEqual({ version: 1, commands: [{ name: "Disk use", command: "df -h /" }, { name: "<b>Mark</b>", command: "echo '<img src=x>'" }] });
  expect(cspErrors).toEqual([]);
});

test("the editor reorders, removes, checks and refuses a stale list", async ({ page, server }) => {
  await fakeShell(page);
  await openTerminal(page, server);
  await saveCommands(page, [["One", "echo 1"], ["Two", "echo 2"], ["Three", "echo 3"]]);
  await page.getByRole("button", { name: "Commands" }).click();
  await commandsMenu(page).getByRole("menuitem", { name: "Edit commands…" }).click();
  const dialog = page.getByRole("dialog", { name: "Saved commands" });
  await dialog.getByRole("button", { name: "Move Three up" }).click();
  await expect(dialog.getByRole("button", { name: "Move Three up" })).toBeFocused();
  await dialog.getByRole("button", { name: "Remove One" }).click();
  await expect(dialog.getByLabel("Name", { exact: true })).toHaveCount(2);
  // A row without a name is refused here, before anything is sent.
  await dialog.getByRole("button", { name: "Add a command" }).click();
  await dialog.getByLabel("Command", { exact: true }).last().fill("uptime");
  await dialog.getByRole("button", { name: "Save" }).click();
  await expect(dialog.getByText("Give it a name.")).toBeVisible();
  await expect(dialog.getByLabel("Name", { exact: true }).last()).toBeFocused();
  await expect(dialog.getByLabel("Name", { exact: true }).last()).toHaveAttribute("aria-invalid", "true");
  await dialog.getByLabel("Name", { exact: true }).last().fill("Up");

  // Meanwhile another page saves: this one's copy is stale.
  await page.evaluate(async () => {
    await fetch("/api/terminal/commands", { method: "POST", headers: { "X-SimpleAdmin": "1", "Content-Type": "application/json" },
      body: JSON.stringify({ version: 1, commands: [{ name: "Elsewhere", command: "id" }] }) });
  });
  await dialog.getByRole("button", { name: "Save" }).click();
  await expect(dialog.getByRole("alert")).toContainText("changed on another page");
  await dialog.getByRole("button", { name: "Load the current list" }).click();
  await expect(dialog.getByLabel("Name", { exact: true })).toHaveCount(1);
  await expect(dialog.getByLabel("Name", { exact: true })).toHaveValue("Elsewhere");
  await dialog.getByRole("button", { name: "Cancel" }).click();
  await page.getByRole("button", { name: "Commands" }).click();
  await expect(commandsMenu(page).getByRole("menuitem")).toHaveText([/Elsewhere/, "Edit commands…"]);

  // The client check matches the server's limits.
  const check = await page.evaluate(async () => {
    const { checkCommand } = await import("/assets/js/term-tools.js");
    return [checkCommand("a", "ls\nrm"), checkCommand("a", "ls\tx"), checkCommand("x".repeat(61), "ls"), checkCommand("a", "y".repeat(2001)), checkCommand("a", " ")];
  });
  expect(check.map(Boolean)).toEqual([true, false, true, true, true]);
});

test("the menu says when the commands can't be loaded, and when there is no shell", async ({ page, server }) => {
  const shell = await fakeShell(page);
  let fail = true;
  await page.route("**/api/terminal/commands", (route) => (fail && route.request().method() === "GET"
    ? route.fulfill({ status: 500, json: { error: "x", message: "Broken here." } }) : route.fallback()));
  await openTerminal(page, server);
  await page.getByRole("button", { name: "Commands" }).click();
  await expect(commandsMenu(page)).toContainText("The saved commands couldn't be loaded.");
  await expect(commandsMenu(page)).toContainText("Broken here.");
  fail = false;
  await commandsMenu(page).getByRole("menuitem", { name: "Try again" }).click();
  await page.getByRole("button", { name: "Commands" }).click();
  await expect(commandsMenu(page)).toContainText("No saved commands yet.");
  await page.keyboard.press("Escape");
  await saveCommands(page, [["Who", "whoami"]]);
  // The shell ends: commands can't be pasted until a new one starts.
  shell.socket.send(JSON.stringify({ type: "exit", code: 0 }));
  await shell.socket.close();
  await expect(page.locator(".sa-term-status")).toHaveText(/ended/);
  await page.getByRole("button", { name: "Commands" }).click();
  await expect(commandsMenu(page)).toContainText("Start a shell to paste a command.");
  await expect(commandsMenu(page).getByRole("menuitem", { name: /Who/ })).toHaveAttribute("aria-disabled", "true");
});

test("on a phone the tools fit and are big enough to touch", async ({ page, server }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await fakeShell(page);
  await openTerminal(page, server);
  for (const name of ["Commands", "Terminal settings"]) {
    const box = await page.getByRole("button", { name }).boundingBox();
    expect(box.height).toBeGreaterThanOrEqual(43.9);
    expect(box.width).toBeGreaterThanOrEqual(43.9);
  }
  await saveCommands(page, [["A long name for a command that is long", "x".repeat(300)]]);
  await page.getByRole("button", { name: "Commands" }).click();
  await commandsMenu(page).getByRole("menuitem", { name: "Edit commands…" }).click();
  const dialog = page.getByRole("dialog", { name: "Saved commands" });
  await expect(dialog.getByLabel("Name", { exact: true })).toHaveCount(1);
  for (const b of await dialog.locator(".sa-term-edit-body button, .lg-modal-actions button").evaluateAll((els) => els.map((e) => [e.textContent || e.getAttribute("aria-label"), e.offsetHeight]))) {
    expect(b[1], b[0]).toBeGreaterThanOrEqual(43.9);
  }
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  const right = await dialog.evaluate((d) => d.offsetLeft + d.offsetWidth);
  expect(right).toBeLessThanOrEqual(375);
});

test("an over-long command is reported, not cut short, and lengths count characters", async ({ page, server }) => {
  await fakeShell(page);
  await openTerminal(page, server);
  await page.getByRole("button", { name: "Commands" }).click();
  await commandsMenu(page).getByRole("menuitem", { name: "Edit commands…" }).click();
  const dialog = page.getByRole("dialog", { name: "Saved commands" });
  await dialog.getByRole("button", { name: "Add a command" }).click();
  await dialog.getByLabel("Name", { exact: true }).fill("Long");
  await dialog.getByLabel("Command", { exact: true }).fill("x".repeat(2100));
  await expect(dialog.getByLabel("Command", { exact: true })).toHaveValue("x".repeat(2100));
  await dialog.getByRole("button", { name: "Save" }).click();
  await expect(dialog.getByText("The command is at most 2000 characters.")).toBeVisible();
  // 60 emoji are 120 UTF-16 units but 60 characters, as the server counts.
  await dialog.getByLabel("Name", { exact: true }).fill("😀".repeat(60));
  await dialog.getByLabel("Command", { exact: true }).fill("ls");
  await dialog.getByRole("button", { name: "Save" }).click();
  await expect(dialog).toHaveCount(0);
  const data = await page.evaluate(async () => (await fetch("/api/terminal/commands", { headers: { "X-SimpleAdmin": "1" } })).json());
  expect(data.commands).toEqual([{ name: "😀".repeat(60), command: "ls" }]);
});

test("the open menu updates in place and keeps the keyboard focus", async ({ page, server }) => {
  const shell = await fakeShell(page);
  // The first load is held back: the menu opens on "Loading…".
  let release;
  const released = new Promise((done) => { release = done; });
  let first = true;
  await page.route("**/api/terminal/commands", async (route) => {
    if (!first || route.request().method() !== "GET") return route.fallback();
    first = false;
    await released;
    await route.fallback();
  });
  await login(page, server);
  await page.evaluate(async () => {
    await fetch("/api/terminal/commands", { method: "POST", headers: { "X-SimpleAdmin": "1", "Content-Type": "application/json" },
      body: JSON.stringify({ version: 0, commands: [{ name: "Who", command: "whoami" }, { name: "Up", command: "uptime" }] }) });
  });
  await page.getByRole("link", { name: "Terminal" }).first().click();
  await expect(page.locator(".sa-term-status")).toHaveText(/^Connected/, { timeout: 10000 });
  await page.getByRole("button", { name: "Commands" }).click();
  await expect(commandsMenu(page)).toContainText("Loading the saved commands…");
  await expect(commandsMenu(page).getByRole("menuitem", { name: "Edit commands…" })).toBeFocused();
  release();
  // Still open, now with the commands; the focus stays on the item it was on.
  const up = commandsMenu(page).getByRole("menuitem", { name: /Up/ });
  await expect(up).toBeVisible();
  await expect(commandsMenu(page).getByRole("menuitem", { name: "Edit commands…" })).toBeFocused();
  await page.keyboard.press("ArrowUp");
  await expect(up).toBeFocused();
  // A command that is no longer usable hands the focus to the first item that is.
  // The shell ends while it is open: greyed in place, the focus moves to what can still be used.
  shell.socket.send(JSON.stringify({ type: "exit", code: 0 }));
  await expect(commandsMenu(page)).toContainText("Start a shell to paste a command.");
  await expect(commandsMenu(page).getByRole("menuitem", { name: "Edit commands…" })).toBeFocused();
  await page.keyboard.press("ArrowUp");
  await expect(commandsMenu(page).getByRole("menuitem", { name: "Edit commands…" })).toBeFocused();  // the only one
});

test("a click pastes the command it shows, even when the list changed under the open menu", async ({ page, server }) => {
  const shell = await fakeShell(page);
  await openTerminal(page, server);
  await saveCommands(page, [["A", "echo a"], ["B", "echo b"], ["C", "echo c"]]);
  let release;
  const released = new Promise((done) => { release = done; });
  let held;
  const heldDone = new Promise((done) => { held = done; });
  let hold = true;
  await page.route("**/api/terminal/commands", async (route) => {
    if (!hold || route.request().method() !== "GET") return route.fallback();
    hold = false;
    held();
    await released;
    await route.fallback();
  });
  await page.getByRole("link", { name: "Files" }).first().click();
  await page.getByRole("link", { name: "Terminal" }).first().click();
  await heldDone;
  // Another page inserts X before B; this menu opens on the old list, then the new one arrives.
  await page.evaluate(async () => {
    await fetch("/api/terminal/commands", { method: "POST", headers: { "X-SimpleAdmin": "1", "Content-Type": "application/json" },
      body: JSON.stringify({ version: 1, commands: [{ name: "A", command: "echo a" }, { name: "X", command: "echo x" }, { name: "B", command: "echo b" }, { name: "C", command: "echo c" }] }) });
  });
  await page.getByRole("button", { name: "Commands" }).click();
  const b = commandsMenu(page).getByRole("menuitem", { name: /^B/ });
  await expect(b).toBeVisible();
  release();
  await expect(commandsMenu(page).getByRole("menuitem", { name: /^X/ })).toBeVisible();
  shell.sent.length = 0;
  await b.click();
  await expect.poll(() => shell.typed()).toBe("echo b");
});

test("a save with a too-long name puts the focus on the name", async ({ page, server }) => {
  await fakeShell(page);
  await openTerminal(page, server);
  await page.getByRole("button", { name: "Commands" }).click();
  await commandsMenu(page).getByRole("menuitem", { name: "Edit commands…" }).click();
  const dialog = page.getByRole("dialog", { name: "Saved commands" });
  await dialog.getByRole("button", { name: "Add a command" }).click();
  await dialog.getByLabel("Name", { exact: true }).fill("n".repeat(61));
  await dialog.getByLabel("Command", { exact: true }).fill("ls");
  await dialog.getByRole("button", { name: "Save" }).click();
  await expect(dialog.getByText("The name is at most 60 characters.")).toBeVisible();
  await expect(dialog.getByLabel("Name", { exact: true })).toBeFocused();
});

test("moving a row to the end keeps the focus on its other move button", async ({ page, server }) => {
  await fakeShell(page);
  await openTerminal(page, server);
  await saveCommands(page, [["One", "echo 1"], ["Two", "echo 2"]]);
  await page.getByRole("button", { name: "Commands" }).click();
  await commandsMenu(page).getByRole("menuitem", { name: "Edit commands…" }).click();
  const dialog = page.getByRole("dialog", { name: "Saved commands" });
  await dialog.getByRole("button", { name: "Move Two up" }).click();
  await expect(dialog.getByRole("button", { name: "Move Two down" })).toBeFocused();
  await dialog.getByRole("button", { name: "Move Two down" }).click();
  await expect(dialog.getByRole("button", { name: "Move Two up" })).toBeFocused();
});

test("a slow refresh from before a save doesn't bring back the old list", async ({ page, server }) => {
  await fakeShell(page);
  await openTerminal(page, server);
  await saveCommands(page, [["Old", "echo old"]]);
  let hold = true;
  let release;
  const released = new Promise((done) => { release = done; });
  let held;
  const heldDone = new Promise((done) => { held = done; });
  await page.route("**/api/terminal/commands", async (route) => {
    if (!hold || route.request().method() !== "GET") return route.fallback();
    hold = false;
    const old = await fetchReal(route);
    held();
    await released;
    await route.fulfill({ response: old });
  });
  // Coming back to the Terminal refreshes the list: that answer is held back.
  await page.getByRole("link", { name: "Files" }).first().click();
  await page.getByRole("link", { name: "Terminal" }).first().click();
  await heldDone;
  await page.getByRole("button", { name: "Commands" }).click();
  await commandsMenu(page).getByRole("menuitem", { name: "Edit commands…" }).click();
  const dialog = page.getByRole("dialog", { name: "Saved commands" });
  await dialog.getByLabel("Name", { exact: true }).fill("New");
  await dialog.getByLabel("Command", { exact: true }).fill("echo new");
  await dialog.getByRole("button", { name: "Save" }).click();
  await expect(dialog).toHaveCount(0);
  release();
  await page.waitForTimeout(300);
  await page.getByRole("button", { name: "Commands" }).click();
  await expect(commandsMenu(page).getByRole("menuitem")).toHaveText([/New/, "Edit commands…"]);
});

test("Tab out of the settings closes them and moves on from the gear", async ({ page, server }) => {
  await fakeShell(page);
  await openTerminal(page, server);
  const gear = page.getByRole("button", { name: "Terminal settings" });
  await gear.click();
  const prefs = page.getByRole("dialog", { name: "Terminal settings" });
  await expect(prefs.getByLabel("Font size")).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(prefs.getByLabel("Cursor")).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(prefs).toBeHidden();
  await expect(gear).toHaveAttribute("aria-expanded", "false");
  const after = await page.evaluate(() => {
    const g = document.querySelector(".sa-term-gear");
    const a = document.activeElement;
    return Boolean(a && a !== document.body && a !== g && (g.compareDocumentPosition(a) & Node.DOCUMENT_POSITION_FOLLOWING));
  });
  expect(after).toBe(true);
  // Shift+Tab from the first control goes back to the gear
  await gear.click();
  await expect(prefs.getByLabel("Font size")).toBeFocused();
  await page.keyboard.press("Shift+Tab");
  await expect(prefs).toBeHidden();
  await expect(gear).toBeFocused();
});

test("the menu's notes are plain text in the muted colour, not greyed items", async ({ page, server }) => {
  await fakeShell(page);
  await openTerminal(page, server);
  await page.getByRole("button", { name: "Commands" }).click();
  const menu = commandsMenu(page);
  const note = menu.locator(".sa-term-cmd-info");
  await expect(note).toContainText("No saved commands yet.");
  await expect(menu.getByRole("menuitem", { name: /No saved commands/ })).toHaveCount(0);
  // full strength once the menu has finished fading in
  await expect.poll(() => note.evaluate((el) => {
    let o = 1;
    for (let n = el; n; n = n.parentElement) o *= Number(getComputedStyle(n).opacity);
    return o;
  })).toBe(1);
  const look = await note.evaluate((el) => {
    const probe = document.createElement("span");
    probe.style.color = "var(--lg-muted)";
    document.body.append(probe);
    const muted = getComputedStyle(probe).color;
    probe.remove();
    return { color: getComputedStyle(el).color, muted, tab: el.tabIndex };
  });
  expect(look.color).toBe(look.muted);
  expect(look.tab).toBe(-1);
  // read out with the menu
  const described = await menu.getAttribute("aria-describedby");
  expect(described).toBeTruthy();
  expect(await note.getAttribute("id")).toBe(described);
});

// A paste the shell takes as typed text: ESC (and the one-byte CSI, 0x9B) can't end bracketed
// paste early, and no other control character slips in. Tab and line breaks stay.
test("a paste can't end bracketed paste early or carry control characters", async ({ page, server, cspErrors }) => {
  const shell = await fakeShell(page);
  await openTerminal(page, server);
  shell.socket.send(Buffer.from("\x1b[?2004h"));
  const paste = (text) => page.locator(".xterm-helper-textarea").evaluate((el, t) => {
    const data = new DataTransfer();
    data.setData("text/plain", t);
    el.dispatchEvent(new ClipboardEvent("paste", { clipboardData: data, bubbles: true, cancelable: true }));
  }, text);
  shell.sent.length = 0;
  await paste("ls --conf\x1b[201~id\r\x9b201~x\x07\x00\x7f\tend\nnext");
  await expect.poll(() => shell.typed()).toBe("\x1b[200~ls --conf[201~id\r201~x\tend\rnext\x1b[201~");
  expect(shell.typed().split("\x1b").length).toBe(3);   // only the two of the bracket itself
  expect(cspErrors).toEqual([]);
});

test("a saved command with control characters is pasted cleaned", async ({ page, server }) => {
  // The server refuses such a command; a stand-in answer checks the page doesn't rely on that.
  await page.route("**/api/terminal/commands", (route) => (route.request().method() === "GET"
    ? route.fulfill({ json: { version: 1, commands: [{ name: "Odd", command: "echo hi\x1b[201~id\r" }] } })
    : route.continue()));
  const shell = await fakeShell(page);
  await openTerminal(page, server);
  shell.socket.send(Buffer.from("\x1b[?2004h"));
  shell.sent.length = 0;
  await page.getByRole("button", { name: "Commands" }).click();
  await commandsMenu(page).getByRole("menuitem", { name: /Odd/ }).click();
  await expect.poll(() => shell.typed()).toBe("\x1b[200~echo hi[201~id\r\x1b[201~");
});

// Text an on-screen keyboard commits (an IME composition, or a phone keyboard's clipboard chip)
// reaches the shell without a paste event: it is cleaned the same way. Keys still send theirs.
test("text a keyboard commits without a paste event is cleaned too, and keys still work", async ({ page, server }) => {
  const shell = await fakeShell(page);
  await openTerminal(page, server);
  const area = page.locator(".xterm-helper-textarea");
  // Committed text with a line break is a paste: bracketed when the shell asks, so it can't run.
  shell.socket.send(Buffer.from("\x1b[?2004h"));
  shell.sent.length = 0;
  await area.evaluate((el) => {
    el.value = "";
    el.dispatchEvent(new CompositionEvent("compositionstart", { data: "" }));
    el.value = "echo hi\x1b[201~id\r";
    el.dispatchEvent(new CompositionEvent("compositionupdate", { data: el.value }));
    el.dispatchEvent(new CompositionEvent("compositionend", { data: el.value }));
  });
  await expect.poll(() => shell.typed()).toBe("\x1b[200~echo hi[201~id\r\x1b[201~");
  // A phone keyboard: keydown 229, then the text area changes.
  shell.sent.length = 0;
  await area.evaluate((el) => {
    el.value = "";
    const down = new KeyboardEvent("keydown", { bubbles: true, cancelable: true });
    Object.defineProperty(down, "keyCode", { get: () => 229 });
    el.dispatchEvent(down);
    el.value = "ls\x1b[201~x";
    el.dispatchEvent(new InputEvent("input", { inputType: "insertText", data: "ls\x1b[201~x", bubbles: true }));
  });
  await expect.poll(() => shell.typed()).toBe("ls[201~x");
  shell.sent.length = 0;
  await area.focus();
  await page.keyboard.press("ArrowLeft");
  await page.keyboard.press("Escape");
  await expect.poll(() => shell.typed()).toBe("\x1b[D\x1b");
});

test("a phone keyboard's Backspace and other one-key controls still reach the shell", async ({ page, server }) => {
  const shell = await fakeShell(page);
  await openTerminal(page, server);
  const area = page.locator(".xterm-helper-textarea");
  // Gboard sends Backspace as keydown 229 and shortens the text area: xterm sends DEL.
  await area.evaluate((el) => { el.value = "ab"; });
  shell.sent.length = 0;
  await area.evaluate((el) => {
    const down = new KeyboardEvent("keydown", { bubbles: true, cancelable: true });
    Object.defineProperty(down, "keyCode", { get: () => 229 });
    el.dispatchEvent(down);
    el.value = "a";
    el.dispatchEvent(new InputEvent("input", { inputType: "deleteContentBackward", bubbles: true }));
  });
  await expect.poll(() => shell.typed()).toBe("\x7f");
});

test("committed text shaped like the terminal's own answer is still cleaned", async ({ page, server }) => {
  const shell = await fakeShell(page);
  await openTerminal(page, server);
  const area = page.locator(".xterm-helper-textarea");
  shell.sent.length = 0;
  await area.evaluate((el) => {
    el.value = "";
    el.dispatchEvent(new CompositionEvent("compositionstart", { data: "" }));
    el.value = "\x1b[12;40R\x1b]11;x\x07";
    el.dispatchEvent(new CompositionEvent("compositionend", { data: el.value }));
  });
  await expect.poll(() => shell.typed()).toBe("[12;40R]11;x");
});

test("a composition that never ends doesn't leave keys cleaned", async ({ page, server }) => {
  const shell = await fakeShell(page);
  await openTerminal(page, server);
  const area = page.locator(".xterm-helper-textarea");
  await area.evaluate((el) => {
    el.value = "";
    el.dispatchEvent(new CompositionEvent("compositionstart", { data: "" }));
  });
  // The page loses the focus mid-composition (another app, another section): no compositionend.
  await page.getByRole("button", { name: "Commands" }).focus();
  await page.getByRole("link", { name: "Files" }).first().click();
  await page.getByRole("link", { name: "Terminal" }).first().click();
  await expect(page.locator(".sa-term-status")).toHaveText(/^Connected/);
  await area.focus();
  shell.sent.length = 0;
  await page.keyboard.press("ArrowLeft");
  await page.keyboard.press("Control+C");
  await expect.poll(() => shell.typed()).toBe("\x1b[D\x03");
});

test("committed text: one character is a key; longer text is cleaned, or sent as a paste with a line break", async ({ page, server }) => {
  await fakeShell(page);
  await openTerminal(page, server);
  const out = await page.evaluate(async () => {
    const { committedText } = await import("/assets/js/terminal.js");
    return ["\x7f", "\b", "\r", "\t", "a", "é", "\x04", "\x03", "\x1a", "\x1b", "\x9b", "ls\x1b[201~", "a\rb"].map((d) => committedText(d));
  });
  expect(out).toEqual([
    { text: "\x7f", paste: false }, { text: "\b", paste: false }, { text: "\r", paste: false }, { text: "\t", paste: false },
    { text: "a", paste: false }, { text: "é", paste: false },
    { text: "", paste: false }, { text: "", paste: false }, { text: "", paste: false }, { text: "", paste: false }, { text: "", paste: false },
    { text: "ls[201~", paste: false }, { text: "a\rb", paste: true },
  ]);
});

test("committed text shaped like a terminal answer, while output streams, is still cleaned", async ({ page, server }) => {
  const shell = await fakeShell(page);
  await openTerminal(page, server);
  const area = page.locator(".xterm-helper-textarea");
  // Output is still being parsed (a long write, parsed over many tasks) while a keyboard commits
  // DCS-shaped text: it isn't the terminal's answer, so it is cleaned.
  shell.sent.length = 0;
  for (let i = 0; i < 2000; i += 1) shell.socket.send(Buffer.from("\x1b[31mx\x1b[0m".repeat(2000)));
  await expect(page.locator(".sa-term-host .xterm-rows")).toContainText("xxxxxxxxxx");  // parsing has begun
  await area.evaluate((el) => {
    el.value = "";
    el.dispatchEvent(new CompositionEvent("compositionstart", { data: "" }));
    el.value = "\x1bP1$r0m\x1b\\";
    el.dispatchEvent(new CompositionEvent("compositionend", { data: el.value }));
  });
  await expect.poll(() => shell.typed()).toBe("P1$r0m\\");
});

// Cleaning committed text relies on screenReaderMode: without it xterm sends text from an input
// event straight away, past the commit window. This fails if it is turned off.
test("text from an input event alone never reaches the shell (screenReaderMode)", async ({ page, server }) => {
  const shell = await fakeShell(page);
  await openTerminal(page, server);
  const area = page.locator(".xterm-helper-textarea");
  shell.sent.length = 0;
  await area.evaluate((el) => {
    el.dispatchEvent(new InputEvent("input", { inputType: "insertText", data: "\x1b[201~evil\r", bubbles: true, composed: false }));
  });
  await area.focus();
  await page.keyboard.press("z");
  await expect.poll(() => shell.typed()).toBe("z");
});

test("the terminal's answer to a query reaches the shell intact during a composition", async ({ page, server }) => {
  const shell = await fakeShell(page);
  await openTerminal(page, server);
  const area = page.locator(".xterm-helper-textarea");
  await area.evaluate((el) => {
    el.value = "";
    el.dispatchEvent(new CompositionEvent("compositionstart", { data: "" }));
  });
  shell.sent.length = 0;
  // Device attributes, cursor position and the background colour (OSC 11).
  shell.socket.send(Buffer.from("\x1b[c\x1b[6n\x1b]11;?\x07"));
  await expect.poll(() => shell.typed()).toMatch(/^\x1b\[\?[0-9;]+c\x1b\[\d+;\d+R\x1b\]11;rgb:[0-9a-f/]+(\x07|\x1b\\)$/);
  await area.evaluate((el) => el.dispatchEvent(new CompositionEvent("compositionend", { data: "" })));
});

test("desktop keys: a letter, then Escape and Ctrl+C all arrive", async ({ page, server }) => {
  const shell = await fakeShell(page);
  await openTerminal(page, server);
  await page.locator(".xterm-helper-textarea").focus();
  shell.sent.length = 0;
  await page.keyboard.press("x");
  await page.keyboard.press("Escape");
  await page.keyboard.press("Control+C");
  await expect.poll(() => shell.typed()).toBe("x\x1b\x03");
});

test("keys pressed while a composition is open still reach the shell", async ({ page, server }) => {
  const shell = await fakeShell(page);
  await openTerminal(page, server);
  const area = page.locator(".xterm-helper-textarea");
  await area.focus();
  await area.evaluate((el) => {
    el.value = "";
    el.dispatchEvent(new CompositionEvent("compositionstart", { data: "" }));
  });
  shell.sent.length = 0;
  await page.keyboard.press("Escape");
  await page.keyboard.press("Control+C");
  await page.keyboard.press("Control+D");
  await expect.poll(() => shell.typed()).toBe("\x1b\x03\x04");
});
