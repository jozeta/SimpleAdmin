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
import { icon } from "./dom.js";

export const NEEDS_ADMIN = "This needs administrator rights. Start SimpleAdmin as administrator (Windows) or with sudo (macOS/Linux).";

const toast = (title, opts) => LadaGlass.toast(title, opts);

export function createGuards({ elevated, loaded = () => true, onNotLoaded = () => toast("This couldn't be loaded. Try again.", { type: "bad" }) }) {
  const guarded = new Set();

  function guard(btn, run, block) {
    if (guarded.has(btn)) return btn;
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
