// The Terminal section's tools (design D in docs/superpowers/specs/2026-12-21-picked-features-design.md):
// preferences (font size and cursor style, kept per browser in localStorage, since a phone and a
// desktop want different sizes) and saved commands (kept on the server, /api/terminal/commands).
// A saved command is pasted into the shell, never run: the user presses Enter.
//   readPrefs() / writePrefs(prefs)          {fontSize, cursorStyle}
//   checkCommand(name, command)              the problem with one command, or "" if none
//   createTermTools({prefs, onPrefs, paste, canPaste})
//     -> {nodes, refresh(), update(), destroy()}
// Names and commands go into the page as text only.
import { request } from "./api.js";
import { h, icon } from "./dom.js";

const PREFS_KEY = "sa-terminal-prefs";
export const FONT_MIN = 10;
export const FONT_MAX = 24;
export const FONT_DEFAULT = 13;
export const CURSORS = [
  { value: "block", label: "Block" },
  { value: "bar", label: "Bar" },
  { value: "underline", label: "Underline" },
];
// The server's limits (check_commands in 56-terminal.py).
export const LIMITS = { count: 50, name: 60, command: 2000 };
// Control characters (C0, DEL, C1) except tab.
const CONTROL = /[\x00-\x08\x0a-\x1f\x7f-\x9f]/;

let counter = 0;
const uid = (prefix) => `${prefix}-${++counter}`;
const chars = (text) => [...text].length;  // code points, as the server counts

export function readPrefs() {
  let saved = null;
  try {
    saved = JSON.parse(localStorage.getItem(PREFS_KEY) || "null");
  } catch {
    saved = null;
  }
  const size = saved && Number.isInteger(saved.fontSize) && saved.fontSize >= FONT_MIN && saved.fontSize <= FONT_MAX
    ? saved.fontSize : FONT_DEFAULT;
  const cursor = saved && CURSORS.some((c) => c.value === saved.cursorStyle) ? saved.cursorStyle : "block";
  return { fontSize: size, cursorStyle: cursor };
}

export function writePrefs(prefs) {
  try {
    localStorage.setItem(PREFS_KEY, JSON.stringify({ fontSize: prefs.fontSize, cursorStyle: prefs.cursorStyle }));
  } catch {
    // No storage (private mode): the choice lasts until the page is reloaded.
  }
}

export function checkCommand(name, command) {
  if (!name.trim()) return "Give it a name.";
  if (chars(name) > LIMITS.name) return `The name is at most ${LIMITS.name} characters.`;
  if (!command.trim()) return "Type the command.";
  if (chars(command) > LIMITS.command) return `The command is at most ${LIMITS.command} characters.`;
  if (CONTROL.test(name) || CONTROL.test(command)) return "Control characters (such as a line break) can't be saved; a tab can.";
  return "";
}

const termApi = {
  read: () => request("GET", "/api/terminal/commands"),
  save: (version, commands) => request("POST", "/api/terminal/commands", { version, commands }),
};

export function createTermTools({ prefs, onPrefs, paste, canPaste }) {
  // What the server has: status loading | error | ready.
  let model = { status: "loading", version: 0, commands: [], error: "" };
  let loading = null;
  // Bumped whenever the editor sets the model: a refresh that started before then is older.
  let generation = 0;
  const setFromEditor = (data) => {
    generation++;
    model = { status: "ready", version: data.version, commands: data.commands, error: "" };
    render();
  };

  // ---- the Commands menu ---------------------------------------------------------------------
  const menuId = uid("sa-term-cmds");
  const menu = h("div", { class: "lg-menu sa-term-cmd-menu", attrs: { role: "menu", id: menuId, "aria-label": "Saved commands" } });
  const cmdBtn = h("button", {
    class: "lg-btn sa-term-tool",
    attrs: { type: "button", "data-lg-menu": menuId, "aria-haspopup": "menu", "aria-expanded": "false", "aria-controls": menuId },
  }, [icon("list"), h("span", { text: "Commands" })]);

  function item(value, label, { detail, disabled, key } = {}) {
    const b = h("button", { class: "sa-term-cmd-item", attrs: { type: "button", role: "menuitem", "data-value": value, "data-key": key || value } }, [
      h("span", { class: "lg-menu-label", text: label }),
      detail ? h("span", { class: "sa-term-cmd-text", text: detail }) : null,
    ]);
    if (disabled) b.setAttribute("aria-disabled", "true");
    return b;
  }

  // A note at the top of the menu (loading, an error, nothing saved, no shell): plain text in the
  // muted colour, not a greyed item.
  const infoId = uid("sa-term-cmd-info");
  function info(text, detail) {
    return h("div", { class: "sa-term-cmd-info", attrs: { id: infoId } }, [
      h("p", { class: "sa-term-cmd-info-text", text }),
      detail ? h("p", { class: "sa-term-cmd-info-detail", text: detail }) : null,
    ]);
  }

  // The commands as the menu shows them, by item value: a pick pastes what was shown, never what
  // the live list holds at that index now. Values are new on every render.
  let shown = new Map();
  let renders = 0;

  // Also while the menu is open: the items are replaced in place and the focus goes back to the
  // same command (by name and text), else the first item that can be picked.
  function render() {
    const open = menu.hasAttribute("data-lg-open");
    const focused = open && menu.contains(document.activeElement)
      ? document.activeElement.closest('[role="menuitem"]') : null;
    const focusKey = focused ? focused.getAttribute("data-key") : null;
    const els = [];
    const next = new Map();
    const round = ++renders;
    if (model.status === "loading") {
      els.push(info("Loading the saved commands…"));
    } else if (model.status === "error") {
      els.push(info("The saved commands couldn't be loaded.", model.error), item("retry", "Try again"));
    } else if (!model.commands.length) {
      els.push(info("No saved commands yet.", "Add the ones you type often."));
    } else {
      const off = !canPaste();
      if (off) els.push(info("Start a shell to paste a command."));
      model.commands.forEach((c, i) => {
        const value = `c${round}-${i}`;
        next.set(value, c.command);
        els.push(item(value, c.name, { detail: c.command, disabled: off, key: JSON.stringify([c.name, c.command]) }));
      });
    }
    els.push(h("div", { class: "lg-menu-sep", attrs: { role: "separator" } }), item("edit", "Edit commands…"));
    shown = next;
    menu.replaceChildren(...els);
    // A note is read out with the menu (it is not an item, so the arrow keys pass it by).
    if (els[0].id === infoId) menu.setAttribute("aria-describedby", infoId);
    else menu.removeAttribute("aria-describedby");
    if (!open) return;
    const items = [...menu.querySelectorAll('[role="menuitem"]')];
    for (const i of items) i.setAttribute("tabindex", "-1");
    if (LadaGlass._float && LadaGlass._float.update) LadaGlass._float.update(menu);
    if (!focused) return;
    const usable = items.filter((i) => i.getAttribute("aria-disabled") !== "true");
    const target = usable.find((i) => i.getAttribute("data-key") === focusKey) || usable[0];
    if (target) target.focus({ preventScroll: true });
  }

  menu.addEventListener("lg-select", (event) => {
    const value = event.detail && event.detail.value;
    if (value === "retry") refresh();
    else if (value === "edit") openEditor(cmdBtn);
    else if (shown.has(value) && canPaste()) paste(shown.get(value));
  });

  function refresh() {
    if (loading) return loading;
    if (model.status !== "ready") {
      model = { ...model, status: "loading" };
      render();
    }
    const started = generation;
    loading = termApi.read().then((data) => {
      if (generation !== started) return;
      model = { status: "ready", version: data.version, commands: data.commands, error: "" };
    }, (err) => {
      if (generation !== started) return;
      model = { ...model, status: "error", error: err.message };
    }).finally(() => {
      loading = null;
      render();
    });
    return loading;
  }

  // ---- the settings popover ------------------------------------------------------------------
  const popId = uid("sa-term-prefs");
  const sizeId = uid("sa-term-size");
  const cursorId = uid("sa-term-cursor");
  const sizes = [];
  for (let n = FONT_MIN; n <= FONT_MAX; n++) sizes.push(h("option", { text: String(n), attrs: { value: String(n) } }));
  const sizeSel = h("select", { class: "lg-select", attrs: { id: sizeId } }, sizes);
  const cursorSel = h("select", { class: "lg-select", attrs: { id: cursorId } },
    CURSORS.map((c) => h("option", { text: c.label, attrs: { value: c.value } })));
  sizeSel.value = String(prefs.fontSize);
  cursorSel.value = prefs.cursorStyle;
  const changed = () => {
    const next = { fontSize: Number(sizeSel.value), cursorStyle: cursorSel.value };
    writePrefs(next);
    onPrefs(next);
  };
  sizeSel.addEventListener("change", changed);
  cursorSel.addEventListener("change", changed);
  const popover = h("div", { class: "lg-popover sa-term-prefs", attrs: { id: popId, role: "dialog", "aria-label": "Terminal settings" } }, [
    h("div", { class: "lg-field" }, [h("label", { text: "Font size", attrs: { for: sizeId } }), sizeSel]),
    h("div", { class: "lg-field" }, [h("label", { text: "Cursor", attrs: { for: cursorId } }), cursorSel]),
    h("p", { class: "lg-small lg-muted sa-term-prefs-note", text: "Kept in this browser only." }),
  ]);
  const gearBtn = h("button", {
    class: "lg-btn sa-term-tool sa-term-gear",
    attrs: { type: "button", "data-lg-popover": popId, "aria-label": "Terminal settings", "aria-expanded": "false", "aria-controls": popId },
  }, [icon("settings")]);
  // The popover lives at the end of the page: Tab out of it closes it and goes on from the gear,
  // as the menus do (Tab past the last control: on to what follows the gear; Shift+Tab before the
  // first: the gear itself).
  popover.addEventListener("keydown", (event) => {
    if (event.key !== "Tab" || event.defaultPrevented || !LadaGlass._float.isOpen(popover)) return;
    const all = LadaGlass.util.focusables(popover);
    const last = all[all.length - 1];
    if (!(event.shiftKey ? event.target === all[0] : event.target === last)) return;
    event.preventDefault();
    LadaGlass._float.close(popover, { focus: true });   // the focus is back on the gear
    if (event.shiftKey) return;
    const order = LadaGlass.util.focusables(document.body).filter((el) => !popover.contains(el));
    const next = order[order.indexOf(gearBtn) + 1];
    if (next) next.focus();
  });

  // ---- the editor ----------------------------------------------------------------------------
  function openEditor(trigger) {
    const titleId = uid("sa-term-edit");
    const body = h("div", { class: "lg-modal-body sa-modal-body sa-term-edit-body" });
    const alertBox = h("div", { class: "sa-term-edit-alert", attrs: { role: "alert" } });
    const cancel = h("button", { class: "lg-btn", text: "Cancel", attrs: { type: "button" } });
    const save = h("button", { class: "lg-btn lg-btn-primary", text: "Save", attrs: { type: "button", disabled: true } });
    const dialog = h("dialog", { class: "lg-modal sa-term-edit", attrs: { "aria-labelledby": titleId, "data-lg-static": true } }, [
      h("h2", { class: "lg-modal-title", text: "Saved commands", attrs: { id: titleId } }),
      body,
      alertBox,
      h("div", { class: "lg-modal-actions" }, [cancel, save]),
    ]);
    let version = 0;
    let rows = [];   // [{name, command, el, setError}]
    let busy = false;
    const close = () => LadaGlass.overlay.close(dialog, "");
    cancel.addEventListener("click", close);

    const list = h("ol", { class: "sa-term-edit-list" });
    const addBtn = h("button", { class: "lg-btn sa-term-tool", attrs: { type: "button" } }, [icon("plus"), h("span", { text: "Add a command" })]);
    const addNote = h("p", { class: "lg-small lg-muted sa-term-edit-note" });
    const empty = h("p", { class: "lg-muted sa-term-edit-empty", text: "No saved commands yet. A saved command is pasted into the shell from the Commands menu; you press Enter to run it." });

    function setAlert(text, action) {
      alertBox.replaceChildren();
      if (!text) return;
      alertBox.append(h("p", { class: "sa-field-error", text }));
      if (action) alertBox.append(action);
    }

    function draw(focusRow) {
      list.replaceChildren(...rows.map((r, i) => r.render(i)));
      empty.hidden = rows.length > 0;
      addBtn.disabled = rows.length >= LIMITS.count;
      addNote.textContent = rows.length >= LIMITS.count
        ? `${LIMITS.count} is the most that can be saved.`
        : `${rows.length} of at most ${LIMITS.count}.`;
      if (focusRow) focusRow.focus();
    }

    function makeRow(c) {
      const nameId = uid("sa-term-cname");
      const cmdId = uid("sa-term-ctext");
      const errId = uid("sa-term-cerr");
      const name = h("input", { class: "lg-input", attrs: { type: "text", id: nameId, autocomplete: "off", spellcheck: "false" } });
      const command = h("input", { class: "lg-input sa-term-edit-cmd", attrs: { type: "text", id: cmdId, autocomplete: "off", spellcheck: "false", autocapitalize: "off" } });
      name.value = c.name;
      command.value = c.command;
      const err = h("p", { class: "lg-field-error sa-field-error", attrs: { id: errId } });
      const row = { name, command };
      const move = (by) => {
        const i = rows.indexOf(row);
        const j = i + by;
        if (j < 0 || j >= rows.length) return;
        [rows[i], rows[j]] = [rows[j], rows[i]];
        draw();
        // At the top or bottom the pressed button is disabled now: the other one takes the focus.
        const pressed = by < 0 ? row.up : row.down;
        (pressed.disabled ? (by < 0 ? row.down : row.up) : pressed).focus();
      };
      row.up = h("button", { class: "lg-btn sa-term-edit-btn", attrs: { type: "button" }, on: { click: () => move(-1) } }, [icon("chevron-up")]);
      row.down = h("button", { class: "lg-btn sa-term-edit-btn", attrs: { type: "button" }, on: { click: () => move(1) } }, [icon("chevron-down")]);
      row.remove = h("button", { class: "lg-btn sa-term-edit-btn", attrs: { type: "button" }, on: {
        click: () => {
          const i = rows.indexOf(row);
          rows.splice(i, 1);
          draw();
          const next = rows[i] || rows[i - 1];
          (next ? next.name : addBtn).focus();
        },
      } }, [icon("trash")]);
      row.setError = (msg) => {
        err.textContent = msg;
        for (const input of [name, command]) {
          if (msg) {
            input.setAttribute("aria-invalid", "true");
            input.setAttribute("aria-describedby", errId);
          } else {
            input.removeAttribute("aria-invalid");
            input.removeAttribute("aria-describedby");
          }
        }
      };
      const el = h("li", { class: "sa-term-edit-row" }, [
        h("div", { class: "lg-field" }, [h("label", { text: "Name", attrs: { for: nameId } }), name]),
        h("div", { class: "lg-field" }, [h("label", { text: "Command", attrs: { for: cmdId } }), command]),
        h("div", { class: "sa-term-edit-actions" }, [row.up, row.down, row.remove]),
        err,
      ]);
      row.render = (i) => {
        const label = name.value.trim() || `command ${i + 1}`;
        row.up.setAttribute("aria-label", `Move ${label} up`);
        row.down.setAttribute("aria-label", `Move ${label} down`);
        row.remove.setAttribute("aria-label", `Remove ${label}`);
        row.up.disabled = i === 0;
        row.down.disabled = i === rows.length - 1;
        return el;
      };
      name.addEventListener("change", () => row.render(rows.indexOf(row)));
      return row;
    }

    addBtn.addEventListener("click", () => {
      if (rows.length >= LIMITS.count) return;
      const row = makeRow({ name: "", command: "" });
      rows.push(row);
      draw(row.name);
    });

    async function load() {
      save.disabled = true;
      setAlert("");
      body.replaceChildren(h("div", { class: "lg-state lg-state-loading", attrs: { role: "status", "aria-live": "polite" } }, [
        h("span", { class: "lg-state-icon" }, [h("span", { class: "lg-spinner", attrs: { "aria-hidden": "true" } })]),
        h("p", { class: "lg-state-title", text: "Loading the saved commands…" }),
      ]));
      try {
        const data = await termApi.read();
        setFromEditor(data);
        version = data.version;
        rows = data.commands.map(makeRow);
        body.replaceChildren(empty, list, h("div", { class: "sa-term-edit-add" }, [addBtn, addNote]));
        draw();
        save.disabled = false;
      } catch (err) {
        const again = h("button", { class: "lg-btn", text: "Try again", attrs: { type: "button" }, on: { click: () => load() } });
        body.replaceChildren(h("div", { class: "lg-state lg-state-error", attrs: { role: "alert" } }, [
          h("span", { class: "lg-state-icon" }, [icon("alert", "sa-i-l")]),
          h("p", { class: "lg-state-title", text: "The saved commands couldn't be loaded." }),
          h("p", { class: "lg-state-text", text: err.message }),
          h("div", { class: "lg-state-actions" }, [again]),
        ]));
      }
    }

    save.addEventListener("click", async () => {
      if (busy) return;
      setAlert("");
      let first = null;
      const commands = rows.map((r) => {
        const c = { name: r.name.value.trim(), command: r.command.value };
        const problem = checkCommand(c.name, c.command);
        r.setError(problem);
        if (problem && !first) first = checkCommand(c.name, "x") ? r.name : r.command;
        return c;
      });
      if (first) {
        first.focus();
        return;
      }
      busy = true;
      save.disabled = true;
      save.textContent = "Saving…";
      try {
        const saved = await termApi.save(version, commands);
        setFromEditor(saved);
        close();
        LadaGlass.toast("Commands saved", { type: "ok", description: `${saved.commands.length} saved.` });
      } catch (err) {
        if (err.code === "stale") {
          const reload = h("button", { class: "lg-btn", text: "Load the current list", attrs: { type: "button" }, on: { click: () => load() } });
          setAlert(`${err.message} Your changes here will be replaced.`, reload);
          reload.focus();
        } else {
          setAlert(err.message);
        }
        save.disabled = false;
      } finally {
        busy = false;
        save.textContent = "Save";
      }
    });

    document.body.append(dialog);
    LadaGlass.overlay.open(dialog, { trigger: trigger || document.activeElement, modal: true, onClose: () => dialog.remove() });
    cancel.focus();
    load();
    return dialog;
  }

  document.body.append(menu, popover);
  render();

  return {
    nodes: [cmdBtn, gearBtn],
    refresh,
    update: render,   // the shell started or ended: paste on or off
    destroy() {
      menu.remove();
      popover.remove();
    },
  };
}
