// A request answered 503 "stopping" (it reached SimpleAdmin while it stopped) ends the page with
// the Stopped screen, whichever request it was.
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
  await login(page, server);
  await expect(page.getByText(STOPPED)).toBeVisible();
  await expect(page.getByText("Your session ended")).toHaveCount(0);
});
