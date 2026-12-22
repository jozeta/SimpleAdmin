// The Permissions block in Files' Properties (docs/api.md, "Files": chmod and chown): read, write
// and execute for owner, group and others, with the octal and rwx value shown live; setuid, setgid
// and sticky are shown and kept as they are. Owner and group can be changed when SimpleAdmin runs
// as root (the rights rule otherwise). A change to everything inside a folder, or to a system file,
// asks first, inside the block. Every name goes in as text.
//   permissionsBlock({path, info, elevated, onChanged}) -> HTMLElement
//     info       GET /api/files/info's answer for path (a file or a folder)
//     onChanged  runs after a change went through (Files reloads its list)
import { ApiError, filesApi } from "./api.js";
import { h, icon } from "./dom.js";
import { createGuards, isReadOnly, lockBoxForReadOnly, lockForReadOnly } from "./rights.js";

const toast = (title, opts) => LadaGlass.toast(title, opts);
const WHO = [["Owner", 6], ["Group", 3], ["Others", 0]];
const WHAT = [["Read", 4, "read"], ["Write", 2, "write"], ["Execute", 1, "execute"]];
let counter = 0;

const octal = (mode) => mode.toString(8).padStart(4, "0");

// "rwsr-x--T" for the nine permission letters, with the special bits where ls shows them.
export function symbolic(mode) {
  const letters = [];
  const specials = [[0o4000, 6, "s"], [0o2000, 3, "s"], [0o1000, 0, "t"]];
  for (const [, shift] of WHO) {
    const special = specials.find(([, at]) => at === shift);
    const set = special && mode & special[0];
    letters.push(mode & (4 << shift) ? "r" : "-", mode & (2 << shift) ? "w" : "-");
    const x = mode & (1 << shift);
    letters.push(set ? (x ? special[2] : special[2].toUpperCase()) : x ? "x" : "-");
  }
  return letters.join("");
}

// "1,204 items changed, 3 skipped. 2 items with other names (hard links) were left as they were."
export function summary(result) {
  if (!result) return undefined;
  const n = (v) => Number(v || 0).toLocaleString();
  const links = Number(result.hard_links) || 0;
  const other = (Number(result.skipped) || 0) - links;
  const parts = [];
  if (result.changed > 1 || other > 0) parts.push(`${n(result.changed)} ${result.changed === 1 ? "item" : "items"} changed${other > 0 ? `, ${n(other)} skipped (links, special files or not allowed)` : ""}.`);
  if (links) parts.push(`${n(links)} ${links === 1 ? "item" : "items"} with other names (hard links) ${links === 1 ? "was" : "were"} left as ${links === 1 ? "it was" : "they were"}.`);
  return parts.length ? parts.join(" ") : undefined;
}

function describe(err) {
  return err instanceof ApiError ? err.message : "Something went wrong.";
}

export function permissionsBlock({ path, info, elevated, onChanged }) {
  let current = parseInt(info.mode_octal, 8) || 0;
  const name = String(info.name || path);
  const isDir = info.type === "dir";
  const readOnly = isReadOnly();
  const id = `sa-perm-${++counter}`;

  // ---- read, write, execute
  const boxes = [];
  // read-only: the boxes keep their values, greyed, with a lock in the corner of the grid
  const head = h("tr", {}, [h("th", { attrs: { scope: "col" } }, [readOnly ? icon("lock", "sa-lock") : null, h("span", { class: "lg-sr-only", text: "Who" })]),
    ...WHAT.map(([label]) => h("th", { text: label, attrs: { scope: "col" } }))]);
  const rows = WHO.map(([who, shift]) => h("tr", {}, [
    h("th", { text: who, attrs: { scope: "row" } }),
    ...WHAT.map(([, bit, verb]) => {
      const box = h("input", { class: "lg-check", attrs: { type: "checkbox", "aria-label": `${who} can ${verb}` } });
      lockBoxForReadOnly(box);
      box.addEventListener("change", () => {
        clearAsk();
        show();
      });
      boxes.push([bit << shift, box]);
      return h("td", {}, [h("label", { class: "sa-perm-cell" }, [box])]);
    }),
  ]));
  const grid = h("table", { class: "sa-perm-grid" }, [h("thead", {}, [head]), h("tbody", {}, rows)]);
  const value = () => boxes.reduce((v, [bit, box]) => (box.checked ? v | bit : v), current & 0o7000);
  const out = h("output", { class: "sa-perm-value", attrs: { id: `${id}-value`, "aria-live": "polite" } });
  const specialNote = h("p", { class: "lg-muted lg-small sa-perm-note" });

  function sync() {
    for (const [bit, box] of boxes) box.checked = !!(current & bit);
    const kept = [[0o4000, "setuid"], [0o2000, "setgid"], [0o1000, "sticky"]].filter(([bit]) => current & bit).map(([, word]) => word);
    specialNote.textContent = kept.length ? `Also set: ${kept.join(", ")}. These stay as they are.` : "";
    show();
  }
  function show() {
    const v = value();
    out.textContent = `${octal(v)} · ${symbolic(v)}`;
  }

  // ---- owner and group
  const field = (label, val) => {
    const input = h("input", { class: "lg-input", attrs: { type: "text", id: `${id}-${label.toLowerCase()}`, autocomplete: "off", autocapitalize: "off", spellcheck: "false" } });
    input.value = val;
    input.readOnly = readOnly || !elevated;
    return [input, h("div", { class: "lg-field sa-perm-field" }, [h("label", { text: label, attrs: { for: input.id } }), input])];
  };
  const [ownerIn, ownerField] = field("Owner", String(info.owner));
  const [groupIn, groupField] = field("Group", String(info.group));

  // ---- everything inside, and the question before a big or risky change
  const deepBox = h("input", { class: "lg-check", attrs: { type: "checkbox", id: `${id}-deep` } });
  lockBoxForReadOnly(deepBox);
  const deep = isDir
    ? h("label", { class: "sa-check", attrs: { for: deepBox.id } }, [deepBox, readOnly ? icon("lock", "sa-lock") : null, h("span", { text: "Also change everything inside" })])
    : null;
  const ask = h("div", { class: "sa-perm-ask", attrs: { role: "group", "aria-label": "Confirm the change" } });
  // A question asked for one set of values is withdrawn as soon as any of them changes.
  function clearAsk() {
    ask.replaceChildren();
  }
  for (const el of [deepBox, ownerIn, groupIn]) el.addEventListener(el === deepBox ? "change" : "input", clearAsk);

  const applyBtn = lockForReadOnly(h("button", { class: "lg-btn lg-btn-primary", text: "Apply permissions", attrs: { type: "button" } }));
  // Every value is taken when the button is pressed, so the question and the change agree.
  applyBtn.addEventListener("click", () => {
    const mode = octal(value());
    const inside = isDir && deepBox.checked;
    if (mode === octal(current) && !inside) return void toast("The permissions are already like this.", { type: "info" });
    const note = inside ? "Folders inside get exactly these permissions; files get the read and write ones, and execute only where they already had some." : null;
    confirmThen(applyBtn, "Change permissions", inside, note, () => filesApi.chmod(path, mode, inside), "Permissions changed");
  });
  const guards = createGuards({ elevated: () => elevated });
  const ownerBtn = guards.guard(h("button", { class: "lg-btn", text: "Change owner", attrs: { type: "button" } }), () => {
    const owner = ownerIn.value.trim();
    const group = groupIn.value.trim();
    const inside = isDir && deepBox.checked;
    if (!owner && !group) return void toast("Enter an owner, a group or both.", { type: "info" });
    // Only what was changed is sent ("" keeps it), so a new group doesn't also reset every
    // owner inside; with nothing changed, Also change everything inside sends both.
    const newOwner = owner !== String(info.owner) ? owner : "";
    const newGroup = group !== String(info.group) ? group : "";
    if (!newOwner && !newGroup && !inside) return void toast("The owner is already like this.", { type: "info" });
    const send = newOwner || newGroup ? [newOwner, newGroup] : [owner, group];
    confirmThen(ownerBtn, "Change owner", inside, null, () => filesApi.chown(path, send[0], send[1], inside), "Owner changed");
  });

  let busy = false;
  // Asks first when everything inside is included or SimpleAdmin flags it as a system file;
  // then runs call() and reports. opener: the button that asked, where the focus goes back to
  // (before the question, and the focus in it, goes away).
  function confirmThen(opener, verb, inside, note, call, done) {
    if (busy) return;
    const lines = [];
    if (info.system) lines.push(`${name} is a system file or folder. Changing it can stop the system or its programs from working.`);
    if (inside) {
      const n = Number(info.items) || 0;
      lines.push(`Change ${info.partial ? "at least " : ""}${n.toLocaleString()} ${n === 1 ? "item" : "items"} inside ${name} too?`);
      if (note) lines.push(note);
    }
    if (!lines.length) return void run(call, done);
    const cancel = h("button", { class: "lg-btn", text: "Cancel", attrs: { type: "button" } });
    const go = h("button", { class: "lg-btn lg-btn-danger", text: verb, attrs: { type: "button" } });
    cancel.addEventListener("click", () => {
      opener.focus();
      ask.replaceChildren();
    });
    go.addEventListener("click", () => {
      opener.focus();
      ask.replaceChildren();
      run(call, done);
    });
    ask.replaceChildren(...lines.map((text) => h("p", { class: "sa-modal-text", text })), h("div", { class: "sa-perm-ask-actions" }, [cancel, go]));
    cancel.focus();
  }

  async function run(call, done) {
    busy = true;
    for (const b of [applyBtn, ownerBtn]) b.setAttribute("aria-busy", "true");
    let result;
    try {
      result = await call();
    } catch (err) {
      toast("That didn't work", { type: "bad", description: describe(err) });
      return;
    } finally {
      busy = false;
      for (const b of [applyBtn, ownerBtn]) b.removeAttribute("aria-busy");
    }
    toast(done, { type: "ok", description: summary(result) });
    try {
      info = await filesApi.info(path);
      current = parseInt(info.mode_octal, 8) || 0;
      ownerIn.value = String(info.owner);
      groupIn.value = String(info.group);
      deepBox.checked = false;
      sync();
    } catch {
      // the change went through; the list reload below shows what is there now
    }
    if (onChanged) onChanged();
  }

  sync();
  return h("section", { class: "sa-perm", attrs: { "aria-labelledby": `${id}-title` } }, [
    h("h3", { class: "sa-perm-title", text: "Permissions", attrs: { id: `${id}-title` } }),
    grid,
    h("p", { class: "sa-perm-line" }, [h("span", { class: "lg-muted", text: "Value " }), out]),
    specialNote,
    h("div", { class: "sa-perm-owner" }, [ownerField, groupField]),
    !elevated ? h("p", { class: "lg-muted lg-small sa-perm-note", text: "Changing the owner needs SimpleAdmin started with sudo." }) : null,
    deep,
    ask,
    h("div", { class: "sa-perm-actions" }, [ownerBtn, applyBtn]),
  ]);
}
