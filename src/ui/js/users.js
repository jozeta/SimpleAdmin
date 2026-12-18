// The Users section: the accounts on this computer, their groups, and the changes an administrator
// can make (new user, groups, password, lock, delete). API: docs/api.md, "Users and groups".
//   mountUsers(page, {os}) -> {destroy()}   os: "Linux" or "macOS", from /api/system
// Every name and message from the server goes in as text (textContent via h()); passwords live
// only in a password field, are sent once in a request body, and are cleared when the form closes.
// Without administrator rights the list still works; every change action stays focusable but
// greyed (aria-disabled) with a lock icon, and activating one explains why in a toast.
import { ApiError, usersApi } from "./api.js";
import { h, icon, state } from "./dom.js";

const NAME_RE = /^[a-z_][a-z0-9_-]{0,31}$/;
const NEEDS_ADMIN = "This needs administrator rights. Start SimpleAdmin as administrator (Windows) or with sudo (macOS/Linux).";
const BANNER = "Run SimpleAdmin as administrator / root to manage users.";
const NEEDS_HTTPS = "Use HTTPS to set passwords from another device.";
const NOT_LOADED = "Users couldn't be loaded. Try Retry.";
const CURRENT_REASON = "You can't lock or delete the account SimpleAdmin runs as.";
const PASSWORD_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789";
const PASSWORD_LENGTH = 16;
const MAX_CHIPS = 3;
// Linux groups whose members can make themselves root (docker/lxd/libvirt run privileged
// containers or VMs, disk reads raw disks, shadow reads password hashes, root owns system files).
// Joining one gets the same "full control" confirmation as an administrator group.
const ROOT_EQUIVALENT_GROUPS = ["docker", "lxd", "disk", "shadow", "libvirt", "root"];

let counter = 0;
const uid = (prefix) => `${prefix}-${++counter}`;
const toast = (title, opts) => LadaGlass.toast(title, opts);

// 16 characters from letters and digits, drawn with rejection sampling so each is uniform.
export function generatePassword() {
  const limit = Math.floor(2 ** 32 / PASSWORD_CHARS.length) * PASSWORD_CHARS.length;
  const buf = new Uint32Array(1);
  let out = "";
  while (out.length < PASSWORD_LENGTH) {
    crypto.getRandomValues(buf);
    if (buf[0] < limit) out += PASSWORD_CHARS[buf[0] % PASSWORD_CHARS.length];
  }
  return out;
}

function describe(err) {
  if (!(err instanceof ApiError)) return "Something went wrong.";
  if (err.code === "needs_https") return NEEDS_HTTPS;
  if (err.code === "not_elevated") return NEEDS_ADMIN;
  return err.message;
}

export function mountUsers(page, { os } = {}) {
  let data = null;               // the last good GET /api/users
  let showSystem = false;
  let query = "";
  let destroyed = false;
  let drawerView = null;         // {name, dialog, render()} while a user's drawer is open
  const overlays = new Set();    // every dialog this section opened, removed on destroy
  const loaded = () => !!data;
  const elevated = () => !!(data && data.elevated);
  const guarded = new Set();    // every guarded button, re-synced when the rights change

  // ---- page frame -----------------------------------------------------------------------------
  const newUserBtn = guard(button({ label: "New user", iconName: "plus", primary: true }), startCreate);
  const bannerHost = h("div");
  const listHost = h("div");
  const search = h("input", { class: "lg-input", attrs: { type: "search", "aria-label": "Search users", placeholder: "Search users", autocomplete: "off", spellcheck: "false" } });
  search.addEventListener("input", () => {
    query = search.value.trim().toLowerCase();
    renderList();
  });
  const systemToggle = h("input", { class: "lg-toggle", attrs: { type: "checkbox", id: uid("sa-sys") } });
  systemToggle.addEventListener("change", () => {
    showSystem = systemToggle.checked;
    renderList();
  });
  const tools = h("div", { class: "sa-users-tools" }, [
    h("div", { class: "lg-search sa-users-search" }, [h("span", { class: "lg-icon sa-i sa-i-search", attrs: { "aria-hidden": "true" } }), search]),
    h("label", { class: "sa-switch", attrs: { for: systemToggle.id } }, [systemToggle, h("span", { text: "Show system accounts" })]),
  ]);
  page.classList.add("sa-users-page");
  page.append(
    h("header", { class: "sa-page-head" }, [h("h1", { class: "sa-page-title", text: "Users" }), newUserBtn]),
    bannerHost,
    tools,
    listHost,
  );

  // ---- buttons that need administrator rights -------------------------------------------------
  function button({ label, iconName, primary, danger, ghost }) {
    const cls = ["lg-btn", primary ? "lg-btn-primary" : "", danger ? "lg-btn-danger" : "", ghost ? "lg-btn-ghost" : ""].filter(Boolean).join(" ");
    const b = h("button", { class: cls, attrs: { type: "button" } }, [iconName ? icon(iconName) : null, h("span", { text: label })]);
    b.dataset.label = label;
    return b;
  }

  // Wires `run` to a click. Without admin rights the button is greyed with a lock (aria-disabled,
  // so it stays focusable) and a click explains instead. `block` is a reason it can't be used at
  // all (the current user), shown as a toast too.
  function guard(btn, run, block) {
    const sync = () => {
      const off = !loaded() || !elevated() || !!block;
      if (off) btn.setAttribute("aria-disabled", "true");
      else btn.removeAttribute("aria-disabled");
      const lock = btn.querySelector(".sa-lock");
      const needLock = loaded() && !elevated();
      if (needLock && !lock) btn.prepend(icon("lock", "sa-lock"));
      if (!needLock && lock) lock.remove();
    };
    btn.addEventListener("click", (event) => {
      event.preventDefault();
      if (!data) return void toast(NOT_LOADED, { type: "bad" });
      if (!elevated()) return void toast(NEEDS_ADMIN, { type: "bad" });
      if (block) return void toast(block, { type: "info" });
      return void run(btn);
    });
    btn.syncGuard = sync;
    sync();
    guarded.add(btn);
    return btn;
  }
  function syncGuards() {
    for (const b of guarded) {
      if (!b.isConnected) guarded.delete(b);
      else b.syncGuard();
    }
  }

  // ---- loading --------------------------------------------------------------------------------
  async function load({ quiet } = {}) {
    if (!quiet) {
      listHost.replaceChildren(state({ kind: "loading", title: "Loading users…" }));
    }
    try {
      data = await usersApi.list();
    } catch (err) {
      if (destroyed) return false;
      if (quiet && data) {
        toast("Couldn't refresh the list", { type: "bad", description: describe(err) });
        return false;
      }
      data = null;
      const retry = h("button", { class: "lg-btn", text: "Retry", attrs: { type: "button" } });
      retry.addEventListener("click", () => load());
      listHost.replaceChildren(state({ kind: "error", title: "Couldn't load the users", text: describe(err), actions: [retry] }));
      renderBanner();
      syncGuards();
      return false;
    }
    if (destroyed) return false;
    renderBanner();
    renderList();
    syncGuards();
    if (drawerView) drawerView.render();
    return true;
  }

  function renderBanner() {
    if (!data || data.elevated) {
      bannerHost.replaceChildren();
      return;
    }
    bannerHost.replaceChildren(h("div", { class: "lg-alert lg-alert-warn sa-users-banner", attrs: { role: "status" } }, [
      icon("lock", "sa-i-l"),
      h("p", { text: BANNER }),
    ]));
  }

  // ---- the list -------------------------------------------------------------------------------
  const actionable = (u) => NAME_RE.test(u.name);

  function renderList() {
    if (!data) return;
    const people = data.users.filter((u) => !u.system);
    const rows = data.users.filter((u) => (showSystem || !u.system)
      && (!query || u.name.toLowerCase().includes(query) || String(u.full_name || "").toLowerCase().includes(query)));
    if (!rows.length) {
      if (!query && !showSystem && !people.length) {
        const create = guard(button({ label: "New user", iconName: "plus", primary: true }), startCreate);
        listHost.replaceChildren(h("section", { class: "lg-card" }, [
          state({ kind: "empty", iconName: "users", title: "Only system accounts here. Create the first user.", actions: [create] }),
        ]));
      } else {
        listHost.replaceChildren(h("section", { class: "lg-card" }, [
          state({ kind: "empty", iconName: "search", title: `No users match “${search.value.trim()}”.`, text: showSystem ? null : "System accounts are hidden. Turn on “Show system accounts” to include them." }),
        ]));
      }
      return;
    }
    const table = h("table", { class: "lg-table sa-users" }, [
      h("caption", { class: "lg-sr-only", text: "Accounts on this computer" }),
      h("thead", {}, [h("tr", {}, [
        h("th", { attrs: { scope: "col" }, text: "User" }),
        h("th", { attrs: { scope: "col" }, text: "Groups" }),
        h("th", { attrs: { scope: "col" }, text: "Status" }),
        h("th", { attrs: { scope: "col" } }, [h("span", { class: "lg-sr-only", text: "Open" })]),
      ])]),
      h("tbody", {}, rows.map(userRow)),
    ]);
    listHost.replaceChildren(h("section", { class: "lg-card sa-users-card" }, [h("div", { class: "lg-table-wrap" }, [table])]));
  }

  function badge(text, cls, iconName) {
    return h("span", { class: `lg-badge ${cls || ""}`.trim() }, [iconName ? icon(iconName, "sa-badge-i") : null, text]);
  }

  function userRow(u) {
    const ok = actionable(u);
    let nameNode;
    if (ok) {
      nameNode = h("button", { class: "sa-user-link", text: u.name, attrs: { type: "button", "aria-label": `Manage ${u.name}` } });
      nameNode.addEventListener("click", () => openUser(u.name, nameNode));
    } else {
      nameNode = h("span", { class: "sa-user-name", text: u.name });
    }
    const sub = [u.full_name, `ID ${u.id}`].filter((x) => x !== "" && x !== undefined && x !== null).join(" · ");
    const groups = u.groups || [];
    const chips = groups.slice(0, MAX_CHIPS).map((g) => h("span", { class: "lg-chip lg-plain", text: g }));
    if (groups.length > MAX_CHIPS) chips.push(h("span", { class: "lg-chip lg-plain", text: `+${groups.length - MAX_CHIPS}` }));
    const status = [];
    if (u.current) status.push(badge("You", "lg-badge-ok"));
    if (u.admin) status.push(badge("Administrator", "lg-badge-warn"));
    if (u.locked === true) status.push(badge("Locked", "lg-badge-bad", "lock"));
    if (u.system) status.push(badge("System"));
    if (!ok) status.push(badge("Read-only"));
    const tr = h("tr", { class: "sa-user", attrs: { "data-user": u.name } }, [
      h("td", { class: "sa-user-main" }, [nameNode, h("span", { class: "sa-user-sub lg-muted lg-small", text: sub })]),
      h("td", { class: "sa-user-groups" }, [h("div", { class: "sa-chips" }, chips)]),
      h("td", { class: "sa-user-status" }, [h("div", { class: "sa-badges" }, status)]),
      h("td", { class: "sa-user-go" }, [ok ? icon("chevron-right", "sa-i-l") : null]),
    ]);
    if (ok) {
      // The whole row (card on phones) opens the user; the chevron is the visible cue.
      tr.classList.add("sa-user-open");
      tr.addEventListener("click", (event) => {
        if (event.target.closest("button")) return;
        openUser(u.name, nameNode);
      });
    }
    return tr;
  }

  // ---- overlays: drawers and dialogs ----------------------------------------------------------
  function open(dialog, trigger, onClose) {
    document.body.append(dialog);
    overlays.add(dialog);
    LadaGlass.overlay.open(dialog, {
      trigger: trigger || document.activeElement,
      modal: true,
      onClose: (value) => {
        overlays.delete(dialog);
        dialog.remove();
        if (onClose) onClose(value);
      },
    });
  }
  const closeOverlay = (dialog) => LadaGlass.overlay.close(dialog, "");

  // A modal with a form: Cancel, and a submit button that runs `submit()` (true closes it).
  function formDialog({ title, content, confirmLabel, danger, submit, trigger, focus }) {
    const titleId = uid("sa-dlg");
    const cancel = h("button", { class: "lg-btn", text: "Cancel", attrs: { type: "button", "data-lg-close": true, value: "cancel" } });
    const ok = h("button", { class: `lg-btn ${danger ? "lg-btn-danger" : "lg-btn-primary"}`, text: confirmLabel, attrs: { type: "submit" } });
    const form = h("form", { attrs: { novalidate: true } }, [
      h("h2", { class: "lg-modal-title", text: title, attrs: { id: titleId } }),
      h("div", { class: "lg-modal-body sa-modal-body" }, content),
      h("div", { class: "lg-modal-actions" }, [cancel, ok]),
    ]);
    const dialog = h("dialog", { class: "lg-modal sa-users-modal", attrs: { "aria-labelledby": titleId } }, [form]);
    let busy = false;
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (busy || ok.disabled) return;
      busy = true;
      ok.setAttribute("aria-busy", "true");
      let done = false;
      try {
        done = await submit();
      } finally {
        busy = false;
        ok.removeAttribute("aria-busy");
      }
      if (done) closeOverlay(dialog);
    });
    open(dialog, trigger);
    if (focus) focus.focus();
    return { dialog, ok };
  }

  function field(label, control, help) {
    const id = control.id || (control.id = uid("sa-f"));
    const err = h("p", { class: "lg-field-error sa-field-error", attrs: { id: `${id}-err` } });
    const helpNode = help ? h("p", { class: "lg-muted lg-small sa-help", text: help, attrs: { id: `${id}-help` } }) : null;
    const wrap = h("div", { class: "lg-field" }, [h("label", { text: label, attrs: { for: id } }), control, helpNode, err]);
    wrap.setError = (msg) => {
      err.textContent = msg || "";
      if (msg) {
        control.setAttribute("aria-invalid", "true");
        control.setAttribute("aria-describedby", `${id}-err`);
      } else {
        control.removeAttribute("aria-invalid");
        if (helpNode) control.setAttribute("aria-describedby", helpNode.id);
        else control.removeAttribute("aria-describedby");
      }
    };
    if (helpNode) control.setAttribute("aria-describedby", helpNode.id);
    control.addEventListener("input", () => wrap.setError(""));
    return wrap;
  }

  function passwordField(label) {
    const input = h("input", {
      class: "lg-input sa-password",
      attrs: { type: "password", autocomplete: "new-password", maxlength: "256", autocapitalize: "off", spellcheck: "false" },
    });
    const toggle = h("button", { class: "lg-btn sa-pw-toggle", attrs: { type: "button", "aria-pressed": "false", "aria-label": "Show password" } }, [icon("eye")]);
    const gen = h("button", { class: "lg-btn", text: "Generate", attrs: { type: "button" } });
    const setShown = (shown) => {
      input.type = shown ? "text" : "password";
      toggle.setAttribute("aria-pressed", String(shown));
      toggle.setAttribute("aria-label", shown ? "Hide password" : "Show password");
    };
    toggle.addEventListener("click", () => setShown(input.type === "password"));
    gen.addEventListener("click", () => {
      input.value = generatePassword();
      input.dispatchEvent(new Event("input", { bubbles: true }));
      setShown(true);
    });
    const row = h("div", { class: "sa-pw-row" }, [input, toggle, gen]);
    // field() puts the input under its label; the row then wraps it with the two buttons.
    const wrap = field(label, input, "A generated password is shown so you can pass it on. It isn't kept anywhere after you close this form.");
    input.after(row);
    row.prepend(input);
    return { node: wrap, input, clear() { input.value = ""; setShown(false); } };
  }

  // ---- changes --------------------------------------------------------------------------------
  function stale(name) {
    toast(`${name} doesn't exist any more`, { type: "info" });
    if (drawerView && drawerView.name === name) closeOverlay(drawerView.dialog);
    load({ quiet: true });
  }

  // Runs one change. Resolves true when it went through; the server's own message on a refusal.
  // A change that worked only in part answers {warning}: shown as a longer-lived toast (Låda
  // Glass toasts have no warn type, so info). The list reloads after every change, failed ones
  // too, so the drawer never shows a state the server no longer has.
  async function change(name, run, { ok, failTitle }) {
    let result;
    try {
      result = await run();
    } catch (err) {
      if (err instanceof ApiError && err.code === "no_such_user") stale(name);
      else {
        toast(failTitle, { type: "bad", description: describe(err) });
        await load({ quiet: true });
      }
      return false;
    }
    const warning = result && typeof result.warning === "string" ? result.warning : "";
    if (warning) toast(ok, { type: "info", description: warning, duration: 10000 });
    else toast(ok, { type: "ok" });
    await load({ quiet: true });
    return true;
  }

  function confirmAdmin(name, confirmLabel) {
    return LadaGlass.confirm({
      title: `Give ${name} full control?`,
      body: `This gives ${name} full control of this computer.`,
      confirmLabel,
      cancelLabel: "Cancel",
      danger: true,
    });
  }

  const groupByName = (name) => (data.groups || []).find((g) => g.name === name);
  // Administrator groups, and on Linux the groups that amount to root.
  const givesFullControl = (name) => {
    const g = groupByName(name);
    return !!(g && g.admin) || (os === "Linux" && ROOT_EQUIVALENT_GROUPS.includes(name));
  };

  async function addToGroup(u, group) {
    if (givesFullControl(group) && !(await confirmAdmin(u.name, `Add to ${group}`))) return;
    await change(u.name, () => usersApi.groups(u.name, [group], []), { ok: `Added ${u.name} to ${group}`, failTitle: `Couldn't add ${u.name} to ${group}` });
  }

  async function removeFromGroup(u, group) {
    const g = groupByName(group);
    if (g && g.admin) {
      const yes = await LadaGlass.confirm({
        title: `Remove ${u.name} from ${group}?`,
        body: `${u.name} loses the administrator rights this group gives.`,
        confirmLabel: `Remove from ${group}`,
        cancelLabel: "Cancel",
        danger: true,
      });
      if (!yes) return;
    }
    await change(u.name, () => usersApi.groups(u.name, [], [group]), { ok: `Removed ${u.name} from ${group}`, failTitle: `Couldn't remove ${u.name} from ${group}` });
  }

  function resetPassword(u, trigger) {
    const pw = passwordField("New password");
    const { dialog } = formDialog({
      title: `Reset password for ${u.name}`,
      content: [pw.node],
      confirmLabel: "Reset password",
      trigger,
      focus: pw.input,
      async submit() {
        if (!pw.input.value) {
          pw.node.setError("Enter a password.");
          pw.input.focus();
          return false;
        }
        const done = await change(u.name, () => usersApi.password(u.name, pw.input.value), { ok: `Password reset for ${u.name}`, failTitle: `Couldn't reset the password for ${u.name}` });
        if (done) pw.clear();
        return done;
      },
    });
    dialog.addEventListener("close", () => pw.clear());
  }

  function lockUser(u, trigger) {
    const locking = u.locked !== true;
    const end = h("input", { class: "lg-check", attrs: { type: "checkbox", id: uid("sa-end"), checked: true } });
    end.checked = true;
    const content = [h("p", { class: "sa-modal-text", text: locking
      ? `${u.name} won't be able to log in, with a password or an SSH key, until you unlock the account.`
      : `${u.name} will be able to log in again.` })];
    if (locking) content.push(h("label", { class: "sa-check", attrs: { for: end.id } }, [end, h("span", { text: "Also end their open sessions now" })]));
    formDialog({
      title: `${locking ? "Lock" : "Unlock"} ${u.name}`,
      content,
      confirmLabel: locking ? "Lock account" : "Unlock account",
      danger: locking,
      trigger,
      async submit() {
        return change(u.name, () => usersApi.lock(u.name, locking, end.checked), {
          ok: locking ? `${u.name} is locked` : `${u.name} is unlocked`,
          failTitle: `Couldn't ${locking ? "lock" : "unlock"} ${u.name}`,
        });
      },
    });
  }

  function deleteUser(u, trigger) {
    const typed = h("input", { class: "lg-input", attrs: { type: "text", autocomplete: "off", autocapitalize: "off", spellcheck: "false" } });
    const keepId = uid("sa-home");
    const keep = h("input", { class: "lg-check", attrs: { type: "radio", name: keepId, id: `${keepId}-keep`, checked: true } });
    keep.checked = true;
    const drop = h("input", { class: "lg-check", attrs: { type: "radio", name: keepId, id: `${keepId}-drop` } });
    const content = [
      h("p", { class: "sa-modal-text", text: `This removes the account ${u.name}. It can't be undone.` }),
      h("fieldset", { class: "sa-fieldset" }, [
        h("legend", { class: "lg-label", text: "Their files" }),
        h("label", { class: "sa-check", attrs: { for: keep.id } }, [keep, h("span", { text: "Keep the home folder" })]),
        h("label", { class: "sa-check", attrs: { for: drop.id } }, [drop, h("span", { text: "Delete the home folder too" })]),
      ]),
      field(`Type ${u.name} to confirm`, typed),
    ];
    const { ok } = formDialog({
      title: `Delete ${u.name}`,
      content,
      confirmLabel: "Delete user",
      danger: true,
      trigger,
      focus: typed,
      async submit() {
        const done = await change(u.name, () => usersApi.remove(u.name, keep.checked), { ok: `User ${u.name} deleted`, failTitle: `Couldn't delete ${u.name}` });
        if (done && drawerView && drawerView.name === u.name) closeOverlay(drawerView.dialog);
        return done;
      },
    });
    ok.disabled = true;
    typed.addEventListener("input", () => {
      ok.disabled = typed.value !== u.name;
    });
  }

  // ---- a user's drawer ------------------------------------------------------------------------
  function drawer(titleText, trigger, onClose, fixed) {
    const titleId = uid("sa-drw");
    const body = h("div", { class: "lg-drawer-body sa-drawer-body" });
    const close = h("button", { class: "lg-btn lg-btn-ghost sa-drawer-close", attrs: { type: "button", "aria-label": "Close", "data-lg-close": true, value: "" } }, [icon("x")]);
    const head = h("header", { class: "sa-drawer-head" }, [h("h2", { class: "sa-drawer-title", text: titleText, attrs: { id: titleId } }), close]);
    const dialog = h("dialog", { class: "lg-drawer sa-user-drawer", attrs: { "aria-labelledby": titleId } }, [
      h("div", { class: "lg-drawer-handle", attrs: { "aria-hidden": "true" } }),
      head,
      body,
    ]);
    if (fixed) dialog.setAttribute("data-lg-static", "");   // a click outside never discards the form
    open(dialog, trigger, onClose);
    return { dialog, body, head };
  }

  function openUser(name, trigger) {
    const view = drawer(name, trigger, () => {
      if (drawerView && drawerView.dialog === view.dialog) drawerView = null;
    });
    drawerView = {
      name,
      dialog: view.dialog,
      render() {
        const u = data && data.users.find((x) => x.name === name);
        if (!u) {
          closeOverlay(view.dialog);
          return;
        }
        const hadFocus = view.body.contains(document.activeElement);
        view.body.replaceChildren(...userBody(u));
        if (hadFocus) view.body.querySelector("h3")?.focus?.();
      },
    };
    drawerView.render();
  }

  function userBody(u) {
    const badges = [];
    if (u.current) badges.push(badge("You", "lg-badge-ok"));
    if (u.admin) badges.push(badge("Administrator", "lg-badge-warn"));
    if (u.locked === true) badges.push(badge("Locked", "lg-badge-bad", "lock"));
    const sub = [u.full_name, `ID ${u.id}`].filter((x) => x !== "" && x !== undefined && x !== null).join(" · ");

    // Groups: the primary group is fixed; every other one has a remove button.
    const names = new Set(u.groups || []);
    for (const g of data.groups || []) if ((g.primary || []).includes(u.name)) names.add(g.name);
    const chips = [...names].map((gname) => {
      const g = groupByName(gname);
      const primary = !!(g && (g.primary || []).includes(u.name));
      const chip = h("li", { class: `lg-chip lg-plain sa-group${g && g.admin ? " sa-group-admin" : ""}`, attrs: { "data-group": gname } }, [
        h("span", { text: gname }),
        primary ? h("span", { class: "sa-group-note", text: "primary" }) : null,
        g && g.admin ? h("span", { class: "sa-group-note", text: "administrator" }) : null,
      ]);
      if (!primary) {
        const rm = h("button", { class: "lg-btn lg-btn-ghost sa-chip-remove", attrs: { type: "button", "aria-label": `Remove from ${gname}` } }, [icon("x")]);
        guard(rm, () => removeFromGroup(u, gname));
        chip.append(rm);
      }
      return chip;
    });

    let adder;
    const available = (data.groups || []).filter((g) => !names.has(g.name));
    if (elevated()) {
      const input = h("input", { class: "lg-input", attrs: { type: "text", "aria-label": "Add to group", placeholder: "Add to group…", autocomplete: "off", spellcheck: "false" } });
      adder = h("div", { class: "sa-adder" }, [input]);
      LadaGlass.combobox(input, {
        options: available.map((g) => ({ value: g.name, label: g.admin ? `${g.name} (administrator group)` : g.name })),
        onSelect(value) {
          input.value = "";
          addToGroup(u, value);
        },
      });
    } else {
      adder = h("div", { class: "sa-adder" }, [guard(button({ label: "Add to group", iconName: "plus" }), () => {})]);
    }

    const lockBtn = guard(button({ label: u.locked === true ? "Unlock" : "Lock", iconName: "shield" }), (b) => lockUser(u, b), u.current ? CURRENT_REASON : null);
    const delBtn = guard(button({ label: "Delete user", iconName: "trash", danger: true }), (b) => deleteUser(u, b), u.current ? CURRENT_REASON : null);
    const pwBtn = guard(button({ label: "Reset password", iconName: "key" }), (b) => resetPassword(u, b));
    for (const b of [lockBtn, delBtn, pwBtn]) b.classList.add("sa-action");

    return [
      h("div", { class: "sa-user-head" }, [
        h("p", { class: "lg-muted sa-user-sub", text: sub }),
        h("div", { class: "sa-badges" }, badges),
      ]),
      h("section", { class: "sa-drawer-section" }, [
        h("h3", { class: "lg-label", text: "Groups", attrs: { tabindex: "-1" } }),
        chips.length ? h("ul", { class: "sa-chips sa-group-list" }, chips) : h("p", { class: "lg-muted", text: "Not in any group." }),
        adder,
      ]),
      h("section", { class: "sa-drawer-section" }, [
        h("h3", { class: "lg-label", text: "Account" }),
        h("div", { class: "sa-actions" }, [pwBtn, lockBtn, delBtn]),
        u.current ? h("p", { class: "lg-muted lg-small sa-help", text: CURRENT_REASON }) : null,
        u.locked === null ? h("p", { class: "lg-muted lg-small sa-help", text: "Whether this account is locked can't be read without administrator rights." }) : null,
      ]),
    ];
  }

  // ---- new user -------------------------------------------------------------------------------
  function startCreate(trigger) {
    const view = drawer("New user", trigger, null, true);
    const name = h("input", { class: "lg-input", attrs: { type: "text", maxlength: "32", autocomplete: "off", autocapitalize: "off", spellcheck: "false" } });
    const full = h("input", { class: "lg-input", attrs: { type: "text", maxlength: "64", autocomplete: "off" } });
    const nameField = field("User name", name, "Lowercase letters, digits, - and _ (up to 32), starting with a letter or _.");
    const fullField = field("Full name", full, "Optional. No colons or commas.");
    const pw = passwordField("Password");
    const checks = [];
    // Another user's primary (personal) group is not offered: joining it opens their files.
    const offered = (g) => g.admin || (!g.system && !(g.primary || []).length);
    const groupRows = (data.groups || []).filter(offered).map((g) => {
      const box = h("input", { class: "lg-check", attrs: { type: "checkbox", id: uid("sa-grp"), value: g.name } });
      checks.push(box);
      return h("label", { class: "sa-check", attrs: { for: box.id } }, [
        box,
        h("span", { text: g.name }),
        g.admin ? h("span", { class: "lg-badge lg-badge-warn", text: "Administrator group" }) : null,
      ]);
    });
    const submit = h("button", { class: "lg-btn lg-btn-primary", text: "Create user", attrs: { type: "submit" } });
    const cancel = h("button", { class: "lg-btn", text: "Cancel", attrs: { type: "button", "data-lg-close": true, value: "cancel" } });
    const form = h("form", { class: "sa-create-form", attrs: { novalidate: true } }, [
      data.filevault ? h("div", { class: "lg-alert lg-alert-info", attrs: { role: "note" } }, [
        icon("alert", "sa-i-l"),
        h("p", { text: "FileVault is on. The new user can log in but can't unlock FileVault at startup, because SimpleAdmin never asks for an administrator's password." }),
      ]) : null,
      nameField,
      fullField,
      pw.node,
      h("fieldset", { class: "sa-fieldset" }, [
        h("legend", { class: "lg-label", text: "Groups" }),
        groupRows.length ? h("div", { class: "sa-checks" }, groupRows) : h("p", { class: "lg-muted", text: "There are no groups to join." }),
      ]),
      h("div", { class: "sa-form-actions" }, [cancel, submit]),
    ]);
    view.body.append(form);
    name.focus();
    // The drawer is a dialog; closing it by any route drops the password and the references to it.
    view.dialog.addEventListener("close", () => pw.clear());

    let busy = false;
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (busy) return;
      const problems = [];
      const n = name.value;
      const fn = full.value;
      if (!NAME_RE.test(n)) problems.push([nameField, name, "Use lowercase letters, digits, - and _, starting with a letter or _ (up to 32 characters)."]);
      else if (data.users.some((u) => u.name === n)) problems.push([nameField, name, "A user with that name already exists."]);
      if (fn.length > 64 || /[\u0000-\u001f\u007f:,]/.test(fn)) problems.push([fullField, full, "Up to 64 characters, with no colons or commas."]);
      if (!pw.input.value) problems.push([pw.node, pw.input, "Enter a password."]);
      nameField.setError(""); fullField.setError(""); pw.node.setError("");
      if (problems.length) {
        for (const [wrap, , msg] of problems) wrap.setError(msg);
        problems[0][1].focus();
        return;
      }
      const groups = checks.filter((c) => c.checked).map((c) => c.value);
      if (groups.some(givesFullControl) && !(await confirmAdmin(n, "Create user"))) return;
      busy = true;
      submit.setAttribute("aria-busy", "true");
      const password = pw.input.value;
      try {
        await usersApi.create({ name: n, full_name: fn, password, groups });
      } catch (err) {
        busy = false;
        submit.removeAttribute("aria-busy");
        toast(`Couldn't create ${n}`, { type: "bad", description: describe(err) });
        await load({ quiet: true });
        return;
      }
      pw.clear();
      closeOverlay(view.dialog);
      toast(`User ${n} created`, { type: "ok" });
      await load({ quiet: true });
    });
  }

  load();

  return {
    destroy() {
      destroyed = true;
      for (const d of overlays) {
        try {
          LadaGlass.overlay.close(d, "");
        } catch {
          d.remove();
        }
      }
      overlays.clear();
    },
  };
}
