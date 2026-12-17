// The login screen. showLogin(root, {version, notice, onLoggedIn}) replaces root's content with the
// form; onLoggedIn() runs after a successful POST /api/login. notice is an optional line shown
// above the form (e.g. after the session ended).
import { request } from "./api.js";
import { h } from "./dom.js";
import { machine } from "./graphics.js";

function errorText(err) {
  if (err.code === "wrong_password") {
    return "Wrong password. Use the PASSWORD set at the top of the SimpleAdmin script on that computer.";
  }
  if (err.code === "too_many_attempts") {
    const wait = Math.ceil(Number(err.data.retry_after) || 30);
    return `Too many wrong passwords. Wait ${wait} seconds, then try again.`;
  }
  if (err.code === "network") return "SimpleAdmin isn't answering. Check that it's still running on the computer.";
  return `Couldn't log in: ${err.message}`;
}

export function showLogin(root, { version, notice, onLoggedIn }) {
  document.title = "Log in – SimpleAdmin";
  const input = h("input", {
    class: "lg-input sa-login-input",
    attrs: { id: "sa-password", type: "password", name: "password", autocomplete: "current-password", required: false, autofocus: true },
  });
  const error = h("p", { class: "sa-login-error", attrs: { role: "alert", id: "sa-login-error" } });
  const button = h("button", { class: "lg-btn lg-btn-primary sa-login-button", text: "Log in", attrs: { type: "submit" } });

  const form = h("form", { class: "sa-login-form", attrs: { novalidate: true } }, [
    h("div", { class: "lg-field" }, [
      h("label", { text: "Password", attrs: { for: "sa-password" } }),
      input,
    ]),
    error,
    button,
  ]);

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    button.disabled = true;
    button.textContent = "Logging in…";
    error.textContent = "";
    input.removeAttribute("aria-invalid");
    input.removeAttribute("aria-describedby");
    try {
      await request("POST", "/api/login", { password: input.value });
      onLoggedIn();
    } catch (err) {
      error.textContent = errorText(err);
      input.setAttribute("aria-invalid", "true");
      input.setAttribute("aria-describedby", "sa-login-error");
      button.disabled = false;
      button.textContent = "Log in";
      input.value = "";
      input.focus();
    }
  });

  const card = h("main", { class: "lg-card sa-login lg-enter", attrs: { id: "main" } }, [
    h("div", { class: "sa-login-art" }, [machine()]),
    h("h1", { class: "sa-login-title", text: "SimpleAdmin" }),
    h("p", { class: "sa-login-lead", text: "Log in to manage this computer." }),
    notice ? h("p", { class: "lg-alert lg-alert-info sa-login-notice", attrs: { role: "status" } }, [notice]) : null,
    form,
  ]);
  const footer = h("footer", { class: "sa-login-footer lg-muted lg-small", text: version ? `Version ${version}` : "" });
  root.replaceChildren(h("div", { class: "sa-login-page" }, [card, footer]));
  input.focus();
}
