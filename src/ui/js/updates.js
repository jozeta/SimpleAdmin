// Updates: the updates waiting from each package tool on this computer (GET /api/updates). A
// check runs on the server in the background; the page asks for one when there has been none
// and looks again every few seconds while it runs. Every value from the server is rendered with
// textContent.
//   mountUpdates(page) -> {destroy()}
import { ApiError, updatesApi } from "./api.js";
import { h, icon, state } from "./dom.js";

const POLL_MS = 3000;
const SHOW_FIRST = 25;  // a long list (Homebrew) shows this many until "Show all"

// 24-hour clock whatever the locale.
const timeFmt = new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit", hourCycle: "h23" });

function describe(err) {
  return err instanceof ApiError ? err.message : "Something went wrong.";
}

export function mountUpdates(page) {
  let destroyed = false;
  let timer = null;
  let asked = false;
  let rendered = false;  // a result is on the page
  const expanded = new Set();

  const again = h("button", { class: "lg-btn", attrs: { type: "button" } }, [icon("refresh"), h("span", { text: "Check again" })]);
  again.addEventListener("click", () => check());
  const summary = h("p", { class: "sa-upd-summary", attrs: { "aria-live": "polite" } });
  const host = h("div", { class: "sa-upd-host" });
  page.append(
    h("header", { class: "sa-page-head" }, [h("h1", { class: "sa-page-title", text: "Updates" }), again]),
    summary,
    host,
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
  }

  function schedule() {
    clearTimeout(timer);
    if (!destroyed) timer = setTimeout(() => load(true), POLL_MS);
  }

  function render(body) {
    if (destroyed) return;
    again.disabled = !!body.checking;
    const sources = Array.isArray(body.sources) ? body.sources : [];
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
      host.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "loading", title: "Checking for updates…", text: "Each package tool is asked in turn; Apple's Software Update can take a minute." })]));
      return;
    }
    const parts = [];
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

  function row(u) {
    const version = u.current && u.available ? `${u.current} → ${u.available}` : (u.available || "");
    const badges = [];
    if (u.security) badges.push(h("span", { class: "lg-badge lg-badge-bad", text: "Security" }));
    if (u.restart) badges.push(h("span", { class: "lg-badge", text: "Restarts" }));
    return h("li", { class: "sa-upd-row" }, [
      h("span", { class: "sa-upd-name", text: String(u.name) }),
      h("span", { class: "sa-upd-version lg-muted", text: String(version) }),
      badges.length ? h("span", { class: "sa-upd-badges" }, badges) : null,
    ]);
  }

  host.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "loading", title: "Loading…" })]));
  load();
  return {
    destroy() {
      destroyed = true;
      clearTimeout(timer);
    },
  };
}
