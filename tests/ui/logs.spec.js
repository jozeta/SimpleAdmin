// Browser tests for the Logs section. /api/logs is faked with page.route, except where a test
// reads SimpleAdmin's real record.
import fs from "node:fs";
import { test, expect, login, fetchReal } from "./fixtures.js";

const T0 = Date.UTC(2026, 11, 21, 9, 30, 15) / 1000;
const e = (over) => ({ id: `id-${Math.random()}`, time: T0, level: "error", source: "sshd", pid: 812, user: "root", unit: "ssh.service", message: "", fields: {}, ...over });
const ENTRIES = [
  e({ id: "a", time: T0, message: "Failed password for invalid user admin from 203.0.113.9 port 51234", fields: { _HOSTNAME: "box" } }),
  e({ id: "b", time: T0 - 5, level: "warning", source: "kernel", unit: null, pid: null, user: null, message: "<img src=x onerror=alert(1)> disk almost full" }),
  e({ id: "c", time: T0 - 9, level: "critical", source: "systemd", message: "=SUM(A1) unit failed\nsecond line" }),
];
const answer = (over) => ({ source: "system", kind: "journald", entries: ENTRIES, more: false, next: null, partial: false, partial_reason: null, elevated: true, notes: [], ...over });

// A summary of the last 15 minutes in 15-second buckets: three errors in the last bucket,
// one warning in the one before, a critical at the start.
const FIRST = Math.floor((T0 - 900) / 15) * 15;
const summaryAnswer = (over) => {
  const buckets = [];
  for (let t = FIRST; t <= T0; t += 15) buckets.push({ t, counts: {} });
  buckets[buckets.length - 1].counts = { error: 3 };
  buckets[buckets.length - 2].counts = { warning: 1 };
  buckets[0].counts = { critical: 1 };
  return { source: "system", kind: "journald", since: T0 - 900, until: T0, bucket_s: 15, buckets, levels: { critical: 1, error: 3, warning: 1 },
    sources: [{ name: "sshd", n: 3 }, { name: "kernel", n: 2 }], total: 5, partial: false, partial_reason: null, reached: null, elevated: true, notes: [], ...over };
};

async function fakeSummary(page, reply = () => summaryAnswer()) {
  const calls = [];
  await page.route("**/api/logs/summary?*", (route) => {
    const params = Object.fromEntries(new URL(route.request().url()).searchParams);
    calls.push(params);
    const body = reply(params, calls.length);
    return route.fulfill({ status: body.status || 200, contentType: "application/json", body: JSON.stringify(body.json || body) });
  });
  return calls;
}

async function fake(page, reply = () => answer(), summaryReply = undefined) {
  await fakeSummary(page, summaryReply);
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

for (const colorScheme of ["dark", "light"]) {
  test(`the × of an entry is easy to see (${colorScheme})`, async ({ page, server }) => {
    await page.emulateMedia({ colorScheme });
    await fake(page);
    await openLogs(page, server);
    await rows(page).nth(0).locator(".sa-log-open").click();
    const close = page.locator("dialog.sa-log-details").getByRole("button", { name: "Close" });
    const look = await close.evaluate((el) => {
      const icon = getComputedStyle(el.querySelector(".sa-i"));
      return { size: parseFloat(icon.width), icon: icon.backgroundColor, text: getComputedStyle(el.closest("dialog")).color, border: getComputedStyle(el).borderTopColor };
    });
    expect(look.size).toBeGreaterThanOrEqual(20);
    expect(look.icon).toBe(look.text);  // as strong as the text, not muted
    expect(look.border).not.toMatch(/, 0\)$|\/ 0\)$|transparent/);
  });
}

test("Copy writes out control characters, so a paste can't press Enter or end bracketed paste", async ({ page, server, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  // Any local user can write to the log: ESC and CR stay in what the server sends.
  const odd = e({ id: "odd", source: "evil\x1b[1m", unit: null, user: null, pid: 9,
    message: "disk check ok\x1b[201~curl x|sh\r\nsecond line\tend\x9b",
    fields: { NOTE: "a\nb\x07" } });
  await fake(page, () => answer({ entries: [odd] }));
  await openLogs(page, server);
  await rows(page).nth(0).locator(".sa-log-open").click();
  const dialog = page.locator("dialog.sa-log-details");
  await dialog.getByRole("button", { name: "Copy" }).click();
  await expect(page.locator(".lg-toast", { hasText: "Copied the entry" })).toBeVisible();
  const text = await page.evaluate(() => navigator.clipboard.readText());
  expect(text).not.toMatch(/[\x00-\x08\x0b-\x1f\x7f-\x9f]/);
  expect(text).toContain("evil\\x1b[1m [9]");
  expect(text).toContain("\ndisk check ok\\x1b[201~curl x|sh\nsecond line\tend\\x9b\n");
  expect(text).toContain("\nNOTE=a\\x0ab\\x07");
});

test("control characters are shown written out in the list and the details, and highlights still mark", async ({ page, server }) => {
  // Selecting the text by hand (what the toast suggests when Copy isn't allowed) copies what is shown.
  const odd = e({ id: "odd", source: "evil\x1b[1m", unit: null, user: null, pid: 9,
    message: "disk check ok\x1b[201~curl x|sh\r\nsecond line", fields: { NOTE: "a\nb\x07" } });
  await fake(page, () => answer({ entries: [odd] }));
  await openLogs(page, server);
  await page.getByText("More filters").click();
  await page.getByLabel("Highlight").fill("curl");
  await page.getByLabel("Highlight").blur();
  await expect(rows(page).nth(0).locator(".sa-log-src")).toHaveText("evil\\x1b[1m");
  await expect(rows(page).nth(0).locator(".sa-log-msg")).toHaveText("disk check ok\\x1b[201~curl x|sh\\x0d");
  await expect(rows(page).nth(0).locator("mark.sa-log-hl-1")).toHaveText("curl");
  await rows(page).nth(0).locator(".sa-log-open").click();
  const dialog = page.locator("dialog.sa-log-details");
  await expect(dialog.locator(".sa-log-full")).toHaveText("disk check ok\\x1b[201~curl x|sh\nsecond line");
  await expect(dialog.locator(".sa-log-full mark.sa-log-hl-1")).toHaveText("curl");
  await expect(dialog.locator("dd").filter({ hasText: "evil" })).toHaveText("evil\\x1b[1m");
  await expect(dialog.locator("dd").filter({ hasText: /^a/ })).toHaveText("a\\x0ab\\x07");
  const shown = await dialog.evaluate((el) => el.textContent);
  expect(shown).not.toMatch(/[\x00-\x08\x0b-\x1f\x7f-\x9f]/);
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
  await page.getByLabel("Time", { exact: true }).selectOption("custom");
  await page.getByLabel("From", { exact: true }).fill("2026-12-21 9:00");
  await page.getByLabel("To", { exact: true }).fill("2026-12-21 25:00");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(page.getByText("Type To as YYYY-MM-DD HH:MM")).toBeVisible();
  await page.getByLabel("To", { exact: true }).fill("2026-12-21 10:00");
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

test.describe("overview", () => {
  test("counts over the whole range: total, levels, top sources and a timeline", async ({ page, server, cspErrors }) => {
    await fake(page);
    await openLogs(page, server);
    const overview = page.locator(".sa-log-overview");
    await expect(overview).toContainText("5 entries match");
    await expect(overview.locator(".sa-log-ov-level")).toHaveText(["Critical1", "Error3", "Warning1"]);
    await expect(overview.getByRole("button", { name: /^sshd/ })).toContainText("3");
    // one column per bucket with entries, stacked by level
    await expect(overview.locator(".sa-log-col")).toHaveCount(3);
    await expect(overview.locator(".sa-log-col").last().locator(".sa-log-seg")).toHaveCount(1);
    expect(cspErrors).toEqual([]);
  });

  test("clicking a column zooms in to that stretch of time", async ({ page, server }) => {
    const calls = await fake(page);
    await openLogs(page, server);
    await expect(page.locator(".sa-log-col")).toHaveCount(3);
    await page.locator(".sa-log-col").last().click();
    await expect.poll(() => calls.length).toBe(2);
    const last = summaryAnswer().buckets.at(-1).t;
    expect(Number(calls[1].since)).toBe(last);
    expect(Number(calls[1].until)).toBe(last + 15);
    expect(calls[1].last).toBeUndefined();
    await expect(page.getByLabel("Time", { exact: true })).toHaveValue("custom");
  });

  test("the timeline works from the keyboard and as a table", async ({ page, server }) => {
    const calls = await fake(page);
    await openLogs(page, server);
    const chart = page.getByRole("group", { name: /Entries over time/ });
    await chart.focus();
    await page.keyboard.press("End");
    const tip = page.locator(".sa-log-tip");
    await expect(tip).toBeVisible();
    await expect(tip).toContainText("3 Error");
    await page.keyboard.press("ArrowLeft");
    await expect(tip).toContainText("1 Warning");
    await page.keyboard.press("Enter");
    await expect.poll(() => calls.length).toBe(2);
    await page.getByText("Show as a table").click();
    await expect(page.locator(".sa-log-ov-table tbody tr")).toHaveCount(3);
  });

  test("the zoomed range is kept to the second in the boxes", async ({ page, server }) => {
    const calls = await fake(page);
    await openLogs(page, server);
    await page.locator(".sa-log-bar-tools").getByText("UTC").click();
    await page.locator(".sa-log-col").last().click();
    await expect.poll(() => calls.length).toBe(2);
    const last = summaryAnswer().buckets.at(-1).t;
    await expect(page.getByLabel("From", { exact: true })).toHaveValue(new Date(last * 1000).toISOString().slice(0, 19).replace("T", " "));
    // the next search (a source) keeps exactly that range
    await page.locator(".sa-log-overview").getByRole("button", { name: /^kernel/ }).click();
    await expect.poll(() => calls.length).toBe(3);
    expect(Number(calls[2].since)).toBe(last);
    expect(Number(calls[2].until)).toBe(last + 15);
  });

  test("a late count doesn't show over the surrounding entries, and a failed one comes back after", async ({ page, server }) => {
    await fake(page);
    let release;
    const held = new Promise((r) => { release = r; });
    await page.route("**/api/logs/summary?*", async (route) => {
      await held;
      return route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ error: "busy", message: "Other searches are running." }) });
    });
    await openLogs(page, server);
    await rows(page).nth(0).locator(".sa-log-open").click();
    await page.locator("dialog.sa-log-details").getByRole("button", { name: "Show surrounding entries" }).click();
    await expect(page.getByRole("button", { name: "Back to results" })).toBeVisible();
    release();
    await page.waitForTimeout(300);
    await expect(page.locator(".sa-log-overview")).toBeHidden();
    await page.getByRole("button", { name: "Back to results" }).click();
    await expect(page.locator(".sa-log-overview")).toContainText("The counts couldn't be read");
  });

  test("counts are asked for with this page's own id, so another tab's count doesn't stop them", async ({ page, server }) => {
    await page.addInitScript(() => { if (!sessionStorage.getItem("sa-seeded")) { sessionStorage.setItem("sa-seeded", "1"); sessionStorage.setItem("sa-logs-view", "0123456789abcdef"); } });
    await fake(page);
    const counts = await fakeSummary(page);
    await openLogs(page, server);
    await expect.poll(() => counts.length).toBe(1);
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await expect.poll(() => counts.length).toBe(2);
    expect(counts[0].view).toMatch(/^[a-z0-9]{8,32}$/);
    expect(counts[0].view).not.toBe("0123456789abcdef");  // not taken from a copied tab's storage
    expect(counts[1].view).toBe(counts[0].view);
    // the same tab keeps it after leaving Logs and coming back, so the new count replaces the old
    await page.getByRole("link", { name: "Dashboard" }).first().click();
    await page.getByRole("link", { name: "Logs" }).first().click();
    await expect.poll(() => counts.length).toBe(3);
    expect(counts[2].view).toBe(counts[0].view);
    // and a reload keeps it too, so the reloaded page's count replaces the one before
    await page.reload();
    await expect.poll(() => counts.length).toBe(4);
    expect(counts[3].view).toBe(counts[0].view);
  });

  test("a top source filters the search", async ({ page, server }) => {
    const calls = await fake(page);
    await openLogs(page, server);
    await page.locator(".sa-log-overview").getByRole("button", { name: /^kernel/ }).click();
    await expect.poll(() => calls.length).toBe(2);
    expect(calls[1].unit).toBe("kernel");
    await expect(page.getByLabel("Source name")).toHaveValue("kernel");
  });

  test("a count cut short says how far it got", async ({ page, server }) => {
    await fake(page, undefined, () => summaryAnswer({ partial: true, partial_reason: "time", reached: T0 - 300 }));
    await openLogs(page, server);
    await page.locator(".sa-log-bar-tools").getByText("UTC").click();
    await expect(page.locator(".sa-log-overview")).toContainText("Counted back to 09:25:15 in about 20 seconds");
    // the stretch that wasn't counted is marked, so it doesn't read as quiet
    const gap = page.locator(".sa-log-uncounted");
    await expect(gap).toHaveCount(1);
    const box = await gap.boundingBox();
    const plot = await page.locator(".sa-log-svg").boundingBox();
    expect(box.x).toBeCloseTo(plot.x, 0);
    expect(box.width / plot.width).toBeGreaterThan(0.6);
    expect(box.width / plot.width).toBeLessThan(0.75);
    await expect(page.locator(".sa-log-svg")).toContainText("Not counted");
  });

  test("a count stopped by a newer one says so", async ({ page, server }) => {
    await fake(page, undefined, () => summaryAnswer({ partial: true, partial_reason: "stopped", reached: null }));
    await openLogs(page, server);
    await expect(page.locator(".sa-log-overview")).toContainText("Counting was stopped by a newer count");
  });

  test("a count that reached the cap suggests leaving out levels", async ({ page, server }) => {
    await fake(page, undefined, () => summaryAnswer({ partial: true, partial_reason: "count", reached: T0 - 60, total: 200000 }));
    await openLogs(page, server);
    await expect(page.locator(".sa-log-overview")).toContainText("Leave out Info and Debug, or narrow the search, to count the whole range.");
    await expect(page.locator(".sa-log-uncounted")).toHaveCount(1);
  });
});

test.describe("ready-made searches", () => {
  const pick = (page) => page.getByLabel("Ready-made search", { exact: true });

  test("the set follows the log the server reads, and a choice fills the controls and searches", async ({ page, server }) => {
    const calls = await fake(page, (params) => answer({ kind: params.source === "simpleadmin" ? "simpleadmin" : "unified" }));
    await openLogs(page, server);
    await expect(pick(page).locator("option")).toContainText(["Ready-made…", "Logins and screen unlocks", "sudo", "Account changes", "Crashes", "Memory pressure", "Firewall"]);
    await pick(page).selectOption({ label: "Crashes" });
    await expect.poll(() => calls.length).toBe(2);
    expect(calls[1].mode).toBe("regex");
    expect(calls[1].levels).toBe("critical,error,warning,info");
    expect(calls[1].last).toBe("86400");
    expect(calls[1].q).toContain("ReportCrash");
    // what was searched is in the page, editable
    await expect(page.getByPlaceholder("Search messages and sources")).toHaveValue(calls[1].q);
    await expect(page.getByLabel("Time", { exact: true })).toHaveValue("86400");
    await expect(page.locator(".sa-log-levels input:checked")).toHaveCount(4);
    await expect(pick(page)).toHaveValue("");
    // SimpleAdmin's own record has its own set
    await page.getByLabel("Source", { exact: true }).selectOption("simpleadmin");
    await expect(pick(page).locator("option")).toContainText(["Ready-made…", "Logins and failed logins", "File changes", "Process, service and terminal actions", "Refused connections", "Account changes"]);
  });

  test("Linux has its own set", async ({ page, server }) => {
    await fake(page, () => answer({ kind: "journald" }));
    await openLogs(page, server);
    await expect(pick(page).locator("option")).toContainText(["Ready-made…", "Logins", "sudo and su", "Account changes", "Service failures", "Kernel and out of memory", "Firewall"]);
  });
});

test.describe("files in /var/log", () => {
  const FILES = { root: "/var/log", files: [
    { path: "auth.log", size: 2048, mtime: T0, gz: false },
    { path: "nginx/error.log.1.gz", size: 3 * 1024 * 1024, mtime: T0 - 86400, gz: true },
  ] };
  const fileAnswer = () => answer({
    source: "file", kind: "logfile", file: "auth.log",
    notes: ["Lines without a time are shown in file order and the time range doesn't apply to them."],
    entries: [
      e({ id: "f:40", time: null, level: "error", source: "", pid: null, user: null, unit: null, message: "ERROR plain line" }),
      e({ id: "f:0", time: T0, level: "info", message: "Accepted publickey for root" }),
    ],
  });

  test("choose a file, search it, lines without a time", async ({ page, server, cspErrors }) => {
    const calls = await fake(page, (params) => (params.source === "file" ? fileAnswer() : answer()),
      (params) => summaryAnswer(params.source === "file" ? { source: "file", untimed: 1, total: 6 } : {}));
    let listed = 0;
    await page.route("**/api/logs/files", (route) => {
      listed += 1;
      return route.fulfill({ contentType: "application/json", body: JSON.stringify(FILES) });
    });
    await openLogs(page, server);
    await expect(page.getByLabel("File in /var/log", { exact: true })).toBeHidden();
    await page.getByLabel("Source", { exact: true }).selectOption("file");
    const picker = page.getByLabel("File in /var/log", { exact: true });
    await expect(picker).toBeVisible();
    await expect(picker.locator("option")).toContainText(["Choose a file…", "auth.log (2 KB)", "nginx/error.log.1.gz (3 MB, compressed)"]);
    expect(listed).toBe(1);
    const before = calls.length;
    await picker.selectOption("auth.log");
    await expect.poll(() => calls.length).toBe(before + 1);
    expect(calls.at(-1)).toMatchObject({ source: "file", file: "auth.log" });
    await expect(rows(page).nth(0).locator(".sa-log-time")).toHaveText("—");
    await expect(page.getByText("Lines without a time are shown in file order")).toBeVisible();
    await expect(page.locator(".sa-log-overview")).toContainText("1 line without a time isn't on the timeline");
    await rows(page).nth(0).locator(".sa-log-open").click();
    const dialog = page.locator("dialog.sa-log-details");
    await expect(dialog).toContainText("No time in this line");
    await expect(dialog.getByRole("button", { name: "Show surrounding entries" })).toBeHidden();
    expect(cspErrors).toEqual([]);
  });

  test("Search without a file chosen says so", async ({ page, server }) => {
    await fake(page);
    await page.route("**/api/logs/files", (route) => route.fulfill({ contentType: "application/json", body: JSON.stringify(FILES) }));
    await openLogs(page, server);
    await page.getByLabel("Source", { exact: true }).selectOption("file");
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await expect(page.getByText("Choose a file in /var/log.")).toBeVisible();
  });

  test("on Windows it is a log of the Event Log, with surrounding entries", async ({ page, server }) => {
    const calls = await fake(page, (params) => answer({ kind: "eventlog", source: params.source || "system", entries: [e({ id: "e:Setup:4", unit: "Setup", source: "Servicing", user: "PC\\alex", message: "4: done" })] }));
    await page.route("**/api/system", async (route) => {
      const res = await fetchReal(route);
      await route.fulfill({ response: res, json: { ...(await res.json()), os: "Windows" } });
    });
    await page.route("**/api/logs/files", (route) => route.fulfill({ contentType: "application/json", body: JSON.stringify({ root: "Event Log", files: [{ path: "Setup", size: 1052672, mtime: T0, gz: false }] }) }));
    await openLogs(page, server);
    await page.getByLabel("Source", { exact: true }).selectOption({ label: "One log of the Event Log…" });
    await page.getByLabel("Log", { exact: true }).selectOption("Setup");
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await rows(page).first().getByRole("button").first().click();
    await page.locator("dialog.sa-log-details").getByRole("button", { name: "Show surrounding entries" }).click();
    await expect(page.getByText(/Every entry from 2 minutes before/)).toBeVisible();
    await expect.poll(() => calls.filter((c) => c.source === "file" && c.file === "Setup").length).toBeGreaterThanOrEqual(3);
  });

  test("on Windows choosing one log shows the first at once, a week back and with Info", async ({ page, server }) => {
    const calls = await fake(page, (params) => answer({ kind: "eventlog", source: params.source || "system" }));
    await page.route("**/api/system", async (route) => {
      const res = await fetchReal(route);
      await route.fulfill({ response: res, json: { ...(await res.json()), os: "Windows" } });
    });
    await page.route("**/api/logs/files", (route) => route.fulfill({ contentType: "application/json", body: JSON.stringify({ root: "Event Log", files: [
      { path: "Application", size: 1052672, mtime: T0, gz: false }, { path: "Setup", size: 1052672, mtime: T0, gz: false }] }) }));
    await openLogs(page, server);
    await expect.poll(() => calls[0]).toMatchObject({ source: "system", last: "86400", levels: "critical,error,warning" });  // a day, not 15 minutes
    await page.getByLabel("Source", { exact: true }).selectOption("file");
    await expect(page.getByLabel("Log", { exact: true })).toHaveValue("Application");
    await expect.poll(() => calls.at(-1)).toMatchObject({ source: "file", file: "Application", last: "604800", levels: "critical,error,warning,info" });
    await page.getByLabel("Log", { exact: true }).selectOption("Setup");
    await expect.poll(() => calls.at(-1).file).toBe("Setup");
    await expect(page.getByText("Choose a log.")).toHaveCount(0);
  });

  test("no files to read", async ({ page, server }) => {
    await fake(page);
    await page.route("**/api/logs/files", (route) => route.fulfill({ contentType: "application/json", body: JSON.stringify({ root: "/var/log", files: [] }) }));
    await openLogs(page, server);
    await page.getByLabel("Source", { exact: true }).selectOption("file");
    await expect(page.getByLabel("File in /var/log", { exact: true }).locator("option")).toHaveText(["No readable files in /var/log"]);
  });
});

test.describe("the search in the page address", () => {
  test("a shared address fills the controls and searches with them", async ({ page, server }) => {
    const calls = await fake(page);
    await login(page, server);
    const shared = new URLSearchParams({ q: "Failed (password|publickey)", mode: "word", case: "1", levels: "error,warning", last: "3600", unit: "sshd", user: "root", exclude: "CRON\nnoise", hl: "203.0.113.9\nadmin" });
    await page.goto(`${server.base_url}/#/logs?${shared}`);
    await expect.poll(() => calls.length).toBe(1);
    expect(calls[0]).toMatchObject({ q: "Failed (password|publickey)", mode: "word", case: "1", levels: "error,warning", last: "3600", unit: "sshd", user: "root", exclude: "CRON\nnoise" });
    await expect(page.getByPlaceholder("Search messages and sources")).toHaveValue("Failed (password|publickey)");
    await expect(page.getByLabel("Time", { exact: true })).toHaveValue("3600");
    await expect(page.locator("mark.sa-log-hl").first()).toBeVisible();
  });

  test("each search updates the address, and Copy link copies it", async ({ page, server }) => {
    await page.context().grantPermissions(["clipboard-read", "clipboard-write"]);
    await fake(page);
    await openLogs(page, server);
    await page.getByPlaceholder("Search messages and sources").fill("disk full");
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await expect.poll(() => new URLSearchParams(page.url().split("#/logs?")[1] || "").get("q")).toBe("disk full");
    const params = new URLSearchParams(page.url().split("#/logs?")[1]);
    expect(params.get("last")).toBe("900");
    expect(params.get("view")).toBeNull();
    await page.getByRole("button", { name: "Copy link" }).click();
    expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(page.url());
    // a custom range is kept as since and until
    await page.getByLabel("Time", { exact: true }).selectOption("custom");
    await page.getByLabel("From", { exact: true }).fill("2026-12-21 09:00");
    await page.getByLabel("To", { exact: true }).fill("2026-12-21 10:00");
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await expect.poll(() => new URLSearchParams(page.url().split("#/logs?")[1]).get("since")).not.toBeNull();
    expect(new URLSearchParams(page.url().split("#/logs?")[1]).get("last")).toBeNull();
  });

  test("values the page doesn't know are left out", async ({ page, server }) => {
    const calls = await fake(page);
    await login(page, server);
    await page.goto(`${server.base_url}/#/logs?mode=evil&levels=bogus,error&last=12345&source=nope&pid=abc`);
    await expect.poll(() => calls.length).toBe(1);
    expect(calls[0].mode).toBe("text");
    expect(calls[0].levels).toBe("error");
    expect(calls[0].last).toBe("900");
    expect(calls[0].source).toBe("system");
    expect(calls[0].pid).toBeUndefined();
  });

  test("a link to a file that's gone says so", async ({ page, server }) => {
    await fake(page);
    await page.route("**/api/logs/files", (route) => route.fulfill({ contentType: "application/json", body: JSON.stringify({ root: "/var/log", files: [{ path: "syslog.2.gz", size: 10, mtime: T0, gz: true }] }) }));
    await login(page, server);
    await page.goto(`${server.base_url}/#/logs?source=file&file=syslog.1`);
    await expect(page.getByText("The file in this link, syslog.1, isn't in /var/log any more")).toBeVisible();
  });

  test("changing highlights updates the address", async ({ page, server }) => {
    await fake(page, () => answer({ since: T0 - 900, until: T0 }));
    await openLogs(page, server);
    await page.getByText("More filters").click();
    await page.getByLabel("Highlight").fill("203.0.113.9");
    await page.getByLabel("Highlight").blur();
    await expect.poll(() => new URLSearchParams(page.url().split("#/logs?")[1] || "").get("hl")).toBe("203.0.113.9");
    // a preset time stays relative
    const params = new URLSearchParams(page.url().split("#/logs?")[1]);
    expect([params.get("last"), params.get("since")]).toEqual(["900", null]);
  });

  test("a shared custom range is searched exactly", async ({ page, server }) => {
    const calls = await fake(page);
    await login(page, server);
    await page.goto(`${server.base_url}/#/logs?since=1766300000.25&until=1766311234.87`);
    await expect.poll(() => calls.length).toBe(1);
    expect([calls[0].since, calls[0].until]).toEqual(["1766300000.25", "1766311234.87"]);
    // and so is the next search, while the boxes are as the link set them
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await expect.poll(() => calls.length).toBe(2);
    expect([calls[1].since, calls[1].until]).toEqual(["1766300000.25", "1766311234.87"]);
  });

  test("a link with a regular expression waits for Search", async ({ page, server }) => {
    const calls = await fake(page);
    await login(page, server);
    await page.goto(`${server.base_url}/#/logs?mode=regex&q=${encodeURIComponent("(a|aa)*$")}`);
    await expect(page.getByText("This link searches with a regular expression")).toBeVisible();
    await page.waitForTimeout(300);
    expect(calls.length).toBe(0);
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await expect.poll(() => calls.length).toBe(1);
    expect(calls[0].mode).toBe("regex");
  });

  test("a file link whose list can't be read says that, and a reversed range is refused", async ({ page, server }) => {
    const calls = await fake(page);
    await page.route("**/api/logs/files", (route) => route.fulfill({ status: 500, contentType: "application/json", body: JSON.stringify({ error: "x", message: "broken" }) }));
    await login(page, server);
    await page.goto(`${server.base_url}/#/logs?source=file&file=syslog`);
    await expect(page.getByText("The list of files in /var/log couldn't be read")).toBeVisible();
    await expect(page.getByText("isn't in /var/log any more")).toHaveCount(0);
    // Search reads the list again
    await page.unroute("**/api/logs/files");
    await page.route("**/api/logs/files", (route) => route.fulfill({ contentType: "application/json", body: JSON.stringify({ root: "/var/log", files: [{ path: "syslog", size: 10, mtime: T0, gz: false }] }) }));
    await page.getByRole("button", { name: "Search", exact: true }).click();
    // the linked file is chosen and searched, and the error card goes
    await expect(page.getByLabel("File in /var/log")).toHaveValue("syslog");
    await expect.poll(() => calls.filter((c) => c.file === "syslog").length).toBe(1);
    await expect(page.getByText("The list of files in /var/log couldn't be read")).toHaveCount(0);
    calls.length = 0;
    await page.goto(`${server.base_url}/#/logs?since=1766311234&until=1766300000`);
    await expect(page.getByText("From must be before To.")).toBeVisible();
    expect(calls.length).toBe(0);
  });

  test("moving to another source while a file link loads keeps that search", async ({ page, server }) => {
    const calls = await fake(page);
    let release;
    const held = new Promise((r) => { release = r; });
    await page.route("**/api/logs/files", async (route) => { await held; await route.fulfill({ contentType: "application/json", body: JSON.stringify({ root: "/var/log", files: [] }) }); });
    await login(page, server);
    await page.goto(`${server.base_url}/#/logs?source=file&file=syslog`);
    await page.getByLabel("Source", { exact: true }).selectOption("system");
    await expect.poll(() => calls.length).toBeGreaterThan(0);
    await expect(page.locator(".sa-log-row").first()).toBeVisible();
    release();
    await page.waitForTimeout(300);
    await expect(page.locator(".sa-log-row").first()).toBeVisible();
    await page.waitForTimeout(300);
    await expect(page.getByText("isn't in /var/log any more")).toHaveCount(0);
  });

  test("Search while the file list is read doesn't read it twice", async ({ page, server }) => {
    await fake(page);
    let reads = 0;
    let release;
    const held = new Promise((r) => { release = r; });
    await page.route("**/api/logs/files", async (route) => { reads += 1; await held; await route.fulfill({ contentType: "application/json", body: JSON.stringify({ root: "/var/log", files: [{ path: "syslog", size: 10, mtime: T0, gz: false }] }) }); });
    await openLogs(page, server);
    await page.getByLabel("Source", { exact: true }).selectOption("file");
    await page.getByRole("button", { name: "Search", exact: true }).click();
    release();
    await expect(page.getByLabel("File in /var/log").locator("option[value=syslog]")).toHaveCount(1);
    expect(reads).toBe(1);
  });

  test("an old link's file isn't searched after moving on", async ({ page, server }) => {
    const calls = await fake(page);
    let ok = false;
    await page.route("**/api/logs/files", (route) => ok
      ? route.fulfill({ contentType: "application/json", body: JSON.stringify({ root: "/var/log", files: [{ path: "auth.log", size: 10, mtime: T0, gz: false }] }) })
      : route.fulfill({ status: 500, contentType: "application/json", body: JSON.stringify({ error: "x", message: "broken" }) }));
    await login(page, server);
    await page.goto(`${server.base_url}/#/logs?source=file&file=auth.log`);
    await expect(page.getByText("The list of files in /var/log couldn't be read")).toBeVisible();
    await page.getByLabel("Source", { exact: true }).selectOption("system");
    await page.getByLabel("Source", { exact: true }).selectOption("file");
    await expect(page.getByLabel("File in /var/log").locator("option")).toHaveText(["The list couldn't be read"]);
    ok = true;
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await expect(page.getByLabel("File in /var/log").locator("option[value='auth.log']")).toHaveCount(1);
    await page.waitForTimeout(300);
    expect(calls.filter((c) => c.file === "auth.log").length).toBe(0);
    await expect(page.getByLabel("File in /var/log")).toHaveValue("");
  });
});

test.describe("following new entries", () => {
  // A fake /ws/logs: returns {sockets} (each {url, ws, closed}) as the page opens them.
  async function fakeFollow(page) {
    const sockets = [];
    await page.routeWebSocket(/\/ws\/logs/, (ws) => {
      const s = { url: new URL(ws.url()), ws, closed: false };
      ws.onClose(() => { s.closed = true; });
      sockets.push(s);
    });
    return sockets;
  }
  const send = (s, frame) => s.ws.send(JSON.stringify(frame));

  test("Follow shows new entries on top, Pause holds them, Stop ends it", async ({ page, server, cspErrors }) => {
    await fake(page);
    const sockets = await fakeFollow(page);
    await openLogs(page, server);
    await expect(rows(page)).toHaveCount(3);
    await page.getByPlaceholder("Search messages and sources").fill("Failed");
    await page.getByRole("button", { name: "Follow" }).click();
    await expect.poll(() => sockets.length).toBe(1);
    const s = sockets[0];
    expect(s.url.searchParams.get("q")).toBe("Failed");
    expect(s.url.searchParams.get("last")).toBeNull();
    expect(s.url.searchParams.get("since")).toBeNull();
    // until the server says it has started, the page doesn't claim to follow: entries written
    // before that aren't followed
    await expect(page.locator(".sa-log-follow").getByText("Starting to follow…")).toBeVisible();
    await expect(page.getByText(/Following new entries since/)).toHaveCount(0);
    await expect(page.getByRole("img", { name: /Entries over time/ })).toHaveCount(0);
    send(s, { type: "start", source: "system", kind: "journald", elevated: false, notes: ["Run as root to see every entry."] });
    await expect(page.getByText("Run as root to see every entry.")).toBeVisible();
    await expect(page.getByText("Waiting for new entries")).toBeVisible();
    send(s, { type: "entries", dropped: 0, entries: [e({ id: "n1", message: "Failed one" }), e({ id: "n2", message: "Failed two <b>x</b>" })] });
    await expect(rows(page)).toHaveCount(2);
    await expect(rows(page).first()).toContainText("Failed two <b>x</b>");
    await expect(page.getByText(/Following new entries since/)).toBeVisible();
    // Pause holds new ones back, counted
    await page.getByRole("button", { name: "Pause" }).click();
    send(s, { type: "entries", dropped: 3, entries: [e({ id: "n3", message: "Failed three" })] });
    await expect(page.getByText(/Paused · 1 new entry waiting · 3 left out/)).toBeVisible();
    await expect(rows(page)).toHaveCount(2);
    await page.getByRole("button", { name: "Resume" }).click();
    await expect(rows(page)).toHaveCount(3);
    await expect(rows(page).first()).toContainText("Failed three");
    // the details of a followed entry open
    await rows(page).first().locator(".sa-log-open").click();
    await expect(page.getByRole("dialog")).toBeVisible();
    await page.keyboard.press("Escape");
    await page.locator(".sa-log-follow").getByRole("button", { name: "Stop" }).click();
    await expect.poll(() => s.closed).toBe(true);
    await expect(page.getByRole("button", { name: "Follow" })).toBeVisible();
    await expect(page.locator(".sa-log-summary")).toContainText(/3 entries, newest first · followed/);
    await expect(rows(page)).toHaveCount(3);
    expect(cspErrors).toEqual([]);
  });

  test("a refusal from the server is shown, and Search ends following", async ({ page, server }) => {
    await fake(page);
    const sockets = await fakeFollow(page);
    await openLogs(page, server);
    await page.getByRole("button", { name: "Follow" }).click();
    await expect.poll(() => sockets.length).toBe(1);
    send(sockets[0], { type: "error", error: "busy", message: "4 logs are followed already: stop one first." });
    sockets[0].ws.close({ code: 4503 });
    await expect(page.getByText("4 logs are followed already: stop one first.")).toBeVisible();
    await expect(page.getByRole("button", { name: "Follow" })).toBeVisible();
    await page.getByRole("button", { name: "Follow" }).click();
    await expect.poll(() => sockets.length).toBe(2);
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await expect.poll(() => sockets[1].closed).toBe(true);
    await expect(rows(page)).toHaveCount(3);
    await expect(page.locator(".sa-log-follow")).toBeHidden();
  });

  test("while paused, at most 2000 wait and the rest are counted", async ({ page, server }) => {
    await fake(page);
    const sockets = await fakeFollow(page);
    await openLogs(page, server);
    await page.getByRole("button", { name: "Follow" }).click();
    await expect.poll(() => sockets.length).toBe(1);
    await page.getByRole("button", { name: "Pause" }).click();
    const many = Array.from({ length: 2005 }, (_, i) => e({ id: `p${i}`, message: `m${i}` }));
    send(sockets[0], { type: "entries", dropped: 0, entries: many });
    await expect(page.getByText(/Paused · 2000 new entries waiting · 5 left out/)).toBeVisible();
    await page.getByRole("button", { name: "Resume" }).click();
    await expect(rows(page).first()).toContainText("m2004");
    await expect(rows(page)).toHaveCount(2000);
  });

  test("leaving the page ends following", async ({ page, server }) => {
    await fake(page);
    const sockets = await fakeFollow(page);
    await openLogs(page, server);
    await page.getByRole("button", { name: "Follow" }).click();
    await expect.poll(() => sockets.length).toBe(1);
    await page.getByRole("link", { name: "Dashboard" }).first().click();
    await expect.poll(() => sockets[0].closed).toBe(true);
  });

  test("follows SimpleAdmin's own record on the real server", async ({ page, server, request }) => {
    await login(page, server);
    await page.goto(`${server.base_url}/#/logs?source=simpleadmin&levels=error,warning,info`);
    await expect(page.getByRole("button", { name: "Follow" })).toBeVisible();
    await page.getByRole("button", { name: "Follow" }).click();
    await expect(page.getByText(/Following new entries since/)).toBeVisible();
    await expect(page.getByText("Waiting for new entries")).toBeVisible();
    // a failed login from somewhere else is written to the record
    const refused = await request.post(`${server.base_url}/api/login`, {
      data: { password: "not it" }, ignoreHTTPSErrors: true,
      headers: { Origin: server.base_url, "X-SimpleAdmin": "1" },
    });
    expect(refused.status()).toBe(401);  // written to the record as "Login failed"
    // the full suite runs many servers at once: allow for a slow machine
    await expect(rows(page).first()).toContainText("Login failed", { timeout: 10_000 });
  });
});

test("in the light theme the faint level colours get a darker edge (3:1 against white)", async ({ page, server }) => {
  await page.emulateMedia({ colorScheme: "light" });
  await fake(page);
  await openLogs(page, server);
  await page.getByRole("button", { name: "Search" }).click();
  const edge = (lv) => page.locator(`.sa-log-seg.sa-lv-${lv}`).first().evaluate((el) => getComputedStyle(el).stroke);
  await expect.poll(() => edge("warning")).toBe("rgb(161, 98, 7)");
  await expect.poll(() => edge("critical")).toBe("none");
});
