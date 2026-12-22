// The dashboard: a system card, three stat tiles (CPU, memory, the fullest disk), the hardware
// and temperatures cards (hardware.js) and three live line charts over the last 5 minutes (CPU %,
// memory %, GPU %).
//   mountDashboard(page, {system, stats}) -> {destroy()}
// stats is the shell's stream: {frames, subscribe(fn), error, retry()}; fn gets {type: "frame" |
// "error" | "recovered"}. Data only ever goes in as text (LadaGlass.number and chart labels use
// textContent too). The page carries data-samples (frames drawn so far) for tests and tooling.
import { h, icon, state, bytes, duration } from "./dom.js";
import { machine, pulse } from "./graphics.js";
import { hardwareCard, temperaturesCard } from "./hardware.js";

const pct = (used, total) => (Number.isFinite(used) && Number.isFinite(total) && total > 0 ? (used / total) * 100 : null);
const fmtPct = (v) => `${Math.round(v)}%`;
const HIGH = 90;
// 24-hour clock whatever the locale (HH:MM:SS).
const timeFmt = new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23" });
const fmtTime = (ms) => timeFmt.format(new Date(ms));

function tile(kind, label, accent) {
  const value = h("span", { class: "sa-tile-value", text: "–" });
  const ring = h("div", { class: "lg-ring sa-tile-ring", attrs: { "aria-hidden": "true" } }, [icon(kind)]);
  const sub = h("p", { class: "sa-tile-sub lg-muted lg-small" }, [h("span", { class: "lg-skeleton sa-skel-line" })]);
  const badge = h("span", { class: "lg-severity lg-severity-warn sa-tile-badge", attrs: { hidden: true } }, [icon("alert"), "High"]);
  const root = h("section", { class: `lg-card sa-tile sa-metric sa-tile-${kind}`, attrs: { "data-accent": accent, "aria-label": label } }, [
    ring,
    h("div", { class: "sa-tile-text" }, [
      h("p", { class: "sa-tile-label" }, [label, badge]),
      value,
      sub,
    ]),
  ]);
  let shown = null;
  return {
    root,
    set(v, text) {
      if (v === null) {
        value.replaceChildren("–");
        value.removeAttribute("aria-label");
        value.classList.remove("lg-number");
        shown = null;
        ring.style.setProperty("--lg-value", "0");
        badge.hidden = true;
      } else {
        const rounded = Math.round(v);
        if (rounded !== shown) {
          LadaGlass.number(value, rounded / 100, { format: { style: "percent", maximumFractionDigits: 0 } });
          shown = rounded;
        }
        ring.style.setProperty("--lg-value", String(Math.min(100, Math.max(0, v))));
        badge.hidden = v < HIGH;
        root.classList.toggle("sa-tile-high", v >= HIGH);
      }
      sub.textContent = text;
    },
  };
}

function chartCard(title, note, accent, accent2) {
  const el = h("div", { class: "sa-chart" });
  const body = h("div", { class: "sa-chart-body" }, [h("div", { class: "lg-skeleton sa-skel-chart", attrs: { "aria-hidden": "true" } })]);
  const card = h("section", {
    class: "lg-card sa-chart-card sa-metric",
    attrs: { "data-accent": accent, "data-accent-2": accent2 || null, "aria-labelledby": `sa-h-${title.toLowerCase()}` },
  }, [
    h("header", { class: "sa-chart-head" }, [
      h("h2", { class: "sa-chart-title", text: title, attrs: { id: `sa-h-${title.toLowerCase()}` } }),
      h("span", { class: "lg-muted lg-small", text: note }),
    ]),
    body,
  ]);
  return { card, body, el, chart: null };
}

// The two reachability lines for the system card: an icon plus words, so meaning never rests on colour.
// `reach` comes from /api/system; an older server sends none, and then no line is shown.
const INTERNET = {
  blocked: ["good", "shield-check", "Blocked by your settings"],
  exposed: ["warn", "alert", "Reachable: this computer has a public address"],
  port_forward_only: ["neutral", "info", "Only through a port forward on your router"],
};
function reachLine(tone, iconName, text) {
  return h("dd", {}, [h("span", { class: `sa-reach sa-reach-${tone}` }, [icon(iconName), h("span", { text })])]);
}
function reachabilityRows(reach) {
  if (!reach || typeof reach !== "object") return [];
  const rows = [];
  const lan = reach.lan;
  if (lan && typeof lan.reachable === "boolean") {
    rows.push(h("dt", { text: "Local network" }));
    if (!lan.reachable) rows.push(reachLine("neutral", "lock", "Not reachable from other devices"));
    else if (typeof lan.url === "string" && lan.url) rows.push(reachLine("good", "check-circle", `Reachable at ${lan.url}`));
    else rows.push(reachLine("good", "check-circle", "Reachable on your network"));
  }
  const net = Object.hasOwn(INTERNET, reach.internet) ? INTERNET[reach.internet] : null;
  if (net) rows.push(h("dt", { text: "Internet" }), reachLine(...net));
  return rows;
}

export function mountDashboard(page, { system, stats }) {
  const mountedAt = performance.now();
  page.classList.add("sa-dashboard");
  page.setAttribute("data-samples", "0");

  // ---- header ---------------------------------------------------------------------------------
  const updated = h("span", { class: "sa-live-text", text: "Connecting…" });
  const head = h("header", { class: "sa-page-head" }, [
    h("h1", { class: "sa-page-title", text: "Dashboard" }),
    h("p", { class: "sa-live lg-muted" }, [h("span", { class: "sa-live-dot", attrs: { "aria-hidden": "true" } }), updated]),
  ]);

  // ---- system card ----------------------------------------------------------------------------
  const art = machine();
  const uptime = h("dd", { text: duration(system.uptime_s) });
  const ips = Array.isArray(system.ips) && system.ips.length
    ? h("dd", { class: "sa-ips" }, system.ips.map((ip) => h("span", { class: "lg-tag lg-mono", text: String(ip) })))
    : h("dd", { class: "lg-muted", text: "None found" });
  const reachRows = reachabilityRows(system.reach);
  const osText = [system.os, system.os_version].filter(Boolean).join(" ");
  const systemCard = h("section", { class: "lg-card sa-system", attrs: { "aria-labelledby": "sa-h-system" } }, [
    h("div", { class: "sa-system-art" }, [art]),
    h("div", { class: "sa-system-text" }, [
      h("h2", { class: "sa-system-host", text: system.hostname, attrs: { id: "sa-h-system" } }),
      h("dl", { class: "lg-kv sa-system-kv" }, [
        h("dt", { text: "Hostname" }), h("dd", { class: "lg-mono", text: system.hostname }),
        h("dt", { text: "Operating system" }), h("dd", { text: osText || "Unknown" }),
        h("dt", { text: "Uptime" }), uptime,
        h("dt", { text: "IP addresses" }), ips,
        ...reachRows,
      ]),
    ]),
  ]);

  // ---- tiles and charts -----------------------------------------------------------------------
  const tiles = {
    cpu: tile("cpu", "CPU", "fjord"),
    mem: tile("memory", "Memory", "aurora-violet"),
    disk: tile("disk", "Fullest disk", "birch-gold"),
  };
  const charts = {
    cpu: chartCard("CPU", "% busy, last 5 minutes", "fjord"),
    mem: chartCard("Memory", "% used, last 5 minutes", "aurora-violet"),
    gpu: chartCard("GPU", "% busy, last 5 minutes", "arctic-teal"),
  };
  const tilesGrid = h("div", { class: "sa-tiles" }, [tiles.cpu.root, tiles.mem.root, tiles.disk.root]);
  const chartsGrid = h("div", { class: "sa-charts" }, [charts.cpu.card, charts.mem.card, charts.gpu.card]);
  const chartsHost = h("div", { class: "sa-charts-host" }, [chartsGrid]);
  const hardware = hardwareCard();
  const temps = temperaturesCard(system);
  const hwRow = h("div", { class: "sa-hw-row" }, [hardware.root, temps.root]);
  page.append(head, h("div", { class: "sa-top" }, [systemCard, tilesGrid]), hwRow, chartsHost);

  // ---- drawing --------------------------------------------------------------------------------
  function ensureChart(c, opts) {
    if (c.chart) return;
    c.body.replaceChildren(c.el);
    c.chart = LadaGlass.chart.line(c.el, opts);
  }

  // The GPU card holds an empty state until a frame carries a reading (null = can't be read).
  function setGpuEmpty(c, empty) {
    if (empty && !c.emptyState) {
      if (c.chart) c.chart.destroy();
      c.chart = null;
      c.emptyState = state({
        kind: "empty", iconName: "gpu", title: "GPU usage isn't available on this machine",
        text: "There is no graphics processor SimpleAdmin can read, or reading it needs administrator rights.",
      });
      c.body.replaceChildren(c.emptyState);
    } else if (!empty && c.emptyState) {
      c.emptyState = null;
    }
  }

  function draw() {
    const frames = stats.frames;
    page.setAttribute("data-samples", String(frames.length));
    if (!frames.length) return;
    const last = frames[frames.length - 1];
    const t = (f) => (Number(f.ts) || 0) * 1000;

    // tiles
    const cpuNow = Number.isFinite(last.cpu_pct) ? last.cpu_pct : null;
    const cpuVals = frames.map((f) => f.cpu_pct).filter(Number.isFinite);
    const avg = cpuVals.length ? cpuVals.reduce((a, b) => a + b, 0) / cpuVals.length : null;
    const span = Math.max(0, (Number(last.ts) || 0) - (Number(frames[0].ts) || 0));
    const over = span < 90 ? `${Math.max(2, Math.round(span / 2) * 2)} seconds` : `${Math.round(span / 60)} minutes`;
    tiles.cpu.set(cpuNow, avg === null || frames.length < 2 ? "Average appears after a few seconds" : `Average ${fmtPct(avg)} over the last ${over}`);
    const mem = last.mem || {};
    tiles.mem.set(pct(mem.used, mem.total), `${bytes(mem.used)} of ${bytes(mem.total)}`);
    const disks = Array.isArray(last.disks) ? last.disks : [];
    let fullest = null;
    for (const d of disks) {
      const p = pct(d.used, d.total);
      if (p !== null && (!fullest || p > fullest.p)) fullest = { d, p };
    }
    temps.update(last.sensors);
    tiles.disk.set(fullest ? fullest.p : null, fullest ? `${bytes(fullest.d.used)} of ${bytes(fullest.d.total)} on ${fullest.d.mount}` : "No disks found");

    // charts
    const y = { format: fmtPct, min: 0, max: 100 };  // every graph is a percentage: a fixed 0–100 axis
    const x = { type: "time", format: fmtTime };
    ensureChart(charts.cpu, { label: "CPU busy, percent", area: true, x, y, series: [] });
    ensureChart(charts.mem, { label: "Memory used, percent", area: true, x, y, series: [] });
    charts.cpu.chart.update({ series: [{ name: "CPU", points: frames.map((f) => [t(f), f.cpu_pct]) }] });
    charts.mem.chart.update({ series: [{ name: "Memory", points: frames.map((f) => [t(f), pct(f.mem && f.mem.used, f.mem && f.mem.total)]) }] });

    // A frame that couldn't read the GPU (null) is a gap in the line, not a zero.
    const gpu = (f) => (Number.isFinite(f.gpu_pct) ? f.gpu_pct : null);
    const anyGpu = frames.some((f) => gpu(f) !== null);
    setGpuEmpty(charts.gpu, !anyGpu);
    if (anyGpu) {
      ensureChart(charts.gpu, { label: "GPU busy, percent", area: true, x, y, series: [] });
      charts.gpu.chart.update({ series: [{ name: "GPU", points: frames.map((f) => [t(f), gpu(f)]) }] });
    }

    uptime.textContent = duration(system.uptime_s + (performance.now() - mountedAt) / 1000);
    updated.textContent = `Live, updated ${fmtTime(t(last))}`;
  }

  function showError() {
    const retry = h("button", { class: "lg-btn", text: "Try again", attrs: { type: "button" } });
    retry.addEventListener("click", () => {
      chartsHost.replaceChildren(chartsGrid);
      updated.textContent = "Connecting…";
      stats.retry();
    });
    updated.textContent = "Not updating";
    chartsHost.replaceChildren(h("section", { class: "lg-card sa-charts-error" }, [
      state({
        kind: "error",
        title: "Live stats stopped",
        text: "The connection to SimpleAdmin dropped, but it's still running. Try again to reconnect.",
        actions: [retry],
      }),
    ]));
  }

  const unsubscribe = stats.subscribe((event) => {
    if (event.type === "frame") {
      draw();
      pulse(art);
    } else if (event.type === "error") {
      showError();
    } else if (event.type === "recovered") {
      chartsHost.replaceChildren(chartsGrid);
    }
  });
  if (stats.error) showError();
  else draw();

  return {
    destroy() {
      unsubscribe();
      hardware.destroy();
      for (const c of Object.values(charts)) if (c.chart) c.chart.destroy();
    },
  };
}
