// The dashboard's hardware cards (docs/api.md, "Hardware").
//   temperaturesCard(system) -> {root, update(sensors)}: the most worrying reading with its label
//     and a status (Normal / High / Critical as a word and an icon, never colour alone), and every
//     reading and fan behind "All readings". `sensors` is the stats frame's field; null hides the
//     card, and on macOS shows a one-line note in its place.
//   hardwareCard() -> {root, destroy()}: CPU, memory, machine and the disks with type, size, mounts
//     and SMART health, from GET /api/hardware, with a Refresh button that bypasses the cache.
// Every value from the server goes in as text.
import { request } from "./api.js";
import { h, icon, state, bytes, isNotSupported, notSupported } from "./dom.js";

// 24-hour clock whatever the locale.
const timeFmt = new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
const num = (v) => (Number.isFinite(v) ? v : null);
const str = (v) => (typeof v === "string" && v ? v : null);
const celsius = (c) => `${Math.round(c)} °C`;

// "critical" | "high" | "normal" for one reading against its own limits.
function heat(t) {
  const c = num(t.c);
  if (c === null) return "normal";
  if (num(t.crit) !== null && c >= t.crit) return "critical";
  if (num(t.high) !== null && c >= t.high) return "high";
  return "normal";
}
const HEAT = {
  critical: ["lg-severity-critical", "alert", "Critical"],
  high: ["lg-severity-warn", "alert", "High"],
  normal: ["lg-severity-ok", "check-circle", "Normal"],
};
const RANK = { critical: 2, high: 1, normal: 0 };
function heatBadge(level) {
  const [cls, iconName, text] = HEAT[level];
  return h("span", { class: `lg-severity ${cls} sa-heat` }, [icon(iconName), text]);
}

function limitsText(t) {
  const parts = [];
  if (num(t.high) !== null) parts.push(`high at ${celsius(t.high)}`);
  if (num(t.crit) !== null) parts.push(`critical at ${celsius(t.crit)}`);
  return parts.join(", ");
}

export function temperaturesCard(system) {
  const isMac = Boolean(system && system.os === "macOS");
  const value = h("span", { class: "sa-temp-value", text: "–" });
  const label = h("p", { class: "sa-temp-label lg-muted lg-small" });
  const badgeHost = h("span", { class: "sa-temp-badge" });
  const summary = h("summary", { text: "All readings" });
  const list = h("ul", { class: "sa-temp-list" });
  const more = h("details", { class: "sa-temp-more" }, [summary, list]);
  const card = h("section", { class: "lg-card sa-temps", attrs: { "aria-labelledby": "sa-h-temps", hidden: true } }, [
    h("header", { class: "sa-chart-head" }, [
      h("h2", { class: "sa-chart-title", text: "Temperatures", attrs: { id: "sa-h-temps" } }),
      h("span", { class: "lg-muted lg-small", text: "Updated every 10 seconds" }),
    ]),
    h("div", { class: "sa-temp-now" }, [value, badgeHost]),
    label,
    more,
  ]);
  const note = h("p", { class: "sa-temp-note lg-muted lg-small", attrs: { hidden: true } }, [
    icon("info"),
    h("span", { text: "Temperatures and fans can't be read on macOS without administrator tools." }),
  ]);
  const root = h("div", { class: "sa-temps-host", attrs: { hidden: true } }, [card, note]);

  let shownLevel = null;
  function update(sensors) {
    const ok = sensors && typeof sensors === "object";
    const temps = ok && Array.isArray(sensors.temps) ? sensors.temps.filter((t) => t && num(t.c) !== null) : [];
    const fans = ok && Array.isArray(sensors.fans) ? sensors.fans.filter((f) => f && num(f.rpm) !== null) : [];
    if (!temps.length && !fans.length) {
      card.hidden = true;
      note.hidden = !isMac;
      root.hidden = !isMac;
      return;
    }
    card.hidden = false;
    note.hidden = true;
    root.hidden = false;
    if (temps.length) {
      // the most worrying reading: critical before high before the hottest normal one
      const worse = (a, b) => RANK[heat(b)] > RANK[heat(a)] || (RANK[heat(b)] === RANK[heat(a)] && b.c > a.c);
      const top = temps.reduce((a, b) => (worse(a, b) ? b : a));
      const level = heat(top);
      value.textContent = celsius(top.c);
      label.textContent = `${level === "normal" ? "Hottest: " : ""}${str(top.label) || "Sensor"}`;
      if (level !== shownLevel) {
        badgeHost.replaceChildren(heatBadge(level));
        shownLevel = level;
      }
    } else {
      value.textContent = "–";
      label.textContent = "No temperature sensors, only fans";
      badgeHost.replaceChildren();
      shownLevel = null;
    }
    const parts = [];
    if (temps.length) parts.push(`${temps.length} ${temps.length === 1 ? "temperature" : "temperatures"}`);
    if (fans.length) parts.push(`${fans.length} ${fans.length === 1 ? "fan" : "fans"}`);
    summary.textContent = `All readings (${parts.join(", ")})`;
    const rows = temps.map((t) => {
      const limits = limitsText(t);
      return h("li", { class: "sa-temp-row" }, [
        h("span", { class: "sa-temp-row-label" }, [
          h("span", { text: str(t.label) || "Sensor" }),
          limits ? h("span", { class: "lg-muted lg-small", text: limits }) : null,
        ]),
        h("span", { class: "sa-temp-row-value", text: celsius(t.c) }),
        heatBadge(heat(t)),
      ]);
    });
    for (const f of fans) {
      rows.push(h("li", { class: "sa-temp-row" }, [
        h("span", { class: "sa-temp-row-label" }, [
          h("span", { text: str(f.label) || "Fan" }),
          h("span", { class: "lg-muted lg-small", text: "Fan" }),
        ]),
        h("span", { class: "sa-temp-row-value", text: `${Math.round(f.rpm)} rpm` }),
        h("span", { class: "lg-severity lg-severity-info sa-heat", text: f.rpm > 0 ? "Spinning" : "Stopped" }),
      ]));
    }
    list.replaceChildren(...rows);
  }
  return { root, update };
}

// ---- hardware ---------------------------------------------------------------------------------

const TYPE = { ssd: "SSD", hdd: "Hard disk", nvme: "NVMe SSD" };

function health(smart, noteText) {
  if (smart && smart.health === "passed") {
    return h("span", { class: "lg-severity lg-severity-ok" }, [icon("check-circle"), "Healthy"]);
  }
  if (smart && smart.health === "failed") {
    return h("span", { class: "lg-severity lg-severity-critical" }, [icon("alert"), "Failing: back it up now"]);
  }
  return h("span", { class: "lg-muted lg-small sa-disk-note", text: str(noteText) || "Health unknown" });
}

function diskRow(d) {
  const facts = [TYPE[d.type] || "Unknown type"];
  if (num(d.size) !== null) facts.push(bytes(d.size));
  if (d.removable === true) facts.push("Removable");
  const smart = d.smart && typeof d.smart === "object" ? d.smart : null;
  const extra = [];
  if (smart && num(smart.temperature_c) !== null) extra.push(`${Math.round(smart.temperature_c)} °C`);
  if (smart && num(smart.power_on_hours) !== null) extra.push(`${smart.power_on_hours.toLocaleString()} hours powered on`);
  const mounts = Array.isArray(d.mounts) ? d.mounts.filter(str) : [];
  return h("li", { class: "sa-disk" }, [
    h("div", { class: "sa-disk-head" }, [
      icon("disk"),
      h("strong", { class: "sa-disk-name", text: str(d.model) || str(d.name) || "Disk" }),
      str(d.model) && str(d.name) ? h("span", { class: "lg-muted lg-small lg-mono", text: d.name }) : null,
    ]),
    h("p", { class: "sa-disk-facts lg-small", text: facts.join(" · ") }),
    h("div", { class: "sa-disk-mounts", attrs: { role: "group", "aria-label": "Mounted at" } }, mounts.length
      ? mounts.map((m) => h("span", { class: "lg-tag lg-mono", text: m }))
      : [h("span", { class: "lg-muted lg-small", text: "Not mounted" })]),
    h("div", { class: "sa-disk-health" }, [
      health(smart, d.smart_note),
      extra.length ? h("span", { class: "lg-muted lg-small", text: extra.join(" · ") }) : null,
    ]),
  ]);
}

function cpuText(cpu) {
  if (!cpu || typeof cpu !== "object") return "Unknown";
  const counts = [];
  if (num(cpu.cores) !== null) counts.push(`${cpu.cores} ${cpu.cores === 1 ? "core" : "cores"}`);
  if (num(cpu.threads) !== null && cpu.threads !== cpu.cores) counts.push(`${cpu.threads} threads`);
  return [str(cpu.model), counts.join(", ")].filter(Boolean).join(" · ") || "Unknown";
}

export function hardwareCard() {
  const readAt = h("span", { class: "lg-muted lg-small" });
  const refresh = h("button", {
    class: "lg-btn lg-btn-ghost sa-hw-refresh",
    attrs: { type: "button", "aria-label": "Refresh hardware information" },
  }, [icon("refresh"), "Refresh"]);
  const body = h("div", { class: "sa-hw-body" });
  const root = h("section", { class: "lg-card sa-hw", attrs: { "aria-labelledby": "sa-h-hw", "aria-busy": "false" } }, [
    h("header", { class: "sa-chart-head" }, [
      h("h2", { class: "sa-chart-title", text: "Hardware", attrs: { id: "sa-h-hw" } }),
      h("span", { class: "sa-hw-tools" }, [readAt, refresh]),
    ]),
    body,
  ]);
  let gone = false;
  let loading = false;

  function render(data) {
    const m = data.machine && typeof data.machine === "object" ? data.machine : {};
    const machine = [str(m.vendor), str(m.model)].filter(Boolean).join(" ");
    const disks = Array.isArray(data.disks) ? data.disks.filter((d) => d && typeof d === "object") : [];
    body.replaceChildren(
      h("dl", { class: "lg-kv sa-hw-kv" }, [
        h("dt", { text: "Processor" }), h("dd", { text: cpuText(data.cpu) }),
        h("dt", { text: "Memory" }), h("dd", { text: num(data.memory_total) !== null ? bytes(data.memory_total) : "Unknown" }),
        h("dt", { text: "Machine" }), h("dd", { text: machine || "Unknown" }),
      ]),
      h("h3", { class: "sa-hw-sub", text: "Disks" }),
      disks.length
        ? h("ul", { class: "sa-disks" }, disks.map(diskRow))
        : state({ kind: "empty", iconName: "disk", title: "No disks found", text: "SimpleAdmin couldn't find a physical disk on this machine." }),
    );
    const at = num(data.read_at);
    readAt.textContent = at === null ? "" : `Read at ${timeFmt.format(new Date(at * 1000))}`;
  }

  async function load(fresh) {
    if (loading) return;
    loading = true;
    // aria-disabled, not disabled: a disabled button would drop the keyboard focus; presses
    // meanwhile are ignored (loading).
    refresh.setAttribute("aria-disabled", "true");
    refresh.setAttribute("aria-busy", "true");
    root.setAttribute("aria-busy", "true");
    body.replaceChildren(state({ kind: "loading", title: fresh ? "Reading the hardware again…" : "Reading the hardware…" }));
    try {
      const data = await request("GET", fresh ? "/api/hardware?refresh=1" : "/api/hardware");
      if (!gone) render(data && typeof data === "object" ? data : {});
    } catch (err) {
      if (gone) return;
      if (isNotSupported(err)) {
        refresh.remove();
        body.replaceChildren(notSupported(err));
        return;
      }
      const retry = h("button", { class: "lg-btn", text: "Try again", attrs: { type: "button" } });
      retry.addEventListener("click", () => load(true));
      readAt.textContent = "";
      body.replaceChildren(state({ kind: "error", title: "Couldn't read the hardware", text: err.message, actions: [retry] }));
    } finally {
      loading = false;
      if (!gone) {
        refresh.removeAttribute("aria-disabled");
        refresh.removeAttribute("aria-busy");
        root.setAttribute("aria-busy", "false");
      }
    }
  }
  refresh.addEventListener("click", () => load(true));
  load(false);
  return { root, destroy() { gone = true; } };
}
