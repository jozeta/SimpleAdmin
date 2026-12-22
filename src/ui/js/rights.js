// The one admin-rights rule for every section: an action that needs administrator rights stays
// focusable but greyed (aria-disabled) with a lock icon while SimpleAdmin runs without them, and
// activating it explains why in a toast and does nothing else. The server still answers
// 403 not_elevated, so this is a courtesy, not a gate.
//   createGuards({elevated, loaded?, onNotLoaded?}) -> {guard(btn, run, block?), sync()}
//     elevated()    true when SimpleAdmin runs with administrator rights
//     loaded()      false while the section's data isn't there (no lock, click calls onNotLoaded)
//     block         per button: a reason (string, or none) the button can't be used, toasted;
//                   fixed when the button is guarded (sections rebuild their buttons on render)
//     onNotLoaded   default: a generic "couldn't be loaded" toast, so a click is never silent
// Read-only mode (READ_ONLY in the settings, /api/system read_only) locks every change control the
// same way, with READ_ONLY_TEXT as the reason: guarded buttons by themselves, other change
// controls through lockForReadOnly(btn). The server refuses the change anyway (403 read_only_mode).
//   setReadOnly(on), isReadOnly(), lockForReadOnly(btn) -> btn, lockBoxForReadOnly(checkbox) -> checkbox
import { icon } from "./dom.js";

export const NEEDS_ADMIN = "This needs administrator rights. Start SimpleAdmin as administrator (Windows) or with sudo (macOS/Linux).";

export const READ_ONLY_TEXT = "Read-only mode: you can look but not change anything (READ_ONLY in SimpleAdmin's settings).";

const toast = (title, opts) => LadaGlass.toast(title, opts);

let readOnly = false;
export function setReadOnly(on) {
  readOnly = !!on;
}
export const isReadOnly = () => readOnly;

// A change control outside createGuards: in read-only mode greyed with a lock, and a click (before
// the button's own listeners, which never run) explains why. Nothing changes otherwise.
export function lockForReadOnly(btn) {
  if (!readOnly) return btn;
  btn.setAttribute("aria-disabled", "true");
  btn.classList.add("sa-read-only-locked");
  const first = btn.querySelector(".sa-i");
  if (first) first.replaceWith(icon("lock", "sa-lock"));
  else if (!btn.querySelector(".sa-lock")) btn.prepend(icon("lock", "sa-lock"));
  btn.addEventListener("click", (event) => {
    event.preventDefault();
    event.stopImmediatePropagation();
    toast(READ_ONLY_TEXT, { type: "info" });
  }, true);
  return btn;
}

// A checkbox the same way: in read-only mode it stays focusable with aria-disabled, a press
// (click, Space) explains why and leaves it as it was.
export function lockBoxForReadOnly(box) {
  if (!readOnly) return box;
  box.setAttribute("aria-disabled", "true");
  box.classList.add("sa-read-only-locked");
  box.addEventListener("click", (event) => {
    event.preventDefault();   // a checkbox's click default is the tick: it stays as it was
    event.stopImmediatePropagation();
    toast(READ_ONLY_TEXT, { type: "info" });
  }, true);
  return box;
}

export function createGuards({ elevated, loaded = () => true, onNotLoaded = () => toast("This couldn't be loaded. Try again.", { type: "bad" }) }) {
  const guarded = new Set();

  function guard(btn, run, block) {
    if (guarded.has(btn)) return btn;
    const sync = () => {
      const off = readOnly || !loaded() || !elevated() || !!block;
      if (off) btn.setAttribute("aria-disabled", "true");
      else btn.removeAttribute("aria-disabled");
      const lock = btn.querySelector(".sa-lock");
      const needLock = readOnly || (loaded() && !elevated());
      if (needLock && !lock) btn.prepend(icon("lock", "sa-lock"));
      if (!needLock && lock) lock.remove();
    };
    btn.addEventListener("click", (event) => {
      event.preventDefault();
      if (readOnly) return void toast(READ_ONLY_TEXT, { type: "info" });
      if (!loaded()) return void onNotLoaded();
      if (!elevated()) return void toast(NEEDS_ADMIN, { type: "bad" });
      if (block) return void toast(block, { type: "info" });
      return void run(btn);
    });
    btn.syncGuard = sync;
    sync();
    guarded.add(btn);
    return btn;
  }

  function sync() {
    for (const b of guarded) {
      if (!b.isConnected) guarded.delete(b);
      else b.syncGuard();
    }
  }

  return { guard, sync };
}
