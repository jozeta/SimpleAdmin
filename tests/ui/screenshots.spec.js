// README screenshots (docs/screenshots/), not a check: runs only with SA_SHOTS=1.
//   SA_SHOTS=1 npx playwright test tests/ui/screenshots.spec.js --workers=1
// (one worker, so the other browsers don't push the CPU graph to 100%). Phone shots are one screen
// high: the fixed bottom bar would land mid-page in a full-page capture.
import { test, login } from "./fixtures.js";

const USERS = {
  elevated: true,
  filevault: false,
  users: [
    { name: "anna", full_name: "Anna Lindqvist", id: 1000, groups: ["anna", "sudo", "docker"], locked: false, admin: true, system: false, current: true },
    { name: "erik", full_name: "Erik Berg", id: 1001, groups: ["erik", "users"], locked: false, admin: false, system: false, current: false },
    { name: "maja", full_name: "Maja Holm", id: 1002, groups: ["maja", "users", "video"], locked: true, admin: false, system: false, current: false },
    { name: "backup", full_name: "", id: 1003, groups: ["backup"], locked: false, admin: false, system: false, current: false },
  ],
  groups: [],
};

test.skip(!process.env.SA_SHOTS, "set SA_SHOTS=1 to write the README screenshots");

for (const scheme of ["dark", "light"]) {
  for (const width of [1280, 375]) {
    test(`screenshots ${scheme} ${width}`, async ({ page, server }) => {
      test.setTimeout(60_000);
      // A made-up machine name and address, so the shots don't show the computer that took them.
      await page.route("**/api/system", async (route) => {
        const res = await route.fetch();
        const body = { ...(await res.json()), hostname: "studio-server", elevated: true, ips: ["192.168.1.20", "fd00::20"],
          reach: { lan: { reachable: true, url: "https://192.168.1.20:8443" }, internet: "blocked" } };
        await route.fulfill({ response: res, json: body });
      });
      await page.emulateMedia({ colorScheme: scheme, reducedMotion: "reduce" });
      await page.setViewportSize({ width, height: width === 375 ? 812 : 860 });
      await page.goto(server.base_url + "/");
      await page.getByLabel("Password").waitFor();
      await page.screenshot({ path: `docs/screenshots/login-${scheme}-${width}.png` });
      await login(page, server);
      // Let the charts collect some samples first.
      await page.waitForFunction(() => Number(document.querySelector("[data-samples]")?.dataset.samples) >= 8, null, { timeout: 30_000 });
      await page.mouse.move(0, 0);
      await page.screenshot({ path: `docs/screenshots/dashboard-${scheme}-${width}.png`, fullPage: width > 375 });
      // The users list, with made-up accounts.
      await page.route("**/api/users", (route) => route.fulfill({ json: USERS }));
      await page.locator(".sa-sidebar, .sa-tabbar").locator("a[data-section=users]:visible").click();
      await page.getByRole("button", { name: "Manage anna", exact: true }).waitFor();
      await page.mouse.move(0, 0);
      await page.screenshot({ path: `docs/screenshots/users-${scheme}-${width}.png`, fullPage: width > 375 });
    });
  }
}
