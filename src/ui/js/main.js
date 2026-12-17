// Start-up: ask the server whether this browser is logged in, then show the login screen or the
// app. Also the "stopped" screen, shown when the server has gone away.
import { request } from "./api.js";
import { h, icon } from "./dom.js";
import { showLogin } from "./login.js";
import { startShell } from "./shell.js";

const STOPPED_TEXT = "SimpleAdmin has stopped. Start it again on the machine, then reload this page.";
const root = document.getElementById("app");
let version = "";

function showStopped() {
  document.title = "Stopped – SimpleAdmin";
  const reload = h("button", { class: "lg-btn lg-btn-primary", text: "Reload", attrs: { type: "button" } });
  reload.addEventListener("click", () => location.reload());
  root.replaceChildren(h("main", { class: "sa-stopped-page", attrs: { id: "main" } }, [
    h("section", { class: "lg-card sa-stopped lg-enter" }, [
      h("div", { class: "lg-state lg-state-empty", attrs: { role: "status" } }, [
        h("span", { class: "lg-state-icon" }, [icon("power", "sa-i-l")]),
        h("h1", { class: "lg-state-title", text: "Stopped" }),
        h("p", { class: "lg-state-text", text: STOPPED_TEXT }),
        h("div", { class: "lg-state-actions" }, [reload]),
      ]),
    ]),
    version ? h("p", { class: "lg-muted lg-small sa-login-footer", text: `Version ${version}` }) : null,
  ]));
  reload.focus();
}

function toLogin(notice) {
  showLogin(root, { version, notice, onLoggedIn: toApp });
}

function toApp() {
  startShell(root, { onLoggedOut: toLogin, onStopped: showStopped });
}

async function boot() {
  let session;
  try {
    session = await request("GET", "/api/session");
  } catch {
    showStopped();
    return;
  }
  version = (session && session.version) || "";
  if (session && session.authenticated) toApp();
  else toLogin();
}

boot();
