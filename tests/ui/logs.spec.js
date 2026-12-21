// Browser tests for the Logs section. /api/logs is faked with page.route, except where a test
// reads SimpleAdmin's real record.
import fs from "node:fs";
import { test, expect, login } from "./fixtures.js";

const T0 = Date.UTC(2026, 11, 21, 9, 30, 15) / 1000;
const e = (over) => ({ id: `id-${Math.random()}`, time: T0, level: "error", source: "sshd", pid: 812, user: "root", unit: "ssh.service", message: "", fields: {}, ...over });
const ENTRIES = [
  e({ id: "a", time: T0, message: "Failed password for invalid user admin from 203.0.113.9 port 51234", fields: { _HOSTNAME: "box" } }),
  e({ id: "b", time: T0 - 5, level: "warning", source: "kernel", unit: null, pid: null, user: null, message: "<img src=x onerror=alert(1)> disk almost full" }),
  e({ id: "c", time: T0 - 9, level: "critical", source: "systemd", message: "=SUM(A1) unit failed\nsecond line" }),
];
const answer = (over) => ({ source: "system", kind: "journald", entries: ENTRIES, more: false, next: null, partial: false, partial_reason: null, elevated: true, notes: [], ...over });

async function fake(page, reply = () => answer()) {
  const calls = [];
  await page.route("**/api/logs?*", (route) => {
    const params = Object.fromEntries(new URL(route.request().url()).searchParams);
    calls.push(params);
    const body = reply(params, calls.length);
    return route.fulfill({ status: body.status || 200, contentType: "application/json", body: JSON.stringify(body.json || body) });
  });
  return calls;
}

async function openLogs(page, server) {
  await login(page, server);
  await page.getByRole("link", { name: "Logs" }).first().click();
  await expect(page.getByRole("heading", { name: "Logs", level: 1 })).toBeVisible();
}
const rows = (page) => page.locator(".sa-log-entry");

test("searches errors and worse in the last 15 minutes and lists them as text", async ({ page, server, cspErrors }) => {
  const calls = await fake(page);
  await openLogs(page, server);
  await expect(rows(page)).toHaveCount(3);
  const first = calls[0];
  expect(first.source).toBe("system");
  expect(first.levels).toBe("critical,error,warning");
  expect(first.last).toBe("900");  // the server's clock decides what "now" is
  expect(first.since).toBeUndefined();
  expect(first.until).toBeUndefined();
  await expect(rows(page).nth(0)).toContainText("sshd");
  await expect(rows(page).nth(0).locator(".sa-log-level")).toHaveText("Error");
  await expect(rows(page).nth(1).locator(".sa-log-level")).toHaveText("Warning");
  await expect(rows(page).nth(1)).toContainText("<img src=x onerror=alert(1)>");
  await expect(page.locator(".sa-log-entry img")).toHaveCount(0);
  await expect(rows(page).nth(2).locator(".sa-log-msg")).toHaveText("=SUM(A1) unit failed");  // first line only
  await expect(page.locator(".sa-log-summary")).toContainText("3 entries");
  expect(cspErrors).toEqual([]);
});

test("search options reach the server and matches are marked", async ({ page, server }) => {
  const calls = await fake(page);
  await openLogs(page, server);
  await page.getByLabel("Search the log").fill("admin from \\d+");
  await page.getByText("Regex", { exact: true }).click();
  await page.getByText("Match case").click();
  await page.locator(".sa-log-chip-info").click();
  await page.getByText("More filters").click();
  await page.getByLabel("Source name").fill("sshd");
  await page.getByLabel("PID", { exact: true }).fill("812");
  await page.getByLabel("User", { exact: true }).fill("root");
  await page.getByLabel("Leave out entries with").fill("cron\nnoise");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect.poll(() => calls.length).toBe(2);
  expect(calls[1]).toMatchObject({ q: "admin from \\d+", mode: "regex", case: "1", unit: "sshd", pid: "812", user: "root", exclude: "cron\nnoise", levels: "critical,error,warning,info" });
  await expect(rows(page).nth(0).locator("mark.sa-log-hit")).toHaveText("admin from 203");
});

test("highlight terms mark in their own colours without filtering", async ({ page, server }) => {
  const calls = await fake(page);
  await openLogs(page, server);
  await page.getByText("More filters").click();
  await page.getByLabel("Highlight").fill("203.0.113.9\ndisk");
  await page.getByLabel("Highlight").blur();
  await expect(rows(page).nth(0).locator("mark.sa-log-hl-1")).toHaveText("203.0.113.9");
  await expect(rows(page).nth(1).locator("mark.sa-log-hl-2")).toHaveText("disk");
  await expect(page.locator(".sa-log-key")).toContainText("1 203.0.113.9");
  expect(calls.length).toBe(1);  // highlighting doesn't search again
  await expect(rows(page)).toHaveCount(3);
});

test("details, copy, filter to the source and the surrounding entries", async ({ page, server, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  const calls = await fake(page, (params) => (params.limit === "1000"
    ? answer({ entries: [e({ id: "z", time: T0 + 60, message: "after" }), ENTRIES[0], e({ id: "y", time: T0 - 60, level: "debug", message: "before" })] })
    : answer()));
  await openLogs(page, server);
  await rows(page).nth(0).locator(".sa-log-open").click();
  const dialog = page.locator("dialog.sa-log-details");
  await expect(dialog).toBeVisible();
  await expect(dialog.locator(".sa-log-full")).toContainText("203.0.113.9");
  await expect(dialog).toContainText("_HOSTNAME");
  await expect(dialog).toContainText("2026-12-21 09:30:15.000 UTC");
  await dialog.getByRole("button", { name: "Copy" }).click();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toContain("Failed password for invalid user admin");
  await dialog.getByRole("button", { name: "Show surrounding entries" }).click();
  // After and before the entry are asked apart, so a busy log can't crowd out the entry itself.
  await expect.poll(() => calls.length).toBe(3);
  expect(calls[1].levels).toBe("critical,error,warning,info,debug");
  expect(Number(calls[1].since)).toBe(T0);
  expect(Number(calls[1].until)).toBe(T0 + 120);
  expect(Number(calls[2].since)).toBe(T0 - 120);
  expect(Number(calls[2].until)).toBe(T0);
  expect(calls[1].q).toBeUndefined();
  await expect(page.locator(".sa-log-focus")).toContainText("203.0.113.9");
  await expect(rows(page)).toHaveCount(3);  // the same entries from both asks, shown once
  await page.getByRole("button", { name: "Back to results" }).click();
  await expect(rows(page).nth(1)).toContainText("disk almost full");
  expect(calls.length).toBe(3);  // back shows the earlier results without asking again
  await rows(page).nth(0).locator(".sa-log-open").click();
  await dialog.getByRole("button", { name: "Filter to this source" }).click();
  await expect.poll(() => calls.length).toBe(4);
  expect(calls[3].unit).toBe("sshd");
});

test("Load older asks for the next page and adds it below", async ({ page, server }) => {
  const calls = await fake(page, (params) => (params.skip
    ? answer({ entries: [e({ id: "old", time: T0 - 100, message: "older one" })] })
    : answer({ more: true, next: { until: T0 - 9, skip: 1, before: 4096 }, since: T0 - 900, until: T0 })));
  await openLogs(page, server);
  await expect(page.locator(".sa-log-summary")).toContainText("older entries match too");
  await page.getByRole("button", { name: "Load older" }).click();
  await expect(rows(page)).toHaveCount(4);
  expect(Number(calls[1].until)).toBe(T0 - 9);
  expect(calls[1].skip).toBe("1");
  expect(calls[1].before).toBe("4096");  // a file goes on by position
  expect(calls[1].last).toBeUndefined();
  expect(Number(calls[1].since)).toBe(T0 - 900);  // the range the server used, from its answer
  expect(calls[1].levels).toBe(calls[0].levels);
  await expect(page.getByRole("button", { name: "Load older" })).toBeHidden();
});

test("export the loaded entries as CSV, safe for spreadsheets", async ({ page, server }) => {
  await fake(page);
  await openLogs(page, server);
  await page.locator(".sa-log-bar-tools").getByText("UTC").click();
  const [download] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "CSV" }).click()]);
  expect(download.suggestedFilename()).toMatch(/^simpleadmin-log-.*\.csv$/);
  const text = fs.readFileSync(await download.path(), "utf8");
  const lines = text.split("\r\n");
  expect(lines[0]).toBe("time,level,source,unit,pid,user,message");
  // Every cell quoted: Excel set to split on ; (Swedish and others) can't find a formula in one.
  expect(lines[1]).toBe('"2026-12-21 09:30:15.000","error","sshd","ssh.service","812","root","Failed password for invalid user admin from 203.0.113.9 port 51234"');
  expect(text).toContain("\"'=SUM(A1) unit failed\nsecond line\"");
});

test("local time or UTC, and a custom range in 24-hour time", async ({ page, server }) => {
  const calls = await fake(page);
  await page.emulateMedia({});
  await openLogs(page, server);
  await page.locator(".sa-log-bar-tools").getByText("UTC").click();
  await expect(rows(page).nth(0).locator(".sa-log-time")).toHaveText("09:30:15");
  await page.getByLabel("Time").selectOption("custom");
  await page.getByLabel("From").fill("2026-12-21 9:00");
  await page.getByLabel("To").fill("2026-12-21 25:00");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(page.getByText("Type To as YYYY-MM-DD HH:MM")).toBeVisible();
  await page.getByLabel("To").fill("2026-12-21 10:00");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect.poll(() => calls.length).toBe(2);
  expect(Number(calls[1].since)).toBe(Date.UTC(2026, 11, 21, 9, 0) / 1000);
  expect(Number(calls[1].until)).toBe(Date.UTC(2026, 11, 21, 10, 0) / 1000);
});

test("notes, nothing found, no log and errors", async ({ page, server }) => {
  let reply = answer({ entries: [], elevated: false, notes: ["Run SimpleAdmin as administrator / root to see every log entry."] });
  await fake(page, () => reply);
  await openLogs(page, server);
  await expect(page.locator(".sa-log-note")).toContainText("administrator / root");
  await expect(page.getByText("Nothing matches")).toBeVisible();
  reply = answer({ entries: [], kind: null, notes: ["No system log was found here."] });
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(page.getByText("No system log here")).toBeVisible();
  reply = { status: 400, json: { error: "bad_request", message: "The regular expression doesn't work: missing )." } };
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(page.getByText("The regular expression doesn't work: missing ).")).toBeVisible();
  await page.locator(".sa-log-chip").evaluateAll((labels) => labels.forEach((l) => {
    const box = l.querySelector("input");
    if (box.checked) l.click();
  }));
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(page.getByText("Choose at least one level.")).toBeVisible();
});

test("SimpleAdmin's own record shows this login", async ({ page, server }) => {
  await openLogs(page, server);
  await page.getByLabel("Source", { exact: true }).selectOption("simpleadmin");
  await expect(page.locator(".sa-log-entry").filter({ hasText: "Logged in (from" }).first()).toBeVisible();
});

test("fits a phone with no sideways scrolling", async ({ page, server }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await fake(page);
  await openLogs(page, server);
  await expect(rows(page)).toHaveCount(3);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});

test("a search cut short at 20 seconds says how far back it got and can go further", async ({ page, server }) => {
  const calls = await fake(page, (params) => (params.skip !== undefined
    ? answer({ entries: [e({ id: "far", time: T0 - 7200, message: "found further back" })] })
    : answer({ entries: [], more: true, partial: true, partial_reason: "time", reached: T0 - 3600, next: { until: T0, skip: 0, before: 900 } })));
  await openLogs(page, server);
  await page.locator(".sa-log-bar-tools").getByText("UTC").click();
  await expect(page.locator(".sa-log-summary")).toContainText("Searched back to 2026-12-21 08:30:15 in about 20 seconds");
  await page.getByRole("button", { name: "Search further back" }).click();
  await expect(rows(page)).toHaveCount(1);
  expect(Number(calls[1].until)).toBe(T0);
  expect(calls[1].skip).toBe("0");
  expect(calls[1].before).toBe("900");
});

test("surrounding entries of surrounding entries stay in the same source", async ({ page, server }) => {
  const calls = await fake(page);
  await openLogs(page, server);
  await page.getByLabel("Source", { exact: true }).selectOption("simpleadmin");
  await expect.poll(() => calls.length).toBe(2);
  const dialog = page.locator("dialog.sa-log-details");
  for (const round of [1, 2]) {
    await rows(page).nth(0).locator(".sa-log-open").click();
    await dialog.getByRole("button", { name: "Show surrounding entries" }).click();
    await expect.poll(() => calls.length).toBe(2 + round * 2);
  }
  expect(calls.slice(2).map((c) => c.source)).toEqual(Array(4).fill("simpleadmin"));
});

test("a regular expression marks matches in the first 4 KB only, as the server searches", async ({ page, server }) => {
  const long = `${"x".repeat(5000)} needle`;
  await fake(page, () => answer({ entries: [e({ id: "l", message: `needle ${long}` })] }));
  await openLogs(page, server);
  await page.getByText("Regex", { exact: true }).click();
  await page.getByRole("searchbox", { name: "Search the log" }).fill("need\\w+");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(rows(page).first().locator("mark.sa-log-hit")).toHaveCount(1);
});

test("a search that couldn't get further back says so", async ({ page, server }) => {
  await fake(page, () => answer({ entries: [], more: true, partial: true, partial_reason: "time", reached: T0, next: null }));
  await openLogs(page, server);
  await expect(page.locator(".sa-log-summary")).toContainText("couldn't get further back in about 20 seconds");
  await expect(page.getByRole("button", { name: "Search further back" })).toBeHidden();
});
