// The shared admin-rights guard (src/ui/js/rights.js), driven directly in the page.
import { test, expect, login } from "./fixtures.js";

test("an unloaded guarded button toasts a default message and guarding twice adds no listener", async ({ page, server }) => {
  await login(page, server);
  const result = await page.evaluate(async () => {
    const { createGuards } = await import("/assets/js/rights.js");
    const { guard } = createGuards({ elevated: () => true, loaded: () => false });
    let runs = 0;
    const btn = document.createElement("button");
    document.body.append(btn);
    const first = guard(btn, () => { runs += 1; });
    const second = guard(btn, () => { runs += 1; });
    btn.click();
    return { same: first === second, runs };
  });
  expect(result).toEqual({ same: true, runs: 0 });
  await expect(page.getByText("This couldn't be loaded. Try again.")).toHaveCount(1);
});
