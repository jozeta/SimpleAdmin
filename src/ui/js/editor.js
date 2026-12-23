// The text editor, opened from Files over the page: UTF-8 text files up to 1 MB, with line
// numbers, Save (also Ctrl/Cmd+S) and a check that the file didn't change on disk since it was
// opened (docs/api.md, "Files": GET/POST /api/files/text with expect {mtime_ns, size, file_id}).
//   openEditor({path, name, trigger, onSaved}) -> {destroy()}   destroy removes it at once
// A file whose every line break is CRLF is shown with LF (as a textarea does anyway) and saved with
// CRLF; a file that mixes them says so and is saved with LF.
// Closing with unsaved changes asks first, also for Esc. The text only ever goes into a textarea,
// and, for colours, into text nodes of a layer under it whose text is transparent on top
// (highlight.js; off over COLOUR_LIMIT). The footer says where the cursor is.
import { ApiError, filesApi, noteTyping } from "./api.js";
import { h, icon, state } from "./dom.js";
import { isReadOnly, lockForReadOnly } from "./rights.js";
import { languageFor, tokens } from "./highlight.js";

export const MAX_TEXT_BYTES = 1024 * 1024;
export const COLOUR_LIMIT = 200 * 1024;  // characters; above it the text is shown plain
const toast = (title, opts) => LadaGlass.toast(title, opts);
let counter = 0;

function describe(err) {
  return err instanceof ApiError ? err.message : "Something went wrong.";
}

// Open editors, so the shell can ask before the login ends and takes them away.
const openEditors = new Set();

// The session has ended (reason "session") or SimpleAdmin has stopped ("stopped"). An editor with
// unsaved changes stays open saying so, with "Log in again" or "Done" (which calls next()); true
// when one did, false when nothing needs keeping.
export function holdForUnsaved(next, reason = "session") {
  for (const ed of openEditors) {
    if (ed.dirty()) {
      ed.sessionEnded(next, reason);
      return true;
    }
  }
  return false;
}

export function openEditor({ path, name, trigger, onSaved }) {
  const titleId = `sa-ed-${++counter}`;
  let expect = null;     // {mtime_ns, size, file_id} of what is on disk, from the last open or save
  let saved = "";        // the text as last opened or saved
  let saving = false;
  let crlf = false;      // the file used CRLF line endings: save it that way again
  let gone = false;
  const boxes = new Set();  // the open questions, removed with the editor

  const status = h("span", { class: "sa-ed-status lg-muted lg-small", attrs: { "aria-live": "polite" } });
  const note = h("span", { class: "sa-ed-note lg-small" });
  const save = h("button", { class: "lg-btn lg-btn-primary", attrs: { type: "button", disabled: true } }, [h("span", { text: "Save" })]);
  const closeBtn = h("button", { class: "lg-btn", attrs: { type: "button", "aria-label": `Close ${name}` } }, [icon("x"), h("span", { text: "Close" })]);
  const gutter = h("div", { class: "sa-ed-gutter", attrs: { "aria-hidden": "true" } });
  const layer = h("pre", { class: "sa-ed-hl", attrs: { "aria-hidden": "true" } });
  const where = h("span", { class: "sa-ed-where" });
  const plainNote = h("span", { class: "sa-ed-plain" });
  let lang = null;
  let painting = 0;
  const area = h("textarea", { class: "sa-ed-text", attrs: { spellcheck: "false", autocapitalize: "off", autocomplete: "off", wrap: "off", "aria-label": `Contents of ${name}` } });
  // Read-only mode: the text can be read and copied, Save is locked with the reason.
  if (isReadOnly()) {
    area.readOnly = true;
    lockForReadOnly(save);
  }
  const body = h("div", { class: "sa-ed-body" }, [state({ kind: "loading", title: "Opening…" })]);
  const dialog = h("dialog", { class: "lg-modal sa-editor", attrs: { "aria-labelledby": titleId, "data-lg-static": true } }, [
    h("header", { class: "sa-ed-head" }, [
      h("div", { class: "sa-ed-title" }, [
        h("h2", { class: "lg-modal-title", text: name, attrs: { id: titleId } }),
        status,
        note,
      ]),
      h("div", { class: "sa-ed-actions" }, [closeBtn, save]),
    ]),
    body,
  ]);

  const dirty = () => !gone && expect !== null && area.value !== saved;
  let loggedOut = false;
  let afterLogout = null;
  const handle = {
    dirty,
    // reason "stopped": SimpleAdmin is stopping; a save that was under way never answers.
    sessionEnded(next, reason = "session") {
      if (loggedOut) return;
      loggedOut = true;
      afterLogout = next;
      saving = false;
      refresh();
      save.disabled = true;
      const stoppedNow = reason === "stopped";
      const again = h("button", { class: "lg-btn lg-btn-primary", text: stoppedNow ? "Done" : "Log in again", attrs: { type: "button" } });
      again.addEventListener("click", () => next());
      const banner = h("div", { class: "sa-ed-ended", attrs: { role: "alert" } }, [
        h("p", {
          text: stoppedNow
            ? "SimpleAdmin has stopped, so your changes can't be saved. Copy them now (select the text and copy it): Done, or waiting more than 10 minutes, closes this editor."
            : "Your session ended. Copy your changes now (select the text and copy it): logging in again, or waiting more than 10 minutes, closes this editor without saving. The login form comes on its own within 10 minutes.",
        }),
        again,
      ]);
      dialog.querySelector(".sa-ed-head").after(banner);
      area.focus();
    },
  };
  openEditors.add(handle);
  function refresh() {
    save.disabled = !isReadOnly() && (!dirty() || saving || loggedOut);
    status.textContent = isReadOnly() ? "Read-only mode" : saving ? "Saving…" : dirty() ? "Unsaved changes" : expect ? "Saved" : "";
  }
  let lineCount = 1;
  function numbers() {
    const lines = area.value.split("\n").length;
    lineCount = lines;
    if (gutter.dataset.lines === String(lines)) return;
    gutter.dataset.lines = String(lines);
    gutter.textContent = Array.from({ length: lines }, (_, i) => i + 1).join("\n");
  }
  // "Line 12 of 340, column 4" for where the cursor (or the selection's end) is.
  function position() {
    const text = area.value;
    const at = area.selectionDirection === "backward" ? area.selectionStart : area.selectionEnd;
    let line = 1;
    for (let i = text.indexOf("\n"); i !== -1 && i < at; i = text.indexOf("\n", i + 1)) line += 1;
    const column = at - (at === 0 ? 0 : text.lastIndexOf("\n", at - 1) + 1) + 1;
    where.textContent = `Line ${line} of ${lineCount}, column ${column}`;
  }
  // The colour layer, rebuilt at most once a frame; its scroll follows the textarea's.
  const coloured = () => lang !== null && area.value.length <= COLOUR_LIMIT;
  function paint() {
    painting = 0;
    if (gone) return;
    let on = coloured();
    plainNote.textContent = lang !== null && !on ? "Colours are off for files over 200 KB" : "";
    if (on) {
      // Into a fragment, not spread as arguments: a file can have far more pieces than a call
      // takes. Should colouring ever fail, the text is shown plain rather than invisible.
      try {
        const frag = document.createDocumentFragment();
        for (const [kind, text] of tokens(area.value, lang)) frag.append(kind ? h("span", { class: `sa-hl-${kind}`, text }) : text);
        frag.append(" ");  // keeps a last empty line's height
        layer.replaceChildren(frag);
      } catch {
        on = false;
      }
    }
    if (!on) layer.replaceChildren();
    body.classList.toggle("sa-ed-coloured", on);
    follow();
  }
  function schedule() {
    if (!painting) painting = requestAnimationFrame(paint);
  }
  function follow() {
    layer.scrollTop = area.scrollTop;
    layer.scrollLeft = area.scrollLeft;
  }
  area.addEventListener("input", () => {
    noteTyping();  // a long edit keeps the login and the server alive
    numbers();
    refresh();
    position();
    schedule();
  });
  for (const type of ["keyup", "click", "select", "focus"]) area.addEventListener(type, position);
  area.addEventListener("scroll", () => {
    gutter.scrollTop = area.scrollTop;
    follow();
  });
  area.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "s") {
      event.preventDefault();
      if (!save.disabled && !isReadOnly()) doSave(expect);
    }
  });
  save.addEventListener("click", () => doSave(expect));
  closeBtn.addEventListener("click", () => tryClose());
  // Esc: ask first when there are unsaved changes. The overlay closes the newest dialog on a
  // document keydown unless it was prevented, so handle it here first; "cancel" covers the
  // browser's own close request.
  dialog.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || event.isComposing || event.target.closest("dialog") !== dialog) return;
    event.preventDefault();
    tryClose();
  });
  dialog.addEventListener("cancel", (event) => {
    event.preventDefault();
    event.stopImmediatePropagation();
    tryClose();
  });

  document.body.append(dialog);
  LadaGlass.overlay.open(dialog, { trigger: trigger || document.activeElement, modal: true, onClose: () => {
    gone = true;
    openEditors.delete(handle);
    dialog.remove();
    if (afterLogout) afterLogout();  // closed while held after the session ended: on to login
  } });
  closeBtn.focus();
  load();

  async function load() {
    body.replaceChildren(state({ kind: "loading", title: "Opening…" }));
    let file;
    try {
      file = await filesApi.text(path);
    } catch (err) {
      const download = h("a", { class: "lg-btn", attrs: { href: filesApi.downloadUrl(path), download: name } }, [icon("download"), h("span", { text: "Download instead" })]);
      const cannot = err instanceof ApiError && (err.code === "not_text" || err.code === "too_large");
      body.replaceChildren(state({
        kind: "error",
        title: cannot ? "This file can't be edited here" : "Couldn't open the file",
        text: describe(err),
        actions: cannot ? [download] : [retryButton()],
      }));
      return;
    }
    expect = { mtime_ns: file.mtime_ns, size: file.size, file_id: file.file_id };
    const breaks = (file.text.match(/\r\n|\r|\n/g) || []);
    crlf = breaks.length > 0 && breaks.every((b) => b === "\r\n");
    note.textContent = !crlf && breaks.some((b) => b !== "\n")
      ? "This file mixes line endings; saving uses LF (\\n) throughout." : "";
    area.value = file.text;
    saved = area.value;  // as the textarea holds it (line breaks as \n)
    lang = languageFor(name, file.text.slice(0, file.text.indexOf("\n") >>> 0));
    body.replaceChildren(
      h("div", { class: "sa-ed-frame" }, [gutter, h("div", { class: "sa-ed-stack" }, [layer, area])]),
      h("footer", { class: "sa-ed-foot lg-muted lg-small" }, [where, plainNote]),
    );
    numbers();
    refresh();
    area.focus();
    area.setSelectionRange(0, 0);
    area.scrollTop = 0;
    position();
    paint();
  }

  async function doSave(expected) {
    if (saving) return;
    saving = true;
    refresh();
    const text = area.value;
    try {
      const result = await filesApi.save(path, crlf ? text.replace(/\n/g, "\r\n") : text, expected);
      expect = { mtime_ns: result.mtime_ns, size: result.size, file_id: result.file_id };
      saved = text;
      toast(`${name} saved`, { type: "ok" });
      if (onSaved) onSaved();
    } catch (err) {
      if (err instanceof ApiError && err.code === "changed") {
        saving = false;
        refresh();
        changedOnDisk();
        return;
      }
      toast(`Couldn't save ${name}`, { type: "bad", description: describe(err) });
    } finally {
      saving = false;
      refresh();
    }
  }

  function ask(title, text, choices) {
    return new Promise((resolve) => {
      const id = `sa-ed-ask-${++counter}`;
      let answer = "cancel";
      const buttons = choices.map(({ label, value, danger, primary }) => {
        const b = h("button", { class: `lg-btn${danger ? " lg-btn-danger" : ""}${primary ? " lg-btn-primary" : ""}`, text: label, attrs: { type: "button" } });
        b.addEventListener("click", () => {
          answer = value;
          LadaGlass.overlay.close(box, "");
        });
        return b;
      });
      const box = h("dialog", { class: "lg-modal sa-files-modal", attrs: { "aria-labelledby": id } }, [
        h("h2", { class: "lg-modal-title", text: title, attrs: { id } }),
        h("div", { class: "lg-modal-body sa-modal-body" }, [h("p", { class: "sa-modal-text", text })]),
        h("div", { class: "lg-modal-actions" }, buttons),
      ]);
      document.body.append(box);
      boxes.add(box);
      LadaGlass.overlay.open(box, {
        trigger: document.activeElement,
        modal: true,
        onClose: () => {
          boxes.delete(box);
          box.remove();
          resolve(answer);
        },
      });
      buttons[0].focus();
    });
  }

  function retryButton() {
    const retry = h("button", { class: "lg-btn", text: "Try again", attrs: { type: "button" } });
    retry.addEventListener("click", () => load());
    return retry;
  }

  async function changedOnDisk() {
    const choice = await ask(`${name} changed on disk`, "Someone or something changed this file after you opened it. Overwrite their changes with yours, or reload the file and lose yours?", [
      { label: "Cancel", value: "cancel" },
      { label: "Reload", value: "reload" },
      { label: "Overwrite", value: "overwrite", danger: true },
    ]);
    if (choice === "overwrite") doSave(null);
    else if (choice === "reload") load();
  }

  async function tryClose() {
    if (dirty()) {
      const choice = await ask("Discard your changes?", `Your changes to ${name} haven't been saved.`, [
        { label: "Keep editing", value: "keep" },
        { label: "Discard", value: "discard", danger: true },
      ]);
      if (choice !== "discard") {
        area.focus();
        return;
      }
    }
    LadaGlass.overlay.close(dialog, "");
  }

  return {
    destroy() {
      if (gone) return;
      gone = true;
      openEditors.delete(handle);
      if (painting) cancelAnimationFrame(painting);
      for (const box of boxes) box.remove();
      boxes.clear();
      dialog.remove();
    },
  };
}
