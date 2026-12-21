// Browser tests for the Power section. Requests are faked with page.route so nothing here is
// ever restarted; one test reads the real (unprivileged) status.
import { test, expect, login } from "./fixtures.js";

const STATUS = { elevated: true, actions: ["restart", "shutdown"], how: { restart: "systemctl reboot", shutdown: "systemctl poweroff" }, busy: null };

async function fake(page, status = STATUS, onRequest = null) {
  const calls = [];
  await page.route("**/api/power", (route) => {
    if (route.request().method() === "POST") {
      const body = route.request().postDataJSON();
      calls.push(body);
      if (onRequest) return onRequest(route, body);
      return route.fulfill({ status: 202, contentType: "application/json", body: JSON.stringify({ action: body.action }) });
    }
    return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(status) });
  });
  return calls;
}

async function openPower(page, server) {
  await login(page, server);
  await page.getByRole("link", { name: "Power" }).first().click();
  await expect(page.getByRole("heading", { name: "Power", level: 1 })).toBeVisible();
}

test("not running as root: the actions are locked and say why", async ({ page, server }) => {
  await openPower(page, server);  // the real server runs unprivileged
  const restart = page.getByRole("button", { name: "Restart…" });
  await expect(restart).toHaveAttribute("aria-disabled", "true");
  await expect(page.getByText(/doesn't start again by itself/).first()).toBeVisible();
  await restart.click({ force: true });  // aria-disabled: Playwright waits otherwise
  await expect(page.getByText(/needs administrator rights/)).toBeVisible();
  await expect(page.getByRole("dialog")).toHaveCount(0);
});

test("Restart asks first, naming the computer, and Cancel does nothing", async ({ page, server, cspErrors }) => {
  const calls = await fake(page);
  await openPower(page, server);
  await expect(page.getByText("systemctl reboot")).toBeVisible();
  await page.getByRole("button", { name: "Restart…" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByRole("heading", { name: /^Restart .+\?$/ })).toBeVisible();
  await dialog.getByRole("button", { name: "Cancel" }).click();
  await expect(dialog).toHaveCount(0);
  expect(calls).toEqual([]);
  await page.getByRole("button", { name: "Restart…" }).click();
  await page.getByRole("dialog").getByRole("button", { name: /^Restart / }).click();
  await expect.poll(() => calls).toEqual([{ action: "restart" }]);
  await expect(page.getByText(/is restarting/)).toBeVisible();
  await expect(page.getByText(/start it on the computer to use it again/)).toBeVisible();
  expect(cspErrors).toEqual([]);
});

test("Shut down, and a refusal from the server is shown", async ({ page, server }) => {
  const calls = await fake(page, STATUS, (route) => route.fulfill({ status: 409, contentType: "application/json", body: JSON.stringify({ error: "busy", message: "An update is being installed: wait for it to end." }) }));
  await openPower(page, server);
  await page.getByRole("button", { name: "Shut down…" }).click();
  await page.getByRole("dialog").getByRole("button", { name: /^Shut down / }).click();
  await expect.poll(() => calls).toEqual([{ action: "shutdown" }]);
  await expect(page.getByText("An update is being installed: wait for it to end.").first()).toBeVisible();
});

test("while busy the actions explain why and send nothing", async ({ page, server }) => {
  const calls = await fake(page, { ...STATUS, busy: "An update is being installed: wait for it to end." });
  await openPower(page, server);
  await expect(page.getByRole("note").filter({ hasText: "An update is being installed" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Restart…" })).toHaveAttribute("aria-disabled", "true");
  await page.getByRole("button", { name: "Restart…" }).click({ force: true });
  await expect(page.getByText("An update is being installed: wait for it to end.")).toHaveCount(2);  // the note and the toast
  await expect(page.getByRole("dialog")).toHaveCount(0);
  expect(calls).toEqual([]);
});

test("fits a phone", async ({ page, server }) => {
  await page.setViewportSize({ width: 375, height: 740 });
  await fake(page);
  await login(page, server);
  await page.goto(`${server.base_url}/#/power`);
  await expect(page.getByRole("button", { name: "Shut down…" })).toBeVisible();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});

test("no command on this computer: the action says so and sends nothing", async ({ page, server }) => {
  const calls = await fake(page, { ...STATUS, how: { restart: null, shutdown: "shutdown -h now" } });
  await openPower(page, server);
  await expect(page.getByText("No command for this was found on this computer.")).toBeVisible();
  const restart = page.getByRole("button", { name: "Restart…" });
  await expect(restart).toHaveAttribute("aria-disabled", "true");
  await restart.click({ force: true });
  await expect(page.getByText(/no shutdown, reboot or poweroff command/)).toBeVisible();
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Shut down…" })).not.toHaveAttribute("aria-disabled", "true");
  expect(calls).toEqual([]);
});
