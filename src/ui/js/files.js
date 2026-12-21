// The Files section: browse the folder SimpleAdmin may use (FILE_ROOT), upload (picker or drag
// and drop), download, new folder, rename and delete; text files open in the editor (editor.js).
// API: docs/api.md, "Files". Paths are relative to FILE_ROOT ("" is the top); the current folder
// lives in memory. Every name and message from the server goes in as text (h() / textContent).
//   mountFiles(page, {editor}) -> {destroy()}   editor: false when FEATURES turns it off
import { ApiError, filesApi } from "./api.js";
import { bytes, h, icon, state } from "./dom.js";
import { openEditor, MAX_TEXT_BYTES } from "./editor.js";
import { rowMenu } from "./rowmenu.js";
import { lockForReadOnly } from "./rights.js";

const toast = (title, opts) => LadaGlass.toast(title, opts);
let counter = 0;
const uid = (prefix) => `${prefix}-${++counter}`;
const join = (folder, name) => (folder ? `${folder}/${name}` : name);

// 24-hour clock whatever the locale.
const whenFmt = new Intl.DateTimeFormat(undefined, { year: "numeric", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
const TYPE_ICON = { dir: "folder", file: "file", link: "link", other: "file" };
// A file's icon from its extension (lower case); anything else gets the plain file icon.
const KIND_EXTS = {
  image: "png jpg jpeg gif webp bmp tif tiff heic heif svg ico avif raw cr2 nef psd",
  video: "mp4 m4v mov avi mkv webm wmv flv mpg mpeg 3gp",
  audio: "mp3 m4a aac wav flac ogg oga opus aiff aif wma mid midi",
  box: "zip tar gz tgz bz2 tbz2 xz txz 7z rar zst lz lzma cab deb rpm pkg apk jar war",
  code: "py js mjs cjs ts tsx jsx c h cc cpp hpp cs java kt swift go rs rb php pl lua r m mm scala dart sql html htm css scss vue json xml yaml yml toml",
  text: "txt md markdown rst log ini conf cfg env pdf doc docx odt rtf pages tex",
  sheet: "csv tsv xls xlsx ods numbers",
  terminal: "sh bash zsh fish ps1 psm1 bat cmd command",
  key: "pem key crt cer der p12 pfx pub asc gpg",
  disk: "dmg iso img vhd vhdx vmdk qcow2",
};
const EXT_KIND = new Map(Object.entries(KIND_EXTS).flatMap(([kind, exts]) => exts.split(" ").map((ext) => [ext, kind])));
function fileIcon(name) {
  const dot = name.lastIndexOf(".");
  return dot > 0 ? EXT_KIND.get(name.slice(dot + 1).toLowerCase()) || "file" : "file";
}
const HIDDEN_KEY = "sa-files-show-hidden";
const isHidden = (name) => name.startsWith(".");
function readShowHidden() {
  try { return localStorage.getItem(HIDDEN_KEY) === "1"; } catch { return false; }
}

const parentOf = (p) => (p.includes("/") ? p.slice(0, p.lastIndexOf("/")) : "");
const fold = (s) => String(s).normalize("NFC").toLowerCase();
const plural = (n, one, many) => `${n.toLocaleString()} ${n === 1 ? one : many}`;
// "notes copy.txt", "notes copy 2.txt", …: the first name not in taken (a Set of folded names
// when the disk ignores case, else exact names). Folders and dot files keep the whole name.
function copyName(name, isDir, taken, folds) {
  const dot = isDir ? -1 : name.lastIndexOf(".");
  const [stem, ext] = dot > 0 ? [name.slice(0, dot), name.slice(dot)] : [name, ""];
  for (let i = 1; ; i++) {
    const n = `${stem} copy${i > 1 ? ` ${i}` : ""}${ext}`;
    if (!taken.has(folds ? fold(n) : n)) return n;
  }
}
const TYPE_WORD = { dir: "Folder", file: "File", link: "Link outside", other: "Special file" };

function describe(err) {
  return err instanceof ApiError ? err.message : "Something went wrong.";
}

// reveal: a path (relative to FILE_ROOT) to open at, its folder listed and the file marked.
export function mountFiles(page, { editor = true, reveal = null } = {}) {
  let path = "";
  let data = null;
  // The root's own name from the server ("/" for the whole disk, "C:" on Windows), never its path.
  let rootName = "Home";
  const underRoot = (rel) => (!rel ? rootName : rootName.endsWith("/") ? `${rootName}${rel}` : `${rootName}/${rel}`);
  let destroyed = false;
  let loadSeq = 0;
  const overlays = new Set();
  const editors = new Set();  // open editors, removed with the view (logout, idle timeout)

  // ---- page frame -----------------------------------------------------------------------------
  const picker = h("input", { class: "lg-sr-only", attrs: { type: "file", multiple: true, tabindex: "-1", "aria-hidden": "true" } });
  picker.addEventListener("change", () => {
    const files = Array.from(picker.files || []);
    picker.value = "";
    if (files.length) uploadAll(files);
  });
  const uploadBtn = button({ label: "Upload", iconName: "upload", primary: true });
  uploadBtn.addEventListener("click", () => picker.click());
  const folderBtn = button({ label: "New folder", iconName: "plus" });
  folderBtn.addEventListener("click", () => newFolder(folderBtn));
  const fileBtn = button({ label: "New file", iconName: "file" });
  fileBtn.addEventListener("click", () => newFile(fileBtn));
  for (const btn of [uploadBtn, folderBtn, fileBtn]) lockForReadOnly(btn);
  // What was cut or copied ({mode: "cut" | "copy", path, name, type}), for this page only.
  let held = null;
  const pasteHost = h("span", { class: "sa-paste" });
  const crumbs = h("nav", { class: "sa-crumbs", attrs: { "aria-label": "Folder" } });
  const uploadsHost = h("div", { class: "sa-uploads", attrs: { "aria-live": "polite" } });
  const listHost = h("div");
  let showHidden = readShowHidden();
  const hiddenBox = h("input", { class: "lg-check", attrs: { type: "checkbox", id: uid("sa-hidden") } });
  hiddenBox.checked = showHidden;
  hiddenBox.addEventListener("change", () => {
    showHidden = hiddenBox.checked;
    try { localStorage.setItem(HIDDEN_KEY, showHidden ? "1" : "0"); } catch { /* private mode: this page only */ }
    if (data && data.path === path) renderList();  // not over an error card for another folder
  });
  // How to reach the menu, worded for the device (CSS shows one): touch first on phones.
  const hint = h("p", { class: "sa-files-hint lg-muted lg-small" }, [
    h("span", { class: "sa-hint-touch", text: "Press and hold an item for more." }),
    h("span", { class: "sa-hint-mouse", text: "Right-click an item for more (Shift+F10 from the keyboard)." }),
  ]);
  const tools = h("div", { class: "sa-files-tools" }, [
    hint,
    h("label", { class: "sa-check", attrs: { for: hiddenBox.id } }, [hiddenBox, h("span", { text: "Show hidden files" })]),
  ]);
  const dropZone = h("div", { class: "sa-drop" }, [listHost]);
  page.classList.add("sa-files-page");
  page.append(
    h("header", { class: "sa-page-head" }, [
      h("h1", { class: "sa-page-title", text: "Files" }),
      h("div", { class: "sa-head-actions" }, [pasteHost, fileBtn, folderBtn, uploadBtn]),
    ]),
    crumbs,
    tools,
    uploadsHost,
    dropZone,
    picker,
  );

  // Drag and drop: files dropped anywhere on the list go into the current folder.
  let dragDepth = 0;
  dropZone.addEventListener("dragenter", (event) => {
    if (!hasFiles(event)) return;
    event.preventDefault();
    dragDepth += 1;
    dropZone.classList.add("sa-drop-over");
  });
  dropZone.addEventListener("dragover", (event) => {
    if (!hasFiles(event)) return;
    event.preventDefault();
    event.dataTransfer.dropEffect = "copy";
  });
  dropZone.addEventListener("dragleave", () => {
    dragDepth = Math.max(0, dragDepth - 1);
    if (!dragDepth) dropZone.classList.remove("sa-drop-over");
  });
  dropZone.addEventListener("drop", (event) => {
    if (!hasFiles(event)) return;
    event.preventDefault();
    dragDepth = 0;
    dropZone.classList.remove("sa-drop-over");
    const files = Array.from(event.dataTransfer.files || []);
    if (files.length) uploadAll(files);
  });
  function hasFiles(event) {
    return !!(event.dataTransfer && Array.from(event.dataTransfer.types || []).includes("Files"));
  }

  function button({ label, iconName, primary, danger }) {
    const cls = ["lg-btn", primary ? "lg-btn-primary" : "", danger ? "lg-btn-danger" : ""].filter(Boolean).join(" ");
    return h("button", { class: cls, attrs: { type: "button" } }, [iconName ? icon(iconName) : null, h("span", { text: label })]);
  }

  // ---- loading and the list ---------------------------------------------------------------------
  async function load(target = path, { quiet } = {}) {
    const seq = ++loadSeq;
    if (!quiet) listHost.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "loading", title: "Loading…" })]));
    let body;
    try {
      body = await filesApi.list(target);
    } catch (err) {
      if (destroyed || seq !== loadSeq) return;
      const retry = h("button", { class: "lg-btn", text: "Try again", attrs: { type: "button" } });
      retry.addEventListener("click", () => load(target));
      const actions = [retry];
      if (target) {
        const top = h("button", { class: "lg-btn", text: "Go to the top folder", attrs: { type: "button" } });
        top.addEventListener("click", () => load(""));
        actions.push(top);
      }
      path = target;
      data = null;  // the old listing must never be drawn, or acted on, under this path
      renderCrumbs();
      listHost.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "error", title: "Couldn't open this folder", text: describe(err), actions })]));
      return;
    }
    if (destroyed || seq !== loadSeq) return;
    data = body;
    if (typeof body.root_name === "string" && body.root_name) rootName = body.root_name;
    path = body.path;
    renderCrumbs();
    renderList();
  }

  function renderCrumbs() {
    const parts = path ? path.split("/") : [];
    const items = [{ label: rootName, path: "" }];
    parts.forEach((part, i) => items.push({ label: part, path: parts.slice(0, i + 1).join("/") }));
    crumbs.replaceChildren(h("ol", {}, items.map((item, i) => {
      const last = i === items.length - 1;
      if (last) return h("li", {}, [h("span", { class: "sa-crumb-current", text: item.label, attrs: { "aria-current": "location" } })]);
      const link = h("button", { class: "sa-crumb", text: item.label, attrs: { type: "button" } });
      link.addEventListener("click", () => load(item.path));
      return h("li", {}, [link]);
    })));
  }

  function renderList() {
    const all = (data && Array.isArray(data.entries)) ? data.entries : [];
    const entries = showHidden ? all : all.filter((e) => !isHidden(String(e.name)));
    if (!entries.length && all.length) {
      listHost.replaceChildren(h("section", { class: "lg-card" }, [
        state({ kind: "empty", iconName: "eye", title: "Only hidden files here", text: "Tick Show hidden files to see them." }),
      ]));
      return;
    }
    if (!entries.length) {
      listHost.replaceChildren(h("section", { class: "lg-card" }, [
        state({ kind: "empty", iconName: "folder", title: "This folder is empty", text: "Drop files here, or use Upload or New folder." }),
      ]));
      return;
    }
    listHost.replaceChildren(
      h("section", { class: "lg-card sa-files-card" }, [
        h("ul", { class: "sa-files", attrs: { "aria-label": "Files and folders" } }, entries.map(row)),
      ]),
      // The empty space under the list: right-click here for the folder's own menu.
      h("div", { class: "sa-files-below", attrs: { "aria-hidden": "true" } }),
    );
  }

  function meta(e) {
    const when = typeof e.mtime === "number" ? whenFmt.format(new Date(e.mtime * 1000)) : "";
    if (e.type === "file") return `${bytes(e.size)} · ${when}`;
    return `${TYPE_WORD[e.type] || "Item"} · ${when}`;
  }

  function row(e) {
    const name = String(e.name);
    const main = h("button", { class: "sa-file-name", attrs: { type: "button" } }, [
      icon(e.type === "file" ? fileIcon(name) : TYPE_ICON[e.type] || "file", `sa-file-i sa-file-${e.type}`),
      h("span", { class: "sa-file-text" }, [
        h("span", { class: "sa-file-label", text: name }),
        h("span", { class: "sa-file-meta lg-muted lg-small", text: meta(e) }),
      ]),
    ]);
    const li = h("li", { class: "sa-file", attrs: { "data-name": name, "data-type": e.type } }, [main]);
    main.addEventListener("click", () => {
      if (e.type === "dir") load(join(path, name));
      else if (e.type === "file" && editable(e)) edit(e, main);
      // Nothing to open directly: offer what can be done. After this click, or the menu's own
      // "click outside" handling would close it straight away.
      else setTimeout(() => menu.openAt(li), 0);
    });
    if (e.type === "dir") main.setAttribute("aria-label", `Open folder ${name}`);
    if (held && held.mode === "cut" && held.path === join(path, name)) li.classList.add("sa-file-cut");
    return li;
  }

  // The entry a row stands for, from the open listing.
  function entryOf(rowEl) {
    if (!rowEl || !data || data.path !== path || !Array.isArray(data.entries)) return null;
    return data.entries.find((en) => String(en.name) === rowEl.dataset.name) || null;
  }

  const editable = (e) => editor && e.type === "file" && e.size <= MAX_TEXT_BYTES;

  // ---- dialogs ----------------------------------------------------------------------------------
  function open(dialog, trigger) {
    document.body.append(dialog);
    overlays.add(dialog);
    LadaGlass.overlay.open(dialog, {
      trigger: trigger || document.activeElement,
      modal: true,
      onClose: () => {
        overlays.delete(dialog);
        dialog.remove();
      },
    });
  }
  const close = (dialog) => LadaGlass.overlay.close(dialog, "");

  function modal(title, body, footer) {
    const titleId = uid("sa-fdlg");
    const dialog = h("dialog", { class: "lg-modal sa-files-modal", attrs: { "aria-labelledby": titleId } }, [
      h("h2", { class: "lg-modal-title", text: title, attrs: { id: titleId } }),
      h("div", { class: "lg-modal-body sa-modal-body" }, body),
      footer ? h("div", { class: "lg-modal-actions" }, footer) : null,
    ]);
    return dialog;
  }

  // A form with one text field: Cancel and a submit button running submit(value) (true closes).
  function askName({ title, label, value, confirmLabel, submit, trigger }) {
    const input = h("input", { class: "lg-input", attrs: { type: "text", id: uid("sa-name"), autocomplete: "off", autocapitalize: "off", spellcheck: "false", required: true } });
    input.value = value || "";
    const err = h("p", { class: "lg-field-error sa-field-error", attrs: { id: `${input.id}-err` } });
    const cancel = h("button", { class: "lg-btn", text: "Cancel", attrs: { type: "button", "data-lg-close": true, value: "cancel" } });
    const ok = h("button", { class: "lg-btn lg-btn-primary", text: confirmLabel, attrs: { type: "submit" } });
    const titleId = uid("sa-fdlg");
    const form = h("form", { attrs: { novalidate: true } }, [
      h("h2", { class: "lg-modal-title", text: title, attrs: { id: titleId } }),
      h("div", { class: "lg-modal-body sa-modal-body" }, [
        h("div", { class: "lg-field" }, [h("label", { text: label, attrs: { for: input.id } }), input, err]),
      ]),
      h("div", { class: "lg-modal-actions" }, [cancel, ok]),
    ]);
    const dialog = h("dialog", { class: "lg-modal sa-files-modal", attrs: { "aria-labelledby": titleId } }, [form]);
    let busy = false;
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (busy) return;
      const v = input.value;
      const problem = nameProblem(v);
      if (problem) {
        err.textContent = problem;
        input.setAttribute("aria-invalid", "true");
        input.setAttribute("aria-describedby", err.id);
        input.focus();
        return;
      }
      busy = true;
      ok.setAttribute("aria-busy", "true");
      try {
        const message = await submit(v);
        if (message) {
          err.textContent = message;
          input.setAttribute("aria-invalid", "true");
          input.setAttribute("aria-describedby", err.id);
          input.focus();
        } else {
          close(dialog);
        }
      } finally {
        busy = false;
        ok.removeAttribute("aria-busy");
      }
    });
    open(dialog, trigger);
    input.focus();
    const dot = input.value.lastIndexOf(".");
    input.setSelectionRange(0, dot > 0 ? dot : input.value.length);
  }

  function nameProblem(v) {
    if (!v || !v.trim()) return "Enter a name.";
    if (v === "." || v === "..") return "That name isn't allowed.";
    if (v.includes("/")) return "A name can't contain /.";
    if (new TextEncoder().encode(v).length > 255) return "That name is too long.";
    return "";
  }

  // Returns the error text to show in the field, or "" when done.
  const HIDDEN_NOTE = "It's hidden. Tick Show hidden files to see it.";
  const hiddenNote = (name) => (!showHidden && isHidden(name) ? { description: HIDDEN_NOTE } : {});

  async function changed(run, okTitle, name, onDone) {
    try {
      await run();
    } catch (err) {
      if (err instanceof ApiError && ["exists", "bad_name", "is_folder"].includes(err.code)) return err.message;
      toast("That didn't work", { type: "bad", description: describe(err) });
      return "";
    }
    toast(okTitle, { type: "ok", ...hiddenNote(name) });
    await load(path, { quiet: true });
    if (onDone) onDone();
    return "";
  }

  function newFolder(trigger) {
    const here = path;
    askName({
      title: "New folder",
      label: "Name",
      confirmLabel: "Create",
      trigger,
      submit: (name) => changed(() => filesApi.mkdir(here, name), `Folder ${name} created`, name),
    });
  }

  function newFile(trigger) {
    const here = path;
    askName({
      title: "New file",
      label: "Name",
      confirmLabel: "Create",
      trigger,
      submit: (name) => changed(() => filesApi.newFile(here, name), `${name} created`, name, () => {
        // after the name dialog has closed
        if (editor && here === path) setTimeout(() => edit({ name, type: "file", size: 0 }, fileBtn), 0);
      }),
    });
  }

  function rename(e, trigger) {
    const from = join(path, e.name);
    askName({
      title: `Rename ${e.name}`,
      label: "New name",
      value: e.name,
      confirmLabel: "Rename",
      trigger,
      submit: (name) => (name === e.name ? Promise.resolve("") : changed(() => filesApi.rename(from, name), `Renamed to ${name}`, name)),
    });
  }

  function remove(e, trigger) {
    const target = join(path, e.name);
    const text = e.type === "dir"
      ? `Delete the folder ${e.name} and everything in it? This can't be undone.`
      : e.type === "link"
        ? `Delete the link ${e.name}? What it points to stays.`
        : `Delete ${e.name}? This can't be undone.`;
    const cancel = h("button", { class: "lg-btn", text: "Cancel", attrs: { type: "button", "data-lg-close": true, value: "cancel" } });
    const ok = h("button", { class: "lg-btn lg-btn-danger", text: "Delete", attrs: { type: "button" } });
    const dialog = modal(e.type === "dir" ? `Delete folder ${e.name}` : `Delete ${e.name}`, [h("p", { class: "sa-modal-text", text })], [cancel, ok]);
    ok.addEventListener("click", async () => {
      ok.setAttribute("aria-busy", "true");
      ok.disabled = true;
      try {
        await filesApi.remove(target);
      } catch (err) {
        toast(`Couldn't delete ${e.name}`, { type: "bad", description: describe(err) });
        close(dialog);
        return;
      }
      close(dialog);
      toast(`${e.name} deleted`, { type: "ok" });
      load(path, { quiet: true });
    });
    open(dialog, trigger);
    cancel.focus();
  }

  function edit(e, trigger) {
    editors.add(openEditor({ path: join(path, e.name), name: e.name, trigger, onSaved: () => load(path, { quiet: true }) }));
  }

  // ---- the context menu ---------------------------------------------------------------------
  function download(e) {
    const a = h("a", { attrs: { href: filesApi.downloadUrl(join(path, e.name)), download: e.name } });
    document.body.append(a);
    a.click();
    a.remove();
  }

  function menuItems(rowEl) {
    const e = entryOf(rowEl);
    const trigger = rowEl ? rowEl.querySelector("button") : null;
    const pasteHere = held ? [{ label: `Paste ${held.name}`, icon: "paste", run: () => paste(path) }] : [];
    if (!e) {
      return [
        { label: "New file", icon: "file", run: () => newFile(fileBtn) },
        { label: "New folder", icon: "plus", run: () => newFolder(folderBtn) },
        { label: "Upload", icon: "upload", run: () => picker.click() },
        ...pasteHere,
        { label: "Refresh", icon: "refresh", run: () => load(path) },
      ];
    }
    const at = join(path, e.name);
    const hold = (mode) => ({ label: mode === "cut" ? "Cut" : "Copy", icon: mode === "cut" ? "cut" : "copy", run: () => holdIt(mode, e) });
    const rename_ = { label: "Rename", icon: "rename", run: () => rename(e, trigger) };
    const props = { label: "Properties", icon: "info", run: () => properties(e, trigger) };
    const del = { label: "Delete", icon: "trash", danger: true, run: () => remove(e, trigger) };
    const moveTo = { label: "Move to…", icon: "move", run: () => pickFolder(e, "move", trigger) };
    const copyTo = { label: "Copy to…", icon: "copy", run: () => pickFolder(e, "copy", trigger) };
    if (e.type === "dir") {
      return [{ label: "Open", icon: "folder", run: () => load(at) }, "sep", hold("cut"), hold("copy"),
        ...(held ? [{ label: "Paste into", icon: "paste", run: () => paste(at) }] : []), "sep",
        rename_, moveTo, copyTo, "sep", props, "sep", del];
    }
    if (e.type === "file") {
      return [{ label: "Open", icon: "external", run: () => (editable(e) ? edit(e, trigger) : download(e)) },
        ...(editable(e) ? [{ label: "Edit", icon: "edit", run: () => edit(e, trigger) }] : []),
        { label: "Download", icon: "download", run: () => download(e) }, "sep", hold("cut"), hold("copy"), "sep",
        rename_, moveTo, copyTo, "sep", props, "sep", del];
    }
    if (e.type === "link") return [rename_, "sep", props, "sep", del];
    return [hold("cut"), "sep", rename_, moveTo, "sep", props, "sep", del];  // a device or FIFO
  }

  const menu = rowMenu(dropZone, { row: ".sa-file", items: menuItems, label: "File actions", className: "sa-files-menu" });

  // Keys on a focused row: F2 rename, Delete delete, Ctrl/Cmd+C, X and V.
  dropZone.addEventListener("keydown", (event) => {
    const t = event.target;
    if (!(t instanceof Element) || t.closest("input, textarea, [role=menu]")) return;
    const e = entryOf(t.closest(".sa-file"));
    const mod = (event.ctrlKey || event.metaKey) && !event.altKey && !event.shiftKey;
    const key = event.key.toLowerCase();
    let run = null;
    if (e && event.key === "F2" && !mod) run = () => rename(e, t);
    else if (e && (event.key === "Delete" || (event.key === "Backspace" && event.metaKey))) run = () => remove(e, t);
    else if (e && mod && (key === "c" || key === "x") && e.type !== "link") run = () => holdIt(key === "x" ? "cut" : "copy", e);
    else if (mod && key === "v" && held) run = () => paste(path);
    if (!run) return;
    event.preventDefault();
    run();
  });

  // ---- cut, copy and paste ----------------------------------------------------------------------
  function holdIt(mode, e) {
    held = { mode, path: join(path, e.name), name: String(e.name), type: e.type };
    renderPaste();
    markCut();
    toast(mode === "cut" ? `${e.name} cut` : `${e.name} copied`, { description: "Open a folder and choose Paste." });
  }

  // Dims the row that is cut, without redrawing the list (focus stays where it is).
  function markCut() {
    for (const li of listHost.querySelectorAll(".sa-file")) {
      li.classList.toggle("sa-file-cut", !!held && held.mode === "cut" && held.path === join(path, li.dataset.name));
    }
  }

  function renderPaste() {
    if (!held) {
      pasteHost.replaceChildren();
      return;
    }
    const pasteBtn = button({ label: `Paste ${held.name}`, iconName: "paste" });
    pasteBtn.addEventListener("click", () => paste(path));
    const clear = h("button", { class: "lg-btn lg-btn-ghost sa-paste-clear", attrs: { type: "button", "aria-label": `Forget ${held.name}` } }, [icon("x")]);
    clear.addEventListener("click", () => {
      held = null;
      renderPaste();
      markCut();
    });
    pasteHost.replaceChildren(pasteBtn, clear);
  }

  // The names in folder (a Set, folded when the disk ignores case) and whether they're folded.
  async function namesIn(folder) {
    const listing = data && data.path === folder ? data : await filesApi.list(folder);
    const folds = listing.fold_case === true;
    return { taken: new Set((listing.entries || []).map((en) => (folds ? fold(en.name) : String(en.name)))), folds };
  }

  // Puts what is held into folder. A copy into its own folder gets a "copy" name; a taken name
  // elsewhere asks Keep both or Cancel. A cut item is moved and then no longer held.
  async function paste(into) {
    if (!held) return;
    const it = held;
    const cut = it.mode === "cut";
    const from = parentOf(it.path);
    if (cut && from === into) {
      held = null;
      renderPaste();
      markCut();
      return;
    }
    let name = null;
    try {
      const { taken, folds } = await namesIn(into);
      if (taken.has(folds ? fold(it.name) : it.name)) {
        if (cut || from !== into) {
          if (!(await keepBoth(it.name))) return;
        }
        name = copyName(it.name, it.type === "dir", taken, folds);
      }
      if (cut) await filesApi.move(it.path, into, name);
      else await filesApi.copy(it.path, into, name);
    } catch (err) {
      toast(cut ? `Couldn't move ${it.name}` : `Couldn't copy ${it.name}`, { type: "bad", description: describe(err) });
      return;
    }
    if (cut) {
      held = null;
      renderPaste();
    }
    const done = name || it.name;
    toast(cut ? `Moved ${done}` : `Copied ${done}`, { type: "ok", ...hiddenNote(done) });
    await load(path, { quiet: true });
  }

  function keepBoth(name) {
    return new Promise((resolve) => {
      const cancel = h("button", { class: "lg-btn", text: "Cancel", attrs: { type: "button" } });
      const both = h("button", { class: "lg-btn lg-btn-primary", text: "Keep both", attrs: { type: "button" } });
      const dialog = modal(`${name} is already here`, [h("p", { class: "sa-modal-text", text: `Something called ${name} is already in this folder. Keep both gives the new one a name with "copy" in it.` })], [cancel, both]);
      let answer = false;
      cancel.addEventListener("click", () => close(dialog));
      both.addEventListener("click", () => {
        answer = true;
        close(dialog);
      });
      document.body.append(dialog);
      overlays.add(dialog);
      LadaGlass.overlay.open(dialog, {
        trigger: document.activeElement,
        modal: true,
        onClose: () => {
          overlays.delete(dialog);
          dialog.remove();
          resolve(answer);
        },
      });
      both.focus();
    });
  }

  // ---- Move to… and Copy to…: a small folder browser --------------------------------------------
  function pickFolder(e, mode, trigger) {
    const moving = mode === "move";
    const from = join(path, e.name);
    let cur = path;
    let seq = 0;
    const pickCrumbs = h("nav", { class: "sa-crumbs", attrs: { "aria-label": "Folder" } });
    const list = h("div", { class: "sa-pick" });
    const cancel = h("button", { class: "lg-btn", text: "Cancel", attrs: { type: "button", "data-lg-close": true, value: "cancel" } });
    const ok = h("button", { class: "lg-btn lg-btn-primary", text: moving ? "Move here" : "Copy here", attrs: { type: "button" } });
    const dialog = modal(`${moving ? "Move" : "Copy"} ${e.name}`, [pickCrumbs, list], [cancel, ok]);
    dialog.classList.add("sa-pick-modal");

    async function show(folder) {
      const mine = ++seq;
      list.replaceChildren(state({ kind: "loading", title: "Loading…" }));
      let body;
      try {
        body = await filesApi.list(folder);
      } catch (err) {
        if (mine !== seq) return;
        list.replaceChildren(state({ kind: "error", title: "Couldn't open this folder", text: describe(err) }));
        return;
      }
      if (mine !== seq) return;
      cur = body.path;
      const parts = cur ? cur.split("/") : [];
      const items = [{ label: rootName, path: "" }, ...parts.map((part, i) => ({ label: part, path: parts.slice(0, i + 1).join("/") }))];
      pickCrumbs.replaceChildren(h("ol", {}, items.map((item, i) => {
        if (i === items.length - 1) return h("li", {}, [h("span", { class: "sa-crumb-current", text: item.label, attrs: { "aria-current": "location" } })]);
        const b = h("button", { class: "sa-crumb", text: item.label, attrs: { type: "button" } });
        b.addEventListener("click", () => show(item.path));
        return h("li", {}, [b]);
      })));
      const folders = (body.entries || []).filter((en) => en.type === "dir" && (showHidden || !isHidden(String(en.name))));
      if (!folders.length) {
        list.replaceChildren(h("p", { class: "lg-muted sa-modal-text", text: "No folders in here." }));
        return;
      }
      list.replaceChildren(h("ul", { class: "sa-pick-list" }, folders.map((en) => {
        const b = h("button", { class: "sa-pick-folder", attrs: { type: "button" } }, [icon("folder", "sa-file-i sa-file-dir"), h("span", { text: String(en.name) })]);
        b.addEventListener("click", () => show(join(cur, String(en.name))));
        return h("li", {}, [b]);
      })));
    }

    ok.addEventListener("click", async () => {
      if (ok.disabled) return;
      let name = null;
      if (cur === path && moving) {
        toast(`${e.name} is already in this folder`);
        return;
      }
      ok.disabled = true;
      ok.setAttribute("aria-busy", "true");
      try {
        if (!moving && cur === path) {
          const { taken, folds } = await namesIn(cur);
          name = copyName(String(e.name), e.type === "dir", taken, folds);
        }
        if (moving) await filesApi.move(from, cur, name);
        else await filesApi.copy(from, cur, name);
      } catch (err) {
        toast(moving ? `Couldn't move ${e.name}` : `Couldn't copy ${e.name}`, { type: "bad", description: describe(err) });
        return;
      } finally {
        ok.disabled = false;
        ok.removeAttribute("aria-busy");
      }
      close(dialog);
      if (moving && held && held.path === from) {
        held = null;
        renderPaste();
      }
      toast(moving ? `Moved ${e.name}` : `Copied ${name || e.name}`, { type: "ok" });
      load(path, { quiet: true });
    });
    open(dialog, trigger);
    show(cur);
    ok.focus();
  }

  // ---- Properties -------------------------------------------------------------------------------
  async function properties(e, trigger) {
    let info;
    try {
      info = await filesApi.info(join(path, e.name));
    } catch (err) {
      toast(`Couldn't read ${e.name}`, { type: "bad", description: describe(err) });
      return;
    }
    const time = (t) => (typeof t === "number" ? whenFmt.format(new Date(t * 1000)) : null);
    const kind = { dir: "Folder", file: "File", link: info.link_inside === null ? "Link outside" : "Link", other: "Special file" }[info.type] || "Item";
    const where = parentOf(info.path || "");
    const sizeText = (n) => (n >= 1024 ? `${bytes(n)} (${n.toLocaleString()} bytes)` : bytes(n));
    const rows = [["Kind", kind], ["Where", underRoot(where)]];
    if (info.type === "dir") {
      rows.push(["Contains", `${info.partial ? "At least " : ""}${plural(info.items || 0, "item", "items")}, ${sizeText(info.size || 0)}`]);
    } else if (info.type === "file") {
      rows.push(["Size", sizeText(info.size || 0)]);
    }
    if (info.type === "link") rows.push(["Points to", info.link_inside === null ? "Somewhere outside the folder SimpleAdmin may use" : underRoot(info.link_inside)]);
    rows.push(["Modified", time(info.mtime)], ["Changed", time(info.ctime)], ["Created", time(info.created)]);
    rows.push(["Permissions", `${info.mode} (${info.mode_octal})`], ["Owner", `${info.owner}, group ${info.group}`]);
    const dl = h("dl", { class: "sa-props" }, rows.filter(([, v]) => v).flatMap(([k, v]) => [h("dt", { text: k }), h("dd", { text: v })]));
    const closeBtn = h("button", { class: "lg-btn lg-btn-primary", text: "Close", attrs: { type: "button", "data-lg-close": true, value: "close" } });
    const dialog = modal(String(e.name), [dl], [closeBtn]);
    open(dialog, trigger);
    closeBtn.focus();
  }

  // ---- uploads ----------------------------------------------------------------------------------
  let uploading = false;
  const queue = [];

  function uploadAll(files) {
    const folder = path;
    for (const file of files) queue.push({ file, folder });
    if (!uploading) runQueue();
  }

  async function runQueue() {
    uploading = true;
    let done = 0;
    let failed = 0;
    let hidden = 0;
    while (queue.length && !destroyed) {
      const { file, folder } = queue.shift();
      const result = await uploadOne(file, folder);
      if (result === "done") {
        done += 1;
        if (isHidden(file.name)) hidden += 1;
      }
      else if (result === "failed") failed += 1;
    }
    uploading = false;
    if (destroyed) return;
    if (done) toast(done === 1 ? "1 file uploaded" : `${done} files uploaded`, { type: "ok", ...(hidden && !showHidden ? { description: HIDDEN_NOTE } : {}) });
    if (failed) toast(failed === 1 ? "1 upload failed" : `${failed} uploads failed`, { type: "bad" });
    load(path, { quiet: true });
  }

  // What is already called name in folder, as far as the open listing knows (null if nothing).
  // On a disk that ignores case (the listing's fold_case, as macOS disks by default), names
  // that differ only in case or Unicode form are the same entry.
  function listed(folder, name) {
    if (!data || data.path !== folder || !Array.isArray(data.entries)) return null;
    const exact = data.entries.find((en) => en.name === name);
    if (exact || data.fold_case !== true) return exact || null;
    return data.entries.find((en) => fold(en.name) === fold(name)) || null;
  }

  async function uploadOne(file, folder, overwrite = false) {
    // Ask before sending: the server refuses an existing name before reading the body, and a
    // browser still sending a large file may then see only a reset connection, not the answer.
    const there = overwrite ? null : listed(folder, file.name);
    if (there && there.type === "dir") {
      toast(`Couldn't upload ${file.name}`, { type: "bad", description: "A folder with that name is already there." });
      return "failed";
    }
    if (there) {
      if (!(await confirmReplace(there.name))) return "skipped";
      overwrite = true;
    }
    const bar = h("progress", { attrs: { max: "100", value: "0", "aria-label": `Uploading ${file.name}` } });
    const pct = h("span", { class: "sa-upload-pct lg-small", text: "0 %" });
    const cancel = h("button", { class: "lg-btn lg-btn-ghost sa-upload-cancel", attrs: { type: "button", "aria-label": `Cancel upload of ${file.name}` } }, [icon("x")]);
    const item = h("div", { class: "lg-card sa-upload" }, [
      h("span", { class: "sa-upload-name", text: file.name }),
      h("span", { class: "sa-upload-side" }, [h("span", { class: "lg-muted lg-small", text: bytes(file.size) }), pct, cancel]),
      bar,
    ]);
    uploadsHost.append(item);
    const job = filesApi.upload(folder, file, { overwrite, onProgress: (f) => {
      bar.value = Math.round(f * 100);
      pct.textContent = `${Math.round(f * 100)} %`;
    } });
    cancel.addEventListener("click", () => job.abort());
    try {
      await job.promise;
      return "done";
    } catch (err) {
      if (err instanceof ApiError && err.code === "aborted") return "skipped";
      if (err instanceof ApiError && err.code === "exists" && !overwrite) {
        item.remove();
        if (await confirmReplace(file.name)) return uploadOne(file, folder, true);
        return "skipped";
      }
      toast(`Couldn't upload ${file.name}`, { type: "bad", description: describe(err) });
      return "failed";
    } finally {
      item.remove();
    }
  }

  function confirmReplace(name) {
    return new Promise((resolve) => {
      const skip = h("button", { class: "lg-btn", text: "Skip", attrs: { type: "button" } });
      const replace = h("button", { class: "lg-btn lg-btn-danger", text: "Replace", attrs: { type: "button" } });
      const dialog = modal(`Replace ${name}?`, [h("p", { class: "sa-modal-text", text: `A file called ${name} is already in this folder. Replacing it can't be undone.` })], [skip, replace]);
      let answer = false;
      skip.addEventListener("click", () => close(dialog));
      replace.addEventListener("click", () => {
        answer = true;
        close(dialog);
      });
      document.body.append(dialog);
      overlays.add(dialog);
      LadaGlass.overlay.open(dialog, {
        trigger: document.activeElement,
        modal: true,
        onClose: () => {
          overlays.delete(dialog);
          dialog.remove();
          resolve(answer);
        },
      });
      skip.focus();
    });
  }

  if (reveal) revealFile(reveal);
  else load("");

  async function revealFile(rel) {
    const cut = rel.lastIndexOf("/");
    const folder = cut < 0 ? "" : rel.slice(0, cut);
    const name = rel.slice(cut + 1);
    if (isHidden(name) && !showHidden) {
      showHidden = hiddenBox.checked = true;  // for this visit only: the saved choice stays
    }
    await load(folder);
    if (destroyed) return;
    const li = listHost.querySelector(`.sa-file[data-name="${CSS.escape(name)}"]`);
    if (!li) {
      if (data) toast(`${name} isn't in this folder any more.`, { type: "bad" });
      return;
    }
    li.classList.add("sa-file-reveal");
    li.scrollIntoView({ block: "center" });
    li.querySelector(".sa-file-name").focus();
  }
  return {
    destroy() {
      destroyed = true;
      queue.length = 0;
      for (const d of overlays) d.remove();
      overlays.clear();
      for (const ed of editors) ed.destroy();
      editors.clear();
      menu.destroy();
    },
  };
}
