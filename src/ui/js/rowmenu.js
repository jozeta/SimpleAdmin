// A context menu for the rows of a list, on Låda Glass's menu (LadaGlass.contextMenu): right-click
// with a mouse, Shift+F10 from the keyboard, press and hold on a touch screen. Android sends a
// contextmenu event for a long press itself; iOS doesn't, so one is sent after HOLD_MS. The click
// that ends a press and hold is swallowed, so lifting the finger doesn't also open the row.
//   rowMenu(zone, {row: ".selector", items(rowEl|null) -> [item | "sep"], label, className})
//     item: {label, icon, run(), danger, disabled}  -> {openAt(el), destroy()}
//     (disabled: greyed with aria-disabled; choosing it still runs run(), which explains why)
// Labels go in as text.
import { h, icon } from "./dom.js";

const HOLD_MS = 550;
const SLOP_PX = 10;
let counter = 0;

export function rowMenu(zone, { row, items, label, className = "" }) {
  const menu = h("div", { class: `lg-menu sa-row-menu ${className}`.trim(), attrs: { role: "menu", id: `sa-row-menu-${++counter}`, "aria-label": label } });
  document.body.append(menu);
  let actions = new Map();
  let lastNative = 0;

  function build(rowEl) {
    actions = new Map();
    const els = [];
    for (const item of items(rowEl)) {
      if (item === "sep") {
        if (els.length && !els[els.length - 1].classList.contains("lg-menu-sep")) els.push(h("div", { class: "lg-menu-sep", attrs: { role: "separator" } }));
        continue;
      }
      const value = `i${actions.size}`;
      actions.set(value, item.run);
      const b = h("button", { attrs: { type: "button", role: "menuitem", "data-value": value } }, [
        item.icon ? icon(item.icon) : null,
        h("span", { class: "lg-menu-label", text: item.label }),
      ]);
      if (item.danger) b.setAttribute("data-danger", "");
      if (item.disabled) b.setAttribute("aria-disabled", "true");
      els.push(b);
    }
    while (els.length && els[els.length - 1].classList.contains("lg-menu-sep")) els.pop();
    menu.replaceChildren(...els);
  }

  // Before Låda Glass's own listener (same target, added first): fill the menu for what was hit,
  // and focus that row so focus goes back to it when the menu closes.
  const onMenu = (event) => {
    if (event.isTrusted) lastNative = Date.now();
    const rowEl = event.target instanceof Element ? event.target.closest(row) : null;
    build(rowEl && zone.contains(rowEl) ? rowEl : null);
    const focusable = rowEl && rowEl.querySelector("button");
    if (focusable && document.activeElement !== focusable) focusable.focus({ preventScroll: true });
  };
  zone.addEventListener("contextmenu", onMenu);
  const off = LadaGlass.contextMenu(zone, menu);
  menu.addEventListener("lg-select", (event) => {
    const run = actions.get(event.detail && event.detail.value);
    if (run) run();
  });

  function openAt(el) {
    const r = el.getBoundingClientRect();
    el.dispatchEvent(new MouseEvent("contextmenu", { bubbles: true, cancelable: true, clientX: r.left + 16, clientY: r.bottom }));
  }

  // Shift+F10 opens at the focused row (Låda Glass's own handler would open at the whole list).
  const onKey = (event) => {
    if (event.key !== "F10" || !event.shiftKey || event.ctrlKey || event.metaKey || event.altKey) return;
    event.preventDefault();
    event.stopPropagation();
    const rowEl = event.target instanceof Element ? event.target.closest(row) : null;
    openAt(rowEl && zone.contains(rowEl) ? rowEl : zone);
  };
  zone.addEventListener("keydown", onKey, true);

  // Press and hold.
  let timer = null;
  let start = null;
  let swallow = false;
  const stop = () => {
    clearTimeout(timer);
    timer = null;
  };
  const onDown = (event) => {
    swallow = false;
    stop();
    if (event.pointerType !== "touch" && event.pointerType !== "pen") return;
    const target = event.target;
    start = { x: event.clientX, y: event.clientY };
    timer = setTimeout(() => {
      timer = null;
      swallow = true;
      if (Date.now() - lastNative < 1000) return;  // the browser opened it already (Android)
      target.dispatchEvent(new MouseEvent("contextmenu", { bubbles: true, cancelable: true, clientX: start.x, clientY: start.y }));
    }, HOLD_MS);
  };
  const onMove = (event) => {
    if (timer && start && Math.hypot(event.clientX - start.x, event.clientY - start.y) > SLOP_PX) stop();
  };
  // After a hold, cancel the touch's follow-up mouse events: some browsers focus the row under
  // the finger on lift, which would count as focus leaving the menu and close it.
  const onTouchEnd = (event) => {
    if (swallow && event.cancelable) event.preventDefault();
  };
  const onClick = (event) => {
    if (!swallow) return;
    swallow = false;
    event.preventDefault();
    event.stopPropagation();
  };
  zone.addEventListener("pointerdown", onDown);
  zone.addEventListener("pointermove", onMove);
  zone.addEventListener("pointerup", stop);
  zone.addEventListener("pointercancel", stop);
  zone.addEventListener("click", onClick, true);
  zone.addEventListener("touchend", onTouchEnd, { passive: false });

  return {
    openAt,
    destroy() {
      stop();
      off();
      zone.removeEventListener("contextmenu", onMenu);
      zone.removeEventListener("keydown", onKey, true);
      zone.removeEventListener("pointerdown", onDown);
      zone.removeEventListener("pointermove", onMove);
      zone.removeEventListener("pointerup", stop);
      zone.removeEventListener("pointercancel", stop);
      zone.removeEventListener("click", onClick, true);
      zone.removeEventListener("touchend", onTouchEnd);
      menu.remove();
    },
  };
}
