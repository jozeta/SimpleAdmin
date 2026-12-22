// Updates: the updates waiting from each package tool on this computer (GET /api/updates). A
// check runs on the server in the background; the page asks for one when there has been none
// and looks again every few seconds while it runs. Updates are installed per tool, all or a
// selection, behind a confirmation, as one job on the server that keeps going if the page
// closes; its output is followed here. Every value from the server is rendered with
// textContent.
//   mountUpdates(page, {os}) -> {destroy()}   os: from /api/system; on Windows the page also shows
//   what Windows Update has done (GET /api/updates/history) and the installed apps (…/apps)
import { ApiError, updatesApi } from "./api.js";
import { h, icon, state, bytes } from "./dom.js";
import { createGuards } from "./rights.js";

const POLL_MS = 3000;
const JOB_POLL_MS = 1000;
const JOB_LINES = 5000;  // the newest lines shown, as many as the server keeps
const BUSY_INSTALLING = "Updates are being installed: wait for them to finish.";
const BUSY_CHECKING = "A check for updates is running: wait for it to finish.";
let counter = 0;
const uid = (prefix) => `${prefix}-${++counter}`;
const SHOW_FIRST = 25;  // a long list (Homebrew) shows this many until "Show all"

// 24-hour clock whatever the locale.
const timeFmt = new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit", hourCycle: "h23" });

function describe(err) {
  return err instanceof ApiError ? err.message : "Something went wrong.";
}

// "2026-12-21 14:05", local time, for the history.
function stamp(t) {
  const d = new Date(t * 1000);
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
}
const RESULTS = {
  installed: ["Installed", "lg-badge-ok"], installed_with_errors: ["Installed with errors", "lg-badge-warn"], failed: ["Failed", "lg-badge-bad"],
  stopped: ["Stopped", "lg-badge-warn"], installing: ["Installing", ""],
};

export function mountUpdates(page, { os } = {}) {
  const windows = os === "Windows";
  let destroyed = false;
  let timer = null;
  let asked = false;
  let rendered = false;  // a result is on the page
  let last = null;  // the last answer
  const expanded = new Set();
  const selected = new Map();  // source id -> Set of update ids
  const overlays = new Set();
  const rootGuards = createGuards({ elevated: () => !!(last && last.elevated), loaded: () => last !== null });
  const freeGuards = createGuards({ elevated: () => true, loaded: () => last !== null });

  // The install job: one panel that stays put while the rest of the page is redrawn.
  const job = { id: null, next: 0, dropped: 0, current: null, timer: null, following: false };
  const jobTitle = h("h2", { class: "sa-upd-title" });
  const jobDropped = h("p", { class: "lg-small lg-muted" });
  const jobLog = h("pre", { class: "sa-upd-log", attrs: { role: "log", "aria-label": "What the update tool printed", tabindex: "0" } });
  const jobCard = h("section", { class: "lg-card sa-upd-card sa-upd-job" }, [jobTitle, jobDropped, jobLog]);

  const again = h("button", { class: "lg-btn", attrs: { type: "button" } }, [icon("refresh"), h("span", { text: "Check again" })]);
  again.addEventListener("click", () => check());
  const summary = h("p", { class: "sa-upd-summary", attrs: { "aria-live": "polite" } });
  const host = h("div", { class: "sa-upd-host" });
  page.append(
    h("header", { class: "sa-page-head" }, [h("h1", { class: "sa-page-title", text: "Updates" }), again]),
    summary,
    host,
    ...(windows ? [historyCard(), appsCard()] : []),
  );

  async function check() {
    again.disabled = true;
    let body;
    try {
      body = await updatesApi.check();
    } catch (err) {
      again.disabled = false;
      if (destroyed) return;
      if (rendered) {
        LadaGlass.toast(describe(err), { type: "bad" });
      } else {  // the first check: nothing on the page yet but "Loading…"
        const retry = h("button", { class: "lg-btn", text: "Try again", attrs: { type: "button" } });
        retry.addEventListener("click", () => check());
        host.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "error", title: "The check couldn't be started", text: describe(err), actions: [retry] })]));
      }
      return;
    }
    render(body);
    if (body.checking) schedule();
  }

  // auto: a look again while a check runs (the server doesn't count it as activity)
  async function load(auto = false) {
    clearTimeout(timer);
    if (destroyed) return;
    let body;
    try {
      body = await updatesApi.status(auto);
    } catch (err) {
      if (destroyed) return;
      const retry = h("button", { class: "lg-btn", text: "Try again", attrs: { type: "button" } });
      retry.addEventListener("click", () => {
        host.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "loading", title: "Loading…" })]));
        load();
      });
      host.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "error", title: "Updates couldn't be loaded", text: describe(err), actions: [retry] })]));
      return;
    }
    if (destroyed) return;
    if (body.checked_at === null && !body.checking && !asked) {
      asked = true;  // never checked: ask once, then follow it
      check();
      return;
    }
    render(body);
    if (body.checking) schedule();
    if (body.job && (body.job.id !== job.id || (body.job.state === "running" && !job.following))) followJob(body.job);
  }

  function schedule() {
    clearTimeout(timer);
    if (!destroyed) timer = setTimeout(() => load(true), POLL_MS);
  }

  function render(body) {
    if (destroyed) return;
    last = body;
    again.disabled = !!body.checking || installing();
    const sources = Array.isArray(body.sources) ? body.sources : [];
    // keep only what is still listed: a ticked update that went away can't be unticked
    for (const [id, set] of selected) {
      const s = sources.find((x) => x.id === id);
      if (!s) {
        if (!body.checking) selected.delete(id);
        continue;
      }
      const listed = new Set(s.updates.map((u) => u.id));
      for (const u of set) if (!listed.has(u)) set.delete(u);
    }
    const checked = sources.filter((s) => !s.error && !s.skipped);
    const waiting = checked.reduce((n, s) => n + s.updates.length, 0);
    const when = typeof body.checked_at === "number" ? `Checked ${timeFmt.format(new Date(body.checked_at * 1000))}` : "";
    let found = "";
    if (waiting) found = `${waiting} update${waiting === 1 ? "" : "s"} waiting`;
    else if (checked.length) found = "Up to date";
    else if (sources.length) found = "Couldn't be checked";
    const missed = sources.filter((s) => s.error || s.skipped);
    const notChecked = missed.length && checked.length ? `${missed.map((s) => s.name).join(", ")} couldn't be checked` : "";
    summary.textContent = body.checking
      ? `Checking for updates…${when ? ` · Last ${when.toLowerCase()}` : ""}`
      : [found, notChecked, when].filter(Boolean).join(" · ");

    if (body.checked_at === null && body.checking && !sources.length) {
      host.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "loading", title: "Checking for updates…", text: windows ? "Windows Update can take a few minutes; winget is asked after it." : "Each package tool is asked in turn; Apple's Software Update can take a minute." })]));
      return;
    }
    const parts = [];
    if (job.id !== null) parts.push(jobCard);
    if (body.restart_needed) {
      parts.push(h("div", { class: "lg-alert lg-alert-warn", attrs: { role: "note" } }, [
        icon("power"),
        h("p", {}, [h("span", { text: "A restart is needed to finish installing updates. " }), h("a", { href: "#/power", text: "Power" })]),
      ]));
    }
    if (!sources.length) {
      parts.push(h("section", { class: "lg-card" }, [state({ kind: "empty", iconName: "download", title: "No update tool found", text: "SimpleAdmin knows apt, dnf, pacman, zypper, Apple's Software Update and Homebrew; none of them was found here." })]));
    }
    for (const s of sources) parts.push(card(s));
    host.replaceChildren(...parts);
    rendered = true;
  }

  const installing = () => !!(job.current && job.current.state === "running");

  // ---- installing

  function actions(s) {
    const guards = s.needs_root ? rootGuards : freeGuards;
    const block = installing() ? BUSY_INSTALLING : last && last.checking ? BUSY_CHECKING : null;
    const chosen = selected.get(s.id) || new Set();
    const row = [];
    const all = h("button", { class: "lg-btn", text: "Install all", attrs: { type: "button" } });
    guards.guard(all, (btn) => confirmInstall(s, [], btn), block);
    if (s.can_select) {
      const some = h("button", { class: "lg-btn lg-btn-primary sa-upd-some", attrs: { type: "button" } });
      guards.guard(some, (btn) => {
        const ids = [...(selected.get(s.id) || [])];
        if (!ids.length) return void LadaGlass.toast("Select the updates to install first.", { type: "info" });
        confirmInstall(s, ids, btn);
      }, block);
      syncSome(some, chosen.size);
      row.push(some);
    }
    row.push(all);
    const out = [h("div", { class: "sa-upd-actions" }, row)];
    if (!s.can_select) out.push(h("p", { class: "lg-small lg-muted", text: `${s.name} installs all its updates at once.` }));
    return out;
  }

  // "Install selected (N)", greyed while nothing is chosen (unless a lock or a block already is)
  function syncSome(btn, n) {
    btn.replaceChildren(...[...btn.childNodes].filter((c) => c.nodeType === 1 && c.classList.contains("sa-lock")), document.createTextNode(n ? `Install selected (${n})` : "Install selected"));
    btn.syncGuard();
    if (!n) btn.setAttribute("aria-disabled", "true");
  }

  function confirmInstall(s, ids, trigger) {
    const n = ids.length || s.updates.length;
    const id = uid("sa-uconf");
    const title = ids.length
      ? `Install ${n} update${n === 1 ? "" : "s"} from ${s.name}?`
      : n === 1 ? `Install the update from ${s.name}?` : `Install all ${n} updates from ${s.name}?`;
    const chosen = ids.length ? s.updates.filter((u) => ids.includes(u.id)) : s.updates;
    const text = [h("p", { class: "sa-modal-text", text: "It keeps running if you close this page. Restarting, shutting down and stopping SimpleAdmin wait until it's done." })];
    if (chosen.some((u) => u.restart)) text.push(h("p", { class: "sa-modal-text", text: "Some of these need a restart of the computer to finish." }));
    if (!s.can_select) text.push(h("p", { class: "sa-modal-text lg-muted", text: "This upgrades every package on the system at once." }));
    const asks = {
      softwareupdate: "An update that asks for a password or a licence (macOS updates on Apple silicon can) fails here: install it in System Settings → General → Software Update.",
      windowsupdate: "An update with licence terms to accept is left out: install it in Windows Settings. The computer isn't restarted by itself.",
      winget: "Installers that need an administrator ask on this computer's own screen, unless SimpleAdmin runs as administrator. Apps that are open may be closed. An app with an agreement to accept fails here.",
      zypper: "An update with a licence to accept fails here: SimpleAdmin doesn't accept licences for you. Install it with zypper in Terminal.",
    }[s.id];
    if (asks) text.push(h("p", { class: "sa-modal-text lg-muted", text: asks }));
    const cancel = h("button", { class: "lg-btn", text: "Cancel", attrs: { type: "button" } });
    const ok = h("button", { class: "lg-btn lg-btn-primary", text: "Install", attrs: { type: "button" } });
    const dialog = h("dialog", { class: "lg-modal sa-proc-modal", attrs: { "aria-labelledby": id } }, [
      h("h2", { class: "lg-modal-title", text: title, attrs: { id } }),
      h("div", { class: "lg-modal-body sa-modal-body" }, text),
      h("div", { class: "lg-modal-actions" }, [cancel, ok]),
    ]);
    cancel.addEventListener("click", () => close(dialog));
    ok.addEventListener("click", () => {
      close(dialog);
      install(s, ids);
    });
    open(dialog, trigger);
    cancel.focus();
  }

  async function install(s, ids) {
    let answer;
    try {
      answer = await updatesApi.install(s.id, ids);
    } catch (err) {
      if (destroyed) return;
      LadaGlass.toast(describe(err), { type: "bad" });
      if (err instanceof ApiError && (err.code === "busy" || err.code === "unknown_update")) load();
      return;
    }
    if (destroyed) return;
    selected.delete(s.id);
    followJob(answer.job);
    if (last) render(last);
    jobCard.scrollIntoView({ block: "nearest" });
  }

  function followJob(j) {
    if (j.id !== job.id) {
      job.id = j.id;
      job.next = 0;
      job.dropped = 0;
      jobLog.replaceChildren();
    }
    job.current = j;
    showJob();
    clearTimeout(job.timer);
    job.following = true;
    pollJob();
  }

  async function pollJob() {
    if (destroyed) return;
    let got;
    try {
      got = await updatesApi.job(job.next);
    } catch {
      if (!destroyed) job.timer = setTimeout(pollJob, JOB_POLL_MS * 3);  // keep trying: the job goes on
      return;
    }
    if (destroyed || !got.job) return;
    if (got.job.id !== job.id) return void followJob(got.job);
    const nearEnd = jobLog.scrollHeight - jobLog.scrollTop - jobLog.clientHeight < 40;
    for (const line of got.lines) jobLog.append(document.createTextNode(`${line.text}\n`));
    let trimmed = 0;
    while (jobLog.childNodes.length > JOB_LINES) {
      jobLog.firstChild.remove();
      trimmed += 1;
    }
    if (nearEnd) jobLog.scrollTop = jobLog.scrollHeight;
    job.dropped += got.dropped + trimmed;
    job.next = got.next;
    const wasRunning = installing();
    job.current = got.job;
    showJob();
    if (got.job.state === "running") {
      job.timer = setTimeout(pollJob, JOB_POLL_MS);
    } else {
      job.following = false;
      if (wasRunning) load(true);  // the server checks again after an install
    }
  }

  function showJob() {
    const j = job.current;
    if (j.state === "running") jobTitle.textContent = `Installing updates from ${j.name}…`;
    else if (j.state === "done") jobTitle.textContent = `Updates from ${j.name} installed`;
    else jobTitle.textContent = `Installing updates from ${j.name} failed${typeof j.code === "number" ? ` (code ${j.code})` : ""}`;
    jobDropped.textContent = job.dropped ? `${job.dropped} earlier line${job.dropped === 1 ? "" : "s"} aren't kept.` : "";
    jobDropped.hidden = !job.dropped;
    jobCard.dataset.state = j.state;
    if (last && !jobCard.isConnected) render(last);
  }

  function open(dialog, trigger) {
    document.body.append(dialog);
    overlays.add(dialog);
    LadaGlass.overlay.open(dialog, {
      trigger: trigger || document.activeElement,
      modal: true,
      onClose: () => {
        overlays.delete(dialog);
        dialog.remove();
      },
    });
  }
  const close = (dialog) => LadaGlass.overlay.close(dialog, "");

  function card(s) {
    const head = h("div", { class: "sa-upd-head" }, [
      h("h2", { class: "sa-upd-title", text: String(s.name) }),
      s.error ? null
        : s.skipped ? h("span", { class: "lg-badge", text: "Not checked" })
          : h("span", { class: `lg-badge ${s.updates.length ? "lg-badge-warn" : "lg-badge-ok"}`, text: s.updates.length ? `${s.updates.length} waiting` : "Up to date" }),
    ]);
    const body = [head];
    if (s.note) body.push(h("p", { class: "lg-small lg-muted", text: String(s.note) }));
    if (s.error) {
      body.push(state({ kind: "error", title: "Couldn't be checked", text: String(s.error) }));
    } else if (s.updates.length) {
      const all = expanded.has(s.id);
      const shown = all ? s.updates : s.updates.slice(0, SHOW_FIRST);
      const row = (u) => updateRow(s, u);
      body.push(...actions(s));
      body.push(h("ul", { class: "sa-upd-list" }, shown.map(row)));
      if (!all && s.updates.length > SHOW_FIRST) {
        const more = h("button", { class: "lg-btn lg-btn-ghost", text: `Show all ${s.updates.length}`, attrs: { type: "button" } });
        more.addEventListener("click", () => {
          expanded.add(s.id);
          const list = h("ul", { class: "sa-upd-list" }, s.updates.map(row));
          more.previousSibling.replaceWith(list);
          more.remove();
        });
        body.push(more);
      }
    }
    return h("section", { class: "lg-card sa-upd-card", attrs: { "data-source": String(s.id) } }, body);
  }

  // What Windows Update has done: read when it is opened.
  function historyCard() {
    const list = h("div", { class: "sa-upd-history" });
    const box = h("details", { class: "lg-card sa-upd-card" }, [h("summary", { class: "sa-upd-title", text: "Windows Update history" }), list]);
    let read = false;
    async function fill() {
      list.replaceChildren(state({ kind: "loading", title: "Reading the history…" }));
      let entries;
      try {
        ({ entries } = await updatesApi.history());
      } catch (err) {
        read = false;
        if (destroyed) return;
        const retry = h("button", { class: "lg-btn", text: "Try again", attrs: { type: "button" } });
        retry.addEventListener("click", () => fill());
        list.replaceChildren(state({ kind: "error", title: "The history couldn't be read", text: describe(err), actions: [retry] }));
        return;
      }
      if (destroyed) return;
      if (!entries.length) {
        list.replaceChildren(state({ kind: "empty", iconName: "clock", title: "No history", text: "Windows Update has nothing on record here." }));
        return;
      }
      list.replaceChildren(h("ul", { class: "sa-upd-list" }, entries.map((e) => {
        const [word, badge] = RESULTS[e.result] || [String(e.result), ""];
        const said = e.action === "uninstall" && e.result === "installed" ? "Uninstalled" : word;
        return h("li", { class: "sa-upd-row" }, [
          h("span", { class: "sa-upd-version lg-muted", text: stamp(e.time) }),
          h("span", { class: "sa-upd-name", text: String(e.name) }),
          h("span", { class: "sa-upd-badges" }, [h("span", { class: `lg-badge ${badge}`, text: e.code && e.result !== "installed" ? `${said} (${e.code})` : said })]),
        ]);
      })));
    }
    box.addEventListener("toggle", () => {
      if (!box.open || read) return;
      read = true;
      fill();
    });
    return box;
  }

  // The installed apps: read when it is opened, filtered as you type.
  function appsCard() {
    const list = h("div", { class: "sa-upd-history" });
    const search = h("input", { class: "lg-input", attrs: { type: "search", "aria-label": "Search installed apps", placeholder: "Search by name or publisher", autocomplete: "off", spellcheck: "false" } });
    const count = h("p", { class: "lg-muted lg-small", attrs: { "aria-live": "polite" } });
    const body = h("div", { class: "sa-upd-apps", attrs: { hidden: true } }, [search, count]);
    const box = h("details", { class: "lg-card sa-upd-card" }, [h("summary", { class: "sa-upd-title", text: "Installed apps" }), body, list]);
    let apps = null;
    function show() {
      const wanted = search.value.trim().toLowerCase();
      const found = apps.filter((a) => `${a.name} ${a.publisher || ""}`.toLowerCase().includes(wanted));
      count.textContent = `${wanted ? `${found.length} of ${apps.length}` : apps.length} ${apps.length === 1 ? "app" : "apps"}. Apps from Microsoft Store aren't listed.`;
      if (!found.length) {
        list.replaceChildren(state({ kind: "empty", iconName: "search", title: wanted ? "No app matches" : "No apps" }));
        return;
      }
      list.replaceChildren(h("ul", { class: "sa-upd-list" }, found.map((a) => h("li", { class: "sa-upd-row" }, [
        h("span", { class: "sa-upd-name", text: String(a.name) }),
        h("span", { class: "sa-upd-version lg-muted", text: [a.version, a.publisher].filter(Boolean).join(" · ") }),
        h("span", { class: "sa-upd-badges lg-muted lg-small", text: [
          a.scope === "user" ? "Only this account" : "", Number.isFinite(a.size) ? bytes(a.size) : "", a.installed || "",
        ].filter(Boolean).join(" · ") }),
      ]))));
    }
    async function fill() {
      list.replaceChildren(state({ kind: "loading", title: "Reading the apps…" }));
      try {
        ({ apps } = await updatesApi.apps());
      } catch (err) {
        if (destroyed) return;
        const retry = h("button", { class: "lg-btn", text: "Try again", attrs: { type: "button" } });
        retry.addEventListener("click", () => fill());
        list.replaceChildren(state({ kind: "error", title: "The apps couldn't be read", text: describe(err), actions: [retry] }));
        return;
      }
      if (destroyed) return;
      body.hidden = false;
      show();
    }
    search.addEventListener("input", show);
    let asked = false;
    box.addEventListener("toggle", () => {
      if (!box.open || asked) return;
      asked = true;
      fill();
    });
    return box;
  }

  function updateRow(s, u) {
    const version = u.current && u.available ? `${u.current} → ${u.available}` : (u.available || "");
    const badges = [];
    if (u.security) badges.push(h("span", { class: "lg-badge lg-badge-bad", text: "Security" }));
    if (u.restart) badges.push(h("span", { class: "lg-badge", text: "Restarts" }));
    const parts = [
      h("span", { class: "sa-upd-name", text: String(u.name) }),
      h("span", { class: "sa-upd-version lg-muted", text: String(version) }),
      badges.length ? h("span", { class: "sa-upd-badges" }, badges) : null,
    ];
    if (!s.can_select) return h("li", { class: "sa-upd-row" }, parts);
    const box = h("input", { class: "sa-upd-check", attrs: { type: "checkbox", "aria-label": String(u.name) } });
    const chosen = selected.get(s.id);
    box.checked = !!(chosen && chosen.has(u.id));
    box.addEventListener("change", () => {
      if (!selected.has(s.id)) selected.set(s.id, new Set());
      const set = selected.get(s.id);
      if (box.checked) set.add(u.id);
      else set.delete(u.id);
      const btn = host.querySelector(`[data-source="${CSS.escape(String(s.id))}"] .sa-upd-some`);
      if (btn) syncSome(btn, set.size);
    });
    return h("li", { class: "sa-upd-row" }, [h("label", { class: "sa-upd-pick" }, [box, ...parts])]);
  }

  host.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "loading", title: "Loading…" })]));
  load();
  return {
    destroy() {
      destroyed = true;
      clearTimeout(timer);
      clearTimeout(job.timer);
      for (const d of overlays) d.remove();
      overlays.clear();
    },
  };
}
