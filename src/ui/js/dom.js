// Small DOM helpers. Text only ever goes in as textContent; attributes with setAttribute (inline
// event handlers are refused), so server data can never become markup or script.

const SVG_NS = "http://www.w3.org/2000/svg";

function apply(node, opts, children) {
  const o = opts || {};
  if (o.class) node.setAttribute("class", o.class);
  if (o.text !== undefined && o.text !== null) node.textContent = String(o.text);
  for (const [k, v] of Object.entries(o.attrs || {})) {
    if (/^on/i.test(k)) throw new Error(`refusing inline handler attribute ${k}`);
    if (v === false || v === null || v === undefined) continue;
    node.setAttribute(k, v === true ? "" : String(v));
  }
  for (const [type, fn] of Object.entries(o.on || {})) node.addEventListener(type, fn);
  for (const c of children || []) {
    if (c === null || c === undefined || c === false) continue;
    node.append(typeof c === "string" || typeof c === "number" ? document.createTextNode(String(c)) : c);
  }
  return node;
}

// h("div", {class, text, attrs, on}, [children]) -> HTMLElement
export function h(tag, opts, children) {
  return apply(document.createElement(tag), opts, children);
}

// s("path", {attrs}, [children]) -> SVGElement
export function s(tag, opts, children) {
  return apply(document.createElementNS(SVG_NS, tag), opts, children);
}

// icon("cpu") -> a decorative icon drawn by CSS (a mask over currentColor; see app.css .sa-i-*).
export function icon(name, extra) {
  return h("span", { class: `sa-i sa-i-${name}${extra ? ` ${extra}` : ""}`, attrs: { "aria-hidden": "true" } });
}

export const reducedMotion = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

// state({kind, title, text, action, icon}) -> a Låda Glass .lg-state block (empty, loading, error).
export function state({ kind, title, text, actions, iconName }) {
  const roles = { loading: "status", error: "alert", success: "status" };
  const iconNode = kind === "loading"
    ? h("span", { class: "lg-spinner", attrs: { "aria-hidden": "true" } })
    : icon(iconName || (kind === "error" ? "alert" : "box"), "sa-i-l");
  return h("div", {
    class: `lg-state lg-state-${kind}`,
    attrs: { role: roles[kind] || null, "aria-live": kind === "loading" ? "polite" : null },
  }, [
    h("span", { class: "lg-state-icon" }, [iconNode]),
    h("p", { class: "lg-state-title", text: title }),
    text ? h("p", { class: "lg-state-text", text }) : null,
    actions && actions.length ? h("div", { class: "lg-state-actions" }, actions) : null,
  ]);
}

// A part this system doesn't have (501 not_supported): the server's sentence and nothing else.
export const isNotSupported = (err) => Boolean(err) && err.code === "not_supported";
export function notSupported(err) {
  return state({ kind: "empty", iconName: "info", title: err.message });
}

// Formatting shared by the screens.
const UNITS = ["B", "KB", "MB", "GB", "TB", "PB"];
export function bytes(n) {
  if (!Number.isFinite(n) || n < 0) return "–";
  let i = 0;
  let v = n;
  while (v >= 1000 && i < UNITS.length - 1) {
    v /= 1000;
    i += 1;
  }
  return `${v >= 100 || i === 0 ? Math.round(v) : v.toFixed(1)} ${UNITS[i]}`;
}

export function duration(seconds) {
  if (!Number.isFinite(seconds) || seconds < 0) return "–";
  const d = Math.floor(seconds / 86400);
  const hrs = Math.floor((seconds % 86400) / 3600);
  const min = Math.floor((seconds % 3600) / 60);
  const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
  if (d > 0) return `${plural(d, "day")}, ${plural(hrs, "hour")}`;
  if (hrs > 0) return `${plural(hrs, "hour")}, ${plural(min, "minute")}`;
  return plural(Math.max(min, 0), "minute");
}

export function clock(seconds) {
  const t = Math.max(0, Math.ceil(seconds));
  return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, "0")}`;
}

// Text from the computer (a command line, a log entry) made safe to show and to copy: every C0
// and C1 control character and DEL is written out as \xNN, so a paste into a shell can't press
// Enter or end bracketed paste with a hidden ESC[201~. A tab stays; line breaks stay unless
// oneLine (a CR LF pair counts as one break).
//   printable("a\x1b[1mb") -> "a\\x1b[1mb"
const CONTROLS = /[\x00-\x08\x0a-\x1f\x7f-\x9f]/g;
const CONTROLS_BUT_LF = /[\x00-\x08\x0b-\x1f\x7f-\x9f]/g;
const hex = (c) => `\\x${c.charCodeAt(0).toString(16).padStart(2, "0")}`;
export function printable(text, { oneLine = false } = {}) {
  const t = String(text ?? "");
  return oneLine ? t.replace(CONTROLS, hex) : t.replace(/\r\n/g, "\n").replace(CONTROLS_BUT_LF, hex);
}
