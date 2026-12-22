// Playwright fixtures (`page` never lets the real updates check run, see NO_UPDATES_CHECK):
// `server` starts a configured SimpleAdmin (the Python build) for one test
// through the contract harness and stops it afterwards; `serverSettings` overrides its settings
// (test.use({ serverSettings: { IDLE_TIMEOUT_MINUTES: 2.1 } })). `cspErrors` collects console
// messages about Content Security Policy or Trusted Types violations.
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import path from "node:path";
import { test as base, expect } from "@playwright/test";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");

function startServer(settings) {
  const args = ["-m", "tests.contract.harness", "serve", "--kind", process.env.SA_SERVER || "py"];
  for (const [key, value] of Object.entries(settings || {})) args.push("--set", `${key}=${JSON.stringify(value)}`);
  const proc = spawn("python3", args, { cwd: ROOT, stdio: ["pipe", "pipe", "pipe"] });
  return new Promise((resolve, reject) => {
    let out = "", err = "";
    const timer = setTimeout(() => { proc.kill(); reject(new Error(`server did not start\n${err}`)); }, 30_000);
    proc.stderr.on("data", (d) => { err += d; });
    proc.stdout.on("data", (d) => {
      out += d;
      const line = out.split("\n").find((l) => l.startsWith("{"));
      if (!line) return;
      clearTimeout(timer);
      const info = JSON.parse(line);
      // harness_pid: a process of this user that lives as long as the test
      resolve({ ...info, harness_pid: proc.pid, stop: () => new Promise((done) => {
        if (proc.exitCode !== null) return done();
        // The harness stops the server when stdin closes; kill it if it hasn't exited 5 s later.
        const killer = setTimeout(() => proc.kill("SIGKILL"), 5000);
        proc.once("exit", () => { clearTimeout(killer); done(); });
        proc.stdin.end();
      }) });
    });
    proc.once("exit", (code) => { clearTimeout(timer); reject(new Error(`harness exited (${code})\n${err}`)); });
  });
}

// An updates check would run the computer's real package tools (brew update, softwareupdate):
// every page gets a stand-in that answers "never checked", which a test can route over.
export const NO_UPDATES_CHECK = { checking: false, checked_at: null, elevated: false, sources: [], restart_needed: false };

export const test = base.extend({
  serverSettings: [{}, { option: true }],
  page: async ({ page }, use) => {
    await page.route("**/api/updates/check", (route) => route.fulfill({ status: 202, json: NO_UPDATES_CHECK }));
    // nor a real install: a test that installs fakes the answer itself
    await page.route("**/api/updates/install", (route) => route.fulfill({ status: 409, json: { error: "not_checked", message: "Check for updates first." } }));
    await use(page);
  },
  server: async ({ serverSettings }, use) => {
    const server = await startServer(serverSettings);
    await use(server);
    await server.stop();
  },
  cspErrors: async ({ page }, use) => {
    const errors = [];
    page.on("console", (msg) => {
      if (/Content Security Policy|Trusted ?Type|TrustedHTML|TrustedScript|Refused to/i.test(msg.text())) errors.push(msg.text());
    });
    page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
    await use(errors);
  },
});

export async function login(page, server) {
  await page.goto(server.base_url + "/");
  await page.getByLabel("Password").fill(server.password);
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByRole("heading", { name: "Dashboard", level: 1 })).toBeVisible();
}

export { expect };

// route.fetch() for a test that changes a real answer. Playwright's client can reuse a kept-alive
// connection the server has just closed and get ECONNRESET: that request is sent once more.
export async function fetchReal(route) {
  try {
    return await route.fetch();
  } catch (err) {
    if (!/ECONNRESET|socket hang up/.test(String(err && err.message))) throw err;
    return route.fetch();
  }
}
