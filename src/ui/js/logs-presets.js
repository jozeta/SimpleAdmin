// Ready-made searches for the Logs page (docs/superpowers/specs/2026-12-21-logs-design.md, 2a):
// plain queries, one set per log the server reads (its answer's `kind`). Each fills the page's
// controls, so the user sees and can edit what was searched. Every `q` is a regular expression
// the server accepts (tests/py/test_logs.py checks each one with parse_log_query).
//   presetsFor(kind) -> [{label, q}]   kind: journald | file | unified | simpleadmin | null
export const PRESET_LEVELS = "critical,error,warning,info";
export const PRESET_RANGE = "86400";

const LINUX = [
  { label: "Logins", q: String.raw`Accepted (password|publickey|keyboard-interactive)|Failed password|Invalid user|authentication failure|session opened for user|maximum authentication attempts` },
  { label: "sudo and su", q: String.raw`COMMAND=|pam_unix\((sudo|su|su-l):|incorrect password attempts|NOT in sudoers|FAILED su for` },
  { label: "Account changes", q: String.raw`\b(useradd|usermod|userdel|groupadd|groupmod|groupdel|chpasswd|chage)\b|new user: |new group: |delete user |password changed for` },
  { label: "Service failures", q: String.raw`Failed with result|Main process exited|Start request repeated too quickly|dumped core|core-dump|Failed to start` },
  { label: "Kernel and out of memory", q: String.raw`oom-kill|Out of memory|Killed process|segfault|Kernel panic|BUG: |Call Trace|hung_task` },
  { label: "Firewall", q: String.raw`UFW (BLOCK|AUDIT|LIMIT)|IN=\S* OUT=\S*|nft_?[a-z]* ?drop|iptables` },
];

const MACOS = [
  { label: "Logins and screen unlocks", q: String.raw`Accepted (password|publickey|keyboard-interactive)|Failed password|Invalid user|authentication (succeeded|failed)|screen ?(lock|unlock)|unlockScreen|loginwindow.*(login|logout)` },
  { label: "sudo", q: String.raw`COMMAND=|incorrect password attempts|NOT in sudoers|\bsudo\b` },
  { label: "Account changes", q: String.raw`sysadminctl|dscl|\bdseditgroup\b|(creat|delet|modif)(e|ed|ing) (user|record|group)` },
  { label: "Crashes", q: String.raw`ReportCrash|crashed|Crashing|EXC_BAD_ACCESS|EXC_CRASH|Termination Reason` },
  { label: "Memory pressure", q: String.raw`jetsam|memorystatus|memory pressure|low memory|Killing .* for memory` },
  { label: "Firewall", q: String.raw`socketfilterfw|Application Firewall|Stealth Mode|Deny .* (connecting|data)` },
];

const RECORD = [
  { label: "Logins and failed logins", q: String.raw`^(Logged in|Logged out|Login failed|Login refused)` },
  { label: "File changes", q: String.raw`^(Saved|Created (file|folder)|Renamed|Deleted|Moved|Copied|Uploaded) ` },
  { label: "Process, service and terminal actions", q: String.raw`^(Process \d+|Started .* as process|Service |Terminal (opened|closed))` },
  { label: "Refused connections", q: String.raw`^Refused connection` },
  { label: "Account changes", q: String.raw`^User ` },
];

export function presetsFor(kind) {
  if (kind === "simpleadmin") return RECORD;
  if (kind === "unified") return MACOS;
  if (kind === "journald" || kind === "file") return LINUX;
  return [];
}

// Every preset, for the server-side check in the tests.
export const ALL_PRESETS = [...LINUX, ...MACOS, ...RECORD];
