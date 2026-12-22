// Browser tests for the Users section. The /api/users routes are stubbed with page.route (the
// real server still answers login and /api/system); every test records the changes it sends.
import { test, expect, login, fetchReal } from "./fixtures.js";

const NEEDS_ADMIN = "This needs administrator rights. Start SimpleAdmin as administrator (Windows) or with sudo (macOS/Linux).";

function sampleData(extra = {}) {
  const user = (name, over = {}) => ({
    name, full_name: "", id: 501, groups: [name, "staff"], locked: false, admin: false, system: false, current: false, ...over,
  });
  return {
    elevated: true,
    filevault: false,
    users: [
      user("alice", { full_name: "Alice Admin", id: 501, groups: ["alice", "staff", "admin"], admin: true }),
      user("bob", { full_name: "Bob B", id: 502 }),
      user("carol", { id: 503, current: true }),
      user("locky", { id: 504, locked: true }),
      user("Bad.Name", { id: 505, groups: [] }),
      user("_spotlight", { id: 89, system: true, groups: ["_spotlight"] }),
      user("root", { id: 0, system: true, groups: ["wheel"] }),
    ],
    groups: [
      { name: "alice", id: 501, members: [], admin: false, system: false, primary: ["alice"] },
      { name: "bob", id: 502, members: [], admin: false, system: false, primary: ["bob"] },
      { name: "staff", id: 20, members: ["alice", "bob", "carol", "locky"], admin: false, system: false, primary: [] },
      { name: "admin", id: 80, members: ["alice"], admin: true, system: false, primary: [] },
      { name: "wheel", id: 0, members: ["root"], admin: true, system: true, primary: [] },
    ],
    ...extra,
  };
}

// Stubs /api/users*; `respond(path, body, data)` may return {status, json} for a change.
async function stub(page, data, respond) {
  const calls = [];
  const state = { data, listings: 0, listStatus: null };
  await page.route("**/api/users**", async (route) => {
    const req = route.request();
    const path = new URL(req.url()).pathname;
    if (req.method() === "GET") {
      state.listings += 1;
      if (state.listStatus) return route.fulfill({ status: state.listStatus, json: { error: "system_refused", message: "The account list could not be read." } });
      return route.fulfill({ json: state.data });
    }
    const body = req.postDataJSON();
    calls.push({ path, body });
    const custom = respond && respond(path, body, state);
    if (custom) return route.fulfill({ status: custom.status, json: custom.json });
    if (path.endsWith("/groups") || path === "/api/users") return route.fulfill({ status: path === "/api/users" ? 201 : 200, json: { user: {} } });
    return route.fulfill({ status: 204 });
  });
  return { calls, state };
}

async function openUsers(page, server) {
  await login(page, server);
  await page.locator("a[data-section=users]:visible").click();
  await expect(page.getByRole("heading", { name: "Users", level: 1 })).toBeVisible();
}
const user = (page, name) => page.getByRole("button", { name: `Manage ${name}`, exact: true });
const drawer = (page, name) => page.getByRole("dialog", { name });

test("lists users and hides system accounts until toggled", async ({ page, server, cspErrors }) => {
  await stub(page, sampleData());
  await openUsers(page, server);
  for (const name of ["alice", "bob", "carol", "locky"]) await expect(user(page, name)).toBeVisible();
  await expect(user(page, "_spotlight")).toHaveCount(0);
  await expect(page.locator('[data-user="carol"]').getByText("You", { exact: true })).toBeVisible();
  await expect(page.locator('[data-user="alice"]').getByText("Administrator")).toBeVisible();
  await expect(page.locator('[data-user="locky"]').getByText("Locked")).toBeVisible();
  await page.getByLabel("Show system accounts").check();
  await expect(user(page, "_spotlight")).toBeVisible();
  await expect(user(page, "root")).toBeVisible();
  await page.getByRole("searchbox", { name: "Search users" }).fill("bo");
  await expect(user(page, "bob")).toBeVisible();
  await expect(user(page, "alice")).toHaveCount(0);
  await page.getByRole("searchbox", { name: "Search users" }).fill("zzz");
  await expect(page.getByText("No users match")).toBeVisible();
  expect(cspErrors).toEqual([]);
});

test("table at 1280 px, cards at 375 px, no sideways scroll", async ({ page, server }) => {
  await stub(page, sampleData());
  await page.setViewportSize({ width: 1280, height: 800 });
  await openUsers(page, server);
  await expect(page.getByRole("columnheader", { name: "User" })).toBeVisible();
  await page.setViewportSize({ width: 375, height: 800 });
  await expect(page.getByRole("columnheader", { name: "User" })).toBeHidden();
  await expect(user(page, "alice")).toBeVisible();
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
  const height = (locator) => async () => (await locator.boundingBox()).height;
  await expect.poll(height(user(page, "alice"))).toBeGreaterThanOrEqual(44);
  await expect.poll(height(page.getByRole("button", { name: "New user" }))).toBeGreaterThanOrEqual(44);
});

test("not elevated shows the banner and greys the actions", async ({ page, server }) => {
  const { calls } = await stub(page, sampleData({ elevated: false }));
  await openUsers(page, server);
  await expect(page.getByText("Run SimpleAdmin as administrator / root to manage users")).toBeVisible();
  const newUser = page.getByRole("button", { name: "New user" });
  await expect(newUser).toHaveAttribute("aria-disabled", "true");
  await expect(newUser).not.toHaveAttribute("disabled", /.*/);
  await newUser.focus();
  await expect(newUser).toBeFocused();
  await newUser.click({ force: true });  // aria-disabled: Playwright waits otherwise
  await expect(page.getByText(NEEDS_ADMIN)).toBeVisible();
  await expect(drawer(page, "New user")).toHaveCount(0);
  // Viewing a user still works; every change is greyed, focusable, and says why when used.
  await user(page, "bob").click();
  const d = drawer(page, "bob");
  for (const name of ["Reset password", "Lock", "Delete user", "Add to group", "Remove from staff"]) {
    await expect(d.getByRole("button", { name })).toHaveAttribute("aria-disabled", "true");
  }
  await expect(d.getByRole("button", { name: "Delete user" })).toBeInViewport({ ratio: 1 });  // the drawer has slid in
  await d.getByRole("button", { name: "Delete user" }).click({ force: true });
  await expect(page.getByText(NEEDS_ADMIN).last()).toBeVisible();
  await expect(page.getByRole("dialog", { name: "Delete bob" })).toHaveCount(0);
  expect(calls).toEqual([]);
});

test("create user sends name, full name, password and groups, then shows the toast", async ({ page, server }) => {
  const { calls } = await stub(page, sampleData());
  await openUsers(page, server);
  await page.getByRole("button", { name: "New user" }).click();
  const d = drawer(page, "New user");
  await d.getByLabel("User name").fill("dave");
  await d.getByLabel("Full name").fill("Dave D");
  await d.getByLabel("Password", { exact: true }).fill("s3cret-Pass");
  await d.getByLabel("staff").check();
  await d.getByRole("button", { name: "Create user" }).click();
  await expect(page.getByText("User dave created")).toBeVisible();
  await expect(drawer(page, "New user")).toHaveCount(0);
  expect(calls).toEqual([{ path: "/api/users", body: { name: "dave", full_name: "Dave D", password: "s3cret-Pass", groups: ["staff"] } }]);
  // The password is only in the request: not in the page, not in any field.
  const leaked = await page.evaluate(() =>
    document.documentElement.outerHTML.includes("s3cret-Pass")
    || [...document.querySelectorAll("input")].some((i) => i.value.includes("s3cret-Pass")));
  expect(leaked).toBe(false);
});

test("Generate fills a 16 character letters-and-digits password; show/hide toggles it", async ({ page, server }) => {
  await stub(page, sampleData());
  await openUsers(page, server);
  await page.getByRole("button", { name: "New user" }).click();
  const d = drawer(page, "New user");
  const field = d.getByLabel("Password", { exact: true });
  await expect(field).toHaveAttribute("type", "password");
  await d.getByRole("button", { name: "Generate" }).click();
  await expect(field).toHaveAttribute("type", "text");
  expect(await field.inputValue()).toMatch(/^[A-Za-z0-9]{16}$/);
  await d.getByRole("button", { name: "Hide password" }).click();
  await expect(field).toHaveAttribute("type", "password");
});

test("adding to an admin group asks for the extra confirmation", async ({ page, server }) => {
  const { calls } = await stub(page, sampleData());
  await openUsers(page, server);
  await page.getByRole("button", { name: "New user" }).click();
  const d = drawer(page, "New user");
  await d.getByLabel("User name").fill("dave");
  await d.getByLabel("Password", { exact: true }).fill("pw12345678");
  await d.getByLabel(/^admin/).check();
  await d.getByRole("button", { name: "Create user" }).click();
  const confirm = page.getByRole("dialog", { name: /full control|Give/ });
  await expect(page.getByText("This gives dave full control of this computer.")).toBeVisible();
  await confirm.getByRole("button", { name: "Cancel" }).click();
  expect(calls).toEqual([]);
  await d.getByRole("button", { name: "Create user" }).click();
  await page.getByRole("dialog", { name: /full control|Give/ }).getByRole("button", { name: "Create user" }).click();
  await expect(page.getByText("User dave created")).toBeVisible();
  expect(calls[0].body.groups).toEqual(["admin"]);
});

test("the FileVault note shows on a Mac with FileVault on", async ({ page, server }) => {
  await stub(page, sampleData({ filevault: true }));
  await openUsers(page, server);
  await page.getByRole("button", { name: "New user" }).click();
  await expect(drawer(page, "New user").getByText(/can.t unlock FileVault at startup/)).toBeVisible();
});

test("a user's groups: primary group is fixed, others can be removed and added", async ({ page, server }) => {
  const { calls } = await stub(page, sampleData());
  await openUsers(page, server);
  await user(page, "bob").click();
  const d = drawer(page, "bob");
  await expect(d.getByText("bob", { exact: true }).first()).toBeVisible();
  await expect(d.getByRole("button", { name: "Remove from bob" })).toHaveCount(0);
  await expect(d.locator('[data-group="bob"]')).toContainText("primary");
  await d.getByRole("button", { name: "Remove from staff" }).click();
  await expect(page.getByText("Removed bob from staff")).toBeVisible();
  expect(calls[0]).toEqual({ path: "/api/users/bob/groups", body: { add: [], remove: ["staff"] } });
  // Add through the combobox; an admin group asks first.
  const box = d.getByRole("combobox", { name: "Add to group" });
  await box.fill("adm");
  await page.getByRole("option", { name: /^admin / }).click();
  await expect(page.getByText("This gives bob full control of this computer.")).toBeVisible();
  await page.getByRole("dialog", { name: /full control|Give/ }).getByRole("button", { name: "Add to admin" }).click();
  await expect(page.getByText("Added bob to admin")).toBeVisible();
  expect(calls[1]).toEqual({ path: "/api/users/bob/groups", body: { add: ["admin"], remove: [] } });
});

test("delete needs the user name typed and offers keep or delete home", async ({ page, server }) => {
  const { calls } = await stub(page, sampleData());
  await openUsers(page, server);
  await user(page, "bob").click();
  await drawer(page, "bob").getByRole("button", { name: "Delete user" }).click();
  const dlg = page.getByRole("dialog", { name: "Delete bob" });
  const go = dlg.getByRole("button", { name: "Delete user" });
  await expect(go).toBeDisabled();
  await expect(dlg.getByLabel("Keep the home folder")).toBeChecked();
  await dlg.getByLabel("Type bob to confirm").fill("bo");
  await expect(go).toBeDisabled();
  await dlg.getByLabel("Type bob to confirm").fill("bob");
  await expect(go).toBeEnabled();
  await dlg.getByLabel("Delete the home folder too").check();
  await go.click();
  await expect(page.getByText("User bob deleted")).toBeVisible();
  expect(calls).toEqual([{ path: "/api/users/bob/delete", body: { keep_home: false } }]);
});

test("lock offers to end open sessions (ticked); unlock has no checkbox", async ({ page, server }) => {
  const { calls } = await stub(page, sampleData());
  await openUsers(page, server);
  await user(page, "bob").click();
  await drawer(page, "bob").getByRole("button", { name: "Lock" }).click();
  const dlg = page.getByRole("dialog", { name: "Lock bob" });
  const box = dlg.getByLabel("Also end their open sessions now");
  await expect(box).toBeChecked();
  await dlg.getByRole("button", { name: "Lock account" }).click();
  await expect(page.getByText("bob is locked")).toBeVisible();
  expect(calls[0]).toEqual({ path: "/api/users/bob/lock", body: { locked: true, end_sessions: true } });
  await expect(dlg).toHaveCount(0);
  await page.keyboard.press("Escape");
  await expect(drawer(page, "bob")).toHaveCount(0);
  await user(page, "locky").click();
  await drawer(page, "locky").getByRole("button", { name: "Unlock" }).click();
  const un = page.getByRole("dialog", { name: "Unlock locky" });
  await expect(un.getByLabel("Also end their open sessions now")).toHaveCount(0);
  await un.getByRole("button", { name: "Unlock account" }).click();
  await expect(page.getByText("locky is unlocked")).toBeVisible();
  expect(calls[1]).toEqual({ path: "/api/users/locky/lock", body: { locked: false } });
});

test("a lock whose sessions couldn't be ended shows the warning and reloads", async ({ page, server }) => {
  const data = sampleData();
  const warning = "bob is locked, but their open sessions couldn't be ended.";
  const { state } = await stub(page, data, (path, body, st) => {
    st.data = { ...data, users: data.users.map((u) => (u.name === "bob" ? { ...u, locked: true } : u)) };
    return { status: 200, json: { warning } };
  });
  await openUsers(page, server);
  const before = state.listings;
  await user(page, "bob").click();
  await drawer(page, "bob").getByRole("button", { name: "Lock" }).click();
  await page.getByRole("dialog", { name: "Lock bob" }).getByRole("button", { name: "Lock account" }).click();
  await expect(page.getByText(warning)).toBeVisible();
  await expect(page.locator(".lg-toast.lg-bad")).toHaveCount(0);
  await expect(drawer(page, "bob").getByRole("button", { name: "Unlock" })).toBeVisible();
  expect(state.listings).toBeGreaterThan(before);
});

test("an unlock whose earlier end date has passed shows the warning", async ({ page, server }) => {
  const warning = "locky's earlier end date (2024-10-09) has passed, so the account now has no end date.";
  await stub(page, sampleData(), () => ({ status: 200, json: { warning } }));
  await openUsers(page, server);
  await user(page, "locky").click();
  await drawer(page, "locky").getByRole("button", { name: "Unlock" }).click();
  await page.getByRole("dialog", { name: "Unlock locky" }).getByRole("button", { name: "Unlock account" }).click();
  await expect(page.getByText(warning)).toBeVisible();
  await expect(page.getByText("locky is unlocked")).toBeVisible();
});

test("a failed change reloads the list so the drawer isn't stale", async ({ page, server }) => {
  const data = sampleData();
  const { state } = await stub(page, data, (path, body, st) => {
    // Someone else locked bob meanwhile; this request fails.
    st.data = { ...data, users: data.users.map((u) => (u.name === "bob" ? { ...u, locked: true } : u)) };
    return { status: 502, json: { error: "system_refused", message: "usermod failed: busy" } };
  });
  await openUsers(page, server);
  const before = state.listings;
  await user(page, "bob").click();
  await drawer(page, "bob").getByRole("button", { name: "Lock" }).click();
  await page.getByRole("dialog", { name: "Lock bob" }).getByRole("button", { name: "Lock account" }).click();
  await expect(page.getByText("usermod failed: busy")).toBeVisible();
  await expect.poll(() => state.listings).toBeGreaterThan(before);
  await page.getByRole("dialog", { name: "Lock bob" }).getByRole("button", { name: "Cancel" }).click();
  await expect(drawer(page, "bob").getByRole("button", { name: "Unlock" })).toBeVisible();
});

test("a failed create reloads the list", async ({ page, server }) => {
  const { state } = await stub(page, sampleData(), () => ({ status: 502, json: { error: "system_refused", message: "useradd failed: no" } }));
  await openUsers(page, server);
  const before = state.listings;
  await page.getByRole("button", { name: "New user" }).click();
  const dlg = drawer(page, "New user");
  await dlg.getByLabel("User name").fill("dan");
  await dlg.getByLabel("Password", { exact: true }).fill("Pass-w0rd");
  await dlg.getByRole("button", { name: "Create user" }).click();
  await expect(page.getByText("useradd failed: no")).toBeVisible();
  await expect.poll(() => state.listings).toBeGreaterThan(before);
});

test("reset password sends the password and clears it", async ({ page, server }) => {
  const { calls } = await stub(page, sampleData());
  await openUsers(page, server);
  await user(page, "bob").click();
  await drawer(page, "bob").getByRole("button", { name: "Reset password" }).click();
  const dlg = page.getByRole("dialog", { name: "Reset password for bob" });
  await dlg.getByLabel("New password", { exact: true }).fill("An0ther-Pass");
  await dlg.getByRole("button", { name: "Reset password" }).click();
  await expect(page.getByText("Password reset for bob")).toBeVisible();
  expect(calls).toEqual([{ path: "/api/users/bob/password", body: { password: "An0ther-Pass" } }]);
  const leaked = await page.evaluate(() => [...document.querySelectorAll("input")].some((i) => i.value.includes("An0ther-Pass")));
  expect(leaked).toBe(false);
});

test("409 last_admin shows its message", async ({ page, server }) => {
  await stub(page, sampleData(), () => ({ status: 409, json: { error: "last_admin", message: "That would leave no enabled administrator." } }));
  await openUsers(page, server);
  await user(page, "alice").click();
  await drawer(page, "alice").getByRole("button", { name: "Lock" }).click();
  await page.getByRole("dialog", { name: "Lock alice" }).getByRole("button", { name: "Lock account" }).click();
  await expect(page.getByText("That would leave no enabled administrator.")).toBeVisible();
});

test("needs_https says to use HTTPS", async ({ page, server }) => {
  await stub(page, sampleData(), () => ({ status: 403, json: { error: "needs_https", message: "internal text" } }));
  await openUsers(page, server);
  await user(page, "bob").click();
  await drawer(page, "bob").getByRole("button", { name: "Reset password" }).click();
  const dlg = page.getByRole("dialog", { name: "Reset password for bob" });
  await dlg.getByLabel("New password", { exact: true }).fill("An0ther-Pass");
  await dlg.getByRole("button", { name: "Reset password" }).click();
  await expect(page.getByText("Use HTTPS to set passwords from another device.")).toBeVisible();
});

test("a stale user refreshes the list", async ({ page, server }) => {
  const data = sampleData();
  const { state } = await stub(page, data, (path, body, st) => {
    st.data = { ...data, users: data.users.filter((u) => u.name !== "bob") };
    return { status: 404, json: { error: "no_such_user", message: "bob does not exist." } };
  });
  await openUsers(page, server);
  await user(page, "bob").click();
  await drawer(page, "bob").getByRole("button", { name: "Lock" }).click();
  await page.getByRole("dialog", { name: "Lock bob" }).getByRole("button", { name: "Lock account" }).click();
  await expect(page.getByText("bob doesn't exist any more")).toBeVisible();
  await expect(user(page, "bob")).toHaveCount(0);
  await expect(user(page, "alice")).toBeVisible();
  expect(state.listings).toBeGreaterThanOrEqual(2);
});

test("empty state when only system accounts", async ({ page, server }) => {
  const data = sampleData();
  data.users = data.users.filter((u) => u.system);
  await stub(page, data);
  await openUsers(page, server);
  await expect(page.getByText("Only system accounts here. Create the first user.")).toBeVisible();
  await expect(page.getByRole("button", { name: "New user" }).first()).toBeVisible();
});

test("a failed listing shows an error with Retry", async ({ page, server }) => {
  const { state } = await stub(page, sampleData());
  state.listStatus = 502;
  await openUsers(page, server);
  await expect(page.getByText("The account list could not be read.")).toBeVisible();
  state.listStatus = null;
  await page.getByRole("button", { name: "Retry" }).click();
  await expect(user(page, "alice")).toBeVisible();
});

test("the current user can't be locked or deleted, and says why", async ({ page, server }) => {
  const { calls } = await stub(page, sampleData());
  await openUsers(page, server);
  await user(page, "carol").click();
  const d = drawer(page, "carol");
  await expect(d.getByRole("button", { name: "Lock" })).toHaveAttribute("aria-disabled", "true");
  await expect(d.getByRole("button", { name: "Delete user" })).toHaveAttribute("aria-disabled", "true");
  await expect(d.getByText("the account SimpleAdmin runs as", { exact: false })).toBeVisible();
  await expect(d.getByRole("button", { name: "Delete user" })).toBeInViewport({ ratio: 1 });  // the drawer has slid in
  await d.getByRole("button", { name: "Delete user" }).click({ force: true });
  expect(calls).toEqual([]);
});

test("accounts with unusual names are listed read-only", async ({ page, server }) => {
  await stub(page, sampleData());
  await openUsers(page, server);
  await expect(page.locator('[data-user="Bad.Name"]')).toContainText("Bad.Name");
  await expect(page.locator('[data-user="Bad.Name"]').getByRole("button")).toHaveCount(0);
  await expect(page.locator('[data-user="Bad.Name"]')).toContainText("Read-only");
});

test.describe("users turned off", () => {
  test.use({ serverSettings: { FEATURES: { users: false } } });
  test("feature off hides the section", async ({ page, server }) => {
    await login(page, server);
    await expect(page.locator(".sa-sidebar").getByRole("link", { name: "Users" })).toHaveCount(0);
  });
});

test("the whole row is the target: a visible chevron opens the user at 375 px", async ({ page, server }) => {
  await stub(page, sampleData());
  await page.setViewportSize({ width: 375, height: 800 });
  await openUsers(page, server);
  const go = page.locator('[data-user="bob"] .sa-user-go');
  await expect(go).toBeVisible();
  expect((await go.boundingBox()).height).toBeGreaterThanOrEqual(44);
  await go.click();
  await expect(drawer(page, "bob")).toBeVisible();
});

test("a click on the backdrop keeps the new-user form open", async ({ page, server }) => {
  await stub(page, sampleData());
  await page.setViewportSize({ width: 1280, height: 800 });
  await openUsers(page, server);
  await page.getByRole("button", { name: "New user" }).click();
  const d = drawer(page, "New user");
  await d.getByLabel("User name").fill("dave");
  await expect(d.getByRole("button", { name: "Create user" })).toBeInViewport({ ratio: 1 });
  await page.mouse.click(10, 10);
  await page.waitForTimeout(700);
  await expect(d).toBeVisible();
  await expect(d.getByLabel("User name")).toHaveValue("dave");
  await d.getByRole("button", { name: "Cancel" }).click();
  await expect(d).toHaveCount(0);
});

test("New user is greyed after a failed load and says why", async ({ page, server }) => {
  const { state } = await stub(page, sampleData());
  state.listStatus = 502;
  await openUsers(page, server);
  const btn = page.getByRole("button", { name: "New user" });
  await expect(page.getByRole("button", { name: "Retry" })).toBeVisible();
  await expect(btn).toHaveAttribute("aria-disabled", "true");
  await btn.click({ force: true });
  await expect(page.getByText("Users couldn't be loaded. Try Retry.")).toBeVisible();
  await expect(drawer(page, "New user")).toHaveCount(0);
});

// Reports the given OS in /api/system (the rest comes from the real server).
async function reportOs(page, os) {
  await page.route("**/api/system", async (route) => {
    const response = await fetchReal(route);
    const json = await response.json();
    await route.fulfill({ response, json: { ...json, os } });
  });
}

function linuxData() {
  const data = sampleData();
  data.groups.push(
    { name: "docker", id: 1500, members: [], admin: false, system: false, primary: [] },
    { name: "video", id: 1501, members: [], admin: false, system: false, primary: [] },
  );
  return data;
}

test("on Linux, a root-equivalent group asks for the full-control confirmation", async ({ page, server }) => {
  await reportOs(page, "Linux");
  const { calls } = await stub(page, linuxData());
  await openUsers(page, server);
  // Creating a user in docker asks first.
  await page.getByRole("button", { name: "New user" }).click();
  const d = drawer(page, "New user");
  await d.getByLabel("User name").fill("dave");
  await d.getByLabel("Password", { exact: true }).fill("pw12345678");
  await d.getByLabel("docker").check();
  await d.getByRole("button", { name: "Create user" }).click();
  await expect(page.getByText("This gives dave full control of this computer.")).toBeVisible();
  await page.getByRole("dialog", { name: /full control|Give/ }).getByRole("button", { name: "Cancel" }).click();
  expect(calls).toEqual([]);
  await d.getByRole("button", { name: "Cancel" }).click();
  await expect(drawer(page, "New user")).toHaveCount(0);
  // Adding bob to docker asks too.
  await user(page, "bob").click();
  const b = drawer(page, "bob");
  await b.getByRole("combobox", { name: "Add to group" }).fill("dock");
  await page.getByRole("option", { name: /^docker/ }).click();
  await expect(page.getByText("This gives bob full control of this computer.")).toBeVisible();
  await page.getByRole("dialog", { name: /full control|Give/ }).getByRole("button", { name: "Add to docker" }).click();
  await expect(page.getByText("Added bob to docker")).toBeVisible();
  expect(calls).toEqual([{ path: "/api/users/bob/groups", body: { add: ["docker"], remove: [] } }]);
  // An ordinary group doesn't.
  await b.getByRole("combobox", { name: "Add to group" }).fill("vid");
  await page.getByRole("option", { name: /^video/ }).click();
  await expect(page.getByText("Added bob to video")).toBeVisible();
  expect(calls[1]).toEqual({ path: "/api/users/bob/groups", body: { add: ["video"], remove: [] } });
});

test("on macOS, a group named docker is an ordinary group", async ({ page, server }) => {
  await reportOs(page, "macOS");
  const { calls } = await stub(page, linuxData());
  await openUsers(page, server);
  await user(page, "bob").click();
  const b = drawer(page, "bob");
  await b.getByRole("combobox", { name: "Add to group" }).fill("dock");
  await page.getByRole("option", { name: /^docker/ }).click();
  await expect(page.getByText("Added bob to docker")).toBeVisible();
  expect(calls).toEqual([{ path: "/api/users/bob/groups", body: { add: ["docker"], remove: [] } }]);
});

test("the new-user form hides groups that are another user's primary group", async ({ page, server }) => {
  await stub(page, sampleData());
  await openUsers(page, server);
  await page.getByRole("button", { name: "New user" }).click();
  const d = drawer(page, "New user");
  await expect(d.getByLabel("staff")).toBeVisible();
  await expect(d.getByLabel(/^admin/)).toBeVisible();
  await expect(d.getByLabel("alice", { exact: true })).toHaveCount(0);
  await expect(d.getByLabel("bob", { exact: true })).toHaveCount(0);
});

test("on Windows: its own rule for names, and groups that amount to an administrator's", async ({ page, server }) => {
  await reportOs(page, "Windows");
  const data = sampleData();
  data.groups.push(
    { name: "Backup Operators", id: 551, members: [], admin: false, system: true, primary: [] },
    { name: "Remote Desktop Users", id: 555, members: [], admin: false, system: false, primary: [] },
  );
  const { calls } = await stub(page, data);
  await openUsers(page, server);
  await expect(user(page, "Bad.Name")).toBeVisible();  // a fine name on Windows
  await user(page, "bob").click();
  const b = drawer(page, "bob");
  await b.getByRole("combobox", { name: "Add to group" }).fill("backup");
  await page.getByRole("option", { name: /^Backup Operators/ }).click();
  await expect(page.getByText("This gives bob full control of this computer.")).toBeVisible();
  await page.getByRole("button", { name: "Cancel" }).last().click();
  expect(calls).toEqual([]);
  await b.getByRole("button", { name: "Close" }).click();
  await page.getByRole("button", { name: "New user" }).click();
  const d = drawer(page, "New user");
  await expect(d.getByText("Every new user joins Windows' own group for users.")).toBeVisible();
  await expect(d.getByLabel("Remote Desktop Users")).toBeVisible();
  await d.getByLabel("Password", { exact: true }).fill("x");
  await d.getByLabel("User name").fill("BOB");
  await d.getByRole("button", { name: "Create user" }).click();
  await expect(d.getByText("A user with that name already exists.")).toBeVisible();
  await d.getByLabel("User name").fill("Dave.D");
  await d.getByRole("button", { name: "Create user" }).click();
  await expect(page.getByText("User Dave.D created")).toBeVisible();
  expect(calls[0].body.name).toBe("Dave.D");
});
