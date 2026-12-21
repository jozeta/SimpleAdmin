// README screenshots (docs/screenshots/), not a check: runs only with SA_SHOTS=1.
//   SA_SHOTS=1 npx playwright test tests/ui/screenshots.spec.js --workers=1
// (one worker, so the other browsers don't push the CPU graph to 100%). Phone shots are one screen
// high: the fixed bottom bar would land mid-page in a full-page capture.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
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

// ---- every other section, on a computer, with made-up data ------------------------------------

const NOW = Math.floor(Date.now() / 1000);
// The root's own name shows above the list, so it gets a plain one inside a fresh temporary folder.
const DEMO_ROOT = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "sa-shots-")), "anna");
for (const dir of ["Documents", "Projects/website", "backups", "photos"]) fs.mkdirSync(path.join(DEMO_ROOT, dir), { recursive: true });
fs.writeFileSync(path.join(DEMO_ROOT, "notes.md"), "# Studio server\n\n- Backups run at 02:00\n- Renew the certificate in March\n");
fs.writeFileSync(path.join(DEMO_ROOT, "config.yaml"), "# Website settings\nserver:\n  name: studio-server\n  port: 8080 # behind nginx\n  workers: 4\nbackup:\n  folder: /srv/backups\n  keep_days: 30\n  compress: true\nnotify:\n  - anna@example.com\n");
fs.writeFileSync(path.join(DEMO_ROOT, "deploy.sh"), "#!/bin/sh\nset -eu\nrsync -a site/ /var/www/site/\necho \"Deployed at $(date +%H:%M)\"\n");
fs.writeFileSync(path.join(DEMO_ROOT, "report.pdf"), Buffer.alloc(184_320, 1));
fs.writeFileSync(path.join(DEMO_ROOT, "photos", "harbour.jpg"), Buffer.alloc(2_400_000, 2));
fs.writeFileSync(path.join(DEMO_ROOT, ".env.example"), "PORT=8080\n");

const proc = (pid, name, cpu, mem, user = "anna", command = name) => ({ pid, ppid: 1, name, user, cpu_pct: cpu, mem, command, start: String(pid * 7), path: null, files_path: null });
const PROCESSES = { me: "anna", elevated: true, total_mem: 16e9, processes: [
  proc(1, "systemd", 0.1, 12e6, "root", "/sbin/init"),
  proc(812, "sshd", 0.0, 8e6, "root", "sshd: /usr/sbin/sshd -D"),
  proc(1104, "postgres", 3.2, 412e6, "postgres", "/usr/lib/postgresql/16/bin/postgres -D /var/lib/postgresql/16/main"),
  proc(1290, "nginx", 0.8, 24e6, "www-data", "nginx: worker process"),
  proc(2210, "node", 12.4, 286e6, "anna", "node /srv/site/server.js --port 8080"),
  proc(2301, "python3", 1.1, 64e6, "anna", "python3 simpleadmin.py"),
  proc(2877, "rsync", 7.9, 18e6, "anna", "rsync -a site/ /var/www/site/"),
  proc(3011, "ffmpeg", 41.6, 520e6, "anna", "ffmpeg -i harbour.mov -c:v libx264 harbour.mp4"),
  proc(3150, "bash", 0.0, 5e6, "anna", "-bash"),
  proc(3388, "cron", 0.0, 3e6, "root", "/usr/sbin/cron -f"),
] };

const svc = (id, name, state, description, over = {}) => ({ id, name, state, description, detail: null, pid: state === "running" ? 900 + name.length : null, boot: "enabled", scope: "system", needs_admin: true, ...over });
const SERVICES = { supported: true, manager: "systemd", elevated: true, services: [
  svc("nginx.service", "nginx", "running", "A high performance web server and a reverse proxy server"),
  svc("postgresql.service", "postgresql", "running", "PostgreSQL RDBMS"),
  svc("ssh.service", "ssh", "running", "OpenBSD Secure Shell server"),
  svc("backup.service", "backup", "failed", "Nightly backup to the NAS", { detail: "exit code 23" }),
  svc("cups.service", "cups", "stopped", "CUPS Scheduler", { boot: "disabled" }),
  svc("cron.service", "cron", "running", "Regular background program processing daemon"),
  svc("smartd.service", "smartd", "running", "Self Monitoring and Reporting Technology (SMART) Daemon"),
  svc("bluetooth.service", "bluetooth", "stopped", "Bluetooth service", { boot: "disabled" }),
] };

const entry = (ago, level, source, message, over = {}) => ({ id: `e${ago}`, time: NOW - ago, level, source, pid: 812, user: "root", unit: `${source}.service`, message, fields: {}, ...over });
const LOG_ENTRIES = [
  entry(12, "error", "sshd", "Failed password for invalid user admin from 203.0.113.9 port 51234 ssh2"),
  entry(14, "error", "sshd", "Failed password for invalid user oracle from 203.0.113.9 port 51240 ssh2"),
  entry(95, "warning", "kernel", "EXT4-fs (sdb1): mounted filesystem with ordered data mode", { pid: null, user: null, unit: null }),
  entry(240, "error", "backup", "rsync: [sender] write error: Broken pipe (32)", { unit: "backup.service" }),
  entry(241, "critical", "systemd", "backup.service: Failed with result 'exit-code'.", { pid: 1 }),
  entry(530, "warning", "nginx", "upstream server temporarily disabled while connecting to upstream", { user: "www-data" }),
];
const logSummary = () => {
  const bucket = 15;
  const since = Math.floor((NOW - 900) / bucket) * bucket;
  const buckets = [];
  for (let t = since; t <= NOW; t += bucket) buckets.push({ t, counts: {} });
  for (const e of LOG_ENTRIES) {
    const b = buckets[Math.min(buckets.length - 1, Math.floor((e.time - since) / bucket))];
    b.counts[e.level] = (b.counts[e.level] || 0) + 1;
  }
  return { source: "system", kind: "journald", since: NOW - 900, until: NOW, bucket_s: bucket, buckets, levels: { critical: 1, error: 3, warning: 2 },
    sources: [{ name: "sshd", n: 2 }, { name: "backup", n: 1 }, { name: "systemd", n: 1 }, { name: "kernel", n: 1 }, { name: "nginx", n: 1 }],
    total: 6, partial: false, partial_reason: null, reached: null, elevated: true, notes: [] };
};

const check = (id, title, state, detail, how = "") => ({ id, title, state, detail, how });
const SECURITY = { checked_at: NOW - 20, updates: { checking: false, checked_at: NOW - 60 }, checks: [
  check("https", "HTTPS", "ok", "Traffic to SimpleAdmin is encrypted."),
  check("password", "Password", "ok", "Signing in needs a password."),
  check("network", "Network", "ok", "Only devices on your local network can reach SimpleAdmin."),
  check("firewall", "Firewall", "ok", "ufw is active."),
  check("disk_encryption", "Disk encryption", "ok", "The system disk is encrypted (LUKS)."),
  check("auto_updates", "Automatic updates", "ok", "Security updates are installed automatically (unattended-upgrades)."),
  check("ssh", "SSH sign-in", "attention", "SSH accepts passwords, which can be guessed; keys are safer.", "In /etc/ssh/sshd_config set PasswordAuthentication no, after adding your SSH key, then restart sshd."),
  check("mac", "AppArmor", "ok", "AppArmor is enforcing."),
  check("uid0", "Accounts with root rights", "ok", "Only root has user ID 0."),
  check("auto_login", "Automatic login", "ok", "The desktop asks for a password when the computer starts."),
  check("kernel", "Kernel hardening", "ok", "Full address randomization; kernel addresses and the kernel log are kept from other users."),
  check("time_sync", "Time sync", "ok", "The clock is kept in sync, so log times can be trusted."),
  check("updates", "Updates", "attention", "4 updates are waiting (2 for security).", "See them, and install them, on the Updates page."),
] };

const upd = (id, current, available, over = {}) => ({ id, name: id, current, available, restart: false, security: false, ...over });
const UPDATES = { checking: false, checked_at: NOW - 60, elevated: true, restart_needed: false,
  job: { id: 1, source: "apt", name: "APT packages", ids: ["tzdata"], state: "done", started: NOW - 50, ended: NOW - 41, code: 0 },
  sources: [
    { id: "apt", name: "APT packages", note: null, error: null, skipped: false, can_select: true, needs_root: true, updates: [
      upd("openssl", "3.0.13-0ubuntu3.4", "3.0.13-0ubuntu3.5", { security: true }),
      upd("libssl3t64", "3.0.13-0ubuntu3.4", "3.0.13-0ubuntu3.5", { security: true }),
      upd("linux-image-generic", "6.8.0-51.52", "6.8.0-52.53", { restart: true }),
      upd("nginx", "1.24.0-2ubuntu7.1", "1.24.0-2ubuntu7.2"),
    ] },
  ] };
const JOB_LINES = ["Reading package lists...", "Building dependency tree...", "Reading state information...",
  "The following packages will be upgraded:", "  tzdata", "1 upgraded, 0 newly installed, 0 to remove and 4 not upgraded.",
  "Get:1 http://archive.ubuntu.com/ubuntu noble-updates/main amd64 tzdata all 2025a-0ubuntu0.24.04 [273 kB]",
  "Fetched 273 kB in 1s (412 kB/s)", "Preparing to unpack .../tzdata_2025a-0ubuntu0.24.04_all.deb ...",
  "Unpacking tzdata (2025a-0ubuntu0.24.04) over (2024b-0ubuntu0.24.04) ...", "Setting up tzdata (2025a-0ubuntu0.24.04) ..."]
  .map((text, i) => ({ seq: i + 1, text }));

const TERMINAL = [
  "\x1b[1;32manna@studio-server\x1b[0m:\x1b[1;34m~\x1b[0m$ uptime\r\n",
  " 14:05:12 up 12 days,  3:41,  1 user,  load average: 0.42, 0.38, 0.35\r\n",
  "\x1b[1;32manna@studio-server\x1b[0m:\x1b[1;34m~\x1b[0m$ df -h /\r\n",
  "Filesystem      Size  Used Avail Use% Mounted on\r\n/dev/nvme0n1p2  468G  201G  244G  46% /\r\n",
  "\x1b[1;32manna@studio-server\x1b[0m:\x1b[1;34m~\x1b[0m$ ls\r\n",
  "\x1b[1;34mDocuments\x1b[0m  \x1b[1;34mProjects\x1b[0m  \x1b[1;34mbackups\x1b[0m  config.yaml  \x1b[1;32mdeploy.sh\x1b[0m  notes.md  \x1b[1;34mphotos\x1b[0m  report.pdf\r\n",
  "\x1b[1;32manna@studio-server\x1b[0m:\x1b[1;34m~\x1b[0m$ ",
].join("");

// Each of these is in the README in one theme only, alternating, so only that one is written.
const THEME = { files: "dark", editor: "light", processes: "light", terminal: "dark", services: "dark", logs: "light",
  security: "light", updates: "dark", power: "dark", "logs-375": "dark", "updates-375": "light" };

test.describe("sections", () => {
  test.use({ serverSettings: { FILE_ROOT: DEMO_ROOT } });
  for (const scheme of ["dark", "light"]) {
    test(`section screenshots ${scheme}`, async ({ page, server }) => {
      test.setTimeout(120_000);
      await page.route("**/api/system", async (route) => {
        const res = await route.fetch();
        const body = { ...(await res.json()), hostname: "studio-server", elevated: true, ips: ["192.168.1.20", "fd00::20"],
          reach: { lan: { reachable: true, url: "https://192.168.1.20:8443" }, internet: "blocked" } };
        await route.fulfill({ response: res, json: body });
      });
      await page.route(/\/api\/processes(\?.*)?$/, (route) => route.fulfill({ json: PROCESSES }));
      await page.route("**/api/services", (route) => route.fulfill({ json: SERVICES }));
      await page.route("**/api/logs/summary?*", (route) => route.fulfill({ json: logSummary() }));
      await page.route("**/api/logs?*", (route) => route.fulfill({ json: { source: "system", kind: "journald", entries: LOG_ENTRIES, more: false, next: null, partial: false, partial_reason: null, elevated: true, notes: [] } }));
      await page.route(/\/api\/security(\?.*)?$/, (route) => route.fulfill({ json: SECURITY }));
      await page.route(/\/api\/updates(\?.*)?$/, (route) => route.fulfill({ json: UPDATES }));
      await page.route(/\/api\/updates\/job\?/, (route) => route.fulfill({ json: { job: UPDATES.job, lines: JOB_LINES, next: JOB_LINES.length, dropped: 0 } }));
      await page.route("**/api/power", (route) => route.fulfill({ json: { elevated: true, actions: ["restart", "shutdown"], how: { restart: "systemctl reboot", shutdown: "systemctl poweroff" }, busy: null } }));
      await page.routeWebSocket(/\/ws\/terminal/, (ws) => { ws.send(Buffer.from(TERMINAL)); });
      await page.emulateMedia({ colorScheme: scheme, reducedMotion: "reduce" });
      const shoot = async (name, width = 1280) => {
        if (THEME[width === 1280 ? name : `${name}-${width}`] !== scheme) return;
        await page.mouse.move(0, 0);
        await page.screenshot({ path: `docs/screenshots/${name}-${scheme}-${width}.png` });
      };
      const open = async (section, ready) => {
        await page.locator(".sa-sidebar, .sa-tabbar").locator(`a[data-section=${section}]:visible`).click();
        await ready();
      };
      await page.setViewportSize({ width: 1280, height: 860 });
      await page.goto(server.base_url + "/");
      await login(page, server);
      await open("files", () => page.getByText("config.yaml").waitFor());
      await shoot("files");
      await page.getByText("config.yaml").click();
      await page.locator("dialog.sa-editor").getByText("keep_days").waitFor();
      await shoot("editor");
      await page.keyboard.press("Escape");
      await open("processes", () => page.getByText("ffmpeg").first().waitFor());
      await shoot("processes");
      await open("terminal", () => page.locator(".sa-term-host .xterm-rows").getByText("load average").waitFor());
      await shoot("terminal");
      await open("services", () => page.getByText("Nightly backup to the NAS").waitFor());
      await shoot("services");
      await open("logs", () => page.getByText("Failed password for invalid user admin").waitFor());
      await shoot("logs");
      await open("security", () => page.getByText("SSH accepts passwords").waitFor());
      await shoot("security");
      await open("updates", () => page.getByText("Setting up tzdata").waitFor());
      for (const id of ["openssl", "libssl3t64"]) await page.getByRole("checkbox", { name: new RegExp(id) }).check();
      await shoot("updates");
      await open("power", () => page.getByText("systemctl reboot").waitFor());
      await shoot("power");
      // and two on a phone
      await page.setViewportSize({ width: 375, height: 812 });
      await open("logs", () => page.getByText("Failed password for invalid user admin").waitFor());
      await shoot("logs", 375);
      await open("updates", () => page.getByText("openssl").first().waitFor());
      await shoot("updates", 375);
    });
  }
});
