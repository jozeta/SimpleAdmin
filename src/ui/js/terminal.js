// The Terminal section (docs/superpowers/specs/2026-12-21-terminal-design.md): the account's shell
// in xterm.js over /ws/terminal. Binary frames carry keystrokes and output, text frames control
// (resize out, exit in). The shell lives as long as the page: switching sections only detaches the
// terminal, and coming back shows it again with its scrollback.
//   createTerminal({os, osVersion}) -> {attach(page), detach(), destroy()}
// Output only ever reaches the page through xterm, which draws text, never markup.
import { noteActivity } from "./api.js";
import { h, icon } from "./dom.js";
import { createTermTools, readPrefs } from "./term-tools.js";

const MONO = 'ui-monospace, "SF Mono", Menlo, Consolas, "DejaVu Sans Mono", "Liberation Mono", monospace';
const encoder = new TextEncoder();
// The terminal's own answers to queries in the output (cursor position, status, device
// attributes, modes, window size, focus, colours, settings): typed by no one, so not activity.
// The server uses the same rule (is_terminal_report in 56-terminal.py).
// An OSC or DCS answer holds no control character (so never a CR, an ESC[201~ or a C1 CSI).
const REPORT = /^(?:\x1b\[[?>]?[0-9;]*(?:[Rnct]|\$y)|\x1b\[[IO]|\x1b\][^\x00-\x1f\x7f-\x9f]*(?:\x07|\x1b\\)|\x1bP[^\x00-\x1f\x7f-\x9f]*\x1b\\)+$/;

// Keys a phone keyboard can't type, sent as the bytes a terminal sends for them.
const KEYS = [
  { label: "Esc", name: "Escape", seq: "\x1b" },
  { label: "Tab", name: "Tab", seq: "\t" },
  { label: "Ctrl", name: "Control (for the next key)", ctrl: true },
  { label: "←", name: "Left arrow", seq: "\x1b[D" },
  { label: "↑", name: "Up arrow", seq: "\x1b[A" },
  { label: "↓", name: "Down arrow", seq: "\x1b[B" },
  { label: "→", name: "Right arrow", seq: "\x1b[C" },
];

function colours(el) {
  const css = getComputedStyle(el);
  const v = (name) => css.getPropertyValue(name).trim();
  return {
    background: v("--sa-term-bg"),
    foreground: v("--sa-term-fg"),
    cursor: v("--sa-term-fg"),
    cursorAccent: v("--sa-term-bg"),
    selectionBackground: v("--sa-term-selection"),
  };
}

// A control character for "Ctrl + this key" (Ctrl+C is 0x03), or null if it has none.
function ctrlOf(data) {
  if (data.length !== 1) return null;
  const c = data.toUpperCase().charCodeAt(0);
  if (c >= 64 && c <= 95) return String.fromCharCode(c - 64);
  if (data === " ") return "\x00";
  return null;
}

// A link printed in the terminal (OSC 8) can show one address and point to another: ask first,
// showing where it really goes. Only web addresses open, in a new tab without an opener.
// The address is parsed first: what the dialog shows is the parsed host (punycode for lookalike
// letters) and the full address with hidden characters (bidi, zero-width) percent-encoded, never
// the printed text; one with a user name or password (https://bank.example@evil.example) is refused.
export function openLink(uri, trigger) {
  let url;
  try {
    url = new URL(uri);
  } catch {
    return null;
  }
  if (!(url.protocol === "https:" || url.protocol === "http:") || url.username || url.password) return null;
  const id = `sa-tlink-${Date.now()}`;
  const cancel = h("button", { class: "lg-btn", text: "Cancel", attrs: { type: "button" } });
  const go = h("button", { class: "lg-btn lg-btn-primary", text: "Open link", attrs: { type: "button" } });
  const dialog = h("dialog", { class: "lg-modal sa-term-link", attrs: { "aria-labelledby": id } }, [
    h("h2", { class: "lg-modal-title", text: "Open this link?", attrs: { id } }),
    h("div", { class: "lg-modal-body sa-modal-body" }, [
      h("p", { class: "sa-modal-text", text: "A program in the terminal printed it. It goes to the site" }),
      h("p", { class: "sa-term-link-host", text: url.host }),
      h("p", { class: "sa-term-link-uri", text: url.href }),
    ]),
    h("div", { class: "lg-modal-actions" }, [cancel, go]),
  ]);
  const close = () => LadaGlass.overlay.close(dialog, "");
  cancel.addEventListener("click", close);
  go.addEventListener("click", () => {
    window.open(url.href, "_blank", "noopener,noreferrer");
    close();
  });
  document.body.append(dialog);
  LadaGlass.overlay.open(dialog, { trigger: trigger || document.activeElement, modal: true, onClose: () => dialog.remove() });
  cancel.focus();
  return dialog;
}

export function isTerminalReport(data) {
  return REPORT.test(data);
}

// Pasted text, before xterm sends it (bracketed when the shell asks): ESC and the one-byte CSI
// (0x9B) are dropped, so a hidden ESC[201~ can't end bracketed paste and let a line break that
// follows run a command; so is every other C0 and C1 control character and DEL. Tab and line
// breaks stay: they are what a paste is for.
const PASTE_CONTROLS = /[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]/g;
export function cleanPaste(text) {
  return String(text ?? "").replace(PASTE_CONTROLS, "");
}

// Text a phone or IME keyboard commits through the text area (a composition, a word, a clipboard
// chip), not typed as keys. One character is a key: DEL (a phone's Backspace), BS, CR, Tab and
// printable characters pass as they are, any other control character is dropped. Longer text is
// cleaned like a paste, and with a line break in it is sent as one.
//   committedText(data) -> {text, paste}
const COMMITTED_KEYS = new Set(["\x7f", "\b", "\r", "\t"]);
export function committedText(data) {
  if (data.length <= 1) return { text: COMMITTED_KEYS.has(data) ? data : cleanPaste(data), paste: false };
  return { text: cleanPaste(data), paste: /[\r\n]/.test(data) };
}

// The queries xterm answers by itself: device attributes, status and cursor position, modes,
// window reports (CSI), settings (DCS $q) and colours (OSC 4, 10, 11, 12).
const ANSWERED_CSI = [
  { final: "c" }, { prefix: ">", final: "c" }, { prefix: "=", final: "c" },
  { final: "n" }, { prefix: "?", final: "n" },
  { intermediates: "$", final: "p" }, { prefix: "?", intermediates: "$", final: "p" },
  { final: "t" },
];
const ANSWERED_OSC = [4, 10, 11, 12];

export function createTerminal({ os, osVersion } = {}) {
  let term = null;
  let fit = null;
  let ws = null;
  let page = null;
  let destroyed = false;
  let ctrlNext = false;
  // Text a phone or IME keyboard commits (a composition, a clipboard chip) reaches onData without
  // a paste event. It may be on its way while composing, and for a couple of ticks (past xterm's
  // own timers) after a composition ends or after a keydown with keyCode 229 (a phone keyboard):
  // commitWindow counts those stretches. In them, onData goes by committedText. Desktop keys never
  // open one. The terminal's own answers to queries are told by origin: a parser handler for each
  // query xterm answers sets answering, xterm's own handler then answers in the same parse step
  // (synchronously, through onData), and a microtask clears it; an answer passes as it is.
  // A key (Esc, Ctrl+C, even pressed mid-composition) is told the same way: xterm fires onKey just
  // before it sends the key, which sets fromKey until a microtask. committedText only ever sees
  // text from the text area.
  // This relies on screenReaderMode: without it xterm sends text from an input event at once,
  // outside any commit window (a test fails if it is turned off).
  let composing = false;
  let commitWindow = 0;
  let answering = false;
  let fromKey = false;
  let pasting = false;
  let state = "connecting";   // connecting | open | ended | lost | failed
  let resizeObserver = null;
  const media = matchMedia("(prefers-color-scheme: light)");
  let prefs = readPrefs();
  // Saved commands are pasted the way a paste is (bracketed when the shell asks for it), with no
  // Enter: the user reads the line and runs it.
  const tools = createTermTools({
    prefs,
    onPrefs: (next) => {
      prefs = next;
      if (!term) return;
      term.options.fontSize = prefs.fontSize;
      term.options.cursorStyle = prefs.cursorStyle;
      refit();
    },
    paste: (text) => {
      if (!term) return;
      pasteClean(text);
      term.focus();
    },
    canPaste: () => state === "open",
  });

  const status = h("p", { class: "sa-term-status lg-small", attrs: { role: "status", "aria-live": "polite" } });
  const again = h("button", {
    class: "lg-btn lg-btn-primary sa-term-again",
    attrs: { type: "button", hidden: true },
    on: { click: () => connect() },
  }, [icon("terminal"), h("span", { text: "Start a new shell" })]);
  const host = h("div", { class: "sa-term-host" });
  const ctrlBtn = { node: null };
  const keys = h("div", { class: "sa-term-keys", attrs: { role: "group", "aria-label": "Extra keys" } }, KEYS.map((k) => {
    const b = h("button", {
      class: "lg-btn sa-term-key",
      text: k.label,
      attrs: { type: "button", "aria-label": k.name, "aria-pressed": k.ctrl ? "false" : null },
      on: {
        // Keep the focus (and a phone's keyboard) in the terminal.
        pointerdown: (e) => e.preventDefault(),
        click: () => {
          if (k.ctrl) {
            ctrlNext = !ctrlNext;
            b.setAttribute("aria-pressed", String(ctrlNext));
          } else send(k.seq);
          if (term) term.focus();
        },
      },
    });
    if (k.ctrl) ctrlBtn.node = b;
    return b;
  }));
  const view = h("div", { class: "sa-term-page" }, [
    h("header", { class: "sa-page-head" }, [
      h("h1", { class: "sa-page-title", text: "Terminal" }),
      h("div", { class: "sa-term-tools" }, [again, ...tools.nodes]),
    ]),
    status,
    h("div", { class: "sa-term-frame lg-card" }, [host]),
    keys,
    h("p", { class: "sa-term-hint lg-small lg-muted",
      text: "Tab and other keys go to the shell. Ctrl+Shift+L leaves the terminal for the next control; Ctrl+Shift+C copies the selection." }),
  ]);

  // The next control after the terminal in the page's tab order (the terminal keeps Tab itself;
  // 4 is DOCUMENT_POSITION_FOLLOWING).
  function leave() {
    const all = [...document.querySelectorAll("a[href], button, input, select, textarea, summary, [tabindex]")]
      .filter((el) => el.tabIndex >= 0 && !el.disabled && !el.closest("[hidden], [inert]") && el.getClientRects().length);
    const next = all.find((el) => !host.contains(el) && (host.compareDocumentPosition(el) & 4));
    (next || all.find((el) => !host.contains(el)))?.focus();
  }

  function setState(next, text) {
    state = next;
    status.textContent = text;
    status.dataset.state = next;
    again.hidden = !(next === "ended" || next === "lost" || next === "failed");
    tools.update();
  }

  // A paste, cleaned; what xterm sends for it (its own bracket included) goes out as it is.
  function pasteClean(text) {
    if (!term) return;
    pasting = true;
    try {
      term.paste(cleanPaste(text));
    } finally {
      pasting = false;
    }
  }

  function send(data) {
    if (!ws || ws.readyState !== WebSocket.OPEN) return;
    let out = data;
    if (ctrlNext) {
      const c = ctrlOf(data);
      if (c !== null) out = c;
      ctrlNext = false;
      if (ctrlBtn.node) ctrlBtn.node.setAttribute("aria-pressed", "false");
    }
    ws.send(encoder.encode(out));
    if (!isTerminalReport(out)) noteActivity();
  }

  function sendSize() {
    if (ws && ws.readyState === WebSocket.OPEN && term) {
      ws.send(JSON.stringify({ type: "resize", cols: term.cols, rows: term.rows }));
    }
  }

  function refit() {
    if (!fit || !page || !host.isConnected || host.clientWidth === 0) return;
    try {
      fit.fit();
    } catch {
      // Not laid out yet: the observer calls again once it is.
    }
  }

  function connect() {
    if (destroyed || !term) return;
    if (ws) ws.close();
    term.reset();
    refit();
    setState("connecting", "Starting the shell…");
    const scheme = location.protocol === "https:" ? "wss:" : "ws:";
    const socket = new WebSocket(`${scheme}//${location.host}/ws/terminal?cols=${term.cols}&rows=${term.rows}`);
    socket.binaryType = "arraybuffer";
    ws = socket;
    let exited = false;
    let opened = false;
    socket.addEventListener("open", () => {
      opened = true;
      setState("open", "Connected. The shell runs as long as this page is open.");
      if (page) term.focus();
    });
    socket.addEventListener("message", (e) => {
      if (typeof e.data === "string") {
        let msg = null;
        try {
          msg = JSON.parse(e.data);
        } catch {
          return;
        }
        if (msg && msg.type === "exit") {
          exited = true;
          const code = Number.isInteger(msg.code) ? msg.code : null;
          setState("ended", code === null ? "The shell ended." : code < 0
            ? `The shell was stopped (signal ${-code}).`
            : `The shell ended (exit code ${code}).`);
        }
        return;
      }
      term.write(new Uint8Array(e.data));
    });
    socket.addEventListener("close", (e) => {
      if (ws !== socket) return;      // replaced by a newer connection
      ws = null;
      if (exited || destroyed) return;
      if (!opened) {
        setState("failed", "The terminal couldn't be opened. It may be turned off in the settings, or 8 are open already.");
      } else if (e.code === 1001) {
        setState("lost", "SimpleAdmin stopped, and the shell with it.");
      } else {
        setState("lost", "The connection was lost, and the shell with it.");
      }
    });
  }

  async function start() {
    setState("connecting", "Loading the terminal…");
    let Terminal;
    let FitAddon;
    try {
      // Loaded on first use only: xterm is the biggest file SimpleAdmin serves.
      ({ Terminal } = await import("../vendor/xterm-6.0.0/xterm.js"));
      ({ FitAddon } = await import("../vendor/xterm-6.0.0/addon-fit.js"));
    } catch {
      setState("failed", "The terminal couldn't be loaded. Reload the page to try again.");
      return;
    }
    if (destroyed) return;
    term = new Terminal({
      fontFamily: MONO,
      fontSize: prefs.fontSize,
      cursorStyle: prefs.cursorStyle,
      lineHeight: 1.15,
      cursorBlink: !matchMedia("(prefers-reduced-motion: reduce)").matches,
      scrollback: 5000,
      minimumContrastRatio: 4.5,   // ANSI colours stay readable on both themes
      screenReaderMode: true,   // also keeps an input event's text out of onData (see answering)
      // Links printed in the terminal (OSC 8): only web addresses, after asking (openLink).
      linkHandler: {
        activate: (_event, uri) => openLink(uri, term.textarea),  // focus comes back to typing
        allowNonHttpProtocols: false,
      },
      theme: colours(view),
      // Windows' pseudo-console redraws lines itself when the size changes.
      ...(os === "Windows" ? { windowsPty: { backend: "conpty", buildNumber: Number((/build (\d+)/.exec(osVersion || "") || [])[1]) || 19045 } } : {}),
    });
    fit = new FitAddon();
    term.loadAddon(fit);
    // Returns false, so xterm's own handler still answers.
    const answers = () => {
      if (!answering) {
        answering = true;
        Promise.resolve().then(() => { answering = false; });
      }
      return false;
    };
    for (const id of ANSWERED_CSI) term.parser.registerCsiHandler(id, answers);
    term.parser.registerDcsHandler({ intermediates: "$", final: "q" }, answers);
    for (const id of ANSWERED_OSC) term.parser.registerOscHandler(id, answers);
    term.onKey(() => {
      if (!fromKey) {
        fromKey = true;
        Promise.resolve().then(() => { fromKey = false; });
      }
    });
    term.onData((data) => {
      if (pasting || answering || fromKey || !(composing || commitWindow > 0)) return void send(data);
      const { text, paste } = committedText(data);
      if (paste) pasteClean(data);
      else if (text) send(text);
    });
    term.onBinary((data) => {
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(Uint8Array.from(data, (c) => c.charCodeAt(0)));
        noteActivity();
      }
    });
    term.onResize(() => sendSize());
    // Ctrl+Shift+C copies the selection (Ctrl+C itself is the shell's interrupt); Ctrl+Shift+L
    // leaves the terminal, which otherwise keeps Tab for the shell.
    term.attachCustomKeyEventHandler((e) => {
      if (e.type === "keydown" && e.ctrlKey && e.shiftKey && e.code === "KeyL") {
        e.preventDefault();
        leave();
        return false;
      }
      if (e.type === "keydown" && e.ctrlKey && e.shiftKey && e.code === "KeyC") {
        const text = term.getSelection();
        if (text && navigator.clipboard) navigator.clipboard.writeText(text).catch(() => {});
        return false;
      }
      return true;
    });
    // Every paste goes through cleanPaste: caught on the way down (capture), before xterm's own
    // handler on its text area sees the raw clipboard text.
    host.addEventListener("paste", (e) => {
      e.preventDefault();
      e.stopPropagation();
      const text = e.clipboardData ? e.clipboardData.getData("text/plain") : "";
      if (text) pasteClean(text);
    }, true);
    term.open(host);
    const area = term.textarea;
    const openCommitWindow = () => {
      commitWindow += 1;
      setTimeout(() => setTimeout(() => { commitWindow -= 1; }, 0), 0);
    };
    area.addEventListener("compositionstart", () => { composing = true; });
    area.addEventListener("compositionend", () => {
      composing = false;
      openCommitWindow();
    });
    // A composition can end without compositionend (the focus leaves mid-way): not composing then.
    area.addEventListener("blur", () => { composing = false; });
    area.addEventListener("keydown", (e) => { if (e.keyCode === 229) openCommitWindow(); }, true);
    resizeObserver = new ResizeObserver(() => refit());
    resizeObserver.observe(host);
    connect();
  }

  function onScheme() {
    if (term) term.options.theme = colours(view);
  }
  media.addEventListener("change", onScheme);
  start();

  return {
    attach(target) {
      page = target;
      target.append(view);
      tools.refresh();
      if (term) {
        onScheme();
        requestAnimationFrame(() => {
          refit();
          if (state === "open") term.focus();
        });
      }
    },
    detach() {
      page = null;
      composing = false;
      view.remove();
    },
    destroy() {
      destroyed = true;
      media.removeEventListener("change", onScheme);
      tools.destroy();
      if (resizeObserver) resizeObserver.disconnect();
      if (ws) {
        const socket = ws;
        ws = null;
        socket.close();
      }
      if (term) term.dispose();
      view.remove();
    },
  };
}
