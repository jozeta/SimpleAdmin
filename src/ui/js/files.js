// The Files section: browse the folder SimpleAdmin may use (FILE_ROOT), upload (picker or drag
// and drop), download, new folder, rename and delete; text files open in the editor (editor.js).
// Search below the open folder (names, and contents on request); select several items for Copy
// to…, Move to… and Delete, run one item at a time; Properties edits permissions (perms.js).
// API: docs/api.md, "Files". Paths are relative to FILE_ROOT ("" is the top); the current folder
// lives in memory. Every name and message from the server goes in as text (h() / textContent).
//   mountFiles(page, {editor, reveal, elevated}) -> {destroy()}
//     editor: false when FEATURES turns it off; elevated: SimpleAdmin runs as root
import { ApiError, filesApi } from "./api.js";
import { bytes, h, icon, printable, state } from "./dom.js";
import { openEditor, MAX_TEXT_BYTES } from "./editor.js";
import { permissionsBlock } from "./perms.js";
import { rowMenu } from "./rowmenu.js";
import { isReadOnly, lockForReadOnly, READ_ONLY_TEXT } from "./rights.js";

const toast = (title, opts) => LadaGlass.toast(title, opts);
let counter = 0;
const uid = (prefix) => `${prefix}-${++counter}`;
// A file or folder name as shown: any local user names their own, control characters included,
// so they are written out. Every action keeps the real name.
const nameText = (v) => printable(v, { oneLine: true });
const join = (folder, name) => (folder ? `${folder}/${name}` : name);

// 24-hour clock whatever the locale.
const whenFmt = new Intl.DateTimeFormat(undefined, { year: "numeric", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
// A server time (Unix seconds) as text: none when it isn't a number, `unknown` when it lies
// outside what a browser date can hold (format() would throw, and the list would never draw).
function formatTime(t, unknown) {
  if (typeof t !== "number") return null;
  const d = new Date(t * 1000);
  return Number.isFinite(d.getTime()) ? whenFmt.format(d) : unknown;
}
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
const hiddenEntry = (e) => e.hidden === true || isHidden(String(e.name));  // the server knows Windows' own mark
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
export function mountFiles(page, { editor = true, reveal = null, elevated = false } = {}) {
  let path = "";
  let data = null;
  // The root's own name from the server ("/" for the whole disk, "C:" on Windows), never its path.
  let rootName = "Home";
  const underRoot = (rel) => nameText(!rel ? rootName : rootName.endsWith("/") ? `${rootName}${rel}` : `${rootName}/${rel}`);  // for showing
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
  const headActions = h("div", { class: "sa-head-actions" }, [pasteHost, fileBtn, folderBtn, uploadBtn]);
  // With items selected, a bar of what can be done to them replaces the buttons above.
  const selected = new Set();  // names in the open folder
  let anchor = null;           // the name last ticked, for Shift-click ranges
  let batchRunning = false;
  const selCount = h("span", { class: "sa-sel-count", attrs: { "aria-live": "polite" } });
  const selCopy = lockForReadOnly(button({ label: "Copy to…", iconName: "copy" }));
  const selMove = lockForReadOnly(button({ label: "Move to…", iconName: "move" }));
  const selDelete = lockForReadOnly(button({ label: "Delete", iconName: "trash", danger: true }));
  const selClear = button({ label: "Clear", iconName: "x" });
  const selBar = h("div", { class: "sa-head-actions sa-sel-bar", attrs: { role: "toolbar", "aria-label": "Selected items", hidden: true } }, [selCount, selCopy, selMove, selDelete, selClear]);
  selCopy.addEventListener("click", () => { if (!batchRunning) pickFolder(selectedEntries(), "copy", selCopy); });
  selMove.addEventListener("click", () => { if (!batchRunning) pickFolder(selectedEntries(), "move", selMove); });
  selDelete.addEventListener("click", () => { if (!batchRunning) removeMany(selectedEntries(), selDelete); });
  selClear.addEventListener("click", () => { if (!batchRunning) clearSelection(); });
  const crumbs = h("nav", { class: "sa-crumbs", attrs: { "aria-label": "Folder" } });
  const uploadsHost = h("div", { class: "sa-uploads", attrs: { "aria-live": "polite" } });
  const listHost = h("div");
  let showHidden = readShowHidden();
  const hiddenBox = h("input", { class: "lg-check", attrs: { type: "checkbox", id: uid("sa-hidden") } });
  hiddenBox.checked = showHidden;
  hiddenBox.addEventListener("change", () => {
    showHidden = hiddenBox.checked;
    try { localStorage.setItem(HIDDEN_KEY, showHidden ? "1" : "0"); } catch { /* private mode: this page only */ }
    if (search) {
      if (search.body) renderResults();
    } else if (data && data.path === path) renderList();  // not over an error card for another folder
  });
  // How to reach the menu, worded for the device (CSS shows one): touch first on phones.
  const hint = h("p", { class: "sa-files-hint lg-muted lg-small" }, [
    h("span", { class: "sa-hint-touch", text: "Touch and hold an item for more." }),
    h("span", { class: "sa-hint-mouse", text: "Right-click an item for more (Shift+F10 from the keyboard)." }),
  ]);
  // Search below the open folder: Enter runs it, Escape or clearing the field goes back.
  const searchBox = h("input", { class: "lg-input", attrs: { type: "search", "aria-label": "Search in this folder", placeholder: "Search in this folder", autocomplete: "off", autocapitalize: "off", spellcheck: "false", enterkeyhint: "search", maxlength: "200" } });
  const contentBox = h("input", { class: "lg-check", attrs: { type: "checkbox", id: uid("sa-content") } });
  const searchForm = h("form", { class: "sa-files-search", attrs: { role: "search", novalidate: true } }, [
    h("div", { class: "lg-search" }, [h("span", { class: "lg-icon sa-i sa-i-search", attrs: { "aria-hidden": "true" } }), searchBox]),
    h("label", { class: "sa-check", attrs: { for: contentBox.id } }, [contentBox, h("span", { text: "Search contents too" })]),
  ]);
  searchForm.addEventListener("submit", (event) => {
    event.preventDefault();
    runSearch();
  });
  searchBox.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || (!search && !searchBox.value)) return;
    event.preventDefault();
    endSearch();
  });
  searchBox.addEventListener("input", () => {
    if (!searchBox.value && search) endSearch();
  });
  // One status that stays in the page: a search's outcome is set into it (a status inserted
  // already filled is often not read out).
  const searchStatus = h("p", { class: "lg-sr-only sa-search-status", attrs: { role: "status" } });
  const tools = h("div", { class: "sa-files-tools" }, [
    searchForm,
    searchStatus,
    hint,
    h("label", { class: "sa-check", attrs: { for: hiddenBox.id } }, [hiddenBox, h("span", { text: "Show hidden files" })]),
  ]);
  const dropZone = h("div", { class: "sa-drop" }, [listHost]);
  page.classList.add("sa-files-page");
  page.append(
    h("header", { class: "sa-page-head" }, [
      h("h1", { class: "sa-page-title", text: "Files" }),
      headActions,
      selBar,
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
    // Opening a folder ends a search; a quiet refresh (after an upload) leaves its results shown.
    if (search && !quiet) stopSearch(true);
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
      if (target !== path) selected.clear();
      path = target;
      data = null;  // the old listing must never be drawn, or acted on, under this path
      renderCrumbs();
      renderSelection();
      if (search) return;
      listHost.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "error", title: "Couldn't open this folder", text: describe(err), actions })]));
      return;
    }
    if (destroyed || seq !== loadSeq) return;
    data = body;
    if (typeof body.root_name === "string" && body.root_name) rootName = body.root_name;
    if (body.path !== path) {
      selected.clear();
      anchor = null;
    }
    path = body.path;
    renderCrumbs();
    if (search) renderSelection();
    else renderList();
  }

  function renderCrumbs() {
    const parts = path ? path.split("/") : [];
    const items = [{ label: rootName, path: "" }];
    parts.forEach((part, i) => items.push({ label: part, path: parts.slice(0, i + 1).join("/") }));
    crumbs.replaceChildren(h("ol", {}, items.map((item, i) => {
      const last = i === items.length - 1;
      if (last) return h("li", {}, [h("span", { class: "sa-crumb-current", text: nameText(item.label), attrs: { "aria-current": "location" } })]);
      const link = h("button", { class: "sa-crumb", text: nameText(item.label), attrs: { type: "button" } });
      link.addEventListener("click", () => load(item.path));
      return h("li", {}, [link]);
    })));
  }

  const visibleEntries = () => {
    const all = (data && data.path === path && Array.isArray(data.entries)) ? data.entries : [];
    return showHidden ? all : all.filter((e) => !hiddenEntry(e));
  };

  function renderList() {
    const all = (data && Array.isArray(data.entries)) ? data.entries : [];
    const entries = showHidden ? all : all.filter((e) => !hiddenEntry(e));
    // Only what is listed stays selected (not what was deleted, or hidden meanwhile).
    const shown = new Set(entries.map((e) => String(e.name)));
    for (const name of [...selected]) if (!shown.has(name)) selected.delete(name);
    renderSelection();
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
    // The server lists at most 50,000 entries of a folder, read in at most 10 seconds.
    const partial = data && data.truncated === true
      ? [h("p", { class: "lg-muted lg-small sa-files-note", text: "This folder holds more than can be listed here (50,000 items, or 10 seconds of reading), so only part of it is shown. Search for a name, or use the terminal, to find the rest." })]
      : [];
    listHost.replaceChildren(
      ...partial,
      h("section", { class: "lg-card sa-files-card" }, [
        h("ul", { class: `sa-files${selected.size ? " sa-selecting" : ""}`, attrs: { "aria-label": "Files and folders" } }, entries.map(row)),
      ]),
      // The empty space under the list: right-click here for the folder's own menu.
      h("div", { class: "sa-files-below", attrs: { "aria-hidden": "true" } }),
    );
  }

  // A link the server could resolve inside the root: where it points, for the row's text.
  const linkInside = (e) => (e.link === true && typeof e.link_to === "string" ? e.link_to : null);

  function meta(e) {
    const when = formatTime(e.mtime, "time unknown") || "";
    const to = linkInside(e);
    if (to !== null) return `Link to ${underRoot(to)} · ${when}`;
    if (e.type === "file") return `${bytes(e.size)} · ${when}`;
    return `${TYPE_WORD[e.type] || "Item"} · ${when}`;
  }

  function row(e) {
    const name = String(e.name);
    const main = h("button", { class: "sa-file-name", attrs: { type: "button" } }, [
      icon(e.link === true ? "link" : e.type === "file" ? fileIcon(name) : TYPE_ICON[e.type] || "file", `sa-file-i sa-file-${e.type}`),
      h("span", { class: "sa-file-text" }, [
        h("span", { class: "sa-file-label", text: nameText(name) }),
        h("span", { class: "sa-file-meta lg-muted lg-small", text: meta(e) }),
      ]),
    ]);
    const pick = h("input", { class: "lg-check sa-file-check", attrs: { type: "checkbox", "aria-label": `Select ${nameText(name)}` } });
    pick.checked = selected.has(name);
    // A click on the label around the box (its 44 px target) reaches the box as a new click,
    // which may not carry the Shift key: note it on the way.
    let shift = false;
    const pickWrap = h("label", { class: "sa-file-pick" }, [pick]);
    pickWrap.addEventListener("click", (event) => {
      if (event.target === pickWrap) shift = event.shiftKey;
    });
    pick.addEventListener("click", (event) => {
      tick(name, pick.checked, event.shiftKey || shift);
      shift = false;
    });
    const li = h("li", { class: `sa-file${pick.checked ? " sa-file-selected" : ""}`, attrs: { "data-name": name, "data-type": e.type } }, [pickWrap, main]);
    main.addEventListener("click", () => {
      if (e.type === "dir") load(join(path, name));
      else if (fileLink(e)) revealFile(linkInside(e));
      else if (e.type === "file" && editable(e)) edit(e, main);
      // Nothing to open directly: offer what can be done. After this click, or the menu's own
      // "click outside" handling would close it straight away.
      else setTimeout(() => menu.openAt(li), 0);
    });
    if (e.type === "dir") main.setAttribute("aria-label", `Open folder ${nameText(name)}`);
    if (held && held.mode === "cut" && held.path === join(path, name)) li.classList.add("sa-file-cut");
    return li;
  }

  // The entry a row stands for, from the open listing.
  function entryOf(rowEl) {
    if (!rowEl || !data || data.path !== path || !Array.isArray(data.entries)) return null;
    return data.entries.find((en) => String(en.name) === rowEl.dataset.name) || null;
  }

  // A link to a file is never edited or saved through (it could point at a system file): it
  // offers to show the file it points to, which is then opened in its own folder.
  const fileLink = (e) => e.type === "file" && linkInside(e) !== null;
  const editable = (e) => editor && e.type === "file" && !fileLink(e) && e.size <= MAX_TEXT_BYTES;


  const lockedOr = (run) => (isReadOnly() ? toast(READ_ONLY_TEXT, { type: "info" }) : run());

  // ---- selecting several ------------------------------------------------------------------------
  // Ticks or unticks name; with Shift, everything from the last ticked row to this one alike.
  function tick(name, on, range) {
    const names = visibleEntries().map((e) => String(e.name));
    const from = range && anchor !== null ? names.indexOf(anchor) : -1;
    const to = names.indexOf(name);
    const span = from >= 0 && to >= 0 ? names.slice(Math.min(from, to), Math.max(from, to) + 1) : [name];
    for (const n of span) {
      if (on) selected.add(n);
      else selected.delete(n);
    }
    anchor = name;
    renderSelection();
  }

  function selectAll() {
    for (const e of visibleEntries()) selected.add(String(e.name));
    renderSelection();
  }

  function clearSelection() {
    selected.clear();
    anchor = null;
    renderSelection();
  }

  const selectedEntries = () => visibleEntries().filter((e) => selected.has(String(e.name)));

  // The boxes, row marks and the bar, without redrawing the list (focus stays where it is).
  function renderSelection() {
    const list = listHost.querySelector(".sa-files:not(.sa-results)");
    if (list) {
      list.classList.toggle("sa-selecting", selected.size > 0);
      for (const li of list.querySelectorAll(".sa-file")) {
        const on = selected.has(li.dataset.name);
        li.classList.toggle("sa-file-selected", on);
        const box = li.querySelector(".sa-file-check");
        if (box) box.checked = on;
      }
    }
    const showBar = selected.size > 0 && !search;
    const hadFocus = selBar.contains(document.activeElement);
    selBar.hidden = !showBar;
    headActions.hidden = showBar;
    if (!batchRunning) selCount.textContent = `${plural(selected.size, "item", "items")} selected`;
    for (const b of [selCopy, selMove, selDelete, selClear]) b.toggleAttribute("aria-busy", batchRunning);
    if (hadFocus && !showBar) {
      const first = listHost.querySelector(".sa-file-name");
      if (first) first.focus({ preventScroll: true });
    }
  }

  // Runs copy, move or delete for items one at a time through the usual endpoints, saying how far
  // it is; then lists what failed, with the server's reasons. Failed items stay selected.
  // trigger: the button that started it (the report dialog hands the focus back to it).
  async function runBatch(kind, items, dest = null, trigger = null) {
    const words = {
      copy: ["Copying", "copied", "Copy"],
      move: ["Moving", "moved", "Move"],
      delete: ["Deleting", "deleted", "Delete"],
    }[kind];
    const from = path;
    const failures = [];
    let linkedOut = 0;
    // Where the first of them is in the list: after the batch the focus goes to the row there now
    // (the next one after those deleted or moved away, or the first one copied).
    const rowNames = [...listHost.querySelectorAll(".sa-files:not(.sa-results) .sa-file")].map((li) => li.dataset.name);
    const picked = new Set(items.map((e) => String(e.name)));
    const firstAt = Math.max(0, rowNames.findIndex((n) => picked.has(n)));
    batchRunning = true;
    renderSelection();
    let names = null;
    try {
      if (kind === "copy" && dest === from) names = await namesIn(dest);
    } catch {
      names = null;
    }
    for (let i = 0; i < items.length; i++) {
      if (destroyed) return;
      const e = items[i];
      const at = join(from, String(e.name));
      selCount.textContent = `${words[0]} ${i + 1} of ${items.length}…`;
      try {
        if (kind === "delete") await filesApi.remove(at);
        else if (kind === "move") await filesApi.move(at, dest, null);
        else {
          let name = null;
          if (dest === from) {
            if (!names) throw new ApiError("names", "Couldn't read the folder to pick a new name.", 0);
            name = copyName(String(e.name), e.type === "dir", names.taken, names.folds);
            names.taken.add(names.folds ? fold(name) : name);
          }
          linkedOut += leftOut(await filesApi.copy(at, dest, name));
        }
      } catch (err) {
        failures.push([String(e.name), describe(err)]);
      }
    }
    batchRunning = false;
    if (destroyed) return;
    if (kind !== "copy" && held && parentOf(held.path) === from && items.some((e) => String(e.name) === held.name) && !failures.some(([n]) => n === held.name)) {
      held = null;
      renderPaste();
    }
    selected.clear();
    for (const [name] of failures) selected.add(name);
    await load(path, { quiet: true });
    if (destroyed) return;
    renderSelection();
    const done = items.length - failures.length;
    if (!failures.length) {
      toast(`${plural(done, "item", "items")} ${words[1]}`, linkedOut ? { type: "info", description: leftOutNote(linkedOut) } : { type: "ok" });
      // Once the confirmation has finished closing (the page is inert until then), the focus,
      // if it was left on the hidden selection bar or nowhere, goes to the row where they were.
      whenNoDialog(() => {
        const active = document.activeElement;
        const lost = !active || active === document.body || !active.isConnected || selBar.contains(active) || active.getClientRects().length === 0;
        if (destroyed || search || !lost) return;
        const rows = listHost.querySelectorAll(".sa-files:not(.sa-results) .sa-file .sa-file-name");
        const target = rows[Math.min(firstAt, rows.length - 1)];
        if (target) target.focus();
      });
      return;
    }
    const closeBtn = h("button", { class: "lg-btn lg-btn-primary", text: "Close", attrs: { type: "button", "data-lg-close": true, value: "close" } });
    const dialog = modal(`${failures.length} of ${items.length} couldn't be ${words[1]}`, [
      done ? h("p", { class: "sa-modal-text", text: `${plural(done, "item was", "items were")} ${words[1]}. These stay selected:` }) : null,
      h("ul", { class: "sa-batch-failures" }, failures.map(([name, why]) => h("li", {}, [
        h("strong", { text: nameText(name) }),
        h("span", { class: "lg-muted", text: ` ${why}` }),
      ]))),
    ], [closeBtn]);
    open(dialog, trigger && trigger.isConnected ? trigger : selCount);
    closeBtn.focus();
  }

  // Runs fn once no modal dialog is open (or closing) any more.
  function whenNoDialog(fn) {
    const d = document.querySelector("dialog[open]");
    if (!d) return void fn();
    d.addEventListener("close", () => setTimeout(() => whenNoDialog(fn)), { once: true });
  }

  // Delete for several: the count and the first five names, then one at a time.
  function removeMany(items, trigger) {
    if (!items.length) return;
    const first = items.slice(0, 5).map((e) => h("li", { text: nameText(e.name) }));
    const more = items.length > 5 ? h("p", { class: "lg-muted sa-modal-text", text: `and ${plural(items.length - 5, "more", "more")}` }) : null;
    const cancel = h("button", { class: "lg-btn", text: "Cancel", attrs: { type: "button", "data-lg-close": true, value: "cancel" } });
    const ok = h("button", { class: "lg-btn lg-btn-danger", text: "Delete", attrs: { type: "button" } });
    const dialog = modal(`Delete ${plural(items.length, "item", "items")}`, [
      h("p", { class: "sa-modal-text", text: `Delete ${items.length === 1 ? "this item" : `these ${items.length.toLocaleString()} items`}? Folders go with everything in them. This can't be undone.` }),
      h("ul", { class: "sa-batch-names" }, first),
      more,
    ], [cancel, ok]);
    ok.addEventListener("click", () => {
      close(dialog);
      runBatch("delete", items, null, trigger);
    });
    open(dialog, trigger);
    cancel.focus();
  }

  // ---- search ------------------------------------------------------------------------------------
  // search: {q, content, folder, controller, body} while results (or their loading) are shown.
  let search = null;

  async function runSearch() {
    const q = searchBox.value.trim();
    if (!q) {
      endSearch();
      return;
    }
    abortSearch(search);
    const controller = new AbortController();
    // The id lets the page stop exactly this search on the server, never a newer one.
    const id = Array.from(crypto.getRandomValues(new Uint8Array(12)), (b) => b.toString(16).padStart(2, "0")).join("");
    const mine = { q, content: contentBox.checked, folder: path, controller, id, body: null };
    search = mine;
    clearSelection();
    const cancel = h("button", { class: "lg-btn", text: "Cancel", attrs: { type: "button" } });
    cancel.addEventListener("click", () => endSearch());
    searchStatus.textContent = `Searching ${underRoot(path)}…`;
    listHost.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "loading", title: `Searching ${underRoot(path)}…`, text: mine.content ? "Names and contents. This can take up to 20 seconds." : undefined, actions: [cancel] })]));
    let body;
    try {
      body = await filesApi.search(mine.folder, q, mine.content, controller.signal, id);
    } catch (err) {
      if (destroyed || search !== mine) return;
      if (err instanceof ApiError && err.code === "aborted") return;
      mine.controller = null;  // answered: nothing left to stop on the server
      const retry = h("button", { class: "lg-btn", text: "Try again", attrs: { type: "button" } });
      retry.addEventListener("click", () => runSearch());
      searchStatus.textContent = "The search didn't work.";
      listHost.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "error", title: "The search didn't work", text: describe(err), actions: [retry, backButton()] })]));
      return;
    }
    if (destroyed || search !== mine) return;
    mine.controller = null;
    mine.body = body;
    renderResults();
  }

  function backButton() {
    const back = h("button", { class: "lg-btn", text: "Back to the folder", attrs: { type: "button" } });
    back.addEventListener("click", () => endSearch());
    return back;
  }

  // Stops a search and forgets it; clear: empty the field too.
  // A search still running is stopped in the page and on the server, which would otherwise keep
  // walking the disk for up to 20 s.
  function abortSearch(s) {
    if (!s || !s.controller) return;
    s.controller.abort();
    s.controller = null;
    filesApi.cancelSearch(s.id).catch(() => {});
  }

  function stopSearch(clear) {
    abortSearch(search);
    search = null;
    searchStatus.textContent = "";
    if (clear) searchBox.value = "";
  }

  function endSearch() {
    const had = search;
    stopSearch(true);
    if (had && data && data.path === path) renderList();
    else if (had) load(path);
    searchBox.focus({ preventScroll: true });
  }

  function renderResults() {
    const { q, content, folder, body } = search;
    const all = Array.isArray(body.results) ? body.results : [];
    const below = (p) => (folder && p.startsWith(`${folder}/`) ? p.slice(folder.length + 1) : p);
    const results = showHidden ? all : all.filter((r) => r.hidden !== true && !below(String(r.path)).split("/").some(isHidden));
    const hiddenCount = all.length - results.length;
    const notes = [];
    if (body.reason === "limit") notes.push(`The search stopped at its limit (500 results, or 100,000 items in one folder), so there may be more. Search for something longer to narrow it down.`);
    if (body.reason === "time") notes.push("The search stopped after 20 seconds; these are what it found by then.");
    const skipped = Number(body.skipped) || 0;
    if (skipped) notes.push(`${plural(skipped, "folder", "folders")} on a system or network disk ${skipped === 1 ? "was" : "were"} left out.`);
    if (hiddenCount) notes.push(`${plural(hiddenCount, "hidden item", "hidden items")} not shown. Tick Show hidden files to see them.`);
    const where = underRoot(folder);
    const said = `${plural(results.length, "result", "results")} for “${q}” in ${where}${content ? ", names and contents" : ""}`;
    searchStatus.textContent = results.length ? said : `Nothing matches “${q}” in ${where}.`;
    const head = h("div", { class: "sa-search-head" }, [
      h("p", { class: "sa-search-count", text: said }),
      ...notes.map((text) => h("p", { class: "lg-muted lg-small sa-search-note", text })),
      backButton(),
    ]);
    if (!results.length) {
      listHost.replaceChildren(h("section", { class: "lg-card" }, [state({
        kind: "empty",
        iconName: "search",
        title: `Nothing matches “${q}”`,
        text: `${content ? "Names and text files" : "Names"} below ${where} were searched.${notes.length ? ` ${notes.join(" ")}` : ""}`,
        actions: [backButton()],
      })]));
      return;
    }
    listHost.replaceChildren(head, h("section", { class: "lg-card sa-files-card" }, [
      h("ul", { class: "sa-files sa-results", attrs: { "aria-label": "Search results" } }, results.map(resultRow)),
    ]));
  }

  function resultRow(r) {
    const full = String(r.path);
    const name = full.slice(full.lastIndexOf("/") + 1);
    const kind = String(r.kind);
    const when = formatTime(r.mtime, "time unknown");
    const to = linkInside(r);
    const what = to !== null ? `Link to ${underRoot(to)}` : kind === "file" ? bytes(r.size) : TYPE_WORD[kind] || "Item";
    const metaText = [underRoot(parentOf(full)), what, when].filter(Boolean).join(" · ");
    const main = h("button", { class: "sa-file-name", attrs: { type: "button" } }, [
      icon(r.link === true ? "link" : kind === "file" ? fileIcon(name) : TYPE_ICON[kind] || "file", `sa-file-i sa-file-${kind}`),
      h("span", { class: "sa-file-text" }, [
        h("span", { class: "sa-file-label", text: nameText(name) }),
        h("span", { class: "sa-file-meta lg-muted lg-small", text: nameText(metaText) }),
        typeof r.snippet === "string" ? h("span", { class: "sa-result-snippet lg-small", text: `Line ${Number(r.line)}: ${nameText(r.snippet)}` }) : null,
      ]),
    ]);
    main.addEventListener("click", () => openResult(r, main));
    if (kind === "dir") main.setAttribute("aria-label", `Open folder ${nameText(full)}`);
    return h("li", { class: "sa-file sa-result", attrs: { "data-path": full, "data-type": kind } }, [main]);
  }

  function openResult(r, trigger) {
    const full = String(r.path);
    if (r.kind === "dir") {
      stopSearch(true);
      load(full);
    } else if (editor && r.kind === "file" && r.link !== true && r.size <= MAX_TEXT_BYTES) {
      editors.add(openEditor({ path: full, name: nameText(full.slice(full.lastIndexOf("/") + 1)), trigger, onSaved: () => {} }));
    } else {
      showInFolder(full);
    }
  }

  function showInFolder(full) {
    stopSearch(true);
    revealFile(full);
  }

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
  // How many files a copy left out because they have other names (hard links; running as root).
  const leftOut = (result) => Number(result && result.hard_links) || 0;
  const leftOutNote = (n) => `${plural(n, "file was", "files were")} left out: ${n === 1 ? "it has" : "they have"} other names (hard links), so ${n === 1 ? "it" : "each"} may be a system file linked in. Copy those in the terminal if you are sure.`;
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
      title: `Rename ${nameText(e.name)}`,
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
      ? `Delete the folder ${nameText(e.name)} and everything in it? This can't be undone.`
      : e.type === "link"
        ? `Delete the link ${nameText(e.name)}? What it points to stays.`
        : `Delete ${nameText(e.name)}? This can't be undone.`;
    const cancel = h("button", { class: "lg-btn", text: "Cancel", attrs: { type: "button", "data-lg-close": true, value: "cancel" } });
    const ok = h("button", { class: "lg-btn lg-btn-danger", text: "Delete", attrs: { type: "button" } });
    const dialog = modal(e.type === "dir" ? `Delete folder ${nameText(e.name)}` : `Delete ${nameText(e.name)}`, [h("p", { class: "sa-modal-text", text })], [cancel, ok]);
    ok.addEventListener("click", async () => {
      ok.setAttribute("aria-busy", "true");
      ok.disabled = true;
      try {
        await filesApi.remove(target);
      } catch (err) {
        toast(`Couldn't delete ${nameText(e.name)}`, { type: "bad", description: describe(err) });
        close(dialog);
        return;
      }
      close(dialog);
      toast(`${nameText(e.name)} deleted`, { type: "ok" });
      load(path, { quiet: true });
    });
    open(dialog, trigger);
    cancel.focus();
  }

  function edit(e, trigger) {
    editors.add(openEditor({ path: join(path, e.name), name: nameText(e.name), trigger, onSaved: () => load(path, { quiet: true }) }));
  }

  // ---- the context menu ---------------------------------------------------------------------
  function download(e) {
    const a = h("a", { attrs: { href: filesApi.downloadUrl(join(path, e.name)), download: e.name } });
    document.body.append(a);
    a.click();
    a.remove();
  }

  function menuItems(rowEl) {
    if (search) {
      const r = rowEl && rowEl.dataset.path && search.body ? (search.body.results || []).find((x) => String(x.path) === rowEl.dataset.path) : null;
      const back = { label: "Back to the folder", icon: "folder", run: () => endSearch() };
      if (!r) return [back];
      const btn = rowEl.querySelector("button");
      return [{ label: "Open", icon: "external", run: () => openResult(r, btn) },
        { label: "Show in folder", icon: "folder", run: () => showInFolder(String(r.path)) }, "sep", back];
    }
    const e = entryOf(rowEl);
    const trigger = rowEl ? rowEl.querySelector("button") : null;
    const pasteHere = held ? [{ label: `Paste ${nameText(held.name)}`, icon: "paste", run: () => paste(path) }] : [];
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
      // A change goes to a folder's real path (the server refuses one through a link), so a link
      // to a folder pastes into the folder it points to; one pointing outside gets no Paste into.
      const into = e.link === true ? linkInside(e) : at;
      const pasteInto = into === null
        ? { label: "Paste into", icon: "paste", disabled: true, run: () => toast("Can't paste into this link", { type: "info", description: "It leads outside the folder SimpleAdmin may use (FILE_ROOT), so nothing is pasted through it." }) }
        : { label: "Paste into", icon: "paste", run: () => paste(into) };
      return [{ label: "Open", icon: "folder", run: () => load(at) }, "sep", hold("cut"), hold("copy"),
        ...(held ? [pasteInto] : []), "sep",
        rename_, moveTo, copyTo, "sep", props, "sep", del];
    }
    if (fileLink(e)) {
      return [{ label: "Show the file it points to", icon: "external", run: () => revealFile(linkInside(e)) }, "sep",
        hold("cut"), hold("copy"), "sep", rename_, moveTo, copyTo, "sep", props, "sep", del];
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
    if (!(t instanceof Element) || t.closest("input:not(.sa-file-check), textarea, [role=menu]")) return;
    if (search) {
      if (event.key === "Escape") {
        event.preventDefault();
        endSearch();
      }
      return;
    }
    const e = entryOf(t.closest(".sa-file"));
    const mod = (event.ctrlKey || event.metaKey) && !event.altKey && !event.shiftKey;
    const key = event.key.toLowerCase();
    let run = null;
    const deleting = event.key === "Delete" || (event.key === "Backspace" && event.metaKey);
    if (mod && key === "a" && data && data.path === path) run = selectAll;
    else if (event.key === "Escape" && selected.size && !batchRunning) run = clearSelection;
    else if (deleting && selected.size && !batchRunning) run = () => lockedOr(() => removeMany(selectedEntries(), t));
    else if (e && event.key === "F2" && !mod) run = () => rename(e, t);
    else if (e && deleting) run = () => remove(e, t);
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
    toast(mode === "cut" ? `${nameText(e.name)} cut` : `${nameText(e.name)} copied`, { description: "Open a folder and choose Paste." });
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
    const pasteBtn = button({ label: `Paste ${nameText(held.name)}`, iconName: "paste" });
    pasteBtn.addEventListener("click", () => paste(path));
    const clear = h("button", { class: "lg-btn lg-btn-ghost sa-paste-clear", attrs: { type: "button", "aria-label": `Forget ${nameText(held.name)}` } }, [icon("x")]);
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
    let linkedOut = 0;
    try {
      const { taken, folds } = await namesIn(into);
      if (taken.has(folds ? fold(it.name) : it.name)) {
        if (cut || from !== into) {
          if (!(await keepBoth(it.name))) return;
        }
        name = copyName(it.name, it.type === "dir", taken, folds);
      }
      if (cut) await filesApi.move(it.path, into, name);
      else linkedOut = leftOut(await filesApi.copy(it.path, into, name));
    } catch (err) {
      toast(cut ? `Couldn't move ${nameText(it.name)}` : `Couldn't copy ${nameText(it.name)}`, { type: "bad", description: describe(err) });
      return;
    }
    if (cut) {
      held = null;
      renderPaste();
    }
    const done = name || it.name;
    if (linkedOut) toast(`Copied ${nameText(done)}`, { type: "info", description: leftOutNote(linkedOut) });
    else toast(cut ? `Moved ${nameText(done)}` : `Copied ${nameText(done)}`, { type: "ok", ...hiddenNote(done) });
    await load(path, { quiet: true });
  }

  function keepBoth(name) {
    return new Promise((resolve) => {
      const cancel = h("button", { class: "lg-btn", text: "Cancel", attrs: { type: "button" } });
      const both = h("button", { class: "lg-btn lg-btn-primary", text: "Keep both", attrs: { type: "button" } });
      const dialog = modal(`${nameText(name)} is already here`, [h("p", { class: "sa-modal-text", text: `Something called ${nameText(name)} is already in this folder. Keep both gives the new one a name with "copy" in it.` })], [cancel, both]);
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
  // e: one entry, or a list of them (the selection), copied or moved one at a time.
  function pickFolder(e, mode, trigger) {
    const many = Array.isArray(e) && e.length > 1;
    const list = Array.isArray(e) ? e : [e];
    if (!list.length) return;
    e = list[0];
    const moving = mode === "move";
    const from = join(path, e.name);
    let cur = path;
    let seq = 0;
    const pickCrumbs = h("nav", { class: "sa-crumbs", attrs: { "aria-label": "Folder" } });
    const box = h("div", { class: "sa-pick" });
    const cancel = h("button", { class: "lg-btn", text: "Cancel", attrs: { type: "button", "data-lg-close": true, value: "cancel" } });
    const ok = h("button", { class: "lg-btn lg-btn-primary", text: moving ? "Move here" : "Copy here", attrs: { type: "button" } });
    const dialog = modal(`${moving ? "Move" : "Copy"} ${many ? plural(list.length, "item", "items") : nameText(e.name)}`, [pickCrumbs, box], [cancel, ok]);
    dialog.classList.add("sa-pick-modal");

    async function show(folder) {
      const mine = ++seq;
      box.replaceChildren(state({ kind: "loading", title: "Loading…" }));
      let body;
      try {
        body = await filesApi.list(folder);
      } catch (err) {
        if (mine !== seq) return;
        box.replaceChildren(state({ kind: "error", title: "Couldn't open this folder", text: describe(err) }));
        return;
      }
      if (mine !== seq) return;
      cur = body.path;
      const parts = cur ? cur.split("/") : [];
      const items = [{ label: rootName, path: "" }, ...parts.map((part, i) => ({ label: part, path: parts.slice(0, i + 1).join("/") }))];
      pickCrumbs.replaceChildren(h("ol", {}, items.map((item, i) => {
        if (i === items.length - 1) return h("li", {}, [h("span", { class: "sa-crumb-current", text: nameText(item.label), attrs: { "aria-current": "location" } })]);
        const b = h("button", { class: "sa-crumb", text: nameText(item.label), attrs: { type: "button" } });
        b.addEventListener("click", () => show(item.path));
        return h("li", {}, [b]);
      })));
      const folders = (body.entries || []).filter((en) => en.type === "dir" && (showHidden || !hiddenEntry(en)));
      if (!folders.length) {
        box.replaceChildren(h("p", { class: "lg-muted sa-modal-text", text: "No folders in here." }));
        return;
      }
      box.replaceChildren(h("ul", { class: "sa-pick-list" }, folders.map((en) => {
        const b = h("button", { class: "sa-pick-folder", attrs: { type: "button" } }, [icon("folder", "sa-file-i sa-file-dir"), h("span", { text: nameText(en.name) })]);
        b.addEventListener("click", () => show(join(cur, String(en.name))));
        return h("li", {}, [b]);
      })));
    }

    ok.addEventListener("click", async () => {
      if (ok.disabled) return;
      let name = null;
      if (cur === path && moving) {
        toast(many ? "They're already in this folder" : `${nameText(e.name)} is already in this folder`);
        return;
      }
      if (many) {
        close(dialog);
        runBatch(mode, list, cur, trigger);
        return;
      }
      let linkedOut = 0;
      ok.disabled = true;
      ok.setAttribute("aria-busy", "true");
      try {
        if (!moving && cur === path) {
          const { taken, folds } = await namesIn(cur);
          name = copyName(String(e.name), e.type === "dir", taken, folds);
        }
        if (moving) await filesApi.move(from, cur, name);
        else linkedOut = leftOut(await filesApi.copy(from, cur, name));
      } catch (err) {
        toast(moving ? `Couldn't move ${nameText(e.name)}` : `Couldn't copy ${nameText(e.name)}`, { type: "bad", description: describe(err) });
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
      if (linkedOut) toast(`Copied ${nameText(name || e.name)}`, { type: "info", description: leftOutNote(linkedOut) });
      else toast(moving ? `Moved ${nameText(e.name)}` : `Copied ${nameText(name || e.name)}`, { type: "ok" });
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
      toast(`Couldn't read ${nameText(e.name)}`, { type: "bad", description: describe(err) });
      return;
    }
    const time = (t) => formatTime(t, "Unknown");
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
    // Files and folders get the editable Permissions block; links and special files the plain text.
    // Windows has no mode: its owner and attributes are shown, not changed.
    const windows = Array.isArray(info.attributes);
    const editablePerms = !windows && (info.type === "file" || info.type === "dir");
    if (windows) {
      const words = { read_only: "Read-only", hidden: "Hidden", system: "System" };
      rows.push(["Attributes", info.attributes.map((a) => words[a] || String(a)).join(", ") || "None"], ["Owner", info.owner || "Unknown"]);
    } else if (!editablePerms) rows.push(["Permissions", `${info.mode} (${info.mode_octal})`], ["Owner", `${info.owner}, group ${info.group}`]);
    const dl = h("dl", { class: "sa-props" }, rows.filter(([, v]) => v).flatMap(([k, v]) => [h("dt", { text: k }), h("dd", { text: v })]));
    const closeBtn = h("button", { class: "lg-btn", text: "Close", attrs: { type: "button", "data-lg-close": true, value: "close" } });
    const perms = editablePerms ? permissionsBlock({ path: join(path, e.name), info, elevated, onChanged: () => load(path, { quiet: true }) }) : null;
    const dialog = modal(nameText(e.name), [dl, perms], [closeBtn]);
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
      toast(`Couldn't upload ${nameText(file.name)}`, { type: "bad", description: "A folder with that name is already there." });
      return "failed";
    }
    if (there) {
      if (!(await confirmReplace(there.name))) return "skipped";
      overwrite = true;
    }
    const bar = h("progress", { attrs: { max: "100", value: "0", "aria-label": `Uploading ${nameText(file.name)}` } });
    const pct = h("span", { class: "sa-upload-pct lg-small", text: "0 %" });
    const cancel = h("button", { class: "lg-btn lg-btn-ghost sa-upload-cancel", attrs: { type: "button", "aria-label": `Cancel upload of ${nameText(file.name)}` } }, [icon("x")]);
    const item = h("div", { class: "lg-card sa-upload" }, [
      h("span", { class: "sa-upload-name", text: nameText(file.name) }),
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
      toast(`Couldn't upload ${nameText(file.name)}`, { type: "bad", description: describe(err) });
      return "failed";
    } finally {
      item.remove();
    }
  }

  function confirmReplace(name) {
    return new Promise((resolve) => {
      const skip = h("button", { class: "lg-btn", text: "Skip", attrs: { type: "button" } });
      const replace = h("button", { class: "lg-btn lg-btn-danger", text: "Replace", attrs: { type: "button" } });
      const dialog = modal(`Replace ${nameText(name)}?`, [h("p", { class: "sa-modal-text", text: `A file called ${nameText(name)} is already in this folder. Replacing it can't be undone.` })], [skip, replace]);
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
      if (data) toast(`${nameText(name)} isn't in this folder any more.`, { type: "bad" });
      return;
    }
    li.classList.add("sa-file-reveal");
    li.scrollIntoView({ block: "center" });
    li.querySelector(".sa-file-name").focus();
  }
  return {
    destroy() {
      abortSearch(search);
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
