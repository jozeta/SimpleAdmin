// README screenshots (docs/screenshots/), not a check: runs only with SA_SHOTS=1.
//   SA_SHOTS=1 npx playwright test tests/ui/screenshots.spec.js --workers=1
// (one worker, so the other browsers don't push the CPU graph to 100%). Phone shots are one screen
// high: the fixed bottom bar would land mid-page in a full-page capture.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { test, login, fetchReal } from "./fixtures.js";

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

// A made-up machine: name, addresses, system, hardware, memory, disks and sensors, so no shot shows
// the computer that took it. CPU and GPU load follow a made-up curve, so a busy test machine
// doesn't show as a server at 100 %.
const GB = 1e9;
const HARDWARE = {
  cpu: { model: "Intel(R) Core(TM) i7-13700", cores: 16, threads: 24 },
  memory_total: 32 * GB,
  machine: { vendor: "Dell Inc.", model: "OptiPlex 7010" },
  disks: [
    { name: "nvme0n1", model: "Samsung SSD 980 PRO 512GB", size: 512 * GB, type: "nvme", removable: false,
      mounts: ["/", "/boot/efi"], smart: { health: "passed", temperature_c: 41, power_on_hours: 8760 }, smart_note: null },
    { name: "sda", model: "WDC WD20EFZX-68AWUN0", size: 2000 * GB, type: "hdd", removable: false,
      mounts: ["/srv/backups"], smart: { health: "passed", temperature_c: 34, power_on_hours: 21904 }, smart_note: null },
  ],
  read_at: Math.floor(Date.now() / 1000) - 30,
};
const SENSORS = {
  temps: [
    { label: "coretemp Package id 0", c: 52, high: 84, crit: 100 },
    { label: "nvme Composite", c: 41.9, high: 82.8, crit: 84.8 },
    { label: "drivetemp sda", c: 34, high: 60, crit: 70 },
    { label: "acpitz", c: 27.8, high: null, crit: null },
  ],
  fans: [{ label: "dell_smm CPU fan", rpm: 1180 }],
};
async function fakeMachine(page, system = {}) {
  await page.route("**/api/system", async (route) => {
    const res = await fetchReal(route);
    const body = { ...(await res.json()), hostname: "studio-server", os: "Linux", os_version: "Ubuntu 24.04.1 LTS", uptime_s: 12 * 86400 + 3 * 3600 + 41 * 60, elevated: true,
      ips: ["192.168.1.20", "fd00::20"], reach: { lan: { reachable: true, url: "https://192.168.1.20:8443" }, internet: "blocked" }, ...system };
    await route.fulfill({ response: res, json: body });
  });
  await page.route("**/api/hardware*", (route) => route.fulfill({ json: HARDWARE }));
  await page.routeWebSocket("**/ws/stats", (ws) => {
    const upstream = ws.connectToServer();
    upstream.onMessage((msg) => {
      const frame = JSON.parse(msg);
      if ("cpu_pct" in frame) {
        const share = frame.mem && frame.mem.total ? frame.mem.used / frame.mem.total : 0.5;
        frame.mem = { total: HARDWARE.memory_total, used: Math.round(HARDWARE.memory_total * (0.3 + share * 0.2)) };
        frame.disks = [{ mount: "/", total: 468 * GB, used: 201 * GB }, { mount: "/srv/backups", total: 1800 * GB, used: 1262 * GB }];
        frame.sensors = SENSORS;
        const t = Number(frame.ts) || 0;
        frame.cpu_pct = Math.round((14 + 9 * Math.sin(t / 5) + 4 * Math.sin(t / 2.3)) * 10) / 10;
        frame.gpu_pct = Math.round((6 + 4 * Math.sin(t / 4)) * 10) / 10;
      }
      ws.send(JSON.stringify(frame));
    });
  });
}

for (const scheme of ["dark", "light"]) {
  for (const width of [1280, 375]) {
    test(`screenshots ${scheme} ${width}`, async ({ page, server }) => {
      test.setTimeout(60_000);
      await fakeMachine(page);
      await page.emulateMedia({ colorScheme: scheme, reducedMotion: "reduce" });
      await page.setViewportSize({ width, height: width === 375 ? 812 : 860 });
      await page.goto(server.base_url + "/");
      await page.getByLabel("Password").waitFor();
      await page.screenshot({ path: `docs/screenshots/login-${scheme}-${width}.png` });
      await login(page, server);
      // Let the charts collect some samples first.
      await page.waitForFunction(() => Number(document.querySelector("[data-samples]")?.dataset.samples) >= 8, null, { timeout: 30_000 });
      await page.locator(".sa-hw").getByText("OptiPlex 7010").waitFor();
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
fs.chmodSync(path.join(DEMO_ROOT, "deploy.sh"), 0o755);
fs.writeFileSync(path.join(DEMO_ROOT, "report.pdf"), Buffer.alloc(184_320, 1));
fs.writeFileSync(path.join(DEMO_ROOT, "photos", "harbour.jpg"), Buffer.alloc(2_400_000, 2));
fs.writeFileSync(path.join(DEMO_ROOT, ".env.example"), "PORT=8080\n");

const proc = (pid, ppid, name, cpu, mem, user = "anna", command = name) => ({ pid, ppid, name, user, cpu_pct: cpu, mem, command, start: String(pid * 7), path: null, files_path: null });
const PROCESSES = { me: "anna", elevated: true, total_mem: 32e9, processes: [
  proc(1, 0, "systemd", 0.1, 12e6, "root", "/sbin/init"),
  proc(812, 1, "sshd", 0.0, 8e6, "root", "sshd: /usr/sbin/sshd -D"),
  proc(1104, 1, "postgres", 3.2, 412e6, "postgres", "/usr/lib/postgresql/16/bin/postgres -D /var/lib/postgresql/16/main"),
  proc(1131, 1104, "postgres", 0.4, 38e6, "postgres", "postgres: 16/main: checkpointer"),
  proc(1288, 1, "nginx", 0.0, 9e6, "root", "nginx: master process /usr/sbin/nginx"),
  proc(1290, 1288, "nginx", 0.8, 24e6, "www-data", "nginx: worker process"),
  proc(2210, 1, "node", 12.4, 286e6, "anna", "node /srv/site/server.js --port 8080"),
  proc(2301, 3150, "python3", 1.1, 64e6, "anna", "python3 simpleadmin.py"),
  proc(2877, 3150, "rsync", 7.9, 18e6, "anna", "rsync -a site/ /var/www/site/"),
  proc(3011, 3150, "ffmpeg", 41.6, 520e6, "anna", "ffmpeg -i harbour.mov -c:v libx264 harbour.mp4"),
  proc(3140, 812, "sshd", 0.0, 6e6, "anna", "sshd: anna@pts/0"),
  proc(3150, 3140, "bash", 0.0, 5e6, "anna", "-bash"),
  proc(3388, 1, "cron", 0.0, 3e6, "root", "/usr/sbin/cron -f"),
] };
const port = (o) => ({ proto: "tcp", family: 4, local: "0.0.0.0", local_port: 80, remote: null, remote_port: null, state: "listen", pid: 1288, name: "nginx", user: "root", ...o });
const PORTS = { complete: true, ports: [
  port({ local_port: 22, pid: 812, name: "sshd" }),
  port({ family: 6, local: "::", local_port: 22, pid: 812, name: "sshd" }),
  port({}),
  port({ local_port: 443 }),
  port({ local: "127.0.0.1", local_port: 5432, pid: 1104, name: "postgres", user: "postgres" }),
  port({ local: "127.0.0.1", local_port: 8080, pid: 2210, name: "node", user: "anna" }),
  port({ local_port: 8443, pid: 2301, name: "python3", user: "anna" }),
  port({ proto: "udp", local: "127.0.0.53", local_port: 53, pid: 655, name: "systemd-resolve", user: "systemd-resolve" }),
  port({ local: "192.168.1.20", local_port: 22, remote: "192.168.1.31", remote_port: 52114, state: "established", pid: 3140, name: "sshd", user: "anna" }),
  port({ local: "192.168.1.20", local_port: 8443, remote: "192.168.1.31", remote_port: 52230, state: "established", pid: 2301, name: "python3", user: "anna" }),
] };
const PROCESS_INFO = {
  pid: 2210, ppid: 1, parent: { pid: 1, name: "systemd" }, children: [],
  command: "node /srv/site/server.js --port 8080", cwd: "/srv/site", cwd_files_path: null, started: NOW - 3 * 86400 - 4 * 3600, user: "anna", threads: 11,
  files: [{ fd: 0, path: "/dev/null" }, { fd: 1, path: "/var/log/site/out.log" }, { fd: 2, path: "/var/log/site/error.log" },
    { fd: 18, path: "/srv/site/data/sessions.db" }, { fd: 21, path: "socket:[48213]" }, { fd: 22, path: "socket:[48990]" }],
  files_total: 6, files_note: null,
};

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

const task = (o) => ({ source: "systemd-timer", schedule: null, schedule_text: null, next: null, last: null, last_result: null, command: null,
  user: "root", file: null, files_path: null, enabled: true, off_reason: null, ...o });
const SCHEDULED = { notes: [], tasks: [
  task({ id: "systemd-timer:apt-daily.timer", name: "apt-daily", schedule: "*-*-* 06,18:00:00", next: NOW + 4 * 3600, last: NOW - 8 * 3600,
    last_result: { ok: true, text: "Succeeded" }, command: "/usr/lib/apt/apt.systemd.daily update", file: "/lib/systemd/system/apt-daily.timer" }),
  task({ id: "systemd-timer:logrotate.timer", name: "logrotate", schedule: "daily", schedule_text: "every day at 00:00", next: NOW + 9 * 3600, last: NOW - 15 * 3600,
    last_result: { ok: true, text: "Succeeded" }, command: "/usr/sbin/logrotate /etc/logrotate.conf", file: "/lib/systemd/system/logrotate.timer" }),
  task({ id: "systemd-timer:backup.timer", name: "backup", schedule: "*-*-* 02:00:00", schedule_text: "every day at 02:00", next: NOW + 11 * 3600, last: NOW - 13 * 3600,
    last_result: { ok: false, text: "Exit status 23" }, command: "/usr/local/bin/backup-to-nas", file: "/etc/systemd/system/backup.timer" }),
  task({ id: "systemd-timer:fstrim.timer", name: "fstrim", schedule: "weekly", schedule_text: "every Monday at 00:00", next: NOW + 5 * 86400, last: NOW - 2 * 86400,
    last_result: { ok: true, text: "Succeeded" }, command: "/sbin/fstrim --listed-in /etc/fstab:/proc/self/mountinfo --verbose", file: "/lib/systemd/system/fstrim.timer" }),
  task({ id: "cron:crontab-anna:1", source: "cron", name: "certbot renew", schedule: "30 3 * * 1", schedule_text: "every Monday at 03:30", next: NOW + 5 * 86400 + 3600,
    command: "certbot renew --quiet", user: "anna" }),
  task({ id: "cron:crontab-anna:2", source: "cron", name: "site stats", schedule: "*/15 * * * *", schedule_text: "every 15 minutes", next: NOW + 600,
    command: "/srv/site/bin/stats --update", user: "anna" }),
  task({ id: "systemd-timer:man-db.timer", name: "man-db", schedule: "daily", schedule_text: "every day at 00:00", enabled: false,
    off_reason: "The timer isn't active.", command: "/usr/bin/mandb --quiet", file: "/lib/systemd/system/man-db.timer" }),
] };

const SEARCH = { truncated: false, reason: null, skipped: 0, results: [
  { path: "backups", kind: "dir", size: 0, mtime: NOW - 3600, line: null, snippet: null },
  { path: "backups/site-2026-12-21.tar.gz", kind: "file", size: 48_211_968, mtime: NOW - 13 * 3600, line: null, snippet: null },
  { path: "backups/site-2026-12-20.tar.gz", kind: "file", size: 47_902_310, mtime: NOW - 37 * 3600, line: null, snippet: null },
  { path: "backups/postgres-2026-12-21.sql.gz", kind: "file", size: 12_582_912, mtime: NOW - 13 * 3600, line: null, snippet: null },
  { path: "Projects/website/backup.sh", kind: "file", size: 812, mtime: NOW - 20 * 86400, line: null, snippet: null },
  { path: "notes.md", kind: "file", size: 82, mtime: NOW - 2 * 86400, line: 3, snippet: "- Backups run at 02:00" },
  { path: "config.yaml", kind: "file", size: 214, mtime: NOW - 86400, line: 5, snippet: "backup:" },
] };

const iso = (t) => new Date(t * 1000).toISOString().replace(/\.\d+Z$/, "Z");
const SESSIONS = { sessions: [
  { id: "k3Vd9QmT2xLa", ip: "192.168.1.31", browser: "Firefox on Linux", since: iso(NOW - 2 * 3600), last_active: iso(NOW - 5), current: true },
  { id: "R7pWc4ZnE0bY", ip: "192.168.1.47", browser: "Safari on iPhone", since: iso(NOW - 26 * 60), last_active: iso(NOW - 4 * 60), current: false },
] };

const COMMANDS = { version: 4, commands: [
  { name: "Disk use", command: "df -h /" },
  { name: "Biggest folders here", command: "du -sh * | sort -rh | head" },
  { name: "Follow the site log", command: "tail -f /var/log/site/out.log" },
  { name: "Restart the site", command: "sudo systemctl restart site" },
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
  security: "light", updates: "dark", power: "dark", "logs-375": "dark", "updates-375": "light",
  hardware: "dark", "files-search": "dark", "files-perms": "light", "files-select": "dark", "processes-ports": "light",
  "processes-tree": "dark", "process-details": "light", "services-scheduled": "dark", "terminal-commands": "light",
  sessions: "dark", "read-only": "light" };

test.describe("sections", () => {
  test.use({ serverSettings: { FILE_ROOT: DEMO_ROOT } });

  // Made-up answers for every section; the files themselves are the real ones in DEMO_ROOT.
  async function fakeSections(page) {
    await page.route(/\/api\/processes(\?.*)?$/, (route) => route.fulfill({ json: PROCESSES }));
    await page.route(/\/api\/processes\/ports(\?.*)?$/, (route) => route.fulfill({ json: PORTS }));
    await page.route(/\/api\/processes\/info\?/, (route) => route.fulfill({ json: PROCESS_INFO }));
    await page.route("**/api/services", (route) => route.fulfill({ json: SERVICES }));
    await page.route("**/api/services/scheduled", (route) => route.fulfill({ json: SCHEDULED }));
    await page.route("**/api/logs/summary?*", (route) => route.fulfill({ json: logSummary() }));
    await page.route("**/api/logs?*", (route) => route.fulfill({ json: { source: "system", kind: "journald", entries: LOG_ENTRIES, more: false, next: null, partial: false, partial_reason: null, elevated: true, notes: [] } }));
    await page.route(/\/api\/security(\?.*)?$/, (route) => route.fulfill({ json: SECURITY }));
    await page.route(/\/api\/updates(\?.*)?$/, (route) => route.fulfill({ json: UPDATES }));
    await page.route(/\/api\/updates\/job\?/, (route) => route.fulfill({ json: { job: UPDATES.job, lines: JOB_LINES, next: JOB_LINES.length, dropped: 0 } }));
    await page.route("**/api/power", (route) => route.fulfill({ json: { elevated: true, actions: ["restart", "shutdown"], how: { restart: "systemctl reboot", shutdown: "systemctl poweroff" }, busy: null } }));
    await page.route("**/api/files/search?*", (route) => route.fulfill({ json: SEARCH }));
    // The real file's details, with a made-up owner in place of the account that runs the tests.
    await page.route("**/api/files/info?*", async (route) => {
      const res = await fetchReal(route);
      await route.fulfill({ response: res, json: { ...(await res.json()), owner: "anna", group: "anna" } });
    });
    await page.route("**/api/sessions", (route) => route.fulfill({ json: SESSIONS }));
    await page.route("**/api/terminal/commands", (route) => (route.request().method() === "GET" ? route.fulfill({ json: COMMANDS }) : route.fallback()));
    await page.routeWebSocket(/\/ws\/terminal/, (ws) => { ws.send(Buffer.from(TERMINAL)); });
  }
  const shooter = (page, scheme) => async (name, width = 1280, options = {}) => {
    if (THEME[width === 1280 ? name : `${name}-${width}`] !== scheme) return;
    await page.mouse.move(0, 0);
    await page.screenshot({ path: `docs/screenshots/${name}-${scheme}-${width}.png`, ...options });
  };
  const opener = (page) => async (section, ready) => {
    await page.locator(".sa-sidebar, .sa-tabbar").locator(`a[data-section=${section}]:visible`).click();
    await ready();
  };
  const rowOf = (page, name) => page.locator(`.sa-file[data-name="${name}"]`);

  for (const scheme of ["dark", "light"]) {
    test(`section screenshots ${scheme}`, async ({ page, server }) => {
      test.setTimeout(120_000);
      await fakeMachine(page);
      await fakeSections(page);
      await page.emulateMedia({ colorScheme: scheme, reducedMotion: "reduce" });
      const shoot = shooter(page, scheme);
      const open = opener(page);
      await page.setViewportSize({ width: 1280, height: 860 });
      await page.goto(server.base_url + "/");
      await login(page, server);

      // the dashboard's Hardware and Temperatures cards, every reading shown, cropped to them
      const hwRow = page.locator(".sa-hw-row");
      await hwRow.getByText("OptiPlex 7010").waitFor();
      await page.locator(".sa-temps summary").click();
      await page.locator(".sa-temps .sa-temp-row").first().waitFor();
      await hwRow.scrollIntoViewIfNeeded();
      const box = await hwRow.boundingBox();
      await shoot("hardware", 1280, { fullPage: true, clip: { x: box.x - 16, y: box.y + (await page.evaluate(() => window.scrollY)) - 16, width: box.width + 32, height: box.height + 32 } });

      // the Sessions dialog, with this browser and one other
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.getByRole("button", { name: "Sessions" }).click();
      const sessions = page.getByRole("dialog", { name: "Sessions" });
      await sessions.getByText("Safari on iPhone").waitFor();
      await page.waitForTimeout(400);  // the dialog scales in
      await shoot("sessions");
      await page.keyboard.press("Escape");

      await open("files", () => page.getByText("config.yaml").waitFor());
      await shoot("files");
      // search, names and contents
      const search = page.getByRole("searchbox", { name: "Search in this folder" });
      await page.getByLabel("Search contents too").check();
      await search.fill("backup");
      await search.press("Enter");
      await page.locator(".sa-result").nth(SEARCH.results.length - 1).waitFor();
      await shoot("files-search");
      await search.press("Escape");
      await rowOf(page, "config.yaml").waitFor();
      // several ticked, with the actions for all of them
      for (const name of ["config.yaml", "deploy.sh", "notes.md"]) await rowOf(page, name).getByRole("checkbox").check();
      await page.getByRole("toolbar", { name: "Selected items" }).waitFor();
      await shoot("files-select");
      await page.keyboard.press("Escape");
      await page.getByRole("toolbar", { name: "Selected items" }).waitFor({ state: "hidden" });
      // Properties with the permissions editor
      await rowOf(page, "deploy.sh").locator(".sa-file-name").click({ button: "right" });
      await page.locator(".sa-files-menu").getByRole("menuitem", { name: "Properties" }).click();
      const props = page.getByRole("dialog", { name: "deploy.sh" });
      await props.locator(".sa-perm-value").waitFor();
      await props.getByRole("checkbox", { name: "Group can write" }).check();
      await page.waitForTimeout(400);
      await shoot("files-perms");
      await page.keyboard.press("Escape");
      await props.waitFor({ state: "hidden" });

      await page.getByText("config.yaml").click();
      await page.locator("dialog.sa-editor").getByText("keep_days").waitFor();
      await shoot("editor");
      await page.keyboard.press("Escape");

      await open("processes", () => page.getByText("ffmpeg").first().waitFor());
      await shoot("processes");
      await page.getByLabel("Tree").check();
      await page.locator('.sa-proc[data-depth="2"]').first().waitFor();
      await shoot("processes-tree");
      await page.getByLabel("Tree").uncheck();
      await page.getByRole("button", { name: "Details of node, PID 2210" }).click();
      const details = page.getByRole("dialog", { name: "node" });
      await details.getByText("/srv/site/data/sessions.db").waitFor();
      await page.waitForTimeout(400);
      await shoot("process-details");
      await page.keyboard.press("Escape");
      await details.waitFor({ state: "hidden" });
      await page.locator(".sa-proc-views").getByText("Ports", { exact: true }).click();
      await page.getByLabel("Listening only").uncheck();
      await page.locator(".sa-port").nth(PORTS.ports.length - 1).waitFor();
      await shoot("processes-ports");
      await page.locator(".sa-proc-views").getByText("Programs", { exact: true }).click();

      await open("terminal", () => page.locator(".sa-term-host .xterm-rows").getByText("load average").waitFor());
      await shoot("terminal");
      await page.getByRole("button", { name: "Commands" }).click();
      await page.getByRole("menu", { name: "Saved commands" }).getByRole("menuitem", { name: /Disk use/ }).waitFor();
      await shoot("terminal-commands");
      await page.keyboard.press("Escape");

      await open("services", () => page.getByText("Nightly backup to the NAS").waitFor());
      await shoot("services");
      await page.locator(".sa-svc-views").getByText("Scheduled", { exact: true }).click();
      await page.getByText("certbot renew").first().waitFor();
      await shoot("services-scheduled");
      await page.locator(".sa-svc-views").getByText("Services", { exact: true }).click();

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

  // Read-only mode: the banner and the locked change controls, in Files.
  test("read-only screenshot", async ({ page, server }) => {
    const scheme = THEME["read-only"];
    await fakeMachine(page, { read_only: true });
    await fakeSections(page);
    await page.emulateMedia({ colorScheme: scheme, reducedMotion: "reduce" });
    await page.setViewportSize({ width: 1280, height: 860 });
    await page.goto(server.base_url + "/");
    await login(page, server);
    await opener(page)("files", () => page.getByText("config.yaml").waitFor());
    await page.getByRole("note").filter({ hasText: "Read-only mode" }).waitFor();
    await shooter(page, scheme)("read-only");
  });
});
