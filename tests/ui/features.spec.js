import { test, expect } from "./fixtures.js";

async function logIn(page, server) {
  await page.goto(server.base_url + "/");
  await page.getByLabel("Password").fill(server.password);
  await page.getByRole("button", { name: "Log in" }).click();
}

test.describe("dashboard turned off", () => {
  test.use({ serverSettings: { FEATURES: { dashboard: false } } });

  test("opens on the first section left and never opens the stats stream", async ({ page, server }) => {
    const sockets = [];
    page.on("websocket", (ws) => sockets.push(ws.url()));
    await logIn(page, server);
    await expect(page.getByRole("heading", { name: "Files", level: 1 })).toBeVisible();
    await expect(page.locator(".sa-sidebar").getByRole("link", { name: "Dashboard" })).toHaveCount(0);
    await expect(page.locator(".sa-chart")).toHaveCount(0);
    // A link to the dashboard lands on the first section left as well.
    await page.goto(server.base_url + "/#/dashboard");
    await expect(page.getByRole("heading", { name: "Files", level: 1 })).toBeVisible();
    await page.waitForTimeout(1000);
    expect(sockets).toEqual([]);
  });
});

test.describe("every section turned off", () => {
  test.use({
    serverSettings: {
      FEATURES: Object.fromEntries(
        ["dashboard", "files", "editor", "processes", "terminal", "services", "logs", "updates", "power", "users", "security"].map((k) => [k, false]),
      ),
    },
  });

  test("shows an empty state that says why", async ({ page, server }) => {
    await logIn(page, server);
    await expect(page.getByText("Every section is turned off")).toBeVisible();
    await expect(page.locator(".sa-sidebar").getByRole("link")).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Log out" })).toBeVisible();
  });
});
