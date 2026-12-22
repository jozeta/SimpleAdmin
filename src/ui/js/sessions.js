// The Sessions dialog (sidebar footer): every browser signed in to SimpleAdmin, with where it
// signed in from, its browser, when it signed in and was last active (24-hour local time), "This
// browser" marked, Sign out per other browser and Sign out all others, each after a confirmation.
// API: docs/api.md, "Sessions". Every value from the server goes in as text.
//   openSessions(trigger) -> {close()}
// When this browser's own session has ended (401), api.js tells the shell, which goes to the
// login form and closes this dialog.
import { ApiError, request } from "./api.js";
import { h, icon, state, isNotSupported, notSupported } from "./dom.js";

const toast = (title, opts) => LadaGlass.toast(title, opts);
const timeFmt = new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
const dayFmt = new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
let counter = 0;

// 09:41 today, "21 Dec, 09:41" on another day.
export function when(iso) {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "–";
  return d.toDateString() === new Date().toDateString() ? timeFmt.format(d) : dayFmt.format(d);
}

export function openSessions(trigger) {
  const titleId = `sa-sessions-${++counter}`;
  const closeBtn = h("button", { class: "lg-btn lg-btn-icon sa-modal-x", attrs: { type: "button", "aria-label": "Close", title: "Close" } }, [icon("x")]);
  const othersBtn = h("button", { class: "lg-btn lg-btn-danger", attrs: { type: "button" } }, [icon("logout"), h("span", { text: "Sign out all others" })]);
  const actions = h("div", { class: "lg-modal-actions" });  // othersBtn while there are others
  const body = h("div", { class: "lg-modal-body sa-modal-body sa-sessions-body" });
  const dialog = h("dialog", { class: "lg-modal sa-proc-modal sa-sessions", attrs: { "aria-labelledby": titleId } }, [
    h("header", { class: "sa-modal-head" }, [
      h("div", { class: "sa-modal-heading" }, [
        h("h2", { class: "lg-modal-title", text: "Sessions", attrs: { id: titleId } }),
        h("p", { class: "sa-proc-sub", text: "Browsers signed in to SimpleAdmin" }),
      ]),
      closeBtn,
    ]),
    body,
    actions,
  ]);
  let closed = false;
  const close = () => {
    if (!closed) LadaGlass.overlay.close(dialog, "");
  };
  closeBtn.addEventListener("click", close);
  othersBtn.addEventListener("click", () => endOthers());

  function describe(err) {
    return err instanceof ApiError ? err.message : String(err);
  }

  // This browser's session has ended: the shell takes it from here.
  const signedOut = (err) => err instanceof ApiError && err.status === 401;

  async function load(focusAfter) {
    body.replaceChildren(state({ kind: "loading", title: "Loading sessions…" }));
    actions.replaceChildren();
    let data;
    try {
      data = await request("GET", "/api/sessions");
    } catch (err) {
      if (closed || signedOut(err)) return;
      if (isNotSupported(err)) {
        body.replaceChildren(notSupported(err));
        if (focusAfter) closeBtn.focus();
        return;
      }
      const retry = h("button", { class: "lg-btn", text: "Try again", attrs: { type: "button" } });
      retry.addEventListener("click", () => load(true));
      body.replaceChildren(state({ kind: "error", title: "The sessions couldn't be loaded", text: describe(err), actions: [retry] }));
      if (focusAfter) retry.focus();
      return;
    }
    if (closed) return;
    render(data.sessions || []);
    if (focusAfter) (body.querySelector("button") || closeBtn).focus();
  }

  function render(sessions) {
    const others = sessions.filter((s) => !s.current);
    actions.replaceChildren(...(others.length ? [othersBtn] : []));
    const rows = sessions.map((s) => {
      const signOut = s.current ? null : h("button", {
        class: "lg-btn sa-session-end",
        attrs: { type: "button", "aria-label": `Sign out ${s.browser} at ${s.ip || "an unknown address"}` },
      }, [icon("logout"), h("span", { text: "Sign out" })]);
      if (signOut) signOut.addEventListener("click", () => endOne(s, signOut));
      return h("li", { class: "sa-session", attrs: { "data-current": s.current ? "true" : null } }, [
        h("div", { class: "sa-session-main" }, [
          h("span", { class: "sa-session-name" }, [
            h("span", { text: s.browser }),
            s.current ? h("span", { class: "lg-badge lg-badge-ok", text: "This browser" }) : null,
          ]),
          h("span", { class: "sa-session-sub lg-muted lg-small", text: `${s.ip || "Unknown address"} · signed in ${when(s.since)} · last active ${when(s.last_active)}` }),
        ]),
        signOut,
      ]);
    });
    const list = h("ul", { class: "sa-session-list", attrs: { "aria-label": "Signed-in browsers" } }, rows);
    if (others.length) body.replaceChildren(list);
    else body.replaceChildren(list, state({ kind: "empty", iconName: "shield-check", title: "No other browser is signed in", text: "Only this browser is signed in to SimpleAdmin." }));
  }

  async function endOne(s, btn) {
    const yes = await LadaGlass.confirm({
      title: `Sign out ${s.browser}?`,
      body: `${s.browser} at ${s.ip || "an unknown address"} is signed out at once: its open sections and terminals close, and it must log in again.`,
      confirmLabel: "Sign out",
      cancelLabel: "Cancel",
      danger: true,
    });
    if (!yes || closed) return;
    btn.setAttribute("aria-busy", "true");
    try {
      await request("POST", "/api/sessions/end", { id: s.id });
      toast(`${s.browser} signed out`, { type: "ok" });
    } catch (err) {
      if (signedOut(err)) return;
      if (!(err instanceof ApiError && err.status === 404)) {
        btn.removeAttribute("aria-busy");
        toast("Couldn't sign it out", { type: "bad", description: describe(err) });
        return;
      }
    }
    load(true);
  }

  async function endOthers() {
    const yes = await LadaGlass.confirm({
      title: "Sign out all other browsers?",
      body: "Every browser but this one is signed out at once: their open sections and terminals close, and they must log in again.",
      confirmLabel: "Sign out all others",
      cancelLabel: "Cancel",
      danger: true,
    });
    if (!yes || closed) return;
    othersBtn.setAttribute("aria-busy", "true");
    try {
      const result = await request("POST", "/api/sessions/end", { others: true });
      const n = (result && result.ended) || 0;
      toast(n === 1 ? "1 other browser signed out" : `${n} other browsers signed out`, { type: "ok" });
    } catch (err) {
      if (signedOut(err)) return;
      toast("Couldn't sign them out", { type: "bad", description: describe(err) });
    } finally {
      othersBtn.removeAttribute("aria-busy");
    }
    load(true);
  }

  document.body.append(dialog);
  LadaGlass.overlay.open(dialog, {
    trigger: trigger || document.activeElement,
    modal: true,
    onClose: () => {
      closed = true;
      dialog.remove();
    },
  });
  closeBtn.focus();
  load(false);
  return { close };
}
