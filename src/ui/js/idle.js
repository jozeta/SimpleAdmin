// The idle countdown. startIdleWatch(getRemaining, onKeepRunning) checks getRemaining() (seconds
// until the server stops for inactivity, or null when it never does) once a second. At 120 s or
// less it shows a Låda Glass toast with a live countdown and a "Keep running" button, which calls
// onKeepRunning() (the caller posts /api/keepalive). The toast leaves once more than 120 s remain.
// Screen readers hear the warning when it appears and then every 30 s, not every tick.
// getRemaining() may instead return {s, session: true} when this browser's login
// (SESSION_TIMEOUT_MINUTES) runs out first: then the toast says "You'll be logged out in" and its
// button is "Stay logged in". Returns {stop()}.
import { h, clock } from "./dom.js";

export const WARN_AT = 120;

export function startIdleWatch(getRemaining, onKeepRunning) {
  let toast = null;
  let timeEl = null;
  let live = null;
  let button = null;
  let lastSpoken = null;
  let session = false;   // what the shown toast is about
  let before = null;      // where the keyboard focus was before the toast took it
  let sizeWatch = null;   // keeps --sa-idle-h up to date while the toast shows

  // Someone typing in a field keeps the focus (a key press there shouldn't land on the button).
  const typing = (el) => Boolean(el && el.matches("input, textarea, select, [contenteditable], .xterm-helper-textarea"));

  function show(remaining) {
    timeEl = h("span", { class: "sa-idle-time", text: clock(remaining) });
    live = h("span", { class: "lg-sr-only", attrs: { "aria-live": "assertive", "aria-atomic": "true" } });
    button = h("button", {
      class: "lg-btn lg-btn-primary",
      text: session ? "Stay logged in" : "Keep running",
      attrs: { type: "button" },
      on: { click: keepRunning },
    });
    toast = h("div", { class: "lg-toast lg-warn sa-idle-toast", attrs: { role: "region", "aria-label": session ? "Session timeout" : "Idle timeout" } }, [
      h("span", { class: "lg-toast-icon" }, [h("span", { class: "sa-i sa-i-clock", attrs: { "aria-hidden": "true" } })]),
      h("div", { class: "lg-toast-body" }, [
        h("strong", { class: "lg-toast-title", attrs: { "aria-hidden": "true" } }, [session ? "You'll be logged out in " : "SimpleAdmin stops in ", timeEl]),
        h("span", { class: "lg-toast-description", text: session
          ? "Nothing has happened in this browser for a while, so it will ask for the password again."
          : "Nothing has happened here for a while, so it will stop to keep this computer safe." }),
        h("span", { class: "sa-idle-actions" }, [button]),
      ]),
      live,
    ]);
    document.body.append(toast);
    // Its height, for the CSS that lifts other toasts above it (--sa-idle-h on the root).
    const root = document.documentElement;
    const measure = () => { if (toast) root.style.setProperty("--sa-idle-h", `${toast.offsetHeight}px`); };
    measure();
    if (typeof ResizeObserver === "function") {
      sizeWatch = new ResizeObserver(measure);
      sizeWatch.observe(toast);
    }
    lastSpoken = null;
    before = null;
    if (!typing(document.activeElement)) {
      before = document.activeElement;
      button.focus();
    }
  }

  function hide() {
    if (!toast) return;
    // (a button disabled while Keep running waits has dropped the focus to the page)
    const hadFocus = toast.contains(document.activeElement) || document.activeElement === document.body;
    toast.remove();
    toast = timeEl = live = button = null;
    if (sizeWatch) sizeWatch.disconnect();
    sizeWatch = null;
    document.documentElement.style.removeProperty("--sa-idle-h");
    if (hadFocus && before && before !== document.body) {
      // A list redrawn meanwhile has replaced the control: find its successor by its focus key,
      // or else go to the page itself (never the top of the document).
      const key = before.dataset && before.dataset.focusKey;
      const again = before.isConnected ? before
        : (key && document.querySelector(`[data-focus-key="${CSS.escape(key)}"]`)) || document.getElementById("main");
      if (again) again.focus();
    }
    before = null;
  }

  function speak(remaining) {
    const bucket = Math.ceil(remaining / 30);
    if (bucket === lastSpoken) return;
    lastSpoken = bucket;
    const t = Math.max(0, Math.ceil(remaining));
    const words = t >= 60 ? `${Math.round(t / 60)} minute${Math.round(t / 60) === 1 ? "" : "s"}` : `${t} seconds`;
    live.textContent = session
      ? `You'll be logged out in about ${words}. Choose Stay logged in to stay.`
      : `SimpleAdmin stops in about ${words}. Choose Keep running to stay.`;
  }

  async function keepRunning() {
    if (!button) return;
    button.disabled = true;
    try {
      await onKeepRunning();
      hide();   // a no-op when onKeepRunning already ended the watch (e.g. the session had ended)
    } catch {
      if (button) {
        button.disabled = false;
        live.textContent = "Couldn't reach SimpleAdmin. Try again.";
      }
    }
  }

  function tick() {
    const got = getRemaining();
    const remaining = got !== null && typeof got === "object" ? got.s : got;
    if (remaining === null || remaining === undefined || !Number.isFinite(remaining) || remaining > WARN_AT) {
      hide();
      return;
    }
    const isSession = Boolean(got && typeof got === "object" && got.session);
    if (toast && isSession !== session) hide();
    session = isSession;
    if (!toast) show(remaining);
    timeEl.textContent = clock(remaining);
    speak(remaining);
  }

  tick();
  const timer = setInterval(tick, 1000);
  return {
    stop() {
      clearInterval(timer);
      hide();
    },
  };
}
