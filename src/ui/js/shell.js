// The signed-in app: sidebar (bottom bar on phones), the current section, and the footer with the
// version, hostname, privilege badge, Sessions, Log out and Stop SimpleAdmin. In read-only mode
// (READ_ONLY) a banner above the section says so, rights.js locks every change control and the
// Terminal shows why it is off.
//   startShell(root, {onLoggedOut(notice?), onStopped()})
// The shell owns the one /ws/stats stream: it keeps the last 150 frames for the dashboard, feeds
// the idle countdown, and when the socket closes without a logout it asks /api/session whether the
// server is gone (stopped) or the session ended (back to login). With the dashboard turned off in
// FEATURES there is no stream (the server refuses it); the countdown then runs from the last request.
import { request, openStats, onActivity, onSessionEnded, onStopping, ApiError } from "./api.js";
import { h, icon, state } from "./dom.js";
import { mark } from "./graphics.js";
import { startIdleWatch } from "./idle.js";
import { holdForUnsaved } from "./editor.js";
import { mountDashboard } from "./dashboard.js";
import { mountUsers } from "./users.js";
import { mountSecurity } from "./security.js";
import { mountFiles } from "./files.js";
import { mountProcesses } from "./processes.js";
import { mountServices } from "./services.js";
import { mountPower } from "./power.js";
import { mountUpdates } from "./updates.js";
import { mountLogs } from "./logs.js";
import { createTerminal } from "./terminal.js";
import { openSessions } from "./sessions.js";
import { READ_ONLY_TEXT, setReadOnly } from "./rights.js";

// The graphs keep 5 minutes, whatever DASHBOARD_REFRESH_SECONDS is (150 frames at the default 2 s).
const HISTORY_S = 300;
const historyFrames = (sys) => Math.max(10, Math.ceil(HISTORY_S / ((sys && sys.refresh && sys.refresh.dashboard_s) || 2)));

const SECTIONS = [
  { id: "dashboard", label: "Dashboard", icon: "overview", feature: "dashboard" },
  { id: "files", label: "Files", icon: "folder", feature: "files" },
  { id: "processes", label: "Processes", icon: "activity", feature: "processes" },
  { id: "terminal", label: "Terminal", icon: "terminal", feature: "terminal",
    text: "A real shell on this computer, right in the browser." },
  { id: "services", label: "Services", icon: "service", feature: "services",
    text: "Start, stop and restart system services, and see whether each one is running." },
  { id: "logs", label: "Logs", icon: "file", feature: "logs",
    text: "Search the system log and SimpleAdmin's own record." },
  { id: "users", label: "Users", icon: "users", feature: "users" },
  { id: "security", label: "Security", icon: "shield", feature: "security" },
  { id: "updates", label: "Updates", icon: "download", feature: "updates",
    text: "See which updates are waiting and install them." },
  { id: "power", label: "Power", icon: "power", feature: "power",
    text: "Restart or shut down this computer." },
];

const RECONNECT_TRIES = 3;

export async function startShell(root, { onLoggedOut, onStopped }) {
  let system = null;
  let stream = null;
  let idle = null;
  let ended = false;            // logged out, stopped or session gone: ignore late socket events
  let stopping = false;         // the page ended (or is held) because SimpleAdmin stopped
  let tries = 0;
  let reconnectTimer = null;
  let sessionEstimate = null;   // {value, at}: this browser's login, like idleEstimate
  let idleEstimate = null;      // {value, at}: seconds left at a moment (performance.now())
  let view = null;              // the mounted section: {destroy()}
  let reveal = null;            // a file for Files to open at and mark (from Go to file)
  let terminal = null;          // the Terminal, kept while the page is open so its shell lives on
  let sessionsDialog = null;    // the open Sessions dialog: {close()}
  const frames = [];
  const listeners = new Set();
  const streamState = { error: false };

  // ---- loading and error before the shell exists --------------------------------------------
  async function load() {
    root.replaceChildren(h("main", { class: "sa-boot", attrs: { id: "main" } }, [
      state({ kind: "loading", title: "Loading SimpleAdmin…" }),
    ]));
    try {
      system = await request("GET", "/api/system");
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) return onLoggedOut();
      if (err instanceof ApiError && (err.code === "network" || err.code === "stopping")) return end(onStopped);
      const retry = h("button", { class: "lg-btn", text: "Try again", attrs: { type: "button" }, on: { click: load } });
      root.replaceChildren(h("main", { class: "sa-boot", attrs: { id: "main" } }, [
        state({ kind: "error", title: "Couldn't load this computer's details", text: err.message, actions: [retry] }),
      ]));
      retry.focus();
      return undefined;
    }
    setReadOnly(system.read_only === true);
    // Loading /api/system was activity: start the estimate here, frames refine it.
    if (system.idle_timeout_s > 0) idleEstimate = { value: system.idle_timeout_s, at: performance.now() };
    if (system.session_timeout_s > 0) sessionEstimate = { value: system.session_timeout_s, at: performance.now() };
    build();
    if (dashboardOn()) connect();
    idle = startIdleWatch(idleRemaining, keepRunning);
    return undefined;
  }

  // "Keep running": a 401 means the session has already ended, so go back to login.
  async function keepRunning() {
    try {
      await request("POST", "/api/keepalive");
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        sessionGone();
        return;
      }
      if (ended) return; // stopping: the Stopped screen is already up
      throw err;
    }
  }

  // ---- the idle estimate --------------------------------------------------------------------
  const left = (e) => (!e || e.value === null || e.value === undefined ? null : e.value - (performance.now() - e.at) / 1000);
  // Whichever runs out first: the server (IDLE_TIMEOUT_MINUTES) or this browser's login.
  function idleRemaining() {
    const server = left(idleEstimate);
    const mine = left(sessionEstimate);
    if (mine !== null && (server === null || mine < server)) return { s: mine, session: true };
    return server;
  }
  onActivity(() => {
    // Every authenticated request restarts the server's idle timer.
    if (system && system.idle_timeout_s > 0) idleEstimate = { value: system.idle_timeout_s, at: performance.now() };
    if (system && system.session_timeout_s > 0) sessionEstimate = { value: system.session_timeout_s, at: performance.now() };
  });
  // The login has ended: to the login form, unless an editor holds unsaved changes, which then
  // stays open with "Log in again" so they can be copied first. Only the editor stays: the rest of
  // SimpleAdmin leaves the page at once, and after HOLD_MS the login form comes anyway, so an
  // unattended browser doesn't keep showing this computer.
  const HOLD_MS = 10 * 60_000;
  let holding = false;
  function sessionGone() {
    if (ended || holding) return undefined;
    const go = () => end(() => onLoggedOut("Your session ended. Log in again to continue."));
    return holdOr(go, "session", "Your session ended", "Copy your unsaved changes from the editor, then log in again.");
  }
  // SimpleAdmin is stopping: the Stopped screen, after an editor with unsaved text is done.
  function stopped() {
    if (ended || holding) return undefined;
    stopping = true;
    return holdOr(() => end(onStopped), "stopped", "SimpleAdmin has stopped", "Copy your unsaved changes from the editor: they can't be saved now.");
  }
  // go() now, or, when an editor holds unsaved text, keep only the editor until it is closed
  // (or HOLD_MS has passed) and then go().
  function holdOr(go, reason, title, text) {
    if (holdForUnsaved(go, reason)) {
      holding = true;
      clearTimeout(reconnectTimer);
      if (stream) stream.close();
      stream = null;
      if (idle) idle.stop();
      if (terminal) terminal.destroy();
      terminal = null;
      if (sessionsDialog) sessionsDialog.close();
      sessionsDialog = null;
      window.removeEventListener("hashchange", route);
      root.replaceChildren(h("main", { class: "sa-boot", attrs: { id: "main" } }, [
        state({ kind: "empty", title, text }),
      ]));
      setTimeout(go, HOLD_MS);
      return undefined;
    }
    return go();
  }
  // Any request answered "not logged in" (the session timed out) goes back to the login form.
  onSessionEnded(() => {
    // Before the shell is built (system not loaded yet), load() itself shows the login form.
    if (!ended && system) sessionGone();
  });

  // Any request answered 503 "stopping" (it reached SimpleAdmin as it stopped): the Stopped screen.
  onStopping(() => {
    // Taken over only by this page's own stop: after a logout the login form handles its errors.
    if (stopping) return true;
    if (holding) return true;
    if (ended || !system) return false; // still loading: load() shows Stopped from the error
    stopped();
    return true;
  });

  // ---- the stats stream ---------------------------------------------------------------------
  function connect() {
    if (ended || holding) return;
    clearTimeout(reconnectTimer);
    if (stream) stream.close();
    stream = openStats(onFrame, onStreamClosed);
  }

  function onFrame(frame) {
    tries = 0;
    if (streamState.error) {
      streamState.error = false;
      for (const fn of listeners) fn({ type: "recovered" });
    }
    if ("idle_remaining_s" in frame) idleEstimate = { value: frame.idle_remaining_s, at: performance.now() };
    if ("session_remaining_s" in frame) sessionEstimate = { value: frame.session_remaining_s, at: performance.now() };
    frames.push(frame);
    const keep = historyFrames(system);
    if (frames.length > keep) frames.splice(0, frames.length - keep);
    for (const fn of listeners) fn({ type: "frame", frame });
  }

  async function onStreamClosed() {
    stream = null;
    if (ended || holding) return;
    let session;
    try {
      session = await request("GET", "/api/session");
    } catch {
      // nobody answers: the server has stopped (an editor with unsaved text is held first)
      return stopped();
    }
    if (ended || holding) return undefined;
    if (!session || !session.authenticated) return sessionGone();
    tries += 1;
    if (tries <= RECONNECT_TRIES) {
      reconnectTimer = setTimeout(connect, 1000 * tries);
    } else {
      streamState.error = true;
      for (const fn of listeners) fn({ type: "error" });
    }
    return undefined;
  }

  const statsApi = {
    frames,
    subscribe(fn) {
      listeners.add(fn);
      return () => listeners.delete(fn);
    },
    get error() { return streamState.error; },
    retry() {
      tries = 0;
      streamState.error = false;
      connect();
    },
  };

  // ---- leaving: logout, stop, session gone --------------------------------------------------
  function end(next) {
    if (ended) return undefined;
    ended = true;
    if (next === onStopped) stopping = true;
    clearTimeout(reconnectTimer);
    if (stream) stream.close();
    stream = null;
    if (idle) idle.stop();
    if (view) view.destroy();
    if (terminal) terminal.destroy();
    terminal = null;
    if (sessionsDialog) sessionsDialog.close();
    sessionsDialog = null;
    onActivity(null);
    window.removeEventListener("hashchange", route);
    return next();
  }

  async function logout(button) {
    button.disabled = true;
    try {
      await request("POST", "/api/logout");
    } catch (err) {
      if (err.code === "network") return stopped();
      if (ended) return undefined; // stopping: the Stopped screen is already up
      if (err.status !== 401) {
        button.disabled = false;
        LadaGlass.toast("Couldn't log out", { type: "bad", description: err.message });
        return undefined;
      }
    }
    return end(() => onLoggedOut("You're logged out."));
  }

  async function stop(button) {
    const ok = await LadaGlass.confirm({
      title: "Stop SimpleAdmin?",
      body: `SimpleAdmin on ${system.hostname} stops and this page stops working. To use it again, start the script on that computer.`,
      confirmLabel: "Stop SimpleAdmin",
      cancelLabel: "Keep running",
      danger: true,
    });
    if (!ok) return undefined;
    button.disabled = true;
    try {
      await request("POST", "/api/stop");
    } catch (err) {
      if (ended) return undefined; // stopping: the Stopped screen is already up
      if (err.code !== "network") {
        button.disabled = false;
        LadaGlass.toast("Couldn't stop SimpleAdmin", { type: "bad", description: err.message });
        return undefined;
      }
    }
    return end(onStopped);
  }

  // ---- layout -------------------------------------------------------------------------------
  let sectionHost = null;
  const navLinks = [];

  // Files at a file's folder, with the file marked (rel is relative to FILE_ROOT).
  function goToFile(rel) {
    reveal = rel;
    if (location.hash === "#/files") route();
    else location.hash = "#/files";
  }

  function dashboardOn() {
    return visibleSections().some((sec) => sec.id === "dashboard");
  }

  function visibleSections() {
    const features = (system && system.features) || {};
    return SECTIONS.filter((sec) => !sec.feature || features[sec.feature] !== false);
  }

  function navItem(sec, cls) {
    // aria-label: on phones the bottom bar shows only icons (the active tab keeps its text).
    const link = h("a", { class: cls, attrs: { href: `#/${sec.id}`, "data-section": sec.id, "aria-label": sec.label } }, [
      icon(sec.icon),
      h("span", { class: "sa-nav-label", text: sec.label }),
    ]);
    navLinks.push(link);
    return link;
  }

  function build() {
    const sections = visibleSections();
    const logoutBtn = h("button", { class: "lg-btn lg-btn-ghost sa-footer-btn", attrs: { type: "button" } }, [icon("logout"), "Log out"]);
    logoutBtn.addEventListener("click", () => logout(logoutBtn));
    const stopBtn = h("button", { class: "lg-btn lg-btn-danger sa-footer-btn", attrs: { type: "button" } }, [icon("power"), "Stop SimpleAdmin"]);
    stopBtn.addEventListener("click", () => stop(stopBtn));
    const sessionsBtn = h("button", { class: "lg-btn lg-btn-ghost sa-footer-btn", attrs: { type: "button", "aria-haspopup": "dialog" } }, [icon("key"), "Sessions"]);
    sessionsBtn.addEventListener("click", () => {
      sessionsDialog = openSessions(sessionsBtn);
    });

    sectionHost = h("div", { class: "sa-section" });
    const sidebar = h("aside", { class: "lg-sidebar sa-sidebar" }, [
      h("div", { class: "lg-brand sa-brand" }, [h("span", { class: "lg-mark sa-mark" }, [mark()]), h("span", { text: "SimpleAdmin" })]),
      h("nav", { class: "lg-nav sa-nav", attrs: { "aria-label": "Sections" } }, sections.map((sec) => navItem(sec, "sa-nav-link"))),
    ]);
    const tabbar = h("nav", { class: "sa-tabbar", attrs: { "aria-label": "Sections" } },
      sections.map((sec) => navItem(sec, "sa-tab")));
    // data-more: which edges of the phone bar can still be scrolled to (the CSS fades them)
    const edges = () => {
      const more = [];
      if (tabbar.scrollLeft > 1) more.push("start");
      if (tabbar.scrollLeft + tabbar.clientWidth < tabbar.scrollWidth - 1) more.push("end");
      if (tabbar.getAttribute("data-more") !== more.join(" ")) tabbar.setAttribute("data-more", more.join(" "));
    };
    tabbar.addEventListener("scroll", edges, { passive: true });
    window.addEventListener("resize", edges);
    requestAnimationFrame(edges);
    const footer = h("footer", { class: "sa-footer" }, [
      h("div", { class: "sa-footer-info" }, [
        h("span", { class: "sa-footer-item", text: `Version ${system.version}` }),
        h("span", { class: "sa-footer-item sa-footer-host" }, [mark(), h("span", { text: system.hostname })]),
        system.elevated
          ? h("span", { class: "lg-badge lg-badge-warn sa-role", text: "Administrator" })
          : h("span", { class: "lg-badge sa-role", text: "Standard user" }),
      ]),
      h("div", { class: "sa-footer-actions" }, [sessionsBtn, logoutBtn, stopBtn]),
    ]);
    const banner = system.read_only === true
      ? h("div", { class: "lg-alert lg-alert-info sa-read-only-banner", attrs: { role: "note" } }, [
        icon("lock"),
        h("p", {}, [h("strong", { text: "Read-only mode" }), "You can look but not change anything. READ_ONLY in SimpleAdmin's settings turns it off."]),
      ])
      : null;
    const main = h("main", { class: "sa-main", attrs: { id: "main", tabindex: "-1" } }, [banner, sectionHost]);
    const skip = h("a", { class: "sa-skip lg-btn", text: "Skip to content", attrs: { href: "#main" } });
    skip.addEventListener("click", (event) => {
      event.preventDefault();
      main.focus();
    });
    root.replaceChildren(
      skip,
      h("div", { class: "sa-app" }, [sidebar, h("div", { class: "sa-content" }, [main, footer])]),
      tabbar,
    );
    window.addEventListener("hashchange", route);
    route();
  }

  function current() {
    const id = (location.hash.match(/^#\/([a-z]+)(?:\?.*)?$/) || [])[1];
    const sections = visibleSections();
    return sections.find((sec) => sec.id === id) || sections[0] || null;
  }

  function route(event) {
    const sec = current();
    for (const link of navLinks) {
      if (sec && link.dataset.section === sec.id) {
        link.setAttribute("aria-current", "page");
        // The phone bar scrolls inside itself when the sections don't all fit: keep the active one in view.
        if (link.classList.contains("sa-tab") && link.scrollIntoView) link.scrollIntoView({ inline: "nearest", block: "nearest" });
      }
      else link.removeAttribute("aria-current");
    }
    if (view) view.destroy();
    view = null;
    document.title = sec ? `${sec.label} – SimpleAdmin` : "SimpleAdmin";
    const page = h("div", { class: "sa-page" });
    sectionHost.replaceChildren(page);
    // Section transition: restart the entrance animation on each change (none under reduced motion).
    sectionHost.classList.remove("sa-enter");
    void sectionHost.offsetWidth;
    sectionHost.classList.add("sa-enter");
    if (!sec) {
      page.append(
        h("header", { class: "sa-page-head" }, [h("h1", { class: "sa-page-title", text: "SimpleAdmin" })]),
        h("section", { class: "lg-card sa-later" }, [
          state({
            kind: "empty",
            iconName: "overview",
            title: "Every section is turned off",
            text: "FEATURES in the settings at the top of the SimpleAdmin file turns every section off. Turn one on there and start SimpleAdmin again.",
          }),
        ]),
      );
    } else if (sec.id === "dashboard") {
      view = mountDashboard(page, { system, stats: statsApi });
    } else if (sec.id === "users") {
      view = mountUsers(page, { os: system && system.os });
    } else if (sec.id === "files") {
      view = mountFiles(page, { editor: !(system && system.features && system.features.editor === false), reveal, elevated: !!(system && system.elevated) });
      reveal = null;
    } else if (sec.id === "security") {
      view = mountSecurity(page);
    } else if (sec.id === "services") {
      view = mountServices(page, { goToFile: visibleSections().some((x) => x.id === "files") ? goToFile : null });
    } else if (sec.id === "updates") {
      view = mountUpdates(page, { os: system && system.os });
    } else if (sec.id === "power") {
      view = mountPower(page, { system });
    } else if (sec.id === "logs") {
      view = mountLogs(page, { os: system && system.os, params: new URLSearchParams(location.hash.split("?").slice(1).join("?")) });
    } else if (sec.id === "processes") {
      view = mountProcesses(page, {
        // Starting a command is as strong as the terminal: off with it, and in read-only mode.
        // The Windows server says so itself while its Terminal isn't built (start_commands).
        os: system.os,
        canStart: (typeof system.start_commands === "boolean" ? system.start_commands
          : !(system.features && system.features.terminal === false)) && system.read_only !== true,
        refreshMs: ((system && system.refresh && system.refresh.processes_s) || 3) * 1000,
        goToFile: visibleSections().some((s) => s.id === "files") ? goToFile : null,
      });
    } else if (sec.id === "terminal" && system.read_only === true) {
      page.append(
        h("header", { class: "sa-page-head" }, [h("h1", { class: "sa-page-title", text: sec.label })]),
        h("section", { class: "lg-card sa-later" }, [
          state({ kind: "empty", iconName: "lock", title: "The terminal is off in read-only mode", text: READ_ONLY_TEXT }),
        ]),
      );
    } else if (sec.id === "terminal") {
      if (!terminal) terminal = createTerminal({ os: system.os, osVersion: system.os_version });
      terminal.attach(page);
      const shown = terminal;
      view = { destroy: () => shown.detach() };
    } else {
      page.append(
        h("header", { class: "sa-page-head" }, [h("h1", { class: "sa-page-title", text: sec.label })]),
        h("section", { class: "lg-card sa-later" }, [
          state({ kind: "empty", iconName: sec.icon, title: "Coming in a later version", text: sec.text }),
        ]),
      );
    }
    if (event) {
      const heading = page.querySelector("h1");
      if (heading) {
        heading.setAttribute("tabindex", "-1");
        heading.focus({ preventScroll: true });
      }
    }
  }

  await load();
}
