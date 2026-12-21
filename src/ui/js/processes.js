// The Processes section (docs/superpowers/specs/2026-12-21-processes-design.md): every process
// with name, PID, user, CPU and memory, sortable and searchable, refreshed every 3 s while the
// tab is visible (the refresh asks with auto=1, which the server doesn't count as activity).
// End (SIGTERM) and Force end (SIGKILL) after a confirmation; Start a command runs one without a
// shell. Ending another user's process without administrator rights is greyed by the rights rule.
//   mountProcesses(page, {canStart}) -> {destroy()}   canStart: false hides Start a command
//   (it needs the terminal feature as well, the server refuses it otherwise)
// Names and command lines come from the computer: they are only ever set as text.
import { ApiError, processesApi } from "./api.js";
import { bytes, h, icon, state } from "./dom.js";
import { NEEDS_ADMIN } from "./rights.js";

export const REFRESH_MS = 3000;  // PROCESSES_REFRESH_SECONDS' default; the server says the real one
const toast = (title, opts) => LadaGlass.toast(title, opts);
let counter = 0;
const uid = (prefix) => `${prefix}-${++counter}`;
const COLUMNS = [
  { key: "name", cls: "name", label: "Name", text: true },
  { key: "pid", cls: "pid", label: "PID" },
  { key: "user", cls: "user", label: "User", text: true },
  { key: "cpu_pct", cls: "cpu", label: "CPU" },
  { key: "mem", cls: "mem", label: "Memory" },
];
const fold = (v) => String(v).toLocaleLowerCase();

function describe(err) {
  return err instanceof ApiError ? err.message : "Something went wrong.";
}

// The phone layout has no column headings: a menu sorts instead, each key its natural way.
const SORTS = [
  { value: "cpu_pct", label: "CPU, highest first", desc: true },
  { value: "mem", label: "Memory, largest first", desc: true },
  { value: "name", label: "Name, A to Z", desc: false },
  { value: "pid", label: "PID, lowest first", desc: false },
  { value: "user", label: "User, A to Z", desc: false },
];

// goToFile(rel), when given, opens Files at a program's folder (the details' Go to file).
export function mountProcesses(page, { canStart = true, refreshMs = REFRESH_MS, goToFile = null } = {}) {
  let data = null;
  let query = "";
  let sort = { key: "cpu_pct", desc: true };
  let paused = false;
  let destroyed = false;
  let timer = 0;
  let loading = false;
  let liveDetails = null;  // the open details dialog's update, run after each refresh
  const overlays = new Set();

  // ---- page frame -----------------------------------------------------------------------------
  const startBtn = h("button", { class: "lg-btn lg-btn-primary", attrs: { type: "button" } }, [icon("plus"), h("span", { text: "Start a command" })]);
  startBtn.addEventListener("click", () => startCommand(startBtn));
  const search = h("input", { class: "lg-input", attrs: { type: "search", "aria-label": "Search processes", placeholder: "Search name, command, user or PID", autocomplete: "off", spellcheck: "false" } });
  search.addEventListener("input", () => {
    query = fold(search.value.trim());
    render();
  });
  const pauseBtn = h("button", { class: "lg-btn", attrs: { type: "button", "aria-pressed": "false" } });
  pauseBtn.addEventListener("click", () => {
    paused = !paused;
    drawPause();
    if (paused) clearTimeout(timer);
    else load({ quiet: true });
  });
  const count = h("p", { class: "sa-proc-count lg-muted lg-small" });
  const sortId = uid("sa-psort");
  const sortMenu = h("select", { class: "lg-select", attrs: { id: sortId } }, SORTS.map((o) => h("option", { text: o.label, attrs: { value: o.value } })));
  sortMenu.addEventListener("change", () => {
    const o = SORTS.find((x) => x.value === sortMenu.value);
    sort = { key: o.value, desc: o.desc };
    render();
  });
  const sortField = h("div", { class: "sa-proc-sortby" }, [h("label", { text: "Sort by", attrs: { for: sortId } }), sortMenu]);
  const listHost = h("div");
  page.classList.add("sa-proc-page");
  page.append(
    h("header", { class: "sa-page-head" }, [h("h1", { class: "sa-page-title", text: "Processes" }), canStart ? startBtn : null]),
    h("div", { class: "sa-proc-tools" }, [
      h("div", { class: "lg-search sa-proc-search" }, [h("span", { class: "lg-icon sa-i sa-i-search", attrs: { "aria-hidden": "true" } }), search]),
      sortField,
      pauseBtn,
      count,
    ]),
    listHost,
  );
  drawPause();

  function drawPause() {
    pauseBtn.setAttribute("aria-pressed", String(paused));
    pauseBtn.replaceChildren(icon(paused ? "play" : "pause"), h("span", { text: paused ? "Resume" : "Pause" }));
  }

  // ---- loading and the refresh ----------------------------------------------------------------
  async function load({ quiet = false, auto = false } = {}) {
    clearTimeout(timer);
    if (loading) return;
    loading = true;
    if (!quiet && !data) listHost.replaceChildren(state({ kind: "loading", title: "Loading processes…" }));
    try {
      data = await processesApi.list(auto);
    } catch (err) {
      if (destroyed) return;
      if (!data) {
        const retry = h("button", { class: "lg-btn", text: "Try again", attrs: { type: "button" } });
        retry.addEventListener("click", () => load());
        listHost.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "error", title: "Couldn't load the processes", text: describe(err), actions: [retry] })]));
        count.textContent = "";
      } else if (!auto) {
        toast("Couldn't refresh the list", { type: "bad", description: describe(err) });
      }
    } finally {
      loading = false;
    }
    if (destroyed) return;
    if (data) {
      render();
      if (liveDetails) liveDetails();
    }
    schedule();
  }
  function schedule() {
    clearTimeout(timer);
    if (!paused && !destroyed && document.visibilityState === "visible") timer = setTimeout(() => load({ quiet: true, auto: true }), refreshMs);
  }
  const onVisible = () => {
    if (document.visibilityState === "visible" && !paused) load({ quiet: true, auto: true });
    else clearTimeout(timer);
  };
  document.addEventListener("visibilitychange", onVisible);

  // ---- the list -------------------------------------------------------------------------------
  function shown() {
    const rows = data.processes.filter((p) => !query || fold(p.name).includes(query) || fold(p.command).includes(query)
      || fold(p.user).includes(query) || String(p.pid) === query);
    const col = COLUMNS.find((c) => c.key === sort.key);
    const dir = sort.desc ? -1 : 1;
    rows.sort((a, b) => {
      const x = a[sort.key];
      const y = b[sort.key];
      const by = col.text ? fold(x).localeCompare(fold(y)) : x - y;
      return by * dir || a.pid - b.pid;
    });
    return rows;
  }

  function render() {
    const match = SORTS.find((o) => o.value === sort.key && o.desc === sort.desc);
    sortMenu.value = match ? match.value : sort.key;
    const rows = shown();
    count.textContent = query ? `${data.processes.length} processes, ${rows.length} shown` : `${data.processes.length} processes`;
    // Keep focus on the same control of the same process across a refresh; when that process has
    // gone, the search box takes it, so the keyboard isn't sent back to the top of the page.
    const focused = document.activeElement && listHost.contains(document.activeElement) ? document.activeElement.dataset.focusKey || "" : null;
    if (!rows.length) {
      listHost.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "empty", iconName: "search", title: `No process matches “${search.value.trim()}”.` })]));
      if (focused !== null) search.focus({ preventScroll: true });
      return;
    }
    const head = h("tr", {}, [
      ...COLUMNS.map((c) => {
        const active = sort.key === c.key;
        const btn = h("button", { class: "sa-proc-sort", attrs: { type: "button", "data-focus-key": `sort-${c.cls}` } }, [h("span", { text: c.label }), active ? icon(sort.desc ? "chevron-down" : "chevron-up", "sa-proc-arrow") : null]);
        btn.addEventListener("click", () => {
          sort = active ? { key: c.key, desc: !sort.desc } : { key: c.key, desc: c.key === "cpu_pct" || c.key === "mem" };
          render();
        });
        return h("th", { class: `sa-proc-${c.cls}`, attrs: { scope: "col", "aria-sort": active ? (sort.desc ? "descending" : "ascending") : "none" } }, [btn]);
      }),
      h("th", { class: "sa-proc-act", attrs: { scope: "col" } }, [h("span", { class: "lg-sr-only", text: "End" })]),
    ]);
    const table = h("table", { class: "lg-table sa-procs" }, [
      h("caption", { class: "lg-sr-only", text: "Processes on this computer" }),
      h("thead", {}, [head]),
      h("tbody", {}, rows.map(row)),
    ]);
    listHost.replaceChildren(h("section", { class: "lg-card sa-proc-card" }, [h("div", { class: "lg-table-wrap" }, [table])]));
    if (focused !== null) {
      const again = focused && listHost.querySelector(`[data-focus-key="${CSS.escape(focused)}"]`);
      (again || search).focus({ preventScroll: true });
    }
  }

  function row(p) {
    const name = h("button", { class: "sa-proc-name", text: p.name, attrs: { type: "button", "data-focus-key": `name-${p.pid}`, "aria-label": `Details of ${p.name}, PID ${p.pid}` } });
    name.addEventListener("click", () => details(p, name));
    return h("tr", { class: "sa-proc", attrs: { "data-pid": String(p.pid), "data-mem": String(p.mem) } }, [
      h("td", { class: "sa-proc-name-cell" }, [name, h("span", { class: "sa-proc-cmd lg-muted lg-small", text: p.command })]),
      h("td", { class: "sa-proc-pid", attrs: { "data-label": "PID" }, text: String(p.pid) }),
      h("td", { class: "sa-proc-user", attrs: { "data-label": "User" }, text: p.user }),
      h("td", { class: "sa-proc-cpu", attrs: { "data-label": "CPU" }, text: `${p.cpu_pct.toFixed(1)} %` }),
      h("td", { class: "sa-proc-mem", attrs: { "data-label": "Memory" }, text: bytes(p.mem) }),
      h("td", { class: "sa-proc-act" }, [endButton(p, `end-${p.pid}`)]),
    ]);
  }

  // ---- ending ---------------------------------------------------------------------------------
  function endButton(p, focusKey, label = "End") {
    const theirs = !data.elevated && p.user !== data.me;
    const btn = h("button", { class: "lg-btn sa-proc-end", attrs: { type: "button", "data-focus-key": focusKey, "aria-label": `${label} ${p.name}, PID ${p.pid}` } }, [theirs ? icon("lock", "sa-lock") : icon("x"), h("span", { text: label })]);
    if (theirs) btn.setAttribute("aria-disabled", "true");
    btn.addEventListener("click", () => {
      if (theirs) toast(NEEDS_ADMIN, { type: "bad" });
      else confirmEnd(p, btn);
    });
    return btn;
  }

  function confirmEnd(p, trigger) {
    const id = uid("sa-pend");
    const cancel = h("button", { class: "lg-btn", text: "Cancel", attrs: { type: "button" } });
    const force = h("button", { class: "lg-btn lg-btn-danger", text: "Force end", attrs: { type: "button" } });
    const end = h("button", { class: "lg-btn lg-btn-primary", text: "End", attrs: { type: "button" } });
    const dialog = h("dialog", { class: "lg-modal sa-proc-modal", attrs: { "aria-labelledby": id } }, [
      h("h2", { class: "lg-modal-title", text: `End ${p.name}?`, attrs: { id } }),
      h("div", { class: "lg-modal-body sa-modal-body" }, [
        h("p", { class: "sa-modal-text", text: `PID ${p.pid}, run by ${p.user}. End asks it to stop and lets it tidy up; Force end stops it at once, and unsaved work in it is lost.` }),
        h("p", { class: "sa-proc-cmd-full lg-small", text: p.command }),
      ]),
      h("div", { class: "lg-modal-actions" }, [cancel, force, end]),
    ]);
    cancel.addEventListener("click", () => close(dialog));
    const go = async (hard, btn) => {
      if (btn.getAttribute("aria-busy") === "true") return;
      btn.setAttribute("aria-busy", "true");
      try {
        await processesApi.end(p.pid, p.start, hard);
        close(dialog);
        toast(hard ? `${p.name} was stopped` : `${p.name} was asked to end`, { type: "ok", description: `PID ${p.pid}` });
        load({ quiet: true });
      } catch (err) {
        close(dialog);
        toast(`Couldn't end ${p.name}`, { type: "bad", description: describe(err) });
        if (err instanceof ApiError && (err.code === "not_found" || err.code === "changed")) load({ quiet: true });
      } finally {
        btn.removeAttribute("aria-busy");
      }
    };
    end.addEventListener("click", () => go(false, end));
    force.addEventListener("click", () => go(true, force));
    open(dialog, trigger);
    cancel.focus();
  }

  function details(p, trigger) {
    const id = uid("sa-pdet");
    const closeBtn = h("button", {
      class: "lg-btn lg-btn-icon sa-modal-x",
      attrs: { type: "button", "aria-label": "Close", title: "Close" },
    }, [icon("x")]);
    // Each tile is built once and filled by set(), so a refresh can update it in place.
    const tile = (label) => {
      const value = h("p", { class: "sa-proc-tile-value" });
      const note = h("p", { class: "sa-proc-tile-note" });
      const fill = h("span", { class: "sa-proc-meter-fill" });
      const meter = h("span", { class: "sa-proc-meter", attrs: { "aria-hidden": "true" } }, [fill]);
      const el = h("div", { class: "sa-proc-tile" }, [h("p", { class: "sa-proc-tile-label", text: label }), value, note, meter]);
      el.set = (text, noteText, pct) => {
        value.textContent = text;
        note.textContent = noteText || "";
        note.hidden = !noteText;
        meter.hidden = pct === null;
        if (pct !== null) fill.style.width = `${Math.round(Math.min(100, Math.max(0, pct)))}%`;
      };
      return el;
    };
    const cpuTile = tile("CPU");
    const memTile = tile("Memory");
    const show = (q) => {
      const share = data.total_mem > 0 ? (q.mem / data.total_mem) * 100 : null;
      cpuTile.set(`${q.cpu_pct.toFixed(1)} %`, "of one core", q.cpu_pct);
      memTile.set(bytes(q.mem), share === null ? null : `${share < 0.1 && share > 0 ? "< 0.1" : share.toFixed(1)} % of RAM`, share);
    };
    show(p);
    const endedNote = h("p", { class: "sa-proc-ended lg-small", text: "This process has ended.", attrs: { role: "status", hidden: true } });
    const parent = data.processes.find((q) => q.pid === p.ppid);
    const facts = [
      ["PID", String(p.pid)],
      ["Parent", parent ? `${parent.name} (PID ${p.ppid})` : `PID ${p.ppid}`],
      ["User", p.user],
      ...(p.path ? [["Program", p.path]] : []),
    ];
    // Go to file: the program in Files, when Files is on and the program is inside FILE_ROOT.
    let goTo = null;
    if (goToFile && p.files_path) {
      goTo = h("button", { class: "lg-btn", attrs: { type: "button" } }, [icon("folder"), h("span", { text: "Go to file" })]);
      goTo.addEventListener("click", () => {
        close(dialog);
        goToFile(p.files_path);
      });
    }
    const outside = goToFile && p.path && !p.files_path
      ? h("p", { class: "sa-proc-outside lg-muted lg-small", text: "Outside the folder Files shows (FILE_ROOT)." })
      : null;
    const copyBtn = h("button", {
      class: "lg-btn lg-btn-icon sa-proc-copy",
      attrs: { type: "button", "aria-label": "Copy the command line", title: "Copy" },
    }, [icon("copy")]);
    copyBtn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(p.command);
        toast("Command line copied", { type: "ok" });
      } catch {
        toast("The command line couldn't be copied. Select it and copy it instead.", { type: "bad" });
      }
    });
    const dialog = h("dialog", { class: "lg-modal sa-proc-modal sa-proc-details", attrs: { "aria-labelledby": id } }, [
      h("header", { class: "sa-modal-head" }, [
        h("div", { class: "sa-modal-heading" }, [
          h("h2", { class: "lg-modal-title", text: p.name, attrs: { id } }),
          h("p", { class: "sa-proc-sub", text: `PID ${p.pid} · ${p.user}` }),
        ]),
        closeBtn,
      ]),
      h("div", { class: "lg-modal-body sa-modal-body" }, [
        endedNote,
        h("div", { class: "sa-proc-tiles" }, [cpuTile, memTile]),
        h("dl", { class: "sa-props sa-proc-facts" }, facts.flatMap(([k, v]) => [h("dt", { text: k }), h("dd", { text: v })])),
        ...(outside ? [outside] : []),
        h("div", { class: "sa-proc-cmd-block" }, [
          h("div", { class: "sa-proc-cmd-head" }, [h("p", { class: "lg-label", text: "Command line" }), copyBtn]),
          h("p", { class: "sa-proc-cmd-full lg-small", text: p.command }),
        ]),
      ]),
      h("div", { class: "lg-modal-actions" }, [...(goTo ? [goTo] : []), endButton(p, `dend-${p.pid}`)]),
    ]);
    // Follow the list's refresh: the same process (PID and start time) or, once it is gone, say so.
    liveDetails = () => {
      if (!dialog.isConnected) {
        liveDetails = null;
        return;
      }
      // A refresh can miss a process for a moment (a read that failed): it comes back next time.
      const now = data.processes.find((q) => q.pid === p.pid && q.start === p.start);
      if (now) show(now);
      endedNote.hidden = Boolean(now);
      const end = dialog.querySelector(".sa-proc-end");
      if (end) end.disabled = !now;
    };
    closeBtn.addEventListener("click", () => close(dialog));
    dialog.querySelector(".sa-proc-end").addEventListener("click", () => close(dialog), { capture: true });
    open(dialog, trigger);
    closeBtn.focus();
  }

  // ---- starting -------------------------------------------------------------------------------
  function startCommand(trigger) {
    const id = uid("sa-pstart");
    const input = h("input", { class: "lg-input", attrs: { type: "text", id: `${id}-in`, autocomplete: "off", autocapitalize: "off", spellcheck: "false", placeholder: "for example: sleep 60", "aria-describedby": `${id}-hint` } });
    const err = h("p", { class: "lg-field-error sa-field-error", attrs: { id: `${id}-err` } });
    const cancel = h("button", { class: "lg-btn", text: "Cancel", attrs: { type: "button" } });
    const ok = h("button", { class: "lg-btn lg-btn-primary", text: "Start", attrs: { type: "submit" } });
    const form = h("form", { attrs: { novalidate: true } }, [
      h("h2", { class: "lg-modal-title", text: "Start a command", attrs: { id } }),
      h("div", { class: "lg-modal-body sa-modal-body" }, [
        h("div", { class: "lg-field" }, [
          h("label", { text: "Command", attrs: { for: input.id } }),
          input,
          h("p", { class: "lg-muted lg-small", attrs: { id: `${id}-hint` }, text: "It runs in your home folder as the account SimpleAdmin runs as, without a shell (no pipes, ; or $variables) and with its output discarded. For output, use the Terminal." }),
          err,
        ]),
      ]),
      h("div", { class: "lg-modal-actions" }, [cancel, ok]),
    ]);
    const dialog = h("dialog", { class: "lg-modal sa-proc-modal", attrs: { "aria-labelledby": id } }, [form]);
    cancel.addEventListener("click", () => close(dialog));
    const problem = (message) => {
      err.textContent = message;
      input.setAttribute("aria-invalid", "true");
      input.setAttribute("aria-describedby", `${id}-hint ${err.id}`);
      input.focus();
    };
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (ok.getAttribute("aria-busy") === "true") return;
      if (!input.value.trim()) return void problem("Write a command to start.");
      ok.setAttribute("aria-busy", "true");
      try {
        const { pid } = await processesApi.start(input.value);
        close(dialog);
        toast(`Started ${input.value.trim().split(/\s+/)[0]}`, { type: "ok", description: `PID ${pid}` });
        load({ quiet: true });
      } catch (e) {
        problem(describe(e));
      } finally {
        ok.removeAttribute("aria-busy");
      }
    });
    open(dialog, trigger);
    input.focus();
  }

  // ---- dialogs --------------------------------------------------------------------------------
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

  load();
  return {
    destroy() {
      destroyed = true;
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", onVisible);
      for (const d of overlays) d.remove();
      overlays.clear();
    },
  };
}
