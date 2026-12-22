// The Security section: a read-only list of checks (GET /api/security, docs/api.md "Security
// checks"). Checks that need attention come first; each shows its state as an icon and a word,
// what was found, and how to change it. Every value from the server is rendered with textContent.
import { securityApi, updatesApi } from "./api.js";
import { h, icon, state, isNotSupported, notSupported } from "./dom.js";

const STATES = {
  attention: { word: "Needs attention", badge: "lg-badge-warn", iconName: "alert", order: 0 },
  unknown: { word: "Can't tell", badge: "", iconName: "info", order: 1 },
  // "OK", not "On": for checks such as Automatic login or Guest account, good means off
  ok: { word: "OK", badge: "lg-badge-ok", iconName: "check-circle", order: 2 },
};

// 24-hour clock whatever the locale.
const timeFmt = new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23" });

function describe(err) {
  return (err && err.message) || "Something went wrong. Try again.";
}

const POLL_MS = 3000;  // while the updates check runs

export function mountSecurity(page) {
  let destroyed = false;
  let busy = false;
  let timer = null;
  let askUpdates = true;  // the first look asks only when there has been no check
  const again = h("button", { class: "lg-btn", attrs: { type: "button" } }, [icon("refresh"), h("span", { text: "Check again" })]);
  again.addEventListener("click", () => {
    askUpdates = "again";
    load();
  });
  const summary = h("p", { class: "sa-sec-summary", attrs: { "aria-live": "polite" } });
  const listHost = h("div");
  page.classList.add("sa-security-page");
  const intro = h("p", { class: "sa-sec-intro", text: "A quick look at this computer's basic protections and at SimpleAdmin's own settings. Nothing is changed from here." });
  page.append(
    h("header", { class: "sa-page-head" }, [h("h1", { class: "sa-page-title", text: "Security" }), again]),
    intro,
    summary,
    listHost,
  );

  // quiet: a look again while the updates check runs, without the loading state
  async function load(quiet = false) {
    if (busy) return;
    clearTimeout(timer);
    busy = true;
    again.disabled = true;
    if (!quiet) {
      summary.textContent = "";
      listHost.replaceChildren(state({ kind: "loading", title: "Checking…" }));
    }
    let body;
    try {
      body = await securityApi.checks(quiet);
    } catch (err) {
      if (destroyed) return;
      if (isNotSupported(err)) {
        again.remove();
        intro.remove();
        listHost.replaceChildren(notSupported(err));
        return;
      }
      const retry = h("button", { class: "lg-btn", text: "Try again", attrs: { type: "button" } });
      retry.addEventListener("click", () => load());
      listHost.replaceChildren(state({ kind: "error", title: "Couldn't run the checks", text: describe(err), actions: [retry] }));
      return;
    } finally {
      busy = false;
      again.disabled = false;
    }
    if (destroyed) return;
    render(body);
    followUpdates(body.updates);
  }

  // The Updates item comes from a check that runs on its own: ask for one when there has been
  // none, and look again until it ends.
  async function followUpdates(updates) {
    if (!updates || destroyed) return;
    const ask = askUpdates === "again" || (askUpdates && updates.checked_at === null);
    if (ask && !updates.checking) {
      askUpdates = false;
      try {
        updates = await updatesApi.check();
      } catch {
        return;  // the item keeps saying it hasn't been checked
      }
    }
    if (updates.checking && !destroyed) timer = setTimeout(() => load(true), POLL_MS);
  }

  function render(body) {
    const checks = (Array.isArray(body && body.checks) ? body.checks : [])
      .filter((c) => c && STATES[c.state])
      .map((c, i) => ({ c, i }))
      .sort((a, b) => STATES[a.c.state].order - STATES[b.c.state].order || a.i - b.i)
      .map(({ c }) => c);
    if (!checks.length) {
      listHost.replaceChildren(state({ kind: "empty", iconName: "shield", title: "No checks", text: "This system gave no checks to show." }));
      return;
    }
    const count = (s) => checks.filter((c) => c.state === s).length;
    const parts = [];
    if (count("attention")) parts.push(`${count("attention")} need${count("attention") === 1 ? "s" : ""} attention`);
    parts.push(`${count("ok")} OK`);
    if (count("unknown")) parts.push(`${count("unknown")} can't tell`);
    const when = typeof body.checked_at === "number" ? ` · Checked ${timeFmt.format(new Date(body.checked_at * 1000))}` : "";
    summary.textContent = parts.join(" · ") + when;
    listHost.replaceChildren(h("ul", { class: "sa-sec-list" }, checks.map(item)));
  }

  function item(c) {
    const st = STATES[c.state];
    return h("li", { class: `lg-card sa-sec-item sa-sec-${c.state}`, attrs: { "data-check": String(c.id) } }, [
      h("div", { class: "sa-sec-head" }, [
        h("h2", { class: "sa-sec-title", text: String(c.title) }),
        h("span", { class: `lg-badge ${st.badge}`.trim() }, [icon(st.iconName, "sa-badge-i"), st.word]),
      ]),
      h("p", { class: "sa-sec-detail", text: String(c.detail) }),
      c.how ? h("p", { class: "sa-sec-how", text: String(c.how) }) : null,
    ]);
  }

  load();
  return {
    destroy() {
      destroyed = true;
      clearTimeout(timer);
    },
  };
}
