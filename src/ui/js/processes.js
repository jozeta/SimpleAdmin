// The Processes section (docs/superpowers/specs/2026-12-21-processes-design.md): every process
// with name, PID, user, CPU and memory, sortable and searchable, refreshed every 3 s while the
// tab is visible (the refresh asks with auto=1, which the server doesn't count as activity).
// End (SIGTERM) and Force end (SIGKILL) after a confirmation; Start a command runs one without a
// shell. Ending another user's process without administrator rights is greyed by the rights rule.
// A switch shows Programs or Ports (the TCP and UDP ports in use, with the program behind each;
// the page address remembers it as #/processes?view=ports), a Tree box indents each process
// under its parent, and the details dialog reads the process's parent, children, working folder,
// open files and connections (docs/superpowers/specs/2026-12-21-picked-features-design.md B1, B2).
//   mountProcesses(page, {canStart}) -> {destroy()}   canStart: false hides Start a command
//   (it needs the terminal feature as well, the server refuses it otherwise)
// Names and command lines come from the computer: they are only ever set as text.
import { ApiError, processesApi } from "./api.js";
import { bytes, h, icon, printable, state } from "./dom.js";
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
// A command line as shown and copied: one line, control characters written out (any local user
// controls their own process's arguments, so a hidden ESC or CR can't ride along into a shell).
const commandText = (p) => printable(p.command, { oneLine: true });
// A process name or path as shown: on Linux a process sets its own name (comm), and any local
// user names their own files and folders, control characters included.
const nameText = (name) => printable(name, { oneLine: true });
const whenFmt = new Intl.DateTimeFormat(undefined, { year: "numeric", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
const MAX_DEPTH = 4;  // the tree indents no deeper than this, so a phone keeps room for the name;
// deeper levels are told apart by the level in the name's label
const MAX_KIDS = 20; // the details list this many children until Show all
const STATES = { listen: "Listening", established: "Established", syn_sent: "Connecting", syn_recv: "Being connected", time_wait: "Closed, waiting", close_wait: "Closing (other side done)" };
const stateText = (st) => STATES[st] || (st.charAt(0).toUpperCase() + st.slice(1)).replace(/_/g, " ");
const endpoint = (addr, port) => (addr.includes(":") ? `[${addr}]:${port}` : `${addr}:${port}`);
const protoText = (r) => `${r.proto.toUpperCase()}${r.family === 6 ? " (IPv6)" : ""}`;
const viewFromHash = () => (new URLSearchParams(location.hash.split("?").slice(1).join("?")).get("view") === "ports" ? "ports" : "programs");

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
export function mountProcesses(page, { os = "", canStart = true, refreshMs = REFRESH_MS, goToFile = null } = {}) {
  let data = null;
  let query = "";
  let sort = { key: "cpu_pct", desc: true };
  let paused = false;
  let destroyed = false;
  let timer = 0;
  let loading = false;
  let again = null;  // {auto} of the load(s) asked for while one ran: auto only if all of them were
  let liveDetails = null;  // the open details dialog's update, run after each refresh
  let view = viewFromHash();
  let tree = false;
  let ports = null;        // the last GET /api/processes/ports answer
  let portQuery = "";
  const overlays = new Set();

  // ---- page frame -----------------------------------------------------------------------------
  const startBtn = h("button", { class: "lg-btn lg-btn-primary", attrs: { type: "button" } }, [icon("plus"), h("span", { text: "Start a command" })]);
  startBtn.addEventListener("click", () => startCommand(startBtn));
  const search = h("input", { class: "lg-input", attrs: { type: "search", "aria-label": "Search processes", placeholder: "Search name, command, user or PID", autocomplete: "off", spellcheck: "false" } });
  search.addEventListener("input", () => {
    query = fold(search.value.trim());
    if (!data) {
      sayNext = true;
      return;
    }
    render();
    say();
  });
  const pauseBtn = h("button", { class: "lg-btn", attrs: { type: "button", "aria-pressed": "false" } });
  pauseBtn.addEventListener("click", () => {
    paused = !paused;
    drawPause();
    if (paused) clearTimeout(timer);
    else load({ quiet: true });
  });
  const count = h("p", { class: "sa-proc-count lg-muted lg-small" });
  // What a search or filter left, said after the person changed it (never on the 3 s refresh,
  // which would read the count out again and again).
  const announce = h("p", { class: "lg-sr-only sa-proc-announce", attrs: { role: "status" } });
  let summary = "";
  let sayNext = false;  // a search or filter changed before its list had loaded: say it once it has
  const say = () => {
    sayNext = false;
    announce.textContent = summary;
  };
  const sortId = uid("sa-psort");
  const sortMenu = h("select", { class: "lg-select", attrs: { id: sortId } }, SORTS.map((o) => h("option", { text: o.label, attrs: { value: o.value } })));
  sortMenu.addEventListener("change", () => {
    const o = SORTS.find((x) => x.value === sortMenu.value);
    sort = { key: o.value, desc: o.desc };
    render();
  });
  const sortField = h("div", { class: "sa-proc-sortby" }, [h("label", { text: "Sort by", attrs: { for: sortId } }), sortMenu]);
  const listHost = h("div", { class: "sa-proc-host" });
  // Programs | Ports
  const viewId = uid("sa-pview");
  const viewSwitch = h("div", { class: "lg-segmented sa-proc-views", attrs: { role: "radiogroup", "aria-label": "Show" } },
    [["programs", "Programs"], ["ports", "Ports"]].flatMap(([value, label]) => {
      const input = h("input", { attrs: { type: "radio", name: viewId, value, id: `${viewId}-${value}`, ...(view === value ? { checked: true } : {}) } });
      input.addEventListener("change", () => { if (input.checked) setView(value); });
      return [input, h("label", { text: label, attrs: { for: input.id } })];
    }));
  const treeBox = h("input", { class: "lg-check", attrs: { type: "checkbox", id: uid("sa-ptree") } });
  treeBox.addEventListener("change", () => {
    tree = treeBox.checked;
    if (data) render();
  });
  const treeField = h("label", { class: "sa-check sa-proc-tree", attrs: { for: treeBox.id, title: "Show each process under the one that started it" } }, [treeBox, h("span", { text: "Tree" })]);
  const portSearch = h("input", { class: "lg-input", attrs: { type: "search", "aria-label": "Filter ports", placeholder: "Filter port, address, program or user", autocomplete: "off", spellcheck: "false" } });
  portSearch.addEventListener("input", () => {
    portQuery = fold(portSearch.value.trim());
    if (!ports) {
      sayNext = true;
      return;
    }
    render();
    say();
  });
  const listenBox = h("input", { class: "lg-check", attrs: { type: "checkbox", id: uid("sa-plisten"), checked: true } });
  listenBox.addEventListener("change", () => {
    if (!ports) {
      sayNext = true;
      return;
    }
    render();
    say();
  });
  const listenField = h("label", { class: "sa-check sa-port-listen", attrs: { for: listenBox.id } }, [listenBox, h("span", { text: "Listening only" })]);
  const programTools = [h("div", { class: "lg-search sa-proc-search" }, [h("span", { class: "lg-icon sa-i sa-i-search", attrs: { "aria-hidden": "true" } }), search]), sortField, treeField];
  const portTools = [h("div", { class: "lg-search sa-proc-search" }, [h("span", { class: "lg-icon sa-i sa-i-search", attrs: { "aria-hidden": "true" } }), portSearch]), listenField];
  page.classList.add("sa-proc-page");
  page.append(
    h("header", { class: "sa-page-head" }, [h("h1", { class: "sa-page-title", text: "Processes" }), canStart ? startBtn : null]),
    viewSwitch,
    h("div", { class: "sa-proc-tools" }, [...programTools, ...portTools, pauseBtn, count]),
    announce,
    listHost,
  );
  drawPause();
  showTools();

  function showTools() {
    for (const el of programTools) el.hidden = view !== "programs";
    for (const el of portTools) el.hidden = view !== "ports";
  }

  function setView(next) {
    if (next === view) return;
    view = next;
    // replaceState: no history step, and no hashchange that would build the page again
    history.replaceState(null, "", view === "ports" ? "#/processes?view=ports" : "#/processes");
    showTools();
    count.textContent = "";
    // render only a view whose data has arrived; otherwise show its loading state and load it
    // (a load already running is followed by another, see load())
    if (!(view === "ports" ? ports && data : data)) {
      listHost.replaceChildren(state({ kind: "loading", title: view === "ports" ? "Loading ports…" : "Loading processes…" }));
      load();
    } else {
      render();
      load({ quiet: true });
    }
  }

  function drawPause() {
    pauseBtn.setAttribute("aria-pressed", String(paused));
    pauseBtn.replaceChildren(icon(paused ? "play" : "pause"), h("span", { text: paused ? "Resume" : "Pause" }));
  }

  // ---- loading and the refresh ----------------------------------------------------------------
  async function load({ quiet = false, auto = false } = {}) {
    clearTimeout(timer);
    if (loading) {
      // a load is running, maybe for the other view: run another one as soon as it ends
      again = { auto: auto && (again ? again.auto : true) };
      return;
    }
    loading = true;
    const forPorts = view === "ports";
    const had = forPorts ? ports : data;
    if (!quiet && !had) listHost.replaceChildren(state({ kind: "loading", title: forPorts ? "Loading ports…" : "Loading processes…" }));
    try {
      // The Ports view needs the process list as well: a port's program opens its details, and
      // ending it needs the process's start time.
      const [list, portList] = await Promise.all([processesApi.list(auto), forPorts ? processesApi.ports(auto) : null]);
      // Windows doesn't always say whose process it is without administrator rights
      for (const p of list.processes) if (p.user === null) p.user = "Unknown";
      data = list;
      if (forPorts) ports = portList;
    } catch (err) {
      if (destroyed) return;
      if (view !== (forPorts ? "ports" : "programs")) {
        // switched meanwhile: the other view loads for itself
      } else if (!(forPorts ? ports : data)) {
        const retry = h("button", { class: "lg-btn", text: "Try again", attrs: { type: "button" } });
        retry.addEventListener("click", () => load());
        listHost.replaceChildren(h("section", { class: "lg-card" }, [state({ kind: "error", title: forPorts ? "Couldn't load the ports" : "Couldn't load the processes", text: describe(err), actions: [retry] })]));
        count.textContent = "";
      } else if (!auto) {
        toast("Couldn't refresh the list", { type: "bad", description: describe(err) });
      }
    } finally {
      loading = false;
    }
    if (destroyed) return;
    if (view === "ports" ? ports && data : data) {
      render();
      if (sayNext) say();
      if (liveDetails) liveDetails();
    }
    if (again) {
      const next = again;
      again = null;
      load({ quiet: true, auto: next.auto });
      return;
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
    return tree ? asTree(rows) : rows.map((p) => ({ p, depth: 0 }));
  }

  // The sorted rows as a tree: each under its parent, siblings in the sort's order. A process
  // whose parent isn't shown (filtered out, or not listed) starts a tree of its own.
  function asTree(rows) {
    const shownPids = new Set(rows.map((p) => p.pid));
    const kids = new Map();
    const roots = [];
    for (const p of rows) {
      if (p.ppid !== p.pid && shownPids.has(p.ppid)) {
        if (!kids.has(p.ppid)) kids.set(p.ppid, []);
        kids.get(p.ppid).push(p);
      } else roots.push(p);
    }
    const out = [];
    const seen = new Set();
    const walk = (p, depth) => {
      if (seen.has(p.pid)) return;
      seen.add(p.pid);
      out.push({ p, depth });
      for (const c of kids.get(p.pid) || []) walk(c, depth + 1);
    };
    for (const p of roots) walk(p, 0);
    for (const p of rows) walk(p, 0);  // a loop of parents (a PID reused meanwhile): still shown
    return out;
  }

  function render() {
    if (view === "ports") {
      renderPorts();
      return;
    }
    const match = SORTS.find((o) => o.value === sort.key && o.desc === sort.desc);
    sortMenu.value = match ? match.value : sort.key;
    const rows = shown();
    count.textContent = query ? `${data.processes.length} processes, ${rows.length} shown` : `${data.processes.length} processes`;
    summary = rows.length ? `${rows.length} ${rows.length === 1 ? "process" : "processes"} shown` : `No process matches “${search.value.trim()}”.`;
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
      h("tbody", {}, rows.map(({ p, depth }) => row(p, depth))),
    ]);
    listHost.replaceChildren(h("section", { class: "lg-card sa-proc-card" }, [h("div", { class: "lg-table-wrap" }, [table])]));
    if (focused !== null) {
      const again = focused && listHost.querySelector(`[data-focus-key="${CSS.escape(focused)}"]`);
      (again || search).focus({ preventScroll: true });
    }
  }

  function row(p, depth) {
    // In the tree, a nested name says where it is: its level (1 is the top) and its parent.
    const parent = depth ? data.processes.find((q) => q.pid === p.ppid) : null;
    const where = !depth ? "" : `, level ${depth + 1}, under ${parent ? `${nameText(parent.name)}, ` : ""}PID ${p.ppid}`;
    const name = h("button", { class: "sa-proc-name", text: nameText(p.name), attrs: { type: "button", title: nameText(p.name), "data-focus-key": `name-${p.pid}`, "aria-label": `Details of ${nameText(p.name)}, PID ${p.pid}${where}` } });
    name.addEventListener("click", () => details(p, name));
    const cell = h("td", { class: "sa-proc-name-cell" }, [name, h("span", { class: "sa-proc-cmd lg-muted lg-small", text: commandText(p) })]);
    if (depth) {
      cell.style.setProperty("--sa-depth", String(Math.min(depth, MAX_DEPTH)));
      cell.classList.add("sa-proc-nested");
    }
    return h("tr", { class: "sa-proc", attrs: { "data-pid": String(p.pid), "data-mem": String(p.mem), "data-depth": String(depth) } }, [
      cell,
      h("td", { class: "sa-proc-pid", attrs: { "data-label": "PID" }, text: String(p.pid) }),
      h("td", { class: "sa-proc-user", attrs: { "data-label": "User" }, text: p.user }),
      h("td", { class: "sa-proc-cpu", attrs: { "data-label": "CPU" }, text: `${p.cpu_pct.toFixed(1)} %` }),
      h("td", { class: "sa-proc-mem", attrs: { "data-label": "Memory" }, text: bytes(p.mem) }),
      h("td", { class: "sa-proc-act" }, [endButton(p, `end-${p.pid}`)]),
    ]);
  }

  // ---- ports ----------------------------------------------------------------------------------
  function portRows() {
    const listeningOnly = listenBox.checked;
    return ports.ports.filter((r) => (!listeningOnly || r.state === "listen") && (!portQuery || [
      protoText(r), endpoint(r.local, r.local_port), r.remote ? endpoint(r.remote, r.remote_port) : "",
      stateText(r.state), r.name || "", r.user || "", r.pid === null ? "" : String(r.pid),
    ].some((v) => fold(v).includes(portQuery))));
  }

  function renderPorts() {
    const rows = portRows();
    const total = ports.ports.length;
    count.textContent = rows.length === total ? `${total} ports` : `${total} ports, ${rows.length} shown`;
    const filtered = portSearch.value.trim();
    summary = rows.length ? `${rows.length} ${rows.length === 1 ? "port" : "ports"} shown`
      : filtered ? `No port matches “${filtered}”.` : listenBox.checked ? "Nothing is listening on a port." : "No ports are in use.";
    const focused = document.activeElement && listHost.contains(document.activeElement) ? document.activeElement.dataset.focusKey || "" : null;
    const note = ports.complete ? null : h("p", { class: "sa-port-note lg-muted lg-small", text: "Run as root to see which program owns every port." });
    let body;
    if (!rows.length) {
      body = h("section", { class: "lg-card" }, [state({
        kind: "empty",
        iconName: filtered ? "search" : "activity",
        title: filtered ? `No port matches “${filtered}”.` : listenBox.checked ? "Nothing is listening on a port." : "No ports are in use.",
      })]);
    } else {
      const head = h("tr", {}, [
        ["proto", "Protocol"], ["local", "Local address"], ["remote", "Remote"], ["state", "State"], ["prog", "Program"], ["user", "User"],
      ].map(([cls, label]) => h("th", { class: `sa-port-${cls}`, text: label, attrs: { scope: "col" } })).concat(
        h("th", { class: "sa-proc-act", attrs: { scope: "col" } }, [h("span", { class: "lg-sr-only", text: "End" })]),
      ));
      const table = h("table", { class: "lg-table sa-ports" }, [
        h("caption", { class: "lg-sr-only", text: "Ports in use on this computer" }),
        h("thead", {}, [head]),
        h("tbody", {}, rows.map(portRow)),
      ]);
      body = h("section", { class: "lg-card sa-proc-card" }, [h("div", { class: "lg-table-wrap" }, [table])]);
    }
    listHost.replaceChildren(...(note ? [note] : []), body);
    if (focused !== null) {
      const again = focused && listHost.querySelector(`[data-focus-key="${CSS.escape(focused)}"]`);
      (again || portSearch).focus({ preventScroll: true });
    }
  }

  function portRow(r) {
    const key = `${r.proto}${r.family}-${r.local}-${r.local_port}-${r.remote}-${r.remote_port}-${r.pid}`;
    // The program, when it is in the process list (its start time guards the details and End).
    const p = r.pid === null ? null : data.processes.find((q) => q.pid === r.pid);
    let prog;
    if (p) {
      prog = h("button", { class: "sa-proc-name sa-port-prog", text: nameText(r.name || p.name), attrs: { type: "button", title: nameText(r.name || p.name), "data-focus-key": `pname-${key}`, "aria-label": `Details of ${nameText(p.name)}, PID ${p.pid}` } });
      prog.addEventListener("click", () => details(p, prog));
    } else {
      prog = h("span", { class: "sa-port-prog" + (r.name ? "" : " lg-muted"), text: r.name ? `${nameText(r.name)} (PID ${r.pid})` : "Unknown" });
    }
    return h("tr", { class: "sa-port", attrs: { "data-state": r.state } }, [
      h("td", { class: "sa-port-proto", attrs: { "data-label": "Protocol" }, text: protoText(r) }),
      h("td", { class: "sa-port-local", attrs: { "data-label": "Local address" }, text: endpoint(r.local, r.local_port) }),
      h("td", { class: "sa-port-remote", attrs: { "data-label": "Remote" }, text: r.remote ? endpoint(r.remote, r.remote_port) : "–" }),
      h("td", { class: "sa-port-state", attrs: { "data-label": "State" }, text: stateText(r.state) }),
      h("td", { class: "sa-port-prog-cell", attrs: { "data-label": "Program" } }, [prog]),
      h("td", { class: "sa-port-user", attrs: { "data-label": "User" }, text: r.user || "–" }),
      h("td", { class: "sa-proc-act" }, p ? [endButton(p, `pend-${key}`)] : []),
    ]);
  }

  // ---- ending ---------------------------------------------------------------------------------
  function endButton(p, focusKey, label = "End") {
    const theirs = !data.elevated && p.user !== data.me;
    const btn = h("button", { class: "lg-btn sa-proc-end", attrs: { type: "button", "data-focus-key": focusKey, "aria-label": `${label} ${nameText(p.name)}, PID ${p.pid}` } }, [theirs ? icon("lock", "sa-lock") : icon("x"), h("span", { text: label })]);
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
      h("h2", { class: "lg-modal-title", text: `End ${nameText(p.name)}?`, attrs: { id } }),
      h("div", { class: "lg-modal-body sa-modal-body" }, [
        h("p", { class: "sa-modal-text", text: `PID ${p.pid}, run by ${p.user}. ${os === "Windows" ? "End asks its window to close, so it can save first (a program without a window can only be ended by force)" : "End asks it to stop and lets it tidy up"}; Force end stops it at once, and unsaved work in it is lost.` }),
        h("p", { class: "sa-proc-cmd-full lg-small", text: commandText(p) }),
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
        toast(hard ? `${nameText(p.name)} was stopped` : `${nameText(p.name)} was asked to end`, { type: "ok", description: `PID ${p.pid}` });
        load({ quiet: true });
      } catch (err) {
        close(dialog);
        toast(`Couldn't end ${nameText(p.name)}`, { type: "bad", description: describe(err) });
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
      ["Parent", parent ? processLink(parent.pid, parent.name) : p.ppid === 0 ? "None" : `PID ${p.ppid}`],
      ["User", p.user],
      ...(p.path ? [["Program", nameText(p.path)]] : []),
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
        await navigator.clipboard.writeText(commandText(p));
        toast("Command line copied", { type: "ok" });
      } catch {
        toast("The command line couldn't be copied. Select it and copy it instead.", { type: "bad" });
      }
    });
    // A process named in the details (parent, child): a link to its own details, when listed.
    function processLink(pid, rawName) {
      const name = nameText(rawName);
      const q = data.processes.find((x) => x.pid === pid);
      if (!q) return `${name} (PID ${pid})`;
      const link = h("button", { class: "sa-proc-name sa-pinfo-link", attrs: { type: "button", "aria-label": `Details of ${name}, PID ${pid}` } }, [
        h("span", { text: name }), h("span", { class: "lg-muted", text: ` PID ${pid}` }),
      ]);
      link.addEventListener("click", () => {
        close(dialog);
        details(q, trigger);
      });
      return link;
    }
    const factList = h("dl", { class: "sa-props sa-proc-facts" }, facts.flatMap(([k, v]) => [h("dt", { text: k }), h("dd", {}, [v])]));
    // The long lists are not a live region (a screen reader would read them all out): a short
    // status says when they are there.
    const more = h("div", { class: "sa-pinfo" }, [state({ kind: "loading", title: "Reading its files and connections…" })]);
    const loadedNote = h("p", { class: "lg-sr-only", attrs: { role: "status" } });
    // Go to file and End come before the long lists, in the page and in the Tab order.
    const actions = h("div", { class: "lg-modal-actions sa-pinfo-actions" }, [...(goTo ? [goTo] : []), endButton(p, `dend-${p.pid}`)]);
    const dialog = h("dialog", { class: "lg-modal sa-proc-modal sa-proc-details", attrs: { "aria-labelledby": id } }, [
      h("header", { class: "sa-modal-head" }, [
        h("div", { class: "sa-modal-heading" }, [
          h("h2", { class: "lg-modal-title", text: nameText(p.name), attrs: { id } }),
          h("p", { class: "sa-proc-sub", text: `PID ${p.pid} · ${p.user}` }),
        ]),
        closeBtn,
      ]),
      h("div", { class: "lg-modal-body sa-modal-body" }, [
        endedNote,
        h("div", { class: "sa-proc-tiles" }, [cpuTile, memTile]),
        factList,
        ...(outside ? [outside] : []),
        h("div", { class: "sa-proc-cmd-block" }, [
          h("div", { class: "sa-proc-cmd-head" }, [h("p", { class: "lg-label", text: "Command line" }), copyBtn]),
          h("p", { class: "sa-proc-cmd-full lg-small", text: commandText(p) }),
        ]),
        actions,
        loadedNote,
        more,
      ]),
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
    readMore();

    // The parts read for this process alone: started, threads, children, working folder, open
    // files (from /api/processes/info) and connections (its rows of /api/processes/ports).
    async function readMore() {
      let info;
      let conns = null;
      try {
        [info, conns] = await Promise.all([
          processesApi.info(p.pid, p.start),
          processesApi.ports().then((r) => r, () => null),  // the details stand without them
        ]);
      } catch (err) {
        if (dialog.isConnected) {
          more.replaceChildren(state({ kind: "error", title: "Couldn't read its details", text: describe(err) }));
          loadedNote.textContent = "Couldn't read its details.";
        }
        return;
      }
      if (!dialog.isConnected) return;
      const add = (k, v) => factList.append(h("dt", { text: k }), h("dd", {}, [v]));
      if (info.started !== null) add("Started", whenFmt.format(new Date(info.started * 1000)));
      if (info.threads !== null) add("Threads", String(info.threads));
      const section = (title, body) => h("section", { class: "sa-pinfo-part" }, [h("h3", { class: "lg-label sa-pinfo-title", text: title }), ...body]);
      const note = (text) => h("p", { class: "lg-muted lg-small sa-pinfo-note", text });
      const parts = [];
      if (info.children.length) {
        const kid = (c) => h("li", {}, [processLink(c.pid, c.name)]);
        const list = h("ul", { class: "sa-pinfo-list sa-pinfo-kids" }, info.children.slice(0, MAX_KIDS).map(kid));
        const body = [list];
        if (info.children.length > MAX_KIDS) {
          const all = h("button", { class: "lg-btn sa-pinfo-all", text: `Show all ${info.children.length}`, attrs: { type: "button" } });
          all.addEventListener("click", () => {
            const rest = info.children.slice(MAX_KIDS).map(kid);
            list.append(...rest);
            all.remove();
            // the first one just shown takes the focus, so the keyboard carries on from there
            let first = rest[0].querySelector("button");
            if (!first) {
              first = rest[0];
              first.setAttribute("tabindex", "-1");
            }
            first.focus();
          });
          body.push(all);
        }
        parts.push(section(`Children (${info.children.length})`, body));
      }
      let cwdGo = null;
      if (goToFile && info.cwd_files_path) {
        cwdGo = h("button", { class: "lg-btn lg-btn-icon sa-proc-copy", attrs: { type: "button", "aria-label": "Go to the working folder", title: "Go to the folder in Files" } }, [icon("folder")]);
        cwdGo.addEventListener("click", () => {
          close(dialog);
          goToFile(info.cwd_files_path);
        });
      }
      parts.push(section("Working folder", [h("div", { class: "sa-pinfo-cwd" }, [
        h("p", { class: "sa-pinfo-path lg-small", text: info.cwd ? nameText(info.cwd) : "Unknown" }), cwdGo,
      ])]));
      const files = [];
      if (info.files_note) files.push(note(info.files_note));
      else if (!info.files_total) files.push(note("No open files."));
      else {
        files.push(note(`${info.files_total} open file${info.files_total === 1 ? "" : "s"}`));
        files.push(h("ul", { class: "sa-pinfo-list sa-pinfo-files" }, info.files.map((f) => h("li", {}, [
          h("span", { class: "sa-pinfo-fd lg-muted", text: String(f.fd) }), h("span", { class: "sa-pinfo-path", text: nameText(f.path) }),
        ]))));
        if (info.files_total > info.files.length) files.push(note(`The first ${info.files.length} are shown.`));
      }
      parts.push(section("Open files", files));
      const mine = conns ? conns.ports.filter((r) => r.pid === p.pid) : [];
      parts.push(section("Connections", !conns ? [note("The connections couldn't be read.")]
        : !mine.length ? [note(conns.complete ? "No network connections." : "No network connections that SimpleAdmin can see.")]
          : [h("ul", { class: "sa-pinfo-list sa-pinfo-conns" }, mine.map((r) => h("li", {}, [
            h("span", { class: "sa-pinfo-fd lg-muted", text: protoText(r) }),
            h("span", { class: "sa-pinfo-path", text: `${endpoint(r.local, r.local_port)}${r.remote ? ` → ${endpoint(r.remote, r.remote_port)}` : ""} · ${stateText(r.state)}` }),
          ])))]));
      more.replaceChildren(...parts);
      loadedNote.textContent = "Details loaded.";
    }
  }

  // ---- starting -------------------------------------------------------------------------------
  function startCommand(trigger) {
    const id = uid("sa-pstart");
    const input = h("input", { class: "lg-input", attrs: { type: "text", id: `${id}-in`, autocomplete: "off", autocapitalize: "off", spellcheck: "false", placeholder: os === "Windows" ? "for example: ping -n 60 localhost" : "for example: sleep 60", "aria-describedby": `${id}-hint` } });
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
