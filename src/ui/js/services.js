// The Services section (docs/superpowers/specs/2026-12-21-services-and-logs-design.md): systemd
// units or launchd jobs with their state; Start, Stop and Restart (Stop and Restart after a
// confirmation); details on a click. Actions that need administrator rights use the rights rule.
//   mountServices(page) -> {destroy()}
// Names, descriptions and paths come from the computer: they are only ever set as text.
import { ApiError, servicesApi } from "./api.js";
import { h, icon, state } from "./dom.js";
import { NEEDS_ADMIN, lockForReadOnly } from "./rights.js";

const toast = (title, opts) => LadaGlass.toast(title, opts);
let counter = 0;
const uid = (prefix) => `${prefix}-${++counter}`;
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

function describe(err) {
  return err instanceof ApiError ? err.message : "Something went wrong.";
}

export function mountServices(page) {
  let data = null;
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
  const count = h("p", { class: "sa-svc-count lg-muted lg-small" });
  const note = h("p", { class: "sa-svc-note lg-muted lg-small", attrs: { hidden: true } });
  const listHost = h("div", { class: "sa-svc-host" });

  page.classList.add("sa-svc-page");
  page.append(
    h("header", { class: "sa-page-head" }, [h("h1", { class: "sa-page-title", text: "Services" }), refreshBtn]),
    h("div", { class: "sa-proc-tools sa-svc-tools" }, [
      h("div", { class: "lg-search sa-proc-search" }, [h("span", { class: "lg-icon sa-i sa-i-search", attrs: { "aria-hidden": "true" } }), search]),
      h("div", { class: "sa-svc-filter" }, [h("label", { text: "Show", attrs: { for: filterId } }), filter]),
      appleField,
      count,
    ]),
    note,
    listHost,
  );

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
    refreshBtn.setAttribute("aria-busy", "true");
    if (!data) listHost.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "loading", title: "Loading services…" })]));
    try {
      data = await servicesApi.list();
    } catch (err) {
      if (destroyed) return;
      refreshBtn.removeAttribute("aria-busy");
      if (data) {
        toast(describe(err), { type: "bad" });
        return;
      }
      const retry = h("button", { class: "lg-btn", text: "Try again", attrs: { type: "button" } });
      retry.addEventListener("click", () => load());
      listHost.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "error", title: "The services couldn't be loaded", text: describe(err), actions: [retry] })]));
      return;
    }
    if (destroyed) return;
    refreshBtn.removeAttribute("aria-busy");
    appleField.hidden = data.manager !== "launchd";
    const locked = data.services.some((s) => s.needs_admin) && !data.elevated;
    note.hidden = !locked;
    note.textContent = locked
      ? (data.manager === "launchd"
        ? "System services need SimpleAdmin to run as administrator; your own can be managed now."
        : "Starting and stopping services needs SimpleAdmin to run as administrator / root.")
      : "";
    render();
  }

  function render() {
    if (!data) return;
    if (!data.supported) {
      count.textContent = "";
      listHost.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "empty", iconName: "service", title: "Services need systemd", text: "This computer doesn't use systemd, so SimpleAdmin can't list or manage its services." })]));
      return;
    }
    const rows = shown();
    const total = data.services.length;
    count.textContent = rows.length === total ? `${total} services` : `${total} services, ${rows.length} shown`;
    if (!rows.length) {
      const q = search.value.trim();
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

  function badge(s) {
    const st = STATES[s.state] || STATES.stopped;
    const text = s.state === "running" && s.pid ? `${st.word} · PID ${s.pid}` : st.word;
    return h("span", { class: `lg-badge sa-svc-state ${st.badge}`.trim(), attrs: { title: s.detail || "" } }, [icon(st.iconName, "sa-badge-i"), text]);
  }

  function actionButton(s, action) {
    const label = { start: "Start", stop: "Stop", restart: "Restart" }[action];
    const locked = s.needs_admin && !data.elevated;
    const btn = h("button", {
      class: `lg-btn sa-svc-${action}${action === "start" ? " lg-btn-primary" : ""}`,
      attrs: { type: "button", "aria-label": `${label} ${s.name}`, "data-focus-key": `${action}-${s.id}` },
    }, [icon(locked ? "lock" : { start: "play", stop: "x", restart: "refresh" }[action], locked ? "sa-lock" : null), h("span", { text: label })]);
    if (locked) btn.setAttribute("aria-disabled", "true");
    btn.addEventListener("click", () => {
      if (locked) toast(NEEDS_ADMIN, { type: "bad" });
      else confirmAction(s, action, btn);  // Start too: a unit can do anything when it starts
    });
    return lockForReadOnly(btn);
  }

  function row(s) {
    const name = h("button", { class: "sa-svc-name", text: s.name, attrs: { type: "button", "data-focus-key": `name-${s.id}`, "aria-label": `Details of ${s.name}` } });
    name.addEventListener("click", () => details(s, name));
    const sub = [s.description, data.manager === "launchd" ? (s.scope === "system" ? "System" : "Yours") : null, s.boot ? `starts at boot: ${s.boot === "enabled" ? "yes" : s.boot}` : null].filter(Boolean).join(" · ");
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
      toast(`${s.name} was ${PAST[action]}`, { type: "ok" });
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
      start: `${s.name} starts and runs its program as the account it is set up for.`,
      stop: `Programs that use ${s.name} stop working until it is started again.`,
      restart: `${s.name} stops and starts again; programs that use it may lose their connection for a moment.`,
    }[action];
    const keepNote = h("p", { class: "sa-modal-text lg-muted", attrs: { hidden: true }, text: "launchd keeps this service alive: it may start again by itself right away." });
    const dialog = h("dialog", { class: "lg-modal sa-proc-modal", attrs: { "aria-labelledby": id } }, [
      h("h2", { class: "lg-modal-title", text: `${verb} ${s.name}?`, attrs: { id } }),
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
          h("h2", { class: "lg-modal-title", text: s.name, attrs: { id } }),
          h("p", { class: "sa-proc-sub", text: s.description || (s.scope === "system" ? "System service" : "Your service") }),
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
      body.replaceChildren(h("dl", { class: "sa-props sa-proc-facts" }, facts.flatMap(([k, v]) => [h("dt", { text: k }), h("dd", { text: v })])));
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
