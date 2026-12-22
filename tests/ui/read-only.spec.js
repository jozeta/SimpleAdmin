// Read-only mode (READ_ONLY = True): a banner says so, change controls are locked with the reason,
// the terminal is off, and reading works.
import { test, expect, login } from "./fixtures.js";

test.describe("read-only mode", () => {
  test.use({ serverSettings: { READ_ONLY: true } });

  test("a banner says so and the change controls are locked", async ({ page, server, cspErrors }) => {
    await login(page, server);
    await expect(page.getByRole("note").filter({ hasText: "Read-only mode" })).toBeVisible();

    await page.getByRole("link", { name: "Files" }).first().click();
    await expect(page.getByRole("heading", { name: "Files", level: 1 })).toBeVisible();
    const newFolder = page.getByRole("button", { name: "New folder" });
    await expect(newFolder).toHaveAttribute("aria-disabled", "true");
    await newFolder.click({ force: true });
    await expect(page.getByText(/^Read-only mode: you can look but not change anything/)).toBeVisible();
    await expect(page.getByRole("dialog")).toHaveCount(0);

    await page.getByRole("link", { name: "Power" }).first().click();
    await expect(page.getByRole("button", { name: "Restart…" })).toHaveAttribute("aria-disabled", "true");

    await page.getByRole("link", { name: "Processes" }).first().click();
    await expect(page.getByRole("heading", { name: "Processes", level: 1 })).toBeVisible();
    await expect(page.getByRole("button", { name: "Start a command" })).toHaveCount(0);
    expect(cspErrors).toEqual([]);
  });

  test("the terminal is off and says why", async ({ page, server }) => {
    await login(page, server);
    await page.getByRole("link", { name: "Terminal" }).first().click();
    await expect(page.getByText("The terminal is off in read-only mode")).toBeVisible();
  });

  test("the server refuses a change the page didn't lock", async ({ page, server }) => {
    await login(page, server);
    const answer = await page.evaluate(async () => {
      const res = await fetch("/api/files/mkdir", { method: "POST", headers: { "X-SimpleAdmin": "1", "Content-Type": "application/json" }, body: JSON.stringify({ path: "", name: "x" }) });
      return { status: res.status, body: await res.json() };
    });
    expect(answer.status).toBe(403);
    expect(answer.body.error).toBe("read_only_mode");
  });
});

test("without READ_ONLY there is no banner and nothing is locked", async ({ page, server }) => {
  await login(page, server);
  await expect(page.getByRole("note").filter({ hasText: "Read-only mode" })).toHaveCount(0);
  await page.getByRole("link", { name: "Files" }).first().click();
  await expect(page.getByRole("button", { name: "New folder" })).not.toHaveAttribute("aria-disabled", "true");
});
