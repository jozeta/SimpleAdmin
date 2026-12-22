// The Logs overview (docs/superpowers/specs/2026-12-21-logs-design.md, step 2a): every match in
// the search's range counted on the server (/api/logs/summary), as a total, counts by level, the
// top sources and a timeline of stacked columns by level. A column zooms the search in to its
// stretch of time; a source filters the search to it.
//   mountOverview({fmt, onZoom, onSource}) -> {el, show(summary), loading(), fail(text), hide()}
// fmt(t, withDate) formats a time (the page's local time or UTC); every text is set as text.
import { h, printable, s } from "./dom.js";

const ORDER = ["critical", "error", "warning", "info", "debug"];  // bottom of a column first
const WORD = { critical: "Critical", error: "Error", warning: "Warning", info: "Info", debug: "Debug" };
const PLOT_H = 96;   // px: the columns' height at the busiest bucket
const AXIS_H = 18;   // px: room for the time labels under the baseline
const GAP = 2;       // px: surface gap between the segments of a column
const MAX_BAR = 24;  // px: columns never get wider than this

const nf = new Intl.NumberFormat();
let patterns = 0;
const total = (counts) => ORDER.reduce((n, lv) => n + (counts[lv] || 0), 0);

// A rectangle with the top corners rounded by r (the data end), square at the bottom.
function topRounded(x, y, w, hgt, r) {
  const rr = Math.min(r, w / 2, hgt);
  return `M${x},${y + hgt}V${y + rr}Q${x},${y} ${x + rr},${y}H${x + w - rr}Q${x + w},${y} ${x + w},${y + rr}V${y + hgt}Z`;
}

export function mountOverview({ fmt, onZoom, onSource }) {
  const head = h("p", { class: "sa-log-ov-head" });
  const note = h("p", { class: "sa-log-ov-note lg-small lg-muted", attrs: { hidden: true } });
  const levelList = h("ul", { class: "sa-log-ov-levels", attrs: { "aria-label": "Matches by level" } });
  const sourceList = h("ul", { class: "sa-log-ov-sources", attrs: { "aria-label": "Top sources (filters the search)" } });
  const tip = h("div", { class: "sa-log-tip", attrs: { role: "status", hidden: true } });
  const plot = h("div", { class: "sa-log-plot" });
  const chart = h("div", {
    class: "sa-log-chart",
    attrs: { role: "group", tabindex: "0", "aria-label": "Entries over time. Arrow keys move between columns, Enter zooms in." },
  }, [plot, tip]);
  const tableHost = h("div");
  const table = h("details", { class: "sa-log-ov-tablebox" }, [h("summary", { class: "lg-small", text: "Show as a table" }), tableHost]);
  const body = h("div", { class: "sa-log-ov-body" }, [
    chart,
    h("div", { class: "sa-log-ov-side" }, [
      h("div", {}, [h("p", { class: "lg-label sa-log-ov-sub", text: "Levels" }), levelList]),
      h("div", {}, [h("p", { class: "lg-label sa-log-ov-sub", text: "Top sources" }), sourceList]),
    ]),
  ]);
  const el = h("section", { class: "lg-card sa-log-overview", attrs: { "aria-label": "Overview", hidden: true } }, [head, note, body, table]);

  const hatch = `sa-log-hatch-${++patterns}`;
  let data = null;
  let shown = false;    // there is something to show (counts, counting or an error)
  let held = false;     // kept hidden (the surrounding entries are showing)
  const place = () => { el.hidden = held || !shown; };
  let cols = [];        // the buckets with entries, in time order
  let active = -1;      // the column the keyboard is on
  const onResize = () => { if (data) drawChart(); };
  window.addEventListener("resize", onResize);

  function zoom(b) {
    onZoom(b.t, b.t + data.bucket_s);
  }

  function showTip(i) {
    const b = cols[i];
    if (!b) {
      tip.hidden = true;
      return;
    }
    const lines = [h("p", { class: "sa-log-tip-when", text: `${fmt(b.t, data.bucket_s >= 3600)} – ${fmt(b.t + data.bucket_s, data.bucket_s >= 3600)}` })];
    for (const lv of [...ORDER].reverse()) {
      if (!b.counts[lv]) continue;
      lines.push(h("p", { class: "sa-log-tip-row" }, [
        h("span", { class: `sa-log-key-line sa-lv-${lv}`, attrs: { "aria-hidden": "true" } }),
        h("strong", { text: nf.format(b.counts[lv]) }),
        h("span", { text: ` ${WORD[lv]}` }),
      ]));
    }
    tip.replaceChildren(...lines);
    tip.hidden = false;
    // Over its column, kept inside the chart.
    const col = plot.querySelectorAll(".sa-log-col")[i];
    const box = chart.getBoundingClientRect();
    const at = col ? col.getBoundingClientRect() : box;
    const left = Math.max(0, Math.min(at.left - box.left + at.width / 2 - tip.offsetWidth / 2, box.width - tip.offsetWidth));
    tip.style.left = `${left}px`;
    for (const [k, c] of plot.querySelectorAll(".sa-log-col").entries()) c.classList.toggle("sa-log-col-on", k === i);
  }

  function drawChart() {
    const width = Math.max(240, plot.clientWidth || 600);
    const n = data.buckets.length;
    const slot = width / n;
    const bar = Math.max(2, Math.min(MAX_BAR, slot * 0.7));
    const peak = Math.max(1, ...data.buckets.map((b) => total(b.counts)));
    const svg = s("svg", { attrs: { width: String(width), height: String(PLOT_H + AXIS_H), "aria-hidden": "true", class: "sa-log-svg" } });
    svg.append(
      s("line", { class: "sa-log-grid", attrs: { x1: "0", x2: String(width), y1: "0.5", y2: "0.5" } }),
      s("line", { class: "sa-log-base", attrs: { x1: "0", x2: String(width), y1: String(PLOT_H + 0.5), y2: String(PLOT_H + 0.5) } }),
    );
    // A count cut short covers only the newest part: the older stretch is marked "Not counted"
    // (45° lines), so its empty columns don't read as a quiet time.
    const first = data.buckets[0].t;
    const xOf = (t) => Math.max(0, Math.min(width, ((t - first) / data.bucket_s) * slot));
    if (data.partial && typeof data.reached === "number" && data.reached > data.since) {
      const end = xOf(data.reached);
      svg.append(
        s("defs", {}, [s("pattern", { attrs: { id: hatch, width: "6", height: "6", patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" } }, [
          s("line", { class: "sa-log-hatch", attrs: { x1: "0", y1: "0", x2: "0", y2: "6" } }),
        ])]),
        s("rect", { class: "sa-log-uncounted", attrs: { x: "0", y: "1", width: String(end), height: String(PLOT_H - 1), fill: `url(#${hatch})` } }),
      );
      if (end > 90) {
        svg.append(s("text", { class: "sa-log-uncounted-text", text: "Not counted", attrs: { x: String(end / 2), y: String(PLOT_H / 2 + 4), "text-anchor": "middle" } }));
      }
    }
    cols = data.buckets.filter((b) => total(b.counts) > 0);
    for (const [k, b] of cols.entries()) {
      const i = data.buckets.indexOf(b);
      const x = i * slot + (slot - bar) / 2;
      const g = s("g", { class: "sa-log-col" });
      // The hit area: the whole slot, top to bottom, bigger than the column.
      g.append(s("rect", { class: "sa-log-hit", attrs: { x: String(i * slot), y: "0", width: String(slot), height: String(PLOT_H) } }));
      const present = ORDER.filter((lv) => b.counts[lv]);
      let y = PLOT_H;
      for (const [j, lv] of present.entries()) {
        const full = (b.counts[lv] / peak) * PLOT_H;
        const hgt = Math.max(1, full - (j > 0 ? GAP : 0));
        y -= hgt + (j > 0 ? GAP : 0);
        const top = j === present.length - 1;
        g.append(s("path", { class: `sa-log-seg sa-lv-${lv}`, attrs: { d: topRounded(x, y, bar, hgt, top ? 4 : 0) } }));
      }
      g.addEventListener("pointerenter", () => { active = k; showTip(k); });
      g.addEventListener("click", () => zoom(b));
      svg.append(g);
    }
    const withDate = data.until - data.since > 86400;
    const label = (x, t, anchor) => s("text", { class: "sa-log-axis", text: fmt(t, withDate), attrs: { x: String(x), y: String(PLOT_H + AXIS_H - 4), "text-anchor": anchor } });
    svg.append(label(0, data.since, "start"), label(width, data.until, "end"));
    svg.append(s("text", { class: "sa-log-axis", text: nf.format(peak), attrs: { x: "2", y: "12" } }));
    plot.replaceChildren(svg);
    if (active >= cols.length) active = cols.length - 1;
  }

  function drawTable() {
    const shown = ORDER.filter((lv) => data.levels[lv]);
    const head = h("tr", {}, [h("th", { text: "From", attrs: { scope: "col" } }), ...shown.map((lv) => h("th", { text: WORD[lv], attrs: { scope: "col" } })), h("th", { text: "All", attrs: { scope: "col" } })]);
    const rows = cols.map((b) => h("tr", {}, [
      h("th", { text: fmt(b.t, data.until - data.since > 86400), attrs: { scope: "row" } }),
      ...shown.map((lv) => h("td", { text: nf.format(b.counts[lv] || 0) })),
      h("td", { text: nf.format(total(b.counts)) }),
    ]));
    tableHost.replaceChildren(h("table", { class: "lg-table sa-log-ov-table" }, [h("thead", {}, [head]), h("tbody", {}, rows)]));
  }

  function draw() {
    head.replaceChildren(
      h("strong", { text: `${nf.format(data.total)} ${data.total === 1 ? "entry matches" : "entries match"}` }),
      h("span", { class: "lg-muted", text: ` from ${fmt(data.since, true)} to ${fmt(data.until, true)}` }),
    );
    const cut = data.partial_reason === "stopped"
      ? "Counting was stopped by a newer count. Search again to count."
      : data.partial && data.reached !== null && data.reached !== undefined
      ? (data.partial_reason === "count"
        ? `Counted the newest ${nf.format(data.total)}, back to ${fmt(data.reached, data.until - data.since > 86400)}: there are more. Leave out Info and Debug, or narrow the search, to count the whole range.`
        : `Counted back to ${fmt(data.reached, data.until - data.since > 86400)} in about 20 seconds: older entries aren't in these numbers.`)
      : data.partial ? "Counting stopped after about 20 seconds: older entries aren't in these numbers." : "";
    const untimed = data.untimed
      ? `${nf.format(data.untimed)} ${data.untimed === 1 ? "line without a time isn't" : "lines without a time aren't"} on the timeline.`
      : "";
    note.textContent = [cut, untimed].filter(Boolean).join(" ");
    note.hidden = !note.textContent;
    levelList.replaceChildren(...ORDER.filter((lv) => data.levels[lv]).map((lv) => h("li", { class: "sa-log-ov-level" }, [
      h("span", { class: `sa-log-key-line sa-lv-${lv}`, attrs: { "aria-hidden": "true" } }),
      h("span", { class: "sa-log-ov-word", text: WORD[lv] }),
      h("strong", { class: "sa-log-ov-n", text: nf.format(data.levels[lv]) }),
    ])));
    sourceList.replaceChildren(...data.sources.map((src) => {
      const btn = h("button", { class: "lg-btn lg-btn-ghost sa-log-ov-source", attrs: { type: "button", title: `Search only ${printable(src.name, { oneLine: true }) || "(no name)"}` } }, [
        h("span", { class: "sa-log-ov-word", text: printable(src.name, { oneLine: true }) || "(no name)" }),
        h("span", { class: "sa-log-ov-n lg-muted", text: ` ${nf.format(src.n)}` }),
      ]);
      btn.disabled = !src.name;
      btn.addEventListener("click", () => onSource(src.name));
      return h("li", {}, [btn]);
    }));
    body.hidden = data.total === 0;
    table.hidden = data.total === 0;
    tip.hidden = true;
    active = -1;
    if (data.total) {
      drawChart();
      drawTable();
    }
  }

  chart.addEventListener("pointerleave", () => { tip.hidden = true; });
  chart.addEventListener("blur", () => { tip.hidden = true; });
  chart.addEventListener("keydown", (event) => {
    if (!cols.length) return;
    const moves = { ArrowLeft: active - 1, ArrowRight: active + 1, Home: 0, End: cols.length - 1 };
    if (event.key in moves) {
      event.preventDefault();
      active = Math.max(0, Math.min(cols.length - 1, active < 0 && event.key === "ArrowLeft" ? cols.length - 1 : moves[event.key]));
      showTip(active);
    } else if ((event.key === "Enter" || event.key === " ") && active >= 0) {
      event.preventDefault();
      zoom(cols[active]);
    } else if (event.key === "Escape") {
      tip.hidden = true;
    }
  });

  return {
    el,
    show(summary) {
      data = summary;
      shown = true;
      place();
      el.removeAttribute("aria-busy");
      draw();
    },
    loading() {
      shown = true;
      place();
      el.setAttribute("aria-busy", "true");
      head.replaceChildren(h("span", { class: "lg-muted", text: "Counting…" }));
      note.hidden = true;
    },
    fail(text) {
      data = null;
      shown = true;
      place();
      el.removeAttribute("aria-busy");
      head.replaceChildren(h("span", { class: "lg-muted", text: `The counts couldn't be read: ${text}` }));
      note.hidden = true;
      body.hidden = true;
      table.hidden = true;
    },
    redraw() { if (data) draw(); },
    // Kept hidden while the surrounding entries show (a late answer included), and back after.
    hide() { held = true; place(); },
    reveal() { held = false; place(); },
    destroy() { window.removeEventListener("resize", onResize); },
  };
}
