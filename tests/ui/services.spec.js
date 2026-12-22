// Browser tests for the Services section. The listing and actions are faked with page.route so
// nothing on this computer is started or stopped; one test reads the real listing.
import { test, expect, login } from "./fixtures.js";

const svc = (over) => ({ description: "", detail: null, pid: null, boot: null, scope: "user", needs_admin: false, state: "stopped", ...over });
const LISTING = {
  supported: true, manager: "launchd", elevated: false,
  services: [
    svc({ id: "gui/501/com.example.agent", name: "com.example.agent", state: "running", pid: 512 }),
    svc({ id: "gui/501/com.example.broken", name: "com.example.broken", state: "failed", detail: "last exit status 78" }),
    svc({ id: "gui/501/com.example.idle", name: "com.example.idle" }),
    svc({ id: "gui/501/com.apple.hidden", name: "com.apple.hidden", state: "running", pid: 9 }),
    svc({ id: "system/com.example.daemon", name: "com.example.daemon", state: "running", pid: 77, scope: "system", needs_admin: true }),
    svc({ id: "gui/501/<img src=x onerror=alert(1)>", name: "<img src=x onerror=alert(1)>" }),
    svc({ id: "gui/501/com.example.masked", name: "com.example.masked", state: "done", detail: "masked" }),
  ],
};

async function fake(page, listing = LISTING, onAction = null) {
  const calls = [];
  let current = structuredClone(listing);
  await page.route("**/api/services", (route) => route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(current) }));
  await page.route("**/api/services/info?*", (route) => route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({
    id: "gui/501/com.example.agent", name: "com.example.agent", path: "/Users/me/Library/LaunchAgents/com.example.agent.plist",
    program: "/usr/local/bin/agent", pid: 512, last_exit: null, boot: null, keepalive: true }) }));
  await page.route("**/api/services/action", async (route) => {
    const body = route.request().postDataJSON();
    calls.push(body);
    if (onAction) return onAction(route, body);
    const s = current.services.find((x) => x.id === body.id);
    s.state = body.action === "stop" ? "stopped" : "running";
    s.pid = body.action === "stop" ? null : 600;
    return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ service: s }) });
  });
  return calls;
}

async function openServices(page, server) {
  await login(page, server);
  await page.getByRole("link", { name: "Services" }).first().click();
  await expect(page.getByRole("heading", { name: "Services", level: 1 })).toBeVisible();
}
const rowOf = (page, name) => page.locator(".sa-svc").filter({ has: page.getByRole("button", { name: `Details of ${name}`, exact: true }) });

test("lists services with their state; filter, search and Apple's services", async ({ page, server, cspErrors }) => {
  await fake(page);
  await openServices(page, server);
  await expect(page.locator(".sa-svc")).toHaveCount(6);  // Apple's hidden
  await expect(page.locator(".sa-svc-count")).toHaveText("7 services, 6 shown");
  // A masked unit can't start again, so it offers Stop but not Restart.
  await expect(rowOf(page, "com.example.masked").getByRole("button")).toHaveText(["com.example.masked", "Stop"]);
  await expect(rowOf(page, "com.example.agent").locator(".sa-svc-state")).toHaveText("Running · PID 512");
  await expect(rowOf(page, "com.example.broken").locator(".sa-svc-state")).toHaveText("Failed");
  await expect(rowOf(page, "<img src=x onerror=alert(1)>")).toHaveCount(1);  // only ever text
  await expect(page.locator(".sa-svc img")).toHaveCount(0);
  await page.getByLabel("Show Apple's services").check();
  await expect(page.locator(".sa-svc")).toHaveCount(7);
  await page.getByLabel("Show", { exact: true }).selectOption("failed");
  await expect(page.locator(".sa-svc")).toHaveCount(1);
  await page.getByLabel("Show", { exact: true }).selectOption("all");
  await page.getByRole("searchbox", { name: "Search services" }).fill("daemon");
  await expect(page.locator(".sa-svc")).toHaveCount(1);
  await page.getByRole("searchbox", { name: "Search services" }).fill("nothing-like-this");
  await expect(page.getByText("No service matches “nothing-like-this”.")).toBeVisible();
  expect(cspErrors).toEqual([]);
});

test("Start, Stop and Restart each ask first", async ({ page, server }) => {
  const calls = await fake(page);
  await openServices(page, server);
  await rowOf(page, "com.example.idle").getByRole("button", { name: "Start com.example.idle" }).click();
  await page.getByRole("dialog", { name: "Start com.example.idle?" }).getByRole("button", { name: "Start" }).click();
  await expect(page.locator(".lg-toast").filter({ hasText: "com.example.idle was started" })).toBeVisible();
  await expect(rowOf(page, "com.example.idle").locator(".sa-svc-state")).toHaveText("Running · PID 600");
  await rowOf(page, "com.example.agent").getByRole("button", { name: "Stop com.example.agent" }).click();
  const dialog = page.getByRole("dialog", { name: "Stop com.example.agent?" });
  await expect(dialog).toBeVisible();
  await expect(dialog.getByText("launchd keeps this service alive")).toBeVisible();  // keepalive from the details
  await dialog.getByRole("button", { name: "Cancel" }).click();
  await expect(dialog).toHaveCount(0);
  expect(calls).toEqual([{ id: "gui/501/com.example.idle", action: "start" }]);
  await rowOf(page, "com.example.agent").getByRole("button", { name: "Restart com.example.agent" }).click();
  await page.getByRole("dialog", { name: "Restart com.example.agent?" }).getByRole("button", { name: "Restart" }).click();
  await expect(page.locator(".lg-toast").filter({ hasText: "com.example.agent was restarted" })).toBeVisible();
  expect(calls[1]).toEqual({ id: "gui/501/com.example.agent", action: "restart" });
});

test("a system service needs administrator rights; a failure is shown", async ({ page, server }) => {
  const calls = await fake(page, LISTING, (route) => route.fulfill({ status: 502, contentType: "application/json", body: '{"error":"failed","message":"Boot-out failed: 5: Input/output error"}' }));
  await openServices(page, server);
  await expect(page.getByText("System services need SimpleAdmin to run as administrator")).toBeVisible();
  const stop = rowOf(page, "com.example.daemon").getByRole("button", { name: "Stop com.example.daemon" });
  await expect(stop).toHaveAttribute("aria-disabled", "true");
  await stop.click({ force: true });  // aria-disabled: Playwright would wait for it to be enabled
  await expect(page.locator(".lg-toast").filter({ hasText: /administrator/ }).first()).toBeVisible();
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await rowOf(page, "com.example.idle").getByRole("button", { name: "Start com.example.idle" }).click();
  await page.getByRole("dialog", { name: "Start com.example.idle?" }).getByRole("button", { name: "Start" }).click();
  await expect(page.locator(".lg-toast").filter({ hasText: "Boot-out failed: 5: Input/output error" })).toBeVisible();
  expect(calls).toEqual([{ id: "gui/501/com.example.idle", action: "start" }]);
});

test("details: × in the corner, where it is defined and the program", async ({ page, server }) => {
  await fake(page);
  await openServices(page, server);
  await page.getByRole("button", { name: "Details of com.example.agent", exact: true }).click();
  const dialog = page.getByRole("dialog", { name: "com.example.agent" });
  await expect(dialog.getByText("/Users/me/Library/LaunchAgents/com.example.agent.plist")).toBeVisible();
  await expect(dialog.getByText("/usr/local/bin/agent")).toBeVisible();
  await expect(dialog.getByText(/Yes: launchd starts it again/)).toBeVisible();
  await dialog.getByRole("button", { name: "Close" }).click();
  await expect(dialog).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Details of com.example.agent", exact: true })).toBeFocused();
});

test("without systemd the section says so", async ({ page, server }) => {
  await fake(page, { supported: false, manager: null, elevated: false, services: [] });
  await openServices(page, server);
  await expect(page.getByText("Services need systemd")).toBeVisible();
});

test("fits a phone without sideways scrolling", async ({ page, server }) => {
  await page.setViewportSize({ width: 375, height: 740 });
  await fake(page);
  await openServices(page, server);
  await expect(page.locator(".sa-svc").first()).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  const box = await rowOf(page, "com.example.agent").getByRole("button", { name: "Stop com.example.agent" }).boundingBox();
  expect(box.height).toBeGreaterThanOrEqual(44);
});

test("the real listing of this computer loads", async ({ page, server }) => {
  await openServices(page, server);
  await expect(page.locator(".sa-svc").first()).toBeVisible({ timeout: 15000 });
  await expect(page.locator(".sa-svc-count")).toHaveText(/^\d+ services/);
});

test("names, descriptions and details with control characters are shown written out; actions keep the real id", async ({ page, server }) => {
  const odd = svc({ id: "gui/501/odd\x1b[1m", name: "odd\x1b[1m", description: "says\x1b[201~hi\r", boot: "odd\x07" });
  const calls = await fake(page, { ...LISTING, services: [odd] });
  await page.route("**/api/services/info?*", (route) => route.fulfill({ json: { id: odd.id, name: odd.name, path: "/p\x1bq", program: "/bin/x\r", pid: null, last_exit: null, boot: null, keepalive: null } }));
  await openServices(page, server);
  const name = page.getByRole("button", { name: "Details of odd\\x1b[1m", exact: true });
  await expect(name).toHaveText("odd\\x1b[1m");
  await expect(page.locator(".sa-svc-sub")).toHaveText("says\\x1b[201~hi\\x0d · Yours · starts at boot: odd\\x07");
  await name.click();
  const dialog = page.getByRole("dialog", { name: "odd\\x1b[1m" });
  await expect(dialog.locator(".sa-proc-sub")).toHaveText("says\\x1b[201~hi\\x0d");
  await expect(dialog.locator("dd").filter({ hasText: "/p" })).toHaveText("/p\\x1bq");
  await expect(dialog.locator("dd").filter({ hasText: "/bin/x" })).toHaveText("/bin/x\\x0d");
  await page.keyboard.press("Escape");
  await page.getByRole("button", { name: "Start odd\\x1b[1m" }).click();
  const confirm = page.getByRole("dialog", { name: "Start odd\\x1b[1m?" });
  await expect(confirm).toContainText("odd\\x1b[1m starts");
  await confirm.getByRole("button", { name: "Start", exact: true }).click();
  await expect.poll(() => calls).toEqual([{ id: "gui/501/odd\x1b[1m", action: "start" }]);
});
