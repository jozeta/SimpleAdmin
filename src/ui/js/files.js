// The Files section: browse the folder SimpleAdmin may use (FILE_ROOT), upload (picker or drag
// and drop), download, new folder, rename and delete; text files open in the editor (editor.js).
// API: docs/api.md, "Files". Paths are relative to FILE_ROOT ("" is the top); the current folder
// lives in memory. Every name and message from the server goes in as text (h() / textContent).
//   mountFiles(page, {editor}) -> {destroy()}   editor: false when FEATURES turns it off
import { ApiError, filesApi } from "./api.js";
import { bytes, h, icon, state } from "./dom.js";
import { openEditor, MAX_TEXT_BYTES } from "./editor.js";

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

const TYPE_WORD = { dir: "Folder", file: "File", link: "Link outside", other: "Special file" };

function describe(err) {
  return err instanceof ApiError ? err.message : "Something went wrong.";
}

export function mountFiles(page, { editor = true } = {}) {
  let path = "";
  let data = null;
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
  const tools = h("div", { class: "sa-files-tools" }, [
    h("label", { class: "sa-check", attrs: { for: hiddenBox.id } }, [hiddenBox, h("span", { text: "Show hidden files" })]),
  ]);
  const dropZone = h("div", { class: "sa-drop" }, [listHost]);
  page.classList.add("sa-files-page");
  page.append(
    h("header", { class: "sa-page-head" }, [
      h("h1", { class: "sa-page-title", text: "Files" }),
      h("div", { class: "sa-head-actions" }, [folderBtn, uploadBtn]),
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
    path = body.path;
    renderCrumbs();
    renderList();
  }

  function renderCrumbs() {
    const parts = path ? path.split("/") : [];
    const items = [{ label: "Home", path: "" }];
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
    listHost.replaceChildren(h("section", { class: "lg-card sa-files-card" }, [
      h("ul", { class: "sa-files", attrs: { "aria-label": "Files and folders" } }, entries.map(row)),
    ]));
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
    main.addEventListener("click", () => {
      if (e.type === "dir") load(join(path, name));
      else if (e.type === "file" && editable(e)) edit(e, main);
      else actions(e, main);
    });
    if (e.type === "dir") main.setAttribute("aria-label", `Open folder ${name}`);
    const more = h("button", { class: "lg-btn lg-btn-ghost sa-file-more", attrs: { type: "button", "aria-label": `Actions for ${name}` } }, [icon("menu")]);
    more.addEventListener("click", () => actions(e, more));
    return h("li", { class: "sa-file", attrs: { "data-name": name, "data-type": e.type } }, [main, more]);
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

  async function changed(run, okTitle, name) {
    try {
      await run();
    } catch (err) {
      if (err instanceof ApiError && ["exists", "bad_name", "is_folder"].includes(err.code)) return err.message;
      toast("That didn't work", { type: "bad", description: describe(err) });
      return "";
    }
    toast(okTitle, { type: "ok", ...hiddenNote(name) });
    await load(path, { quiet: true });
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

  // The actions for one entry, as a small dialog of full-width buttons (works the same on touch).
  function actions(e, trigger) {
    const buttons = [];
    const add = (label, iconName, fn, danger) => {
      const b = button({ label, iconName, danger });
      b.classList.add("sa-action");
      b.addEventListener("click", () => {
        close(dialog);
        fn();
      });
      buttons.push(b);
    };
    const notes = [];
    if (e.type === "dir") add("Open", "folder", () => load(join(path, e.name)));
    if (e.type === "file") {
      const a = h("a", { class: "lg-btn sa-action", attrs: { href: filesApi.downloadUrl(join(path, e.name)), download: e.name } }, [icon("download"), h("span", { text: "Download" })]);
      a.addEventListener("click", () => setTimeout(() => close(dialog), 0));
      buttons.push(a);
      if (editable(e)) add("Edit", "edit", () => edit(e, trigger));
      else if (editor) notes.push("Files over 1 MB can't be edited here.");
    }
    if (e.type === "link") notes.push("This link points outside the folder SimpleAdmin may use, so it can't be opened.");
    add("Rename", "edit", () => rename(e, trigger));
    add("Delete", "trash", () => remove(e, trigger), true);
    const cancel = h("button", { class: "lg-btn sa-action", text: "Cancel", attrs: { type: "button", "data-lg-close": true, value: "cancel" } });
    const body = [
      h("p", { class: "lg-muted lg-small sa-modal-text", text: meta(e) }),
      ...notes.map((n) => h("p", { class: "sa-modal-text", text: n })),
      h("div", { class: "sa-actions" }, [...buttons, cancel]),
    ];
    const dialog = modal(e.name, body);
    open(dialog, trigger);
    buttons[0].focus();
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
  const fold = (s) => String(s).normalize("NFC").toLowerCase();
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

  load("");
  return {
    destroy() {
      destroyed = true;
      queue.length = 0;
      for (const d of overlays) d.remove();
      overlays.clear();
      for (const ed of editors) ed.destroy();
      editors.clear();
    },
  };
}
