// Power: restart or shut down this computer, each behind a confirmation that names it. The
// buttons use the shared rights rule; after a request the page says the computer is going down
// and that SimpleAdmin doesn't start again by itself (it isn't a service).
//   mountPower(page, {system}) -> {destroy()}
import { ApiError, powerApi } from "./api.js";
import { h, icon, state, duration } from "./dom.js";
import { createGuards } from "./rights.js";

const toast = (title, opts) => LadaGlass.toast(title, opts);
let counter = 0;
const uid = (prefix) => `${prefix}-${++counter}`;

const ACTIONS = {
  restart: {
    label: "Restart",
    iconName: "power",
    text: "Closes every program and starts the computer again. Anyone using it is disconnected, and unsaved work in open programs is lost.",
    going: "is restarting",
  },
  shutdown: {
    label: "Shut down",
    iconName: "power",
    text: "Closes every program and turns the computer off. It stays off until someone turns it on again where it stands.",
    going: "is shutting down",
  },
};

function describe(err) {
  return err instanceof ApiError ? err.message : "Something went wrong.";
}

export function mountPower(page, { system } = {}) {
  let status = null;
  let destroyed = false;
  const overlays = new Set();
  const name = (system && system.hostname) || "this computer";
  const guards = createGuards({ elevated: () => !!(status && status.elevated), loaded: () => status !== null });

  const facts = h("p", { class: "sa-power-facts lg-muted" });
  const host = h("div", { class: "sa-power-host" });
  page.append(
    h("header", { class: "sa-page-head" }, [h("h1", { class: "sa-page-title", text: "Power" }), facts]),
    host,
  );
  if (system && typeof system.uptime_s === "number") {
    facts.textContent = `${name} · up ${duration(system.uptime_s)}`;
  }

  async function load() {
    host.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "loading", title: "Loading…" })]));
    try {
      status = await powerApi.status();
    } catch (err) {
      if (destroyed) return;
      host.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "error", title: "Power couldn't be loaded", text: describe(err) })]));
      return;
    }
    if (!destroyed) render();
  }

  function render() {
    const cards = Object.entries(ACTIONS).map(([action, a]) => {
      const btn = h("button", { class: `lg-btn ${action === "shutdown" ? "lg-btn-danger" : "lg-btn-primary"}`, attrs: { type: "button" } }, [icon(a.iconName), h("span", { text: `${a.label}…` })]);
      const how = status.how[action];
      const block = status.busy || (how ? undefined : "This computer has no shutdown, reboot or poweroff command that SimpleAdmin knows.");
      guards.guard(btn, () => confirm(action, btn), block);
      return h("section", { class: "lg-card sa-power-card" }, [
        h("h2", { class: "sa-power-title", text: a.label }),
        h("p", { text: a.text }),
        how
          ? h("p", { class: "lg-small lg-muted" }, [h("span", { text: "Runs " }), h("code", { text: how })])
          : h("p", { class: "lg-small lg-muted", text: "No command for this was found on this computer." }),
        h("div", { class: "sa-power-actions" }, [btn]),
      ]);
    });
    const note = h("div", { class: "lg-alert lg-alert-info sa-power-note", attrs: { role: "note" } }, [
      icon("info"),
      h("p", { text: "SimpleAdmin isn't a service: after a restart it doesn't start again by itself. To use it again, start it on the computer." }),
    ]);
    const busy = status.busy
      ? [h("div", { class: "lg-alert lg-alert-warn", attrs: { role: "note" } }, [icon("lock"), h("p", { text: status.busy })])]
      : [];
    host.replaceChildren(...busy, note, h("div", { class: "sa-power-cards" }, cards));
  }

  function confirm(action, trigger) {
    const a = ACTIONS[action];
    const id = uid("sa-pconf");
    const cancel = h("button", { class: "lg-btn", text: "Cancel", attrs: { type: "button" } });
    const ok = h("button", { class: `lg-btn ${action === "shutdown" ? "lg-btn-danger" : "lg-btn-primary"}`, text: `${a.label} ${name}`, attrs: { type: "button" } });
    const dialog = h("dialog", { class: "lg-modal sa-proc-modal", attrs: { "aria-labelledby": id } }, [
      h("h2", { class: "lg-modal-title", text: `${a.label} ${name}?`, attrs: { id } }),
      h("div", { class: "lg-modal-body sa-modal-body" }, [
        h("p", { class: "sa-modal-text", text: a.text }),
        h("p", { class: "sa-modal-text lg-muted", text: "SimpleAdmin stops too, and doesn't start again by itself." }),
      ]),
      h("div", { class: "lg-modal-actions" }, [cancel, ok]),
    ]);
    cancel.addEventListener("click", () => close(dialog));
    ok.addEventListener("click", () => {
      close(dialog);
      run(action);
    });
    open(dialog, trigger);
    cancel.focus();
  }

  async function run(action) {
    const a = ACTIONS[action];
    try {
      await powerApi.request(action);
    } catch (err) {
      if (!destroyed) toast(describe(err), { type: "bad" });
      if (err instanceof ApiError && err.code === "busy") load();
      return;
    }
    if (destroyed) return;
    host.replaceChildren(h("section", { class: "lg-card" }, [state({
      kind: "success",
      iconName: "power",
      title: `${name} ${a.going}`,
      text: "This page loses its connection in a moment. SimpleAdmin doesn't start again by itself: start it on the computer to use it again.",
    })]));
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
