// The Logs section (docs/superpowers/specs/2026-12-21-logs-design.md): search the system log or
// SimpleAdmin's own record, newest first, with levels, a time range and more filters; matches and
// up to five highlight terms are marked; a row opens every field with Copy, Filter to this source
// and Show surrounding entries; the loaded rows export as CSV or JSON.
//   mountLogs(page, {params, os}) -> {destroy()}   os: from /api/system (on Windows the "files" are
//   the other logs of the Event Log); params: the search in the page address
//   (#/logs?q=…&levels=…&last=…), applied before the first search; each new search writes it.
// Log text comes from the computer: it is only ever set as text, and marks are built from text
// nodes and <mark> elements.
import { ApiError, logsApi } from "./api.js";
import { h, icon, printable, state } from "./dom.js";
import { mountOverview } from "./logs-overview.js";
import { PRESET_LEVELS, PRESET_RANGE, presetsFor } from "./logs-presets.js";

const toast = (title, opts) => LadaGlass.toast(title, opts);
let counter = 0;
const uid = (prefix) => `${prefix}-${++counter}`;
// Anyone on the computer can write to the log: control characters are shown and copied written
// out (printable), so selecting or copying an entry can't carry a hidden ESC or Enter into a shell.
const one = (v) => printable(v, { oneLine: true });

export const LEVELS = [
  { id: "critical", word: "Critical", badge: "lg-badge-bad", iconName: "alert" },
  { id: "error", word: "Error", badge: "lg-badge-bad", iconName: "alert" },
  { id: "warning", word: "Warning", badge: "lg-badge-warn", iconName: "alert" },
  { id: "info", word: "Info", badge: "", iconName: "info" },
  { id: "debug", word: "Debug", badge: "", iconName: "code" },
];
const LEVEL = Object.fromEntries(LEVELS.map((l) => [l.id, l]));
const RANGES = [
  { value: "900", label: "Last 15 minutes" },
  { value: "3600", label: "Last hour" },
  { value: "21600", label: "Last 6 hours" },
  { value: "86400", label: "Last 24 hours" },
  { value: "604800", label: "Last 7 days" },
  { value: "custom", label: "Custom…" },
];
const MAX_HIGHLIGHTS = 5;
const FOLLOW_KEEP = 2000;  // entries kept on the page while following
const AROUND_S = 120;
const AROUND_LIMIT = 1000;  // per side
const REGEX_SCAN = 4096;
// The words for source=file: a text file in /var/log, or on Windows another log of the Event Log.
const FILE_WORDS = {
  option: "File in /var/log…", label: "File in /var/log", choose: "Choose a file in /var/log.", pick: "Choose a file…",
  none: "No readable files in /var/log", reading: "Reading the list of files…", failed: "The list of files in /var/log couldn't be read",
  gone: (file) => [`The file in this link, ${file}, isn't in /var/log any more`, "Logs are rotated and renamed: choose a file from the list above."],
};
const WINDOWS_WORDS = {
  option: "One log of the Event Log…", label: "Log", choose: "Choose a log.", pick: "Choose a log…",
  none: "No readable logs", reading: "Reading the list of logs…", failed: "The list of logs couldn't be read",
  gone: (file) => [`The log in this link, ${file}, isn't here, is empty or can't be read`, "Choose a log from the list above."],
};

const pad = (n, w = 2) => String(n).padStart(w, "0");

// "2026-12-21 14:05:09" in local time or UTC; parts are picked out so the clock is always 24-hour.
// A line of a plain log file can have no time (null): that gives "".
export function stamp(t, utc, withDate = true, withMs = false) {
  if (t === null || t === undefined) return "";
  const d = new Date(t * 1000);
  const get = utc
    ? [d.getUTCFullYear(), d.getUTCMonth() + 1, d.getUTCDate(), d.getUTCHours(), d.getUTCMinutes(), d.getUTCSeconds(), d.getUTCMilliseconds()]
    : [d.getFullYear(), d.getMonth() + 1, d.getDate(), d.getHours(), d.getMinutes(), d.getSeconds(), d.getMilliseconds()];
  const [y, mo, da, hh, mi, ss, ms] = get;
  const time = `${pad(hh)}:${pad(mi)}:${pad(ss)}${withMs ? `.${pad(ms, 3)}` : ""}`;
  return withDate ? `${y}-${pad(mo)}-${pad(da)} ${time}` : time;
}

// "YYYY-MM-DD HH:MM" (or with :SS) as Unix seconds, in local time or UTC; null when it doesn't parse.
export function parseStamp(text, utc) {
  const m = /^\s*(\d{4})-(\d{1,2})-(\d{1,2})[ T](\d{1,2}):(\d{2})(?::(\d{2}))?\s*$/.exec(text);
  if (!m) return null;
  const [y, mo, d, hh, mi, ss] = m.slice(1).map((v) => Number(v || 0));
  if (mo < 1 || mo > 12 || d < 1 || d > 31 || hh > 23 || mi > 59 || ss > 59) return null;
  const ms = utc ? Date.UTC(y, mo - 1, d, hh, mi, ss) : new Date(y, mo - 1, d, hh, mi, ss).getTime();
  return Number.isFinite(ms) ? ms / 1000 : null;
}

const escapeRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

// A RegExp that finds what the search finds (text, word or regex mode), or null.
export function searchRegExp(q, mode, matchCase) {
  if (!q) return null;
  const flags = matchCase ? "g" : "gi";
  try {
    if (mode === "regex") return new RegExp(q, flags);
    if (mode === "word") return new RegExp(`\\b${escapeRe(q)}\\b`, flags);
    return new RegExp(escapeRe(q), flags);
  } catch {
    return null;  // Python's syntax and the browser's differ a little: then nothing is marked
  }
}

// Text split into text nodes and <mark>s: each finder is {re, cls, title}; earlier finders win
// where marks would overlap.
export function marked(text, finders) {
  const spans = [];
  for (const f of finders) {
    if (!f.re) continue;
    f.re.lastIndex = 0;
    const subject = f.scan ? text.slice(0, f.scan) : text;
    let m;
    let guard = 0;
    while ((m = f.re.exec(subject)) && guard++ < 1000) {
      if (m[0] === "") {
        f.re.lastIndex += 1;
        continue;
      }
      const a = m.index;
      const b = a + m[0].length;
      if (!spans.some((s) => a < s.b && b > s.a)) spans.push({ a, b, f });
    }
  }
  spans.sort((x, y) => x.a - y.a);
  const frag = document.createDocumentFragment();
  let at = 0;
  for (const s of spans) {
    if (s.a > at) frag.append(document.createTextNode(text.slice(at, s.a)));
    frag.append(h("mark", { class: s.f.cls, text: text.slice(s.a, s.b), attrs: s.f.title ? { title: s.f.title } : {} }));
    at = s.b;
  }
  if (at < text.length) frag.append(document.createTextNode(text.slice(at)));
  return frag;
}

// Every cell quoted (Excel set to split on ";" would otherwise split an unquoted message into
// cells of its own), and one that starts like a formula gets a ' first.
const csvCell = (v) => {
  const s = v === null || v === undefined ? "" : String(v);
  return `"${(/^[\s=+\-@]/.test(s) ? "'" : "") + s.replace(/"/g, '""')}"`;
};

export function toCsv(entries, utc) {
  const head = ["time", "level", "source", "unit", "pid", "user", "message"];  // plain words: no quotes needed
  const rows = entries.map((e) => [stamp(e.time, utc, true, true), e.level, e.source, e.unit, e.pid, e.user, e.message].map(csvCell).join(","));
  return [head.join(","), ...rows].join("\r\n") + "\r\n";
}

function describe(err) {
  return err instanceof ApiError ? err.message : "Something went wrong.";
}

// One id per tab: leaving Logs and coming back, or reloading, keeps it (the new count replaces
// the old one on the server). It is kept in sessionStorage but only reused on a reload: a copied
// tab, or one opened from this one, gets a copy of sessionStorage and must not share the id.
const PAGE_ID = (() => {
  const fresh = Array.from(crypto.getRandomValues(new Uint8Array(8)), (b) => b.toString(16).padStart(2, "0")).join("");
  try {
    const nav = performance.getEntriesByType("navigation")[0];
    const kept = sessionStorage.getItem("sa-logs-view");
    if (nav && nav.type === "reload" && /^[a-f0-9]{16}$/.test(kept || "")) return kept;
    sessionStorage.setItem("sa-logs-view", fresh);
  } catch {
    // no storage: one id per page load
  }
  return fresh;
})();

// The parts of a search that go in the page address, so it can be shared or kept.
const SHARED = ["source", "file", "q", "mode", "case", "levels", "last", "since", "until", "unit", "pid", "user", "exclude"];

export function mountLogs(page, { params, os } = {}) {
  const windows = os === "Windows";
  const words = windows ? WINDOWS_WORDS : FILE_WORDS;
  let destroyed = false;
  let seq = 0;
  let utc = false;
  let result = null;       // the last answer, with entries growing as older ones load
  let asked = null;        // the query that answer is for
  let around = null;       // {entry, saved}: showing the minutes around one entry
  const overlays = new Set();

  // ---- controls
  const searchBox = h("input", { class: "lg-input", attrs: { type: "search", placeholder: "Search messages and sources", "aria-label": "Search the log", autocomplete: "off", spellcheck: "false", maxlength: "300" } });
  const modeId = uid("sa-lmode");
  const modes = h("div", { class: "lg-segmented sa-log-modes", attrs: { role: "radiogroup", "aria-label": "Search as" } },
    [["text", "Text"], ["word", "Word"], ["regex", "Regex"]].flatMap(([value, label], i) => {
      const input = h("input", { attrs: { type: "radio", name: modeId, value, id: `${modeId}-${value}`, ...(i === 0 ? { checked: true } : {}) } });
      return [input, h("label", { class: "sa-log-mode", text: label, attrs: { for: input.id } })];
    }));
  const caseBox = h("input", { class: "lg-check", attrs: { type: "checkbox", id: uid("sa-lcase") } });
  const caseField = h("label", { class: "sa-check sa-log-case", attrs: { for: caseBox.id, title: "Match upper and lower case exactly" } }, [caseBox, h("span", { text: "Match case" })]);
  const sourceId = uid("sa-lsrc");
  const sourceSel = h("select", { class: "lg-select", attrs: { id: sourceId } }, [
    h("option", { text: "System log", attrs: { value: "system" } }),
    h("option", { text: "SimpleAdmin", attrs: { value: "simpleadmin" } }),
    h("option", { text: words.option, attrs: { value: "file" } }),
  ]);
  // One file or log (words): the list is read when first needed.
  const fileId = uid("sa-lfile");
  const fileSel = h("select", { class: "lg-select sa-log-file", attrs: { id: fileId } });
  const filePick = h("div", { class: "sa-log-pick", attrs: { hidden: true } }, [h("label", { class: "lg-sr-only", text: words.label, attrs: { for: fileId } }), fileSel]);
  let filesLoaded = false;
  const sizeText = (n) => (n < 1024 ? `${n} B` : n < 1024 * 1024 ? `${Math.round(n / 1024)} KB` : `${Math.round(n / (1024 * 1024))} MB`);
  // true when the list is there (read now or before), false when it couldn't be read. A second
  // caller while it is being read shares that read.
  let filesLoading = null;
  function loadFiles() {
    if (filesLoaded) return Promise.resolve(true);
    if (!filesLoading) filesLoading = readFiles().finally(() => { filesLoading = null; });
    return filesLoading;
  }
  async function readFiles() {
    fileSel.replaceChildren(h("option", { text: "Reading the list…", attrs: { value: "" } }));
    let list;
    try {
      list = (await logsApi.files()).files;
    } catch (err) {
      fileSel.replaceChildren(h("option", { text: "The list couldn't be read", attrs: { value: "" } }));
      toast(describe(err), { type: "bad" });
      return false;
    }
    filesLoaded = true;
    if (destroyed) return true;
    fileSel.replaceChildren(...(list.length
      ? [h("option", { text: words.pick, attrs: { value: "" } }),
        ...list.map((f) => h("option", { text: `${f.path} (${sizeText(f.size)}${f.gz ? ", compressed" : ""})`, attrs: { value: f.path } }))]
      : [h("option", { text: words.none, attrs: { value: "" } })]));
    return true;
  }
  const rangeId = uid("sa-lrange");
  const rangeSel = h("select", { class: "lg-select", attrs: { id: rangeId } }, RANGES.map((r) => h("option", { text: r.label, attrs: { value: r.value } })));
  if (windows) rangeSel.value = "86400";  // Windows writes few warnings: 15 minutes are often empty
  const fromBox = h("input", { class: "lg-input sa-log-when", attrs: { type: "text", placeholder: "YYYY-MM-DD HH:MM", "aria-label": "From", inputmode: "numeric", autocomplete: "off" } });
  const toBox = h("input", { class: "lg-input sa-log-when", attrs: { type: "text", placeholder: "YYYY-MM-DD HH:MM (empty: now)", "aria-label": "To", inputmode: "numeric", autocomplete: "off" } });
  const custom = h("div", { class: "sa-log-custom", attrs: { hidden: true } }, [
    h("label", { text: "From" }), fromBox, h("label", { text: "To" }), toBox,
  ]);
  const go = h("button", { class: "lg-btn lg-btn-primary", attrs: { type: "submit" } }, [icon("search"), h("span", { text: "Search" })]);
  const followBtn = h("button", { class: "lg-btn", attrs: { type: "button", title: "Show new entries that match as they come" } }, [icon("play"), h("span", { text: "Follow" })]);

  // Ready-made searches: the set follows the log the server reads (its answer's kind).
  const presetId = uid("sa-lpreset");
  const presetSel = h("select", { class: "lg-select", attrs: { id: presetId, disabled: true } }, [h("option", { text: "Ready-made…", attrs: { value: "" } })]);
  let systemKind = null;
  let presetKind;
  function fillPresets() {
    const kind = sourceSel.value === "simpleadmin" ? "simpleadmin" : systemKind;
    if (kind === presetKind) return;
    presetKind = kind;
    const list = presetsFor(kind);
    presetSel.replaceChildren(h("option", { text: "Ready-made…", attrs: { value: "" } }), ...list.map((p, i) => h("option", { text: p.label, attrs: { value: String(i) } })));
    presetSel.disabled = !list.length;
  }
  const levelBoxes = new Map();
  const levelChips = h("fieldset", { class: "sa-log-levels" }, [
    h("legend", { class: "lg-sr-only", text: "Levels" }),
    ...LEVELS.map((l) => {
      const box = h("input", { attrs: { type: "checkbox", id: uid("sa-llev"), value: l.id, ...(["critical", "error", "warning"].includes(l.id) ? { checked: true } : {}) } });
      levelBoxes.set(l.id, box);
      return h("label", { class: `sa-log-chip sa-log-chip-${l.id}`, attrs: { for: box.id } }, [box, icon(l.iconName), h("span", { text: l.word })]);
    }),
  ]);

  const unitBox = h("input", { class: "lg-input", attrs: { type: "text", autocomplete: "off", spellcheck: "false", maxlength: "200", id: uid("sa-lunit") } });
  const pidBox = h("input", { class: "lg-input", attrs: { type: "text", inputmode: "numeric", autocomplete: "off", maxlength: "10", id: uid("sa-lpid") } });
  const userBox = h("input", { class: "lg-input", attrs: { type: "text", autocomplete: "off", spellcheck: "false", maxlength: "64", id: uid("sa-luser") } });
  const excludeBox = h("textarea", { class: "lg-input sa-log-terms", attrs: { rows: "3", spellcheck: "false", id: uid("sa-lexcl"), placeholder: "One term per line" } });
  const highlightBox = h("textarea", { class: "lg-input sa-log-terms", attrs: { rows: "3", spellcheck: "false", id: uid("sa-lhl"), placeholder: "One term per line, up to 5" } });
  const field = (label, input, hint) => h("div", { class: "sa-log-field" }, [
    h("label", { text: label, attrs: { for: input.id } }), input, hint ? h("span", { class: "lg-muted lg-small", text: hint }) : null,
  ].filter(Boolean));
  const more = h("details", { class: "sa-log-more" }, [
    h("summary", { text: "More filters" }),
    h("div", { class: "sa-log-more-grid" }, [
      field("Source name", unitBox, "Exact program or unit, e.g. sshd"),
      field("PID", pidBox),
      field("User", userBox, "Name or number"),
      field("Leave out entries with", excludeBox),
      field("Highlight", highlightBox, "Marks without filtering"),
    ]),
  ]);

  const form = h("form", { class: "sa-log-form", attrs: { role: "search", "aria-label": "Log search" } }, [
    h("div", { class: "sa-log-row" }, [
      h("div", { class: "lg-search sa-log-search" }, [h("span", { class: "lg-icon sa-i sa-i-search", attrs: { "aria-hidden": "true" } }), searchBox]),
      modes,
      caseField,
    ]),
    h("div", { class: "sa-log-row" }, [
      h("div", { class: "sa-log-pick" }, [h("label", { text: "Source", attrs: { for: sourceId } }), sourceSel]),
      filePick,
      h("div", { class: "sa-log-pick" }, [h("label", { text: "Time", attrs: { for: rangeId } }), rangeSel]),
      h("div", { class: "sa-log-pick" }, [h("label", { class: "lg-sr-only", text: "Ready-made search", attrs: { for: presetId } }), presetSel]),
      custom,
      go,
      followBtn,
    ]),
    levelChips,
    more,
  ]);

  const utcBox = h("input", { class: "lg-check", attrs: { type: "checkbox", id: uid("sa-lutc") } });
  const utcField = h("label", { class: "sa-check", attrs: { for: utcBox.id } }, [utcBox, h("span", { text: "UTC" })]);
  const csvBtn = h("button", { class: "lg-btn", attrs: { type: "button", disabled: true } }, [icon("download"), h("span", { text: "CSV" })]);
  const linkBtn = h("button", { class: "lg-btn", attrs: { type: "button", title: "Copy a link to this search" } }, [icon("link"), h("span", { text: "Copy link" })]);
  const jsonBtn = h("button", { class: "lg-btn", attrs: { type: "button", disabled: true } }, [icon("download"), h("span", { text: "JSON" })]);
  const summary = h("p", { class: "sa-log-summary lg-small", attrs: { "aria-live": "polite" } });
  const key = h("p", { class: "sa-log-key lg-small", attrs: { hidden: true } });
  const notes = h("div", { class: "sa-log-notes" });
  const aroundBar = h("div", { class: "lg-alert lg-alert-info sa-log-around", attrs: { hidden: true } });
  const followText = h("p", { class: "sa-log-follow-text" });
  const pauseBtn = h("button", { class: "lg-btn", attrs: { type: "button" } }, [icon("pause"), h("span", { text: "Pause" })]);
  const stopBtn = h("button", { class: "lg-btn", attrs: { type: "button" } }, [icon("x"), h("span", { text: "Stop" })]);
  const followBar = h("div", { class: "lg-alert lg-alert-info sa-log-follow", attrs: { hidden: true, role: "status" } }, [
    icon("activity"), followText, h("div", { class: "sa-log-follow-tools" }, [pauseBtn, stopBtn]),
  ]);
  const listHost = h("div", { class: "sa-log-host" });
  const olderBtn = h("button", { class: "lg-btn sa-log-older", attrs: { type: "button", hidden: true } }, [h("span", { text: "Load older" })]);

  // Counts over the whole range: a column zooms in, a source filters (logs-overview.js).
  const overview = mountOverview({
    fmt: (t, withDate) => stamp(t, utc, withDate),
    onZoom: (since, until) => {
      const { q, problem } = fromControls();
      if (problem) {
        toast(problem, { type: "bad" });
        return;
      }
      rangeSel.value = "custom";
      custom.hidden = false;
      pin(since, until);  // kept exactly, so the next search keeps this range
      delete q.last;
      newSearch({ ...q, since: String(since), until: String(until) });
    },
    onSource: (name) => {
      unitBox.value = name;
      more.open = true;
      submit();
    },
  });
  let summarySeq = 0;
  // The server stops an older count with the same id (this page's, never another tab's).
  const view = PAGE_ID;

  async function count(q) {
    const mine = ++summarySeq;
    overview.loading();
    try {
      const answer = await logsApi.summary({ ...q, view });
      if (!destroyed && mine === summarySeq) overview.show(answer);
    } catch (err) {
      if (!destroyed && mine === summarySeq) overview.fail(describe(err));
    }
  }

  // A new search (not Load older, not the entries around one): the list and the counts.
  function newSearch(q) {
    stopFollow();
    linked = null;
    writeAddress(q);
    around = null;
    aroundBar.hidden = true;
    overview.reveal();
    showKey();
    search(q);
    count(q);
  }

  page.classList.add("sa-log-page");
  page.append(
    h("header", { class: "sa-page-head" }, [h("h1", { class: "sa-page-title", text: "Logs" })]),
    h("section", { class: "lg-card sa-log-card" }, [form]),
    notes,
    aroundBar,
    followBar,
    overview.el,
    h("div", { class: "sa-log-bar" }, [summary, h("div", { class: "sa-log-bar-tools" }, [utcField, linkBtn, csvBtn, jsonBtn])]),
    key,
    listHost,
    olderBtn,
  );

  // ---- reading the controls
  const mode = () => (form.querySelector(`input[name="${modeId}"]:checked`) || { value: "text" }).value;
  const lines = (box) => box.value.split("\n").map((t) => t.trim()).filter(Boolean);
  const levels = () => LEVELS.filter((l) => levelBoxes.get(l.id).checked).map((l) => l.id);

  // An exact range (from a link or a zoom) is kept as numbers while the boxes show it unchanged:
  // the boxes hold whole seconds in local time, which can't say every moment exactly.
  let pinned = null;
  function pin(since, until) {
    fromBox.value = stamp(since, utc);
    toBox.value = until === null ? "" : stamp(until, utc);
    pinned = { since, until, from: fromBox.value, to: toBox.value };
  }

  // The query for the controls, or a message saying what is wrong with them.
  function fromControls() {
    const lv = levels();
    if (!lv.length) return { problem: "Choose at least one level." };
    const pid = pidBox.value.trim();
    if (pid && !/^[1-9]\d*$/.test(pid)) return { problem: "PID must be a whole number." };
    const excl = lines(excludeBox);
    if (excl.length > 10) return { problem: "Leave out at most 10 terms." };
    if (sourceSel.value === "file" && !fileSel.value) return { problem: words.choose };
    const q = {
      source: sourceSel.value, file: sourceSel.value === "file" ? fileSel.value : "", levels: lv.join(","), q: searchBox.value.trim(), mode: mode(),
      case: caseBox.checked ? "1" : "", exclude: excl.join("\n"), unit: unitBox.value.trim(),
      pid, user: userBox.value.trim(),
    };
    if (rangeSel.value === "custom" && pinned && fromBox.value === pinned.from && toBox.value === pinned.to) {
      const until = pinned.until === null ? Date.now() / 1000 : pinned.until;
      if (pinned.since > until) return { problem: "From must be before To." };
      Object.assign(q, { since: String(pinned.since), until: String(until) });
    } else if (rangeSel.value === "custom") {
      const since = parseStamp(fromBox.value, utc);
      if (since === null) return { problem: "Type From as YYYY-MM-DD HH:MM (24-hour)." };
      const until = toBox.value.trim() ? parseStamp(toBox.value, utc) : Date.now() / 1000;
      if (until === null) return { problem: "Type To as YYYY-MM-DD HH:MM (24-hour), or leave it empty for now." };
      if (since > until) return { problem: "From must be before To." };
      Object.assign(q, { since: String(since), until: String(until) });
    } else {
      q.last = rangeSel.value;  // "now" is the server's clock, which this device's may not match
    }
    return { q };
  }

  function finders(q) {
    const list = [];
    // A regular expression looks at the first 4 KB of each message, as the server's does.
    if (q && q.q) list.push({ re: searchRegExp(q.q, q.mode, q.case === "1"), cls: "sa-log-hit", title: "", scan: q.mode === "regex" ? REGEX_SCAN : 0 });
    lines(highlightBox).slice(0, MAX_HIGHLIGHTS).forEach((term, i) => {
      list.push({ re: searchRegExp(term, "text", false), cls: `sa-log-hl sa-log-hl-${i + 1}`, title: `Highlight ${i + 1}: ${term}` });
    });
    return list;
  }

  function showKey() {
    const terms = lines(highlightBox).slice(0, MAX_HIGHLIGHTS);
    key.hidden = !terms.length;
    key.replaceChildren(...(terms.length ? [h("span", { class: "lg-muted", text: "Highlighted: " }),
      ...terms.map((t, i) => h("mark", { class: `sa-log-hl sa-log-hl-${i + 1}`, text: `${i + 1} ${t}` }))] : []));
  }

  // ---- searching
  async function search(q, { append = false } = {}) {
    if (!append) stopFollow();
    const mine = ++seq;
    go.setAttribute("aria-busy", "true");
    olderBtn.disabled = true;
    if (!append) {
      olderBtn.hidden = true;
      listHost.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "loading", title: "Reading the log…", text: "Big logs can take up to 20 seconds." })]));
      summary.textContent = "";
    }
    let answer;
    try {
      answer = q.around ? await aroundPage(q.around) : await logsApi.search(q);
    } catch (err) {
      if (destroyed || mine !== seq) return;
      go.removeAttribute("aria-busy");
      olderBtn.disabled = false;
      if (append) {
        toast(describe(err), { type: "bad" });
      } else {
        result = null;
        render();
        listHost.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "error", title: "The log couldn't be read", text: describe(err) })]));
      }
      return;
    }
    if (destroyed || mine !== seq) return;
    go.removeAttribute("aria-busy");
    olderBtn.disabled = false;
    if (append && result) {
      result = { ...answer, entries: result.entries.concat(answer.entries) };
    } else {
      result = answer;
      asked = q;
      if (answer.source === "system") {
        systemKind = answer.kind || null;
        fillPresets();
      }
      // A "last …" search continues (Load older) in the range the server used.
      if (q.last !== undefined && typeof answer.since === "number") {
        asked = { ...q, since: String(answer.since), until: String(answer.until) };
        delete asked.last;
      }
    }
    render();
  }

  function submit() {
    if (sourceSel.value === "file" && !filesLoaded) {
      // The list isn't there (still being read, or it failed): Search reads it (again).
      if (linked) {
        openLinkedFile();
        return;
      }
      loadFiles().then((ok) => {
        if (!destroyed && ok && sourceSel.value === "file" && !fileSel.value) toast(words.choose, { type: "ok" });
      });
      return;
    }
    const { q, problem } = fromControls();
    if (problem) {
      toast(problem, { type: "bad" });
      return;
    }
    newSearch(q);
  }
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    submit();
  });
  rangeSel.addEventListener("change", () => {
    custom.hidden = rangeSel.value !== "custom";
    if (rangeSel.value === "custom" && !fromBox.value) {
      fromBox.value = stamp(Date.now() / 1000 - 3600, utc).slice(0, 16);
      fromBox.focus();
    }
  });
  sourceSel.addEventListener("change", () => {
    linked = null;  // a link's file is for the link's own first search only
    // SimpleAdmin's record is mostly info lines: show every level there by default.
    if (sourceSel.value === "simpleadmin") for (const box of levelBoxes.values()) box.checked = box.value !== "debug";
    fillPresets();
    filePick.hidden = sourceSel.value !== "file";
    if (sourceSel.value === "file") {
      if (windows) {
        // Most of these logs hold a few info entries a day: look a week back, and show them.
        for (const box of levelBoxes.values()) box.checked = box.value !== "debug";
        if (rangeSel.value !== "custom") rangeSel.value = "604800";
        loadFiles().then((ok) => {
          if (destroyed || !ok || linked || sourceSel.value !== "file" || fileSel.value) return;
          const first = [...fileSel.options].find((o) => o.value);
          if (!first) return;
          fileSel.value = first.value;
          submit();
        });
      } else {
        loadFiles();
      }
      if (!fileSel.value) return;  // searched once a file is chosen
    }
    submit();
  });
  fileSel.addEventListener("change", () => {
    if (fileSel.value) submit();
  });
  presetSel.addEventListener("change", () => {
    const preset = presetsFor(presetKind)[Number(presetSel.value)];
    presetSel.value = "";
    if (!preset) return;
    searchBox.value = preset.q;
    const regex = form.querySelector(`input[name="${modeId}"][value="regex"]`);
    if (regex) regex.checked = true;
    caseBox.checked = false;
    const wanted = PRESET_LEVELS.split(",");
    for (const [id, box] of levelBoxes) box.checked = wanted.includes(id);
    rangeSel.value = PRESET_RANGE;
    custom.hidden = true;
    submit();
  });
  olderBtn.addEventListener("click", () => {
    if (!result || !result.next || !asked) return;
    const next = { ...asked, until: String(result.next.until), skip: String(result.next.skip) };
    if (result.next.before !== undefined) next.before = String(result.next.before);  // a file: by position
    search(next, { append: true });
  });
  utcBox.addEventListener("change", () => {
    utc = utcBox.checked;
    overview.redraw();
    render();
  });
  highlightBox.addEventListener("change", () => {
    if (shared) writeAddress(shared);
    showKey();
    render();
  });
  csvBtn.addEventListener("click", () => download("csv"));
  jsonBtn.addEventListener("click", () => download("json"));

  // ---- following new entries (WS /ws/logs)
  // New entries go on top, the newest FOLLOW_KEEP kept; Pause holds new ones back (counted) until
  // Resume. Searching, or leaving the page, stops it. It isn't activity for the idle timeout.
  let following = null;  // {socket, paused, held, dropped, started}

  function startFollow() {
    const { q, problem } = fromControls();
    if (problem) {
      toast(problem, { type: "bad" });
      return;
    }
    stopFollow();
    seq += 1;         // a search still running is dropped
    summarySeq += 1;  // and so is its count
    linked = null;
    around = null;
    aroundBar.hidden = true;
    overview.hide();
    go.removeAttribute("aria-busy");
    const ask = { ...q };
    for (const k of ["since", "until", "last"]) delete ask[k];
    asked = ask;
    // from: when the server has started following (its "start"); entries before it aren't followed
    result = { entries: [], notes: [], source: q.source, kind: null, followed: { from: null, to: null } };
    following = { socket: null, paused: false, held: [], dropped: 0, started: false };
    const mine = following;
    mine.socket = logsApi.follow(ask, (frame) => onFollow(mine, frame), (event) => {
      if (following !== mine) return;
      stopFollow(mine.error || (event.code === 1008 ? "Following stopped: you were logged out." : "Following stopped: the connection to SimpleAdmin closed."));
    });
    followBtn.hidden = true;
    followBar.hidden = false;
    setPaused(false);
    render();
  }

  function onFollow(mine, frame) {
    if (following !== mine) return;
    if (frame.type === "start") {
      mine.started = true;
      result.followed.from = Date.now() / 1000;
      result.notes = Array.isArray(frame.notes) ? frame.notes : [];
      if (frame.source === "system") {
        systemKind = frame.kind || null;
        fillPresets();
      }
      render();
    } else if (frame.type === "entries" && Array.isArray(frame.entries)) {
      mine.dropped += Number(frame.dropped) || 0;
      if (mine.paused) {
        // held back up to what the page would show; older ones count as left out
        mine.held.push(...frame.entries);
        if (mine.held.length > FOLLOW_KEEP) mine.dropped += mine.held.splice(0, mine.held.length - FOLLOW_KEEP).length;
      }
      else addFollowed(frame.entries);
      showFollow();
    } else if (frame.type === "error") {
      mine.error = typeof frame.message === "string" ? frame.message : "Following stopped.";
    }
  }

  // entries: oldest first, as the server sends them.
  function addFollowed(entries) {
    if (!entries.length || !result) return;
    const newest = entries.slice(-FOLLOW_KEEP).reverse();
    const hadRows = result.entries.length > 0;
    result.entries = newest.concat(result.entries).slice(0, FOLLOW_KEEP);
    const list = listHost.querySelector("ol.sa-log-list");
    if (!hadRows || !list) {
      render();
      return;
    }
    const find = finders(asked);
    const frag = document.createDocumentFragment();
    for (const e of newest) frag.append(row(e, false, find));
    list.prepend(frag);
    while (list.children.length > FOLLOW_KEEP) list.lastElementChild.remove();
    csvBtn.disabled = jsonBtn.disabled = false;
    showFollow();
  }

  function setPaused(paused) {
    if (!following) return;
    following.paused = paused;
    pauseBtn.replaceChildren(icon(paused ? "play" : "pause"), h("span", { text: paused ? "Resume" : "Pause" }));
    if (!paused && following.held.length) {
      const held = following.held;
      following.held = [];
      addFollowed(held);
    }
    showFollow();
  }

  function showFollow() {
    if (!following || !result) return;
    const shown = result.entries.length;
    const parts = [following.paused
      ? `Paused · ${following.held.length === 1 ? "1 new entry" : `${following.held.length} new entries`} waiting`
      : following.started ? `Following new entries since ${stamp(result.followed.from, utc)}` : "Starting to follow…"];
    if (following.dropped) parts.push(`${following.dropped} left out: more came than the page can show`);
    followText.textContent = parts.join(" · ");
    summary.textContent = `${shown === 1 ? "1 entry" : `${shown} entries`}, newest first${shown >= FOLLOW_KEEP ? ` (the newest ${FOLLOW_KEEP} kept)` : ""}`;
  }

  // Ends following (if on); with a message, says why it ended.
  function stopFollow(why) {
    const was = following;
    if (!was) return;
    following = null;
    was.socket.close();
    if (was.held.length) {
      // what came while paused isn't lost
      const held = was.held;
      was.held = [];
      const kept = result;
      if (kept) {
        kept.entries = held.slice(-FOLLOW_KEEP).reverse().concat(kept.entries).slice(0, FOLLOW_KEEP);
      }
    }
    if (result && result.followed) {
      result.followed.to = Date.now() / 1000;
      if (result.followed.from === null) result.followed.from = result.followed.to;  // never started
    }
    followBar.hidden = true;
    followBtn.hidden = false;
    if (why) toast(why, { type: "bad" });
    if (!destroyed && result && result.followed) render();
  }

  followBtn.addEventListener("click", startFollow);
  pauseBtn.addEventListener("click", () => setPaused(!(following && following.paused)));
  stopBtn.addEventListener("click", () => stopFollow());

  // ---- showing
  function render() {
    const entries = result ? result.entries : [];
    csvBtn.disabled = jsonBtn.disabled = !entries.length;
    olderBtn.hidden = !(result && result.more && result.next);
    olderBtn.firstChild.textContent = result && result.partial ? "Search further back" : "Load older";
    notes.replaceChildren(...(result ? result.notes : []).map((n) => h("div", { class: "lg-alert lg-alert-warn sa-log-note", attrs: { role: "note" } }, [icon("lock"), h("p", { text: n })])));
    if (!result) return;
    if (result.followed) {
      renderFollowed(entries);
      return;
    }
    const parts = [entries.length === 1 ? "1 entry" : `${entries.length} entries`, "newest first"];
    const reached = typeof result.reached === "number" ? result.reached : result.next && result.next.until;
    if (result.partial && result.next) parts.push(`Searched back to ${stamp(reached, utc)} in about 20 seconds`);
    else if (result.partial) parts.push("The search couldn't get further back in about 20 seconds: narrow the time range or the search");
    else if (result.partial) parts.push("reading stopped after 20 seconds: narrow the search or the time range to see more");
    else if (result.more) parts.push("older entries match too");
    summary.textContent = parts.join(" · ");
    if (!entries.length) {
      listHost.replaceChildren(h("section", { class: "lg-card" }, [state(result.kind === null
        ? { kind: "empty", iconName: "file", title: "No system log here", text: "SimpleAdmin found no log it can read on this computer." }
        : result.partial
          ? { kind: "empty", iconName: "search", title: "Nothing found in the part read so far", text: "Search further back to go on, or narrow the time range." }
          : { kind: "empty", iconName: "search", title: "Nothing matches", text: "Try a longer time range, more levels or a shorter search." })]));
      return;
    }
    const span = asked ? Number(asked.until) - Number(asked.since) : 0;
    const withDate = span > 86400 || !sameDay(entries, utc);
    const find = finders(asked);
    const list = h("ol", { class: "sa-log-list", attrs: { "aria-label": "Log entries" } }, entries.map((e) => row(e, withDate, find)));
    listHost.replaceChildren(h("section", { class: "lg-card sa-log-results" }, [list]));
    const focus = around && list.querySelector(".sa-log-focus");
    if (focus) focus.scrollIntoView({ block: "center" });
  }

  function renderFollowed(entries) {
    if (following) {
      showFollow();
    } else {
      const { from, to } = result.followed;
      summary.textContent = `${entries.length === 1 ? "1 entry" : `${entries.length} entries`}, newest first · followed ${stamp(from, utc)}–${stamp(to, utc)}`;
    }
    if (!entries.length) {
      listHost.replaceChildren(h("section", { class: "lg-card" }, [state(following && !following.started
        ? { kind: "loading", title: "Starting to follow…" }
        : following
        ? { kind: "empty", iconName: "activity", title: "Waiting for new entries", text: "New entries that match appear here as they come, newest on top." }
        : { kind: "empty", iconName: "search", title: "No new entries came", text: "Nothing matching was written while following. Search to see older entries." })]));
      return;
    }
    const find = finders(asked);
    const list = h("ol", { class: "sa-log-list", attrs: { "aria-label": "Log entries" } }, entries.map((e) => row(e, !sameDay(entries, utc), find)));
    listHost.replaceChildren(h("section", { class: "lg-card sa-log-results" }, [list]));
  }

  function sameDay(entries, inUtc) {
    const timed = entries.filter((e) => e.time !== null);
    if (!timed.length) return true;
    const first = stamp(timed[0].time, inUtc).slice(0, 10);
    return timed.every((e) => stamp(e.time, inUtc).slice(0, 10) === first);
  }

  function row(e, withDate, find) {
    const lv = LEVEL[e.level] || LEVEL.info;
    const open = h("button", { class: "sa-log-open", attrs: { type: "button", "aria-label": e.time === null ? `Details of the ${lv.word.toLowerCase()} line without a time` : `Details of the ${lv.word.toLowerCase()} entry at ${stamp(e.time, utc)}` } });
    const item = h("li", { class: `sa-log-entry sa-log-${lv.id}${around && around.entry.id === e.id && around.entry.time === e.time ? " sa-log-focus" : ""}` }, [
      e.time === null
        ? h("span", { class: "sa-log-time sa-log-notime", text: "—", attrs: { title: "No time in this line" } })
        : h("span", { class: "sa-log-time", text: stamp(e.time, utc, withDate) }),
      h("span", { class: `lg-badge sa-log-level ${lv.badge}` }, [icon(lv.iconName), h("span", { text: lv.word })]),
      h("span", { class: "sa-log-src", text: e.source ? one(e.source) : "—" }),
      h("span", { class: "sa-log-msg" }, [marked(one(e.message.split("\n")[0]), find)]),
      open,
    ]);
    open.addEventListener("click", () => details(e, open));
    return item;
  }

  function download(kind) {
    const entries = result ? result.entries : [];
    if (!entries.length) return;
    const blob = kind === "csv"
      ? new Blob([toCsv(entries, utc)], { type: "text/csv" })
      : new Blob([JSON.stringify(entries, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = h("a", { attrs: { href: url, download: `simpleadmin-log-${stamp(Date.now() / 1000, utc).replace(/[: ]/g, "-")}.${kind}` } });
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10_000);
    toast(`Exported the ${entries.length} loaded ${entries.length === 1 ? "entry" : "entries"}`, { type: "ok" });
  }

  // ---- one entry
  function asText(e) {
    const lv = LEVEL[e.level] || LEVEL.info;
    // Only the message keeps its line breaks.
    const head = [stamp(e.time, utc, true, true) + (utc ? " UTC" : ""), lv.word, one(e.source || ""), e.pid ? `[${e.pid}]` : ""].filter(Boolean).join(" ");
    const extra = Object.entries(e.fields || {}).map(([k, v]) => `${one(k)}=${one(v)}`);
    return [head, printable(e.message), ...(e.unit ? [`unit=${one(e.unit)}`] : []), ...(e.user ? [`user=${one(e.user)}`] : []), ...extra].join("\n");
  }

  function details(e, trigger) {
    const id = uid("sa-ldet");
    const lv = LEVEL[e.level] || LEVEL.info;
    const closeBtn = h("button", { class: "lg-btn lg-btn-icon sa-modal-x", attrs: { type: "button", "aria-label": "Close", title: "Close" } }, [icon("x")]);
    const copyBtn = h("button", { class: "lg-btn", attrs: { type: "button" } }, [icon("copy"), h("span", { text: "Copy" })]);
    const sourceBtn = h("button", { class: "lg-btn", attrs: { type: "button", ...(e.source ? {} : { hidden: true }) } }, [icon("search"), h("span", { text: "Filter to this source" })]);
    // A text file is already shown in its own order: no surrounding entries there.
    const inFile = (!windows && asked && asked.source === "file") || e.time === null;
    const aroundBtn = h("button", { class: "lg-btn lg-btn-primary", attrs: { type: "button", ...(inFile ? { hidden: true } : {}) } }, [icon("clock"), h("span", { text: "Show surrounding entries" })]);
    const facts = [
      ["Time", e.time === null ? "No time in this line" : `${stamp(e.time, false, true, true)} local · ${stamp(e.time, true, true, true)} UTC`],
      ["Level", lv.word],
      ["Source", e.source],
      [windows ? "Log" : "Unit", e.unit],
      ["PID", e.pid ? String(e.pid) : null],
      ["User", e.user],
      ...Object.entries(e.fields || {}),
    ].filter(([, v]) => v !== null && v !== undefined && v !== "");
    const dialog = h("dialog", { class: "lg-modal sa-proc-modal sa-proc-details sa-log-details", attrs: { "aria-labelledby": id } }, [
      h("header", { class: "sa-modal-head" }, [
        h("div", { class: "sa-modal-heading" }, [
          h("h2", { class: "lg-modal-title", text: e.time === null ? `${one(e.source) || "Line"} without a time` : `${one(e.source) || "Entry"} at ${stamp(e.time, utc, false)}`, attrs: { id } }),
          h("p", { class: "sa-proc-sub" }, [h("span", { class: `lg-badge ${lv.badge}` }, [icon(lv.iconName), h("span", { text: lv.word })])]),
        ]),
        closeBtn,
      ]),
      h("div", { class: "lg-modal-body sa-modal-body" }, [
        h("pre", { class: "sa-log-full" }, [marked(printable(e.message), finders(asked))]),
        h("dl", { class: "sa-props sa-proc-facts sa-log-facts" }, facts.flatMap(([k, v]) => [h("dt", { text: one(k) }), h("dd", { text: one(v) })])),
      ]),
      h("div", { class: "lg-modal-actions sa-log-actions" }, [copyBtn, sourceBtn, aroundBtn]),
    ]);
    const close = () => LadaGlass.overlay.close(dialog, "");
    closeBtn.addEventListener("click", close);
    copyBtn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(asText(e));
        toast("Copied the entry", { type: "ok" });
      } catch {
        toast("The browser didn't allow copying. Select the text and copy it instead.", { type: "bad" });
      }
    });
    sourceBtn.addEventListener("click", () => {
      close();
      unitBox.value = e.source;
      more.open = true;
      submit();
    });
    aroundBtn.addEventListener("click", () => {
      close();
      showAround(e);
    });
    document.body.append(dialog);
    overlays.add(dialog);
    LadaGlass.overlay.open(dialog, {
      trigger: trigger || document.activeElement, modal: true,
      onClose: () => {
        overlays.delete(dialog);
        dialog.remove();
      },
    });
    closeBtn.focus();
  }

  function showAround(e) {
    const saved = around ? around.saved : { result, asked };
    around = { entry: e, saved };
    overview.hide();  // its counts are for the search, not these minutes
    const back = h("button", { class: "lg-btn", attrs: { type: "button" } }, [h("span", { text: "Back to results" })]);
    back.addEventListener("click", () => {
      const s = around.saved;
      around = null;
      aroundBar.hidden = true;
      seq += 1;  // a search still running for the surrounding entries is dropped
      go.removeAttribute("aria-busy");
      result = s.result;
      asked = s.asked;
      overview.reveal();
      render();
    });
    aroundBar.replaceChildren(
      icon("clock"),
      h("p", { text: `Every entry from 2 minutes before to up to 2 minutes after ${stamp(e.time, utc)}, with no search or filters. The entry you chose is marked.` }),
      back,
    );
    aroundBar.hidden = false;
    const { source, file } = (asked && asked.around) || asked || {};
    search({ around: { entry: e, source: source || "system", file: file || "" } });
    back.focus();
  }

  // The entries after and before e, asked apart: newest first, one ask over the whole span could
  // fill up with later entries on a busy log and never reach e. The after side narrows until all
  // of it fits.
  async function aroundPage({ entry: e, source, file }) {
    const base = { source, ...(file ? { file } : {}), levels: LEVELS.map((l) => l.id).join(","), limit: String(AROUND_LIMIT) };
    let span = AROUND_S;
    let after = await logsApi.search({ ...base, since: String(e.time), until: String(e.time + span) });
    while (after.more && span > 2) {
      span = Math.floor(span / 4);
      after = await logsApi.search({ ...base, since: String(e.time), until: String(e.time + span) });
    }
    const before = await logsApi.search({ ...base, since: String(e.time - AROUND_S), until: String(e.time) });
    const seen = new Set();
    const entries = after.entries.concat(before.entries).filter((x) => {
      const k = `${x.id}@${x.time}`;
      if (seen.has(k)) return false;
      seen.add(k);
      return true;
    });
    return {
      ...before, entries, more: false, next: null,
      partial: after.partial || before.partial, partial_reason: after.partial_reason || before.partial_reason,
      notes: [...new Set([...(after.notes || []), ...(before.notes || [])])],
    };
  }

  // ---- the search in the page address
  // Each value is checked as the controls would allow it: anything else is left out.
  function applyParams(p) {
    if (!p || ![...p.keys()].length) return "";
    const get = (k) => (p.get(k) || "").slice(0, 2000);
    if ([...sourceSel.options].some((o) => o.value === get("source"))) sourceSel.value = get("source");
    if (sourceSel.value === "simpleadmin") for (const box of levelBoxes.values()) box.checked = box.value !== "debug";
    fillPresets();
    searchBox.value = get("q").slice(0, 300);
    const radio = form.querySelector(`input[name="${modeId}"][value="${["text", "word", "regex"].includes(get("mode")) ? get("mode") : "text"}"]`);
    if (radio) radio.checked = true;
    caseBox.checked = get("case") === "1";
    const wanted = get("levels").split(",").filter((l) => LEVEL[l]);
    if (wanted.length) for (const [id, box] of levelBoxes) box.checked = wanted.includes(id);
    if (RANGES.some((r) => r.value === get("last") && r.value !== "custom")) rangeSel.value = get("last");
    const since = Number(get("since"));
    const until = Number(get("until"));
    if (get("since") && Number.isFinite(since) && !get("last")) {
      rangeSel.value = "custom";
      custom.hidden = false;
      pin(since, get("until") && Number.isFinite(until) ? until : null);
    }
    unitBox.value = get("unit").slice(0, 200);
    if (/^[1-9]\d{0,9}$/.test(get("pid"))) pidBox.value = get("pid");
    userBox.value = get("user").slice(0, 64);
    excludeBox.value = get("exclude");
    highlightBox.value = get("hl");
    if (unitBox.value || pidBox.value || userBox.value || excludeBox.value || highlightBox.value) more.open = true;
    if (sourceSel.value === "file") {
      filePick.hidden = false;
      linked = { file: get("file"), regex: get("mode") === "regex" };
      openLinkedFile();
      return "waiting";
    }
    return get("mode") === "regex" ? "regex" : "";
  }

  // A link names a file: once the list is read, choose it and search (a regex link waits).
  // Kept in `linked` until that happens, so Search after a failed read tries again.
  let linked = null;
  function openLinkedFile() {
    const card = (s) => listHost.replaceChildren(h("section", { class: "lg-card" }, [state(s)]));
    card({ kind: "loading", title: words.reading });
    const before = seq;
    loadFiles().then((ok) => {
      // The person may have moved on (another source, a search) while the list was read.
      if (destroyed || seq !== before || sourceSel.value !== "file" || !linked) return;
      if (!ok) {
        card({ kind: "error", title: words.failed, text: "Try again with Search, or choose another source." });
        return;
      }
      const { file, regex } = linked;
      linked = null;
      if ([...fileSel.options].some((o) => o.value === file && o.value)) fileSel.value = file;
      if (!fileSel.value) {
        const [title, text] = words.gone(file || "(none)");
        card({ kind: "empty", iconName: "file", title, text });
      } else if (regex) {
        card({ kind: "empty", iconName: "search", title: "This link searches with a regular expression", text: "Check the search above, then press Search to run it." });
      } else {
        submit();
      }
    });
  }

  // The address for the search just asked: replaceState, so it adds no history step and doesn't
  // start the page again.
  let shared = null;  // the query as asked ("last" kept relative), for a later highlight change
  function writeAddress(q) {
    shared = q;
    const p = new URLSearchParams();
    for (const k of SHARED) if (q[k] !== undefined && q[k] !== null && q[k] !== "") p.set(k, String(q[k]));
    const hl = lines(highlightBox).slice(0, MAX_HIGHLIGHTS).join("\n");
    if (hl) p.set("hl", hl);
    if (p.get("source") === "system") p.delete("source");
    history.replaceState(null, "", `#/logs?${p}`);
  }

  linkBtn.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(location.href);
      toast("Copied the link to this search", { type: "ok" });
    } catch {
      toast("The browser didn't allow copying. Copy the address from the address bar instead.", { type: "bad" });
    }
  });

  const waiting = applyParams(params);
  showKey();
  if (waiting === "regex") {
    // A link can't start a regular-expression search by itself: it could be a heavy one.
    listHost.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "empty", iconName: "search", title: "This link searches with a regular expression", text: "Check the search above, then press Search to run it." })]));
  } else if (waiting !== "waiting") {
    submit();
  }
  return {
    destroy() {
      destroyed = true;
      stopFollow();
      overview.destroy();
      for (const d of overlays) d.remove();
      overlays.clear();
    },
  };
}
