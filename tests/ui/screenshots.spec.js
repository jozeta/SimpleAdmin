// README screenshots (docs/screenshots/), not a check: runs only with SA_SHOTS=1.
//   SA_SHOTS=1 npx playwright test tests/ui/screenshots.spec.js --workers=1
// (one worker, so the other browsers don't push the CPU graph to 100%). Phone shots are one screen
// high: the fixed bottom bar would land mid-page in a full-page capture.
import { test, login } from "./fixtures.js";

test.skip(!process.env.SA_SHOTS, "set SA_SHOTS=1 to write the README screenshots");

for (const scheme of ["dark", "light"]) {
  for (const width of [1280, 375]) {
    test(`screenshots ${scheme} ${width}`, async ({ page, server }) => {
      test.setTimeout(60_000);
      // A made-up machine name and address, so the shots don't show the computer that took them.
      await page.route("**/api/system", async (route) => {
        const res = await route.fetch();
        const body = { ...(await res.json()), hostname: "studio-server", ips: ["192.168.1.20", "fd00::20"] };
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
    });
  }
}
