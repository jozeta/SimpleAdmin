// The text editor, opened from Files over the page: UTF-8 text files up to 1 MB, with line
// numbers, Save (also Ctrl/Cmd+S) and a check that the file didn't change on disk since it was
// opened (docs/api.md, "Files": GET/POST /api/files/text with expect {mtime_ns, size}).
//   openEditor({path, name, trigger, onSaved})
// Closing with unsaved changes asks first, also for Esc. The text only ever goes into a textarea.
import { ApiError, filesApi } from "./api.js";
import { h, icon, state } from "./dom.js";

export const MAX_TEXT_BYTES = 1024 * 1024;
const toast = (title, opts) => LadaGlass.toast(title, opts);
let counter = 0;

function describe(err) {
  return err instanceof ApiError ? err.message : "Something went wrong.";
}

export function openEditor({ path, name, trigger, onSaved }) {
  const titleId = `sa-ed-${++counter}`;
  let expect = null;     // {mtime_ns, size} of what is on disk, from the last open or save
  let saved = "";        // the text as last opened or saved
  let saving = false;

  const status = h("span", { class: "sa-ed-status lg-muted lg-small", attrs: { "aria-live": "polite" } });
  const save = h("button", { class: "lg-btn lg-btn-primary", attrs: { type: "button", disabled: true } }, [h("span", { text: "Save" })]);
  const closeBtn = h("button", { class: "lg-btn", attrs: { type: "button", "aria-label": `Close ${name}` } }, [icon("x"), h("span", { text: "Close" })]);
  const gutter = h("div", { class: "sa-ed-gutter", attrs: { "aria-hidden": "true" } });
  const area = h("textarea", { class: "sa-ed-text", attrs: { spellcheck: "false", autocapitalize: "off", autocomplete: "off", wrap: "off", "aria-label": `Contents of ${name}` } });
  const body = h("div", { class: "sa-ed-body" }, [state({ kind: "loading", title: "Opening…" })]);
  const dialog = h("dialog", { class: "lg-modal sa-editor", attrs: { "aria-labelledby": titleId, "data-lg-static": true } }, [
    h("header", { class: "sa-ed-head" }, [
      h("div", { class: "sa-ed-title" }, [
        h("h2", { class: "lg-modal-title", text: name, attrs: { id: titleId } }),
        status,
      ]),
      h("div", { class: "sa-ed-actions" }, [closeBtn, save]),
    ]),
    body,
  ]);

  const dirty = () => expect !== null && area.value !== saved;
  function refresh() {
    save.disabled = !dirty() || saving;
    status.textContent = saving ? "Saving…" : dirty() ? "Unsaved changes" : expect ? "Saved" : "";
  }
  function numbers() {
    const lines = area.value.split("\n").length;
    if (gutter.dataset.lines === String(lines)) return;
    gutter.dataset.lines = String(lines);
    gutter.textContent = Array.from({ length: lines }, (_, i) => i + 1).join("\n");
  }
  area.addEventListener("input", () => {
    numbers();
    refresh();
  });
  area.addEventListener("scroll", () => {
    gutter.scrollTop = area.scrollTop;
  });
  area.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "s") {
      event.preventDefault();
      if (!save.disabled) doSave(expect);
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
  LadaGlass.overlay.open(dialog, { trigger: trigger || document.activeElement, modal: true, onClose: () => dialog.remove() });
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
        actions: cannot ? [download] : [],
      }));
      return;
    }
    expect = { mtime_ns: file.mtime_ns, size: file.size };
    saved = file.text;
    area.value = file.text;
    body.replaceChildren(h("div", { class: "sa-ed-frame" }, [gutter, area]));
    numbers();
    refresh();
    area.focus();
    area.setSelectionRange(0, 0);
    area.scrollTop = 0;
  }

  async function doSave(expected) {
    if (saving) return;
    saving = true;
    refresh();
    const text = area.value;
    try {
      const result = await filesApi.save(path, text, expected);
      expect = { mtime_ns: result.mtime_ns, size: result.size };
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
      LadaGlass.overlay.open(box, {
        trigger: document.activeElement,
        modal: true,
        onClose: () => {
          box.remove();
          resolve(answer);
        },
      });
      buttons[0].focus();
    });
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
}
