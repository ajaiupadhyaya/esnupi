/* BASIS No. 012 — interactive build-out model. Draws from DCModel (model.js). */
(function () {
  const M = window.DCModel;
  const $ = (id) => document.getElementById(id);
  const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  const NS = "http://www.w3.org/2000/svg";
  const n0 = (v) => Math.round(v).toLocaleString("en-US");
  const n1 = (v) => v.toFixed(1);
  const pct = (v, d) => (v * 100).toFixed(d == null ? 1 : d) + "%";
  const usd = (b) => (b >= 1000 ? "$" + (b / 1000).toFixed(2) + "T" : "$" + n0(b) + "B");
  const NAMES = { money: "Money", power: "Power", chips: "Chips" };

  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function txt(parent, x, y, s, cls, anchor) {
    const t = el("text", { x, y, class: cls || "tick", "text-anchor": anchor || "start" }, parent);
    t.textContent = s;
    return t;
  }
  function svgFor(container, w, h, label) {
    const old = container.querySelector("svg"); if (old) old.remove();
    const s = el("svg", { viewBox: `0 0 ${w} ${h}`, role: "img", "aria-label": label });
    container.appendChild(s);
    return s;
  }
  function niceMax(v) {
    if (v <= 0) return 1;
    const p = Math.pow(10, Math.floor(Math.log10(v)));
    for (const m of [1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10]) if (m * p >= v) return m * p;
    return 10 * p;
  }
  function ticks(min, max, n) {
    const span = max - min, raw = span / n, p = Math.pow(10, Math.floor(Math.log10(raw)));
    let step = p; for (const m of [1, 2, 2.5, 5, 10]) { if (m * p >= raw) { step = m * p; break; } }
    const out = []; for (let v = Math.ceil(min / step) * step; v <= max + 1e-9; v += step) out.push(+v.toFixed(6));
    return out;
  }
  function tipFor(container) {
    let t = container.querySelector(".tip");
    if (!t) { t = document.createElement("div"); t.className = "tip"; t.setAttribute("aria-hidden", "true"); container.appendChild(t); }
    return t;
  }
  function showTip(container, html, x, y) {
    const t = tipFor(container); t.innerHTML = html; t.style.opacity = 1;
    const cw = container.clientWidth, tw = t.offsetWidth;
    t.style.left = Math.min(Math.max(0, x - tw / 2), cw - tw) + "px";
    t.style.top = Math.max(0, y - t.offsetHeight - 12) + "px";
  }
  function hideTip(container) { const t = container.querySelector(".tip"); if (t) t.style.opacity = 0; }
  function toPx(container, svg, x, y) {
    const r = svg.getBoundingClientRect(), vb = svg.viewBox.baseVal, cr = container.getBoundingClientRect();
    return [x * (r.width / vb.width) + r.left - cr.left, y * (r.height / vb.height) + r.top - cr.top];
  }
  function grid(svg, L, R, W, y, tk, fmt) {
    const g = el("g", { class: "grid" }, svg);
    tk.forEach((t) => { el("line", { x1: L, x2: W - R, y1: y(t), y2: y(t) }, g); txt(svg, L - 8, y(t) + 4, fmt ? fmt(t) : n0(t), "tick", "end"); });
  }

  /* ---------------- Static parts ---------------- */
  const FMT = {
    capexScale: (v) => v.toFixed(2) + "×",
    costScale: (v) => v.toFixed(2) + "×",
    powerScale: (v) => v.toFixed(2) + "×",
    chipScale: (v) => v.toFixed(2) + "×",
    pue: (v) => v.toFixed(2),
    load: (v) => pct(v, 0),
    wue: (v) => v.toFixed(2) + " L/kWh",
    gridWater: (v) => v.toFixed(1) + " L/kWh",
  };
  const knobBox = $("knobs");
  for (const key in M.KNOBS) {
    const k = M.KNOBS[key];
    const d = document.createElement("div"); d.className = "knob";
    d.innerHTML = `<label for="k-${key}">${k.label}</label><output id="o-${key}" for="k-${key}"></output>` +
      `<input type="range" id="k-${key}" min="${k.min}" max="${k.max}" step="${k.step}" value="${k.def}">`;
    knobBox.appendChild(d);
  }
  const seg = $("seg");
  ["bear", "base", "bull"].forEach((sc) => {
    const b = document.createElement("button");
    b.type = "button"; b.dataset.sc = sc; b.textContent = M.SCENARIOS[sc].label;
    b.setAttribute("aria-pressed", String(sc === "base"));
    seg.appendChild(b);
  });
  const SPEC = [
    ["Scope", "All datacenters, worldwide"],
    ["Horizon", "2026–2030, annual"],
    ["Start, end 2025", `${M.START.aiGW} GW AI · ${M.START.otherGW} GW other`],
    ["Rule", "Added = min(money, power, chips)"],
    ["Benchmark", "IEA: 950 TWh in 2030"],
    ["Updated", "December 4, 2026"],
  ];
  $("spec").innerHTML = SPEC.map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join("");
  $("sources").innerHTML = M.SOURCES.map((s) => `<li>${s}</li>`).join("");

  /* ---------------- State ---------------- */
  let scenario = "base";
  function readKnobs() {
    const o = { scenario };
    for (const key in M.KNOBS) {
      const v = parseFloat($("k-" + key).value);
      $("o-" + key).textContent = FMT[key](v);
      o[key] = v;
    }
    return o;
  }
  function resetKnobs() { for (const key in M.KNOBS) $("k-" + key).value = M.KNOBS[key].def; }

  function railText(res) {
    const sc = M.SCENARIOS[scenario];
    return `<div><b>${sc.label} case.</b> ${sc.note}</div>` +
      `<div><b>Money</b> is capex × the share that builds new capacity (${pct(sc.newShare, 0)}) ÷ the all-in cost of a gigawatt ($${n0(res.rows[0].costPerGW)}B in 2026).</div>` +
      `<div><b>Power</b> is the IT load that grids and onsite plants can energise each year. <b>Chips</b> is what accelerator and memory supply can fill. Both are one shared estimate; the levers scale them.</div>` +
      `<div><b>Electricity</b> = capacity × average load × PUE × 8,760 hours, for AI and conventional datacenters separately.</div>`;
  }

  /* ---------------- Charts ---------------- */
  function drawAdded(res) {
    const box = $("c-added"), W = 560, H = 300, L = 40, R = 70, T = 14, B = 30;
    const rows = res.rows;
    const svg = svgFor(box, W, H, `AI capacity added each year: ${rows.map((r) => `${r.year} ${n1(r.addedGW)} GW, ${r.binding} binds`).join("; ")}`);
    const ymax = niceMax(Math.max(...rows.map((r) => Math.max(r.moneyGW, r.powerGW, r.chipGW))) * 1.05);
    const y = (v) => T + (H - T - B) * (1 - v / ymax);
    const band = (W - L - R) / rows.length, bw = Math.min(44, band * 0.5);
    const cx = (i) => L + band * i + band / 2;
    grid(svg, L, R, W, y, ticks(0, ymax, 4));
    rows.forEach((r, i) => {
      el("rect", { x: cx(i) - bw / 2, y: y(r.addedGW), width: bw, height: Math.max(0, y(0) - y(r.addedGW)), fill: css("--s4") }, svg);
      txt(svg, cx(i), H - B + 18, String(r.year), "tick", "middle");
    });
    el("line", { x1: L, x2: W - R, y1: y(0), y2: y(0), class: "baseline" }, svg);
    const series = [["moneyGW", "--ink", null, "Money"], ["powerGW", "--accent", null, "Power"], ["chipGW", "--s3", "5 4", "Chips"]];
    const ends = [];
    series.forEach(([k, col, dash, name]) => {
      const pts = rows.map((r, i) => [cx(i), y(r[k])]);
      const a = { points: pts.map((p) => p.join(",")).join(" "), fill: "none", stroke: css(col), "stroke-width": 2, "stroke-linejoin": "round" };
      if (dash) a["stroke-dasharray"] = dash;
      el("polyline", a, svg);
      pts.forEach((p) => el("circle", { cx: p[0], cy: p[1], r: 3, fill: css(col) }, svg));
      ends.push({ y: pts[pts.length - 1][1] + 4, s: `${name} ${n1(rows[rows.length - 1][k])}`, col });
    });
    // keep end labels from overlapping
    ends.sort((a, b) => a.y - b.y);
    for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 13) ends[i].y = ends[i - 1].y + 13;
    ends.forEach((e) => { const t = txt(svg, cx(rows.length - 1) + bw / 2 + 6, e.y, e.s, "lbl"); t.style.fill = css(e.col === "--s3" ? "--ink-2" : e.col); });
    rows.forEach((r, i) => {
      const hit = el("rect", { x: cx(i) - band / 2, y: T, width: band, height: H - T - B, fill: "transparent" }, svg);
      hit.addEventListener("mouseenter", () => {
        const [px, py] = toPx(box, svg, cx(i), y(Math.max(r.moneyGW, r.powerGW, r.chipGW)));
        showTip(box, `<b>${r.year}: ${NAMES[r.binding].toLowerCase()} binds</b>` +
          `<div class="r"><span>Added</span><b>${n1(r.addedGW)} GW</b></div>` +
          `<div class="r"><span>Money allows</span><span>${n1(r.moneyGW)}</span></div>` +
          `<div class="r"><span>Power allows</span><span>${n1(r.powerGW)}</span></div>` +
          `<div class="r"><span>Chips allow</span><span>${n1(r.chipGW)}</span></div>` +
          `<div class="r"><span>Capex</span><span>${usd(r.capexB)}</span></div>`, px, py);
      });
      hit.addEventListener("mouseleave", () => hideTip(box));
    });
  }

  function drawTwh(results, sel) {
    const box = $("c-twh"), W = 560, H = 300, L = 48, R = 76, T = 14, B = 30;
    const years = [2025].concat(M.YEARS);
    const series = ["bear", "base", "bull"].map((k) => {
      const r = k === scenario ? sel : results[k];
      return { k, sel: k === scenario, vals: [r.start.twh].concat(r.rows.map((x) => x.twh)) };
    });
    const last = series.find((s) => s.sel).vals;
    const svg = svgFor(box, W, H, `Datacenter electricity in this model rises from ${n0(last[0])} TWh in 2025 to ${n0(last[last.length - 1])} TWh in 2030, against the IEA's 950 TWh base case`);
    const hi = niceMax(Math.max(1000, ...series.flatMap((s) => s.vals)) * 1.05);
    const x = (i) => L + (W - L - R) * (i / (years.length - 1));
    const y = (v) => T + (H - T - B) * (1 - v / hi);
    grid(svg, L, R, W, y, ticks(0, hi, 4));
    years.forEach((yr, i) => txt(svg, x(i), H - B + 18, String(yr), "tick", "middle"));
    el("line", { x1: L, x2: W - R, y1: y(0), y2: y(0), class: "baseline" }, svg);
    const ends = [];
    series.slice().sort((a, b) => a.sel - b.sel).forEach((s) => {
      el("polyline", { points: s.vals.map((v, i) => x(i) + "," + y(v)).join(" "), fill: "none", stroke: css(s.sel ? "--accent" : "--s3"), "stroke-width": s.sel ? 2.5 : 1.5, "stroke-linejoin": "round" }, svg);
      ends.push({ y: y(s.vals[s.vals.length - 1]) + 4, s: `${M.SCENARIOS[s.k].label} ${n0(s.vals[s.vals.length - 1])}`, sel: s.sel });
    });
    // IEA points
    el("circle", { cx: x(0), cy: y(M.START.dcTWh2025), r: 4.5, fill: css("--ink") }, svg);
    txt(svg, x(0) + 8, y(M.START.dcTWh2025) + 18, "IEA 2025: " + M.START.dcTWh2025, "lbl2");
    const iea = M.BENCHMARKS[0];
    el("circle", { cx: x(years.length - 1), cy: y(iea.twh), r: 4.5, fill: css("--ink") }, svg);
    ends.push({ y: y(iea.twh) + 4, s: "IEA " + iea.twh, sel: false, iea: true });
    ends.sort((a, b) => a.y - b.y);
    for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 13) ends[i].y = ends[i - 1].y + 13;
    ends.forEach((e) => txt(svg, W - R + 8, e.y, e.s, e.sel || e.iea ? "lbl" : "lbl2"));
    const cross = el("line", { y1: T, y2: H - B, stroke: css("--axis"), "stroke-width": 1, opacity: 0 }, svg);
    const hit = el("rect", { x: L, y: T, width: W - L - R, height: H - T - B, fill: "transparent" }, svg);
    hit.addEventListener("mousemove", (ev) => {
      const r = svg.getBoundingClientRect(); const vx = (ev.clientX - r.left) * (W / r.width);
      const i = Math.max(0, Math.min(years.length - 1, Math.round(((vx - L) / (W - L - R)) * (years.length - 1))));
      cross.setAttribute("x1", x(i)); cross.setAttribute("x2", x(i)); cross.setAttribute("opacity", 1);
      const [px, py] = toPx(box, svg, x(i), T + 30);
      showTip(box, `<b>${years[i]}</b>` + series.map((s) => `<div class="r"><span>${M.SCENARIOS[s.k].label}${s.sel ? " (yours)" : ""}</span><span>${n0(s.vals[i])} TWh</span></div>`).join(""), px, py + 60);
    });
    hit.addEventListener("mouseleave", () => { cross.setAttribute("opacity", 0); hideTip(box); });
  }

  function drawWater(res) {
    const box = $("c-water"), W = 760, H = 280, L = 56, R = 16, T = 14, B = 30;
    const rows = res.rows;
    const r30 = rows[rows.length - 1];
    const svg = svgFor(box, W, H, `In 2030 datacenters consume about ${n0(r30.waterDirectGL)} GL of water onsite and ${n0(r30.waterIndirectGL)} GL at their power plants`);
    const ymax = niceMax(Math.max(10, ...rows.map((r) => Math.max(r.waterDirectGL, r.waterIndirectGL))) * 1.1);
    const y = (v) => T + (H - T - B) * (1 - v / ymax);
    const band = (W - L - R) / rows.length, bw = Math.min(40, band * 0.3);
    const cx = (i) => L + band * i + band / 2;
    grid(svg, L, R, W, y, ticks(0, ymax, 4));
    rows.forEach((r, i) => {
      [[r.waterDirectGL, "--accent", -1], [r.waterIndirectGL, "--s3", 1]].forEach(([v, col, side]) => {
        const x0 = cx(i) + (side < 0 ? -bw - 2 : 2);
        el("rect", { x: x0, y: y(v), width: bw, height: Math.max(0, y(0) - y(v)), fill: css(col) }, svg);
        txt(svg, x0 + bw / 2, y(v) - 6, n0(v), "lbl", "middle");
      });
      txt(svg, cx(i), H - B + 18, String(r.year), "tick", "middle");
      const hit = el("rect", { x: cx(i) - band / 2, y: T, width: band, height: H - T - B, fill: "transparent" }, svg);
      hit.addEventListener("mouseenter", () => {
        const [px, py] = toPx(box, svg, cx(i), y(Math.max(r.waterDirectGL, r.waterIndirectGL)));
        showTip(box, `<b>${r.year}</b><div class="r"><span>Onsite</span><span>${n0(r.waterDirectGL)} GL</span></div>` +
          `<div class="r"><span>Power plants</span><span>${n0(r.waterIndirectGL)} GL</span></div>` +
          `<div class="r"><span>Electricity</span><span>${n0(r.twh)} TWh</span></div>`, px, py);
      });
      hit.addEventListener("mouseleave", () => hideTip(box));
    });
    el("line", { x1: L, x2: W - R, y1: y(0), y2: y(0), class: "baseline" }, svg);
  }

  function drawBinds(res) {
    $("binds").innerHTML = res.rows.map((r) =>
      `<div class="${r.binding}"><span>${r.year}</span>${NAMES[r.binding]} · +${n1(r.addedGW)} GW</div>`).join("");
  }

  function drawTable(res) {
    const rows = res.rows;
    const lines = [
      ["Capex ($B)", (r) => n0(r.capexB)],
      ["Cost per GW ($B)", (r) => n1(r.costPerGW)],
      ["Money allows (GW)", (r) => n1(r.moneyGW)],
      ["Power allows (GW)", (r) => n1(r.powerGW)],
      ["Chips allow (GW)", (r) => n1(r.chipGW)],
      ["Added (GW)", (r) => n1(r.addedGW), "sum"],
      ["Binding limit", (r) => NAMES[r.binding]],
      ["AI IT capacity (GW)", (r) => n1(r.aiGW)],
      ["Other IT capacity (GW)", (r) => n1(r.otherGW)],
      ["AI electricity (TWh)", (r) => n0(r.aiTWh)],
      ["Other electricity (TWh)", (r) => n0(r.otherTWh)],
      ["All datacenters (TWh)", (r) => n0(r.twh), "sum"],
      ["Share of world electricity (2030 base)", (r) => pct(r.worldShare)],
      ["Onsite water (GL)", (r) => n0(r.waterDirectGL)],
      ["Power-plant water (GL)", (r) => n0(r.waterIndirectGL)],
    ];
    let h = `<table><thead><tr><th scope="col">${M.SCENARIOS[scenario].label} case, with your levers</th>${rows.map((r) => `<th scope="col">${r.year}</th>`).join("")}</tr></thead><tbody>`;
    lines.forEach(([n, f, cls]) => { h += `<tr class="${cls || ""}"><td>${n}</td>${rows.map((r) => `<td>${f(r)}</td>`).join("")}</tr>`; });
    $("tbl").innerHTML = h + "</tbody></table>";
  }

  function insight(res) {
    const rows = res.rows, r30 = rows[rows.length - 1];
    const by = res.totals.bindingYears;
    const keys = Object.keys(by).sort((a, b) => by[b] - by[a]);
    const parts = keys.length === 1 ? [`${NAMES[keys[0]].toLowerCase()} in every year`]
      : keys.map((k) => `${NAMES[k].toLowerCase()} in ${by[k]} year${by[k] > 1 ? "s" : ""}`);
    // How close the runner-up limit is, in the tightest year
    let tight = null;
    rows.forEach((r) => {
      const lims = [r.moneyGW, r.powerGW, r.chipGW].sort((a, b) => a - b);
      const gap = lims[1] / lims[0] - 1;
      if (!tight || gap < tight.gap) tight = { gap, year: r.year };
    });
    const vsIEA = r30.twh / M.BENCHMARKS[0].twh - 1;
    const close = tight.gap <= 0.1
      ? `The closest call is ${tight.year}, when the next limit is only ${pct(tight.gap, 0)} above the one that binds, so a small change in either flips the answer. `
      : `Even in the closest year, ${tight.year}, the next limit is ${pct(tight.gap, 0)} above the one that binds, so the answer is not close. `;
    return `With these settings the binding limit is ${parts.join(", ")}. ` + close +
      `Datacenters use ${n0(r30.twh)} TWh in 2030, ${vsIEA >= 0 ? pct(vsIEA, 0) + " above" : pct(-vsIEA, 0) + " below"} the IEA's base case. ` +
      `Onsite water is ${n0(r30.waterDirectGL)} GL; the power plants behind the load evaporate ${n0(r30.waterIndirectGL)} GL.`;
  }

  function update() {
    const o = readKnobs();
    const sel = M.project(o);
    const results = {};
    ["bear", "base", "bull"].forEach((k) => { if (k !== scenario) results[k] = M.project({ scenario: k }); });
    const r30 = sel.rows[sel.rows.length - 1];
    $("r-gw").textContent = n0(r30.aiGW) + " GW";
    $("r-twh").textContent = n0(r30.twh) + " TWh";
    $("r-share").textContent = pct(r30.worldShare);
    $("r-capex").textContent = usd(sel.totals.capexB);
    $("r-water").textContent = n0(r30.waterDirectGL) + " GL";
    $("r-plant").textContent = n0(r30.waterIndirectGL) + " GL";
    $("rail-model").innerHTML = railText(sel);
    drawBinds(sel); drawAdded(sel); drawTwh(results, sel); drawWater(sel); drawTable(sel);
    $("insight").textContent = insight(sel);
  }

  seg.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => {
    scenario = b.dataset.sc;
    seg.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    resetKnobs(); update();
  }));
  $("reset").addEventListener("click", () => { resetKnobs(); update(); });
  for (const key in M.KNOBS) $("k-" + key).addEventListener("input", update);
  $("tbl-toggle").addEventListener("click", () => {
    const open = $("tbl").hidden; $("tbl").hidden = !open;
    $("tbl-toggle").setAttribute("aria-expanded", String(open));
    $("tbl-toggle").textContent = open ? "Hide the year-by-year table" : "Show the year-by-year table";
  });

  update();
})();
