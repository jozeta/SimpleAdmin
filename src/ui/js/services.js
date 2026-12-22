// The Services section (docs/superpowers/specs/2026-12-21-services-and-logs-design.md): systemd
// units or launchd jobs with their state; Start, Stop and Restart (Stop and Restart after a
// confirmation); details on a click. Actions that need administrator rights use the rights rule.
// A switch shows Services or Scheduled (systemd timers, cron and launchd jobs with a schedule,
// read-only; the page address remembers it as #/services?view=scheduled), per
// docs/superpowers/specs/2026-12-21-picked-features-design.md F.
//   mountServices(page, {goToFile}) -> {destroy()}   goToFile(rel), when given, opens Files at a
//   scheduled task's file (the details' Go to file)
// Names, descriptions and paths come from the computer: they are only ever set as text.
import { ApiError, servicesApi } from "./api.js";
import { h, icon, printable, state } from "./dom.js";
import { NEEDS_ADMIN, lockForReadOnly } from "./rights.js";

const toast = (title, opts) => LadaGlass.toast(title, opts);
let counter = 0;
const uid = (prefix) => `${prefix}-${++counter}`;
// Names, descriptions, schedules and commands come from the computer (any user can write a crontab
// or a launch agent): shown with control characters written out. Actions keep the real id.
const plain = (v) => printable(v, { oneLine: true });
const fold = (v) => String(v).toLocaleLowerCase();

const STATES = {
  running: { word: "Running", badge: "lg-badge-ok", iconName: "check-circle" },
  stopped: { word: "Stopped", badge: "", iconName: "minus" },
  failed: { word: "Failed", badge: "lg-badge-bad", iconName: "alert" },
  starting: { word: "Starting", badge: "lg-badge-warn", iconName: "clock" },
  stopping: { word: "Stopping", badge: "lg-badge-warn", iconName: "clock" },
  done: { word: "Done", badge: "", iconName: "check" },
};
const FILTERS = [
  { value: "all", label: "All" },
  { value: "running", label: "Running" },
  { value: "stopped", label: "Stopped" },
  { value: "failed", label: "Failed" },
];
const PAST = { start: "started", stop: "stopped", restart: "restarted" };
const SOURCES = { "systemd-timer": "systemd timer", cron: "cron", launchd: "launchd", "task-scheduler": "Task Scheduler" };
// The system's own tasks, hidden until asked for
const isOwn = (t) => (t.source === "launchd" && t.name.startsWith("com.apple.")) || (t.source === "task-scheduler" && t.name.startsWith("Microsoft\\Windows\\"));
const whenFmt = new Intl.DateTimeFormat(undefined, { weekday: "short", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
const when = (t) => (t === null || t === undefined ? null : whenFmt.format(new Date(t * 1000)));
const viewFromHash = () => (new URLSearchParams(location.hash.split("?").slice(1).join("?")).get("view") === "scheduled" ? "scheduled" : "services");

function describe(err) {
  return err instanceof ApiError ? err.message : "Something went wrong.";
}

export function mountServices(page, { goToFile = null } = {}) {
  let data = null;
  let tasks = null;  // the last GET /api/services/scheduled answer
  let view = viewFromHash();
  let loading = false;
  let again = false;  // a load was asked for while one ran (maybe for the other view)
  let destroyed = false;
  const overlays = new Set();

  const refreshBtn = h("button", { class: "lg-btn", attrs: { type: "button" } }, [icon("refresh"), h("span", { text: "Refresh" })]);
  refreshBtn.addEventListener("click", () => load());
  const search = h("input", { class: "lg-input", attrs: { type: "search", placeholder: "Search name or description", "aria-label": "Search services", autocomplete: "off", spellcheck: "false" } });
  search.addEventListener("input", () => render());
  const filterId = uid("sa-sfilter");
  const filter = h("select", { class: "lg-select", attrs: { id: filterId } }, FILTERS.map((f) => h("option", { text: f.label, attrs: { value: f.value } })));
  filter.addEventListener("change", () => render());
  const appleBox = h("input", { class: "lg-check", attrs: { type: "checkbox", id: uid("sa-apple") } });
  appleBox.addEventListener("change", () => render());
  const appleField = h("label", { class: "sa-check", attrs: { for: appleBox.id, hidden: true } }, [appleBox, h("span", { text: "Show Apple's services" })]);
  // A status: a search or filter that leaves nothing (or something) is said, too.
  const count = h("p", { class: "sa-svc-count lg-muted lg-small", attrs: { role: "status" } });
  const note = h("p", { class: "sa-svc-note lg-muted lg-small", attrs: { hidden: true } });
  const listHost = h("div", { class: "sa-svc-host" });
  // Scheduled: its own search and Apple box
  const taskSearch = h("input", { class: "lg-input", attrs: { type: "search", placeholder: "Search name, command or schedule", "aria-label": "Search scheduled tasks", autocomplete: "off", spellcheck: "false" } });
  taskSearch.addEventListener("input", () => render());
  const taskAppleBox = h("input", { class: "lg-check", attrs: { type: "checkbox", id: uid("sa-tapple") } });
  taskAppleBox.addEventListener("change", () => render());
  const taskAppleText = h("span", { text: "Show Apple's tasks" });
  const taskAppleField = h("label", { class: "sa-check", attrs: { for: taskAppleBox.id, hidden: true } }, [taskAppleBox, taskAppleText]);
  // Services | Scheduled
  const viewId = uid("sa-sview");
  const viewSwitch = h("div", { class: "lg-segmented sa-proc-views sa-svc-views", attrs: { role: "radiogroup", "aria-label": "View" } },
    [["services", "Services"], ["scheduled", "Scheduled"]].flatMap(([value, label]) => {
      const input = h("input", { attrs: { type: "radio", name: viewId, value, id: `${viewId}-${value}`, ...(view === value ? { checked: true } : {}) } });
      input.addEventListener("change", () => { if (input.checked) setView(value); });
      return [input, h("label", { text: label, attrs: { for: input.id } })];
    }));
  const serviceTools = [h("div", { class: "lg-search sa-proc-search" }, [h("span", { class: "lg-icon sa-i sa-i-search", attrs: { "aria-hidden": "true" } }), search]),
    h("div", { class: "sa-svc-filter" }, [h("label", { text: "Show", attrs: { for: filterId } }), filter]), appleField];
  const taskTools = [h("div", { class: "lg-search sa-proc-search" }, [h("span", { class: "lg-icon sa-i sa-i-search", attrs: { "aria-hidden": "true" } }), taskSearch]), taskAppleField];
  const toolsWrap = [h("div", { class: "sa-svc-toolset" }, serviceTools), h("div", { class: "sa-svc-toolset" }, taskTools)];

  page.classList.add("sa-svc-page");
  page.append(
    h("header", { class: "sa-page-head" }, [h("h1", { class: "sa-page-title", text: "Services" }), refreshBtn]),
    viewSwitch,
    h("div", { class: "sa-proc-tools sa-svc-tools" }, [...toolsWrap, count]),
    note,
    listHost,
  );
  showTools();

  function showTools() {
    toolsWrap[0].hidden = view !== "services";
    toolsWrap[1].hidden = view !== "scheduled";
    note.hidden = view !== "services" || !note.textContent;
  }

  function setView(next) {
    if (next === view) return;
    view = next;
    // replaceState: no history step, and no hashchange that would build the page again
    history.replaceState(null, "", view === "scheduled" ? "#/services?view=scheduled" : "#/services");
    showTools();
    count.textContent = "";
    if (view === "scheduled" ? tasks : data) render();
    else listHost.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "loading", title: view === "scheduled" ? "Loading scheduled tasks…" : "Loading services…" })]));
    load();  // a load already running is followed by another, see load()
  }

  function shown() {
    const q = fold(search.value.trim());
    return data.services.filter((s) => {
      if (data.manager === "launchd" && !appleBox.checked && s.name.startsWith("com.apple.")) return false;
      if (filter.value === "running" && s.state !== "running") return false;
      if (filter.value === "stopped" && !(s.state === "stopped" || s.state === "done")) return false;
      if (filter.value === "failed" && s.state !== "failed") return false;
      return !q || fold(s.name).includes(q) || fold(s.description).includes(q);
    });
  }

  async function load() {
    if (loading) {
      again = true;
      return;
    }
    loading = true;
    const forTasks = view === "scheduled";
    refreshBtn.setAttribute("aria-busy", "true");
    if (!(forTasks ? tasks : data)) listHost.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "loading", title: forTasks ? "Loading scheduled tasks…" : "Loading services…" })]));
    let failure = null;
    try {
      if (forTasks) tasks = await servicesApi.scheduled();
      else data = await servicesApi.list();
    } catch (err) {
      failure = err;
    } finally {
      loading = false;
    }
    if (destroyed) return;
    refreshBtn.removeAttribute("aria-busy");
    if (again) {
      again = false;
      load();
      if (failure) return;
    }
    if (failure) {
      if (view !== (forTasks ? "scheduled" : "services")) return;  // switched meanwhile
      if (forTasks ? tasks : data) {
        toast(describe(failure), { type: "bad" });
        return;
      }
      const retry = h("button", { class: "lg-btn", text: "Try again", attrs: { type: "button" } });
      retry.addEventListener("click", () => load());
      listHost.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "error", title: forTasks ? "The scheduled tasks couldn't be loaded" : "The services couldn't be loaded", text: describe(failure), actions: [retry] })]));
      return;
    }
    if (!forTasks) {
      appleField.hidden = data.manager !== "launchd";
      const locked = data.services.some((sv) => sv.needs_admin) && !data.elevated;
      note.textContent = locked
        ? (data.manager === "launchd"
          ? "System services need SimpleAdmin to run as administrator; your own can be managed now."
          : "Starting and stopping services needs SimpleAdmin to run as administrator / root.")
        : "";
    } else {
      const windows = tasks.tasks.some((t) => t.source === "task-scheduler");
      taskAppleText.textContent = windows ? "Show Windows' own tasks" : "Show Apple's tasks";
      taskAppleField.hidden = !windows && !tasks.tasks.some((t) => t.source === "launchd");
    }
    showTools();
    if (view === (forTasks ? "scheduled" : "services")) render();
  }

  function render() {
    if (view === "scheduled") {
      if (tasks) renderTasks();
      return;
    }
    if (!data) return;
    if (!data.supported) {
      count.textContent = "";
      listHost.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "empty", iconName: "service", title: "Services need systemd", text: "This computer doesn't use systemd, so SimpleAdmin can't list or manage its services." })]));
      return;
    }
    const rows = shown();
    const total = data.services.length;
    const q = search.value.trim();
    count.textContent = rows.length === total ? `${total} services`
      : !rows.length ? `${total} services, ${q ? `no service matches “${q}”` : "none to show"}` : `${total} services, ${rows.length} shown`;
    if (!rows.length) {
      listHost.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "empty", iconName: "search", title: q ? `No service matches “${q}”.` : "No service to show here.", text: q ? null : "Change what Show lists." })]));
      return;
    }
    const focused = document.activeElement && listHost.contains(document.activeElement) ? document.activeElement.dataset.focusKey : null;
    listHost.replaceChildren(h("section", { class: "lg-card sa-svc-card" }, [
      h("ul", { class: "sa-svc-list", attrs: { "aria-label": "Services" } }, rows.map(row)),
    ]));
    if (focused) {
      const again = listHost.querySelector(`[data-focus-key="${CSS.escape(focused)}"]`);
      if (again) again.focus({ preventScroll: true });
    }
  }

  // ---- Scheduled ------------------------------------------------------------------------------
  function shownTasks() {
    const q = fold(taskSearch.value.trim());
    return tasks.tasks.filter((t) => {
      if (!taskAppleBox.checked && isOwn(t)) return false;
      return !q || [t.name, t.command || "", t.schedule, t.schedule_text || "", t.user || "", SOURCES[t.source] || t.source]
        .some((v) => fold(v).includes(q));
    });
  }

  function resultBadge(t) {
    if (!t.last_result) return h("span", { class: "lg-muted", text: "–" });
    const ok = t.last_result.ok;
    return h("span", { class: `lg-badge sa-svc-state ${ok ? "lg-badge-ok" : "lg-badge-bad"}` }, [icon(ok ? "check-circle" : "alert", "sa-badge-i"), t.last_result.text]);
  }

  function nextText(t) {
    if (t.enabled === false) return "Off";
    return when(t.next) || "–";
  }

  function renderTasks() {
    const rows = shownTasks();
    const total = tasks.tasks.length;
    const q = taskSearch.value.trim();
    count.textContent = rows.length === total ? `${total} tasks`
      : !rows.length && q ? `${total} tasks, no task matches “${q}”` : `${total} tasks, ${rows.length} shown`;
    const notes = tasks.notes.length
      ? h("ul", { class: "sa-sched-notes lg-muted lg-small", attrs: { "aria-label": "Notes" } }, tasks.notes.map((n) => h("li", { text: plain(n) })))
      : null;
    let body;
    if (!rows.length) {
      body = h("section", { class: "lg-card" }, [state(q
        ? { kind: "empty", iconName: "search", title: `No scheduled task matches “${q}”.` }
        : total
          ? { kind: "empty", iconName: "clock", title: "No scheduled task to show here.", text: `The system's own tasks are hidden: tick ${taskAppleText.textContent} to see them.` }
          : { kind: "empty", iconName: "clock", title: "No scheduled tasks", text: "Nothing on this computer runs on a schedule that SimpleAdmin can see." })]);
    } else {
      const head = h("tr", {}, [["name", "Name"], ["when", "Schedule"], ["next", "Next run"], ["last", "Last run"], ["result", "Result"], ["source", "Source"]]
        .map(([cls, label]) => h("th", { class: `sa-sched-${cls}`, text: label, attrs: { scope: "col" } })));
      body = h("section", { class: "lg-card sa-proc-card" }, [h("div", { class: "lg-table-wrap" }, [h("table", { class: "lg-table sa-sched" }, [
        h("caption", { class: "lg-sr-only", text: "Scheduled tasks on this computer" }),
        h("thead", {}, [head]),
        h("tbody", {}, rows.map(taskRow)),
      ])])]);
    }
    const focused = document.activeElement && listHost.contains(document.activeElement) ? document.activeElement.dataset.focusKey : null;
    listHost.replaceChildren(...(notes ? [notes] : []), body);
    if (focused) {
      const back = listHost.querySelector(`[data-focus-key="${CSS.escape(focused)}"]`);
      if (back) back.focus({ preventScroll: true });
    }
  }

  function taskRow(t) {
    const name = h("button", { class: "sa-svc-name sa-sched-open", text: plain(t.name), attrs: { type: "button", "data-focus-key": `task-${t.id}`, "aria-label": `Details of ${plain(t.name)}` } });
    name.addEventListener("click", () => taskDetails(t, name));
    const schedule = t.schedule_text
      ? h("span", { text: plain(t.schedule_text), attrs: { title: plain(t.schedule) } })
      : h("code", { class: "sa-sched-raw", text: plain(t.schedule) });
    return h("tr", { class: "sa-sched-row", attrs: { "data-id": t.id } }, [
      h("td", { class: "sa-sched-name", attrs: { "data-label": "Name" } }, [name]),
      h("td", { class: "sa-sched-when", attrs: { "data-label": "Schedule" } }, [schedule]),
      h("td", { class: `sa-sched-next${t.enabled === false ? " lg-muted" : ""}`, attrs: { "data-label": "Next" }, text: nextText(t) }),
      h("td", { class: "sa-sched-last", attrs: { "data-label": "Last" }, text: when(t.last) || "–" }),
      h("td", { class: "sa-sched-result", attrs: { "data-label": "Result" } }, [resultBadge(t)]),
      h("td", { class: "sa-sched-source lg-muted", attrs: { "data-label": "Source" }, text: SOURCES[t.source] || t.source }),
    ]);
  }

  function taskDetails(t, trigger) {
    const id = uid("sa-tdet");
    const closeBtn = h("button", { class: "lg-btn lg-btn-icon sa-modal-x", attrs: { type: "button", "aria-label": "Close", title: "Close" } }, [icon("x")]);
    const user = t.user || (t.source === "launchd" ? "Each signed-in user" : null);
    const facts = [
      ["Source", SOURCES[t.source] || t.source],
      ["Schedule", t.schedule_text],
      [t.schedule_text ? "As written" : "Schedule", t.schedule],
      ["State", t.enabled === false ? `Off: ${t.off_reason || "it isn't scheduled."}` : null],
      ["Next run", when(t.next)],
      ["Last run", when(t.last)],
      ["Last result", t.last_result ? t.last_result.text : null],
      ["Runs as", user],
      ["Command", t.command],
      ["Defined in", t.file],
    ].filter(([, v]) => v);
    let goTo = null;
    if (goToFile && t.files_path) {
      goTo = h("button", { class: "lg-btn", attrs: { type: "button" } }, [icon("folder"), h("span", { text: "Go to file" })]);
      goTo.addEventListener("click", () => {
        close(dialog);
        goToFile(t.files_path);
      });
    }
    const outside = goToFile && t.file && !t.files_path
      ? h("p", { class: "sa-proc-outside lg-muted lg-small", text: "Outside the folder Files shows (FILE_ROOT)." })
      : null;
    const dialog = h("dialog", { class: "lg-modal sa-proc-modal sa-proc-details", attrs: { "aria-labelledby": id } }, [
      h("header", { class: "sa-modal-head" }, [
        h("div", { class: "sa-modal-heading" }, [
          h("h2", { class: "lg-modal-title", text: plain(t.name), attrs: { id } }),
          h("p", { class: "sa-proc-sub", text: "Scheduled task (read-only)" }),
        ]),
        closeBtn,
      ]),
      h("div", { class: "lg-modal-body sa-modal-body" }, [
        h("dl", { class: "sa-props sa-proc-facts sa-sched-facts" }, facts.flatMap(([k, v]) => [h("dt", { text: k }), h("dd", { text: plain(v) })])),
        outside,
      ]),
      goTo ? h("div", { class: "lg-modal-actions" }, [goTo]) : null,
    ]);
    closeBtn.addEventListener("click", () => close(dialog));
    open(dialog, trigger);
    closeBtn.focus();
  }

  function badge(s) {
    const st = STATES[s.state] || STATES.stopped;
    const text = s.state === "running" && s.pid ? `${st.word} · PID ${s.pid}` : st.word;
    return h("span", { class: `lg-badge sa-svc-state ${st.badge}`.trim(), attrs: { title: plain(s.detail || "") } }, [icon(st.iconName, "sa-badge-i"), text]);
  }

  function actionButton(s, action) {
    const label = { start: "Start", stop: "Stop", restart: "Restart" }[action];
    const locked = s.needs_admin && !data.elevated;
    const btn = h("button", {
      class: `lg-btn sa-svc-${action}${action === "start" ? " lg-btn-primary" : ""}`,
      attrs: { type: "button", "aria-label": `${label} ${plain(s.name)}`, "data-focus-key": `${action}-${s.id}` },
    }, [icon(locked ? "lock" : { start: "play", stop: "x", restart: "refresh" }[action], locked ? "sa-lock" : null), h("span", { text: label })]);
    if (locked) btn.setAttribute("aria-disabled", "true");
    btn.addEventListener("click", () => {
      if (locked) toast(NEEDS_ADMIN, { type: "bad" });
      else confirmAction(s, action, btn);  // Start too: a unit can do anything when it starts
    });
    return lockForReadOnly(btn);
  }

  function row(s) {
    const name = h("button", { class: "sa-svc-name", text: plain(s.name), attrs: { type: "button", "data-focus-key": `name-${s.id}`, "aria-label": `Details of ${plain(s.name)}` } });
    name.addEventListener("click", () => details(s, name));
    const sub = [plain(s.description), data.manager === "launchd" ? (s.scope === "system" ? "System" : "Yours") : null, s.boot ? `starts at boot: ${s.boot === "enabled" ? "yes" : plain(s.boot)}` : null].filter(Boolean).join(" · ");
    const running = s.state === "running" || s.state === "starting";
    // A masked systemd unit can't be started again: Stop only, never Restart.
    const masked = s.detail === "masked";
    const actions = masked ? [actionButton(s, "stop")] : running ? [actionButton(s, "restart"), actionButton(s, "stop")] : [actionButton(s, "start")];
    return h("li", { class: "sa-svc", attrs: { "data-id": s.id, "data-state": s.state } }, [
      h("div", { class: "sa-svc-main" }, [name, sub ? h("span", { class: "sa-svc-sub lg-muted lg-small", text: sub }) : null]),
      badge(s),
      h("div", { class: "sa-svc-actions" }, actions),
    ]);
  }

  async function run(s, action, trigger) {
    if (trigger) trigger.setAttribute("aria-busy", "true");
    try {
      const { service } = await servicesApi.action(s.id, action);
      const i = data.services.findIndex((x) => x.id === s.id);
      if (i >= 0 && service) data.services[i] = service;
      toast(`${plain(s.name)} was ${PAST[action]}`, { type: "ok" });
    } catch (err) {
      toast(describe(err), { type: "bad" });
    }
    if (destroyed) return;
    if (trigger) trigger.removeAttribute("aria-busy");
    render();
    load();
  }

  function confirmAction(s, action, trigger) {
    const id = uid("sa-sconf");
    const verb = { start: "Start", stop: "Stop", restart: "Restart" }[action];
    const cancel = h("button", { class: "lg-btn", text: "Cancel", attrs: { type: "button" } });
    const ok = h("button", { class: `lg-btn ${action === "stop" ? "lg-btn-danger" : "lg-btn-primary"}`, text: verb, attrs: { type: "button" } });
    const text = {
      start: `${plain(s.name)} starts and runs its program as the account it is set up for.`,
      stop: `Programs that use ${plain(s.name)} stop working until it is started again.`,
      restart: `${plain(s.name)} stops and starts again; programs that use it may lose their connection for a moment.`,
    }[action];
    const keepNote = h("p", { class: "sa-modal-text lg-muted", attrs: { hidden: true }, text: "launchd keeps this service alive: it may start again by itself right away." });
    const dialog = h("dialog", { class: "lg-modal sa-proc-modal", attrs: { "aria-labelledby": id } }, [
      h("h2", { class: "lg-modal-title", text: `${verb} ${plain(s.name)}?`, attrs: { id } }),
      h("div", { class: "lg-modal-body sa-modal-body" }, [h("p", { class: "sa-modal-text", text }), keepNote]),
      h("div", { class: "lg-modal-actions" }, [cancel, ok]),
    ]);
    cancel.addEventListener("click", () => close(dialog));
    ok.addEventListener("click", () => {
      close(dialog);
      run(s, action, trigger);
    });
    open(dialog, trigger);
    cancel.focus();
    if (action === "stop" && data.manager === "launchd") {
      servicesApi.info(s.id).then((info) => {
        if (info && info.keepalive) keepNote.hidden = false;
      }).catch(() => {});
    }
  }

  function details(s, trigger) {
    const id = uid("sa-sdet");
    const closeBtn = h("button", { class: "lg-btn lg-btn-icon sa-modal-x", attrs: { type: "button", "aria-label": "Close", title: "Close" } }, [icon("x")]);
    const body = h("div", { class: "lg-modal-body sa-modal-body" }, [state({ kind: "loading", title: "Loading details…" })]);
    const dialog = h("dialog", { class: "lg-modal sa-proc-modal sa-proc-details", attrs: { "aria-labelledby": id } }, [
      h("header", { class: "sa-modal-head" }, [
        h("div", { class: "sa-modal-heading" }, [
          h("h2", { class: "lg-modal-title", text: plain(s.name), attrs: { id } }),
          h("p", { class: "sa-proc-sub", text: plain(s.description) || (s.scope === "system" ? "System service" : "Your service") }),
        ]),
        closeBtn,
      ]),
      body,
    ]);
    closeBtn.addEventListener("click", () => close(dialog));
    open(dialog, trigger);
    closeBtn.focus();
    servicesApi.info(s.id).then((info) => {
      const facts = [
        ["State", (STATES[s.state] || STATES.stopped).word + (s.detail ? ` (${s.detail})` : "")],
        ["PID", info.pid ? String(info.pid) : null],
        ["Last exit status", info.last_exit === null || info.last_exit === undefined ? null : String(info.last_exit)],
        ["Starts at boot", info.boot],
        ["Kept alive", info.keepalive === null || info.keepalive === undefined ? null : (info.keepalive ? "Yes: launchd starts it again if it stops" : "No")],
        ["Defined in", info.path],
        ["Program", info.program],
      ].filter(([, v]) => v);
      body.replaceChildren(h("dl", { class: "sa-props sa-proc-facts" }, facts.flatMap(([k, v]) => [h("dt", { text: k }), h("dd", { text: plain(v) })])));
    }).catch((err) => {
      body.replaceChildren(state({ kind: "error", title: "The details couldn't be loaded", text: describe(err) }));
    });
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

  load();
  return {
    destroy() {
      destroyed = true;
      for (const d of overlays) d.remove();
      overlays.clear();
    },
  };
}
