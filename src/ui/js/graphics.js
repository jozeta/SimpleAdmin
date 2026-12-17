// SimpleAdmin's own graphics, drawn as SVG DOM (no markup strings) so CSS can colour them with the
// Låda Glass tokens in both themes.
//   machine()  the host: a small server with three drive bays; its first status light blinks once
//              per stats frame (pulse(svg)), standing still under reduced motion.
//   mark()     the brand mark: a bay with a status light, on the 24 px icon grid.
import { s } from "./dom.js";

export function machine() {
  const bays = [0, 1, 2].map((i) => {
    const y = 26 + i * 24;
    return s("g", { class: "sa-bay" }, [
      s("rect", { class: "sa-bay-face", attrs: { x: 24, y, width: 72, height: 17, rx: 4.5 } }),
      s("circle", { class: `sa-led${i === 0 ? " sa-led-live" : ""}`, attrs: { cx: 34, cy: y + 8.5, r: 2.6 } }),
      s("path", { class: "sa-bay-slot", attrs: { d: `M46 ${y + 8.5}H${i === 2 ? 70 : 86}` } }),
    ]);
  });
  return s("svg", {
    class: "sa-machine",
    attrs: { viewBox: "0 0 120 120", "aria-hidden": "true", focusable: "false" },
  }, [
    s("ellipse", { class: "sa-machine-shadow", attrs: { cx: 60, cy: 108, rx: 42, ry: 5 } }),
    s("rect", { class: "sa-machine-body", attrs: { x: 14, y: 14, width: 92, height: 88, rx: 12 } }),
    s("path", { class: "sa-machine-sheen", attrs: { d: "M22 18.5h76" } }),
    ...bays,
    s("path", { class: "sa-machine-feet", attrs: { d: "M28 102v4M92 102v4" } }),
  ]);
}

export function pulse(svg) {
  const led = svg && svg.querySelector(".sa-led-live");
  if (!led) return;
  led.classList.remove("sa-blink");
  // Restart the animation: reading a layout property flushes the removal first.
  void led.getBoundingClientRect();
  led.classList.add("sa-blink");
}

export function mark() {
  return s("svg", { class: "sa-mark-svg", attrs: { viewBox: "0 0 24 24", "aria-hidden": "true", focusable: "false" } }, [
    s("rect", { attrs: { x: 3.5, y: 5, width: 17, height: 14, rx: 3 } }),
    s("path", { attrs: { d: "M3.5 12h17M11 8.5h5.5M11 15.5h3.5" } }),
    s("circle", { class: "sa-mark-led", attrs: { cx: 7.25, cy: 8.5, r: 1.1 } }),
    s("circle", { attrs: { cx: 7.25, cy: 15.5, r: 1.1 } }),
  ]);
}
