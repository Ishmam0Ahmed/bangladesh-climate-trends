// Live report for the Bangladesh climate analysis. Summary numbers come from
// site/data.json (written by pipeline/export_site.py); the station explorer reads
// the raw station CSV straight from its source repository.

const NS = "http://www.w3.org/2000/svg";
const $ = id => document.getElementById(id);
const tip = $("tip");
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function el(name, attrs = {}, parent) {
  const e = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (parent) parent.appendChild(e);
  return e;
}
function showTip(evt, html) {
  tip.innerHTML = html;
  tip.hidden = false;
  const r = tip.getBoundingClientRect();
  let x = evt.clientX + 14, y = evt.clientY + 14;
  if (x + r.width > innerWidth - 8) x = evt.clientX - r.width - 14;
  if (y + r.height > innerHeight - 8) y = evt.clientY - r.height - 14;
  tip.style.transform = `translate(${x}px, ${y}px)`;
}
const hideTip = () => (tip.hidden = true);
const pval = p => (p < 0.001 ? "p < 0.001" : `p = ${p.toFixed(3)}`);
const fmt = (v, d = 2) => (v >= 0 ? "+" : "−") + Math.abs(v).toFixed(d);

// Diverging blue-grey-red ramp (cool to warm, neutral grey midpoint).
const RAMP = ["#2166ac", "#4393c3", "#92c5de", "#d1e5f0", "#ececec", "#fddbc7", "#f4a582", "#d6604d", "#b2182b"];
function diverging(v, max) {
  const t = Math.max(-1, Math.min(1, v / max));
  const pos = (t + 1) / 2 * (RAMP.length - 1);
  const i = Math.min(RAMP.length - 2, Math.floor(pos));
  const f = pos - i;
  const a = RAMP[i].match(/\w\w/g).map(h => parseInt(h, 16));
  const b = RAMP[i + 1].match(/\w\w/g).map(h => parseInt(h, 16));
  return `rgb(${a.map((c, k) => Math.round(c + (b[k] - c) * f)).join(",")})`;
}

const D = await (await fetch("site/data.json")).json();

// ---------- Stripes ----------
(function stripes() {
  const box = $("stripes");
  const readout = $("stripe-readout");
  for (const [year, anom] of D.national.max_temp) {
    const s = document.createElement("span");
    s.style.background = diverging(anom, 0.8);
    s.addEventListener("pointerenter", () => { readout.textContent = `${year}: ${fmt(anom)} °C against 1971–2000.`; });
    box.appendChild(s);
  }
})();

// ---------- Findings ----------
(function findings() {
  const r = D.rates;
  const sum = D.summary;
  const items = [
    [`Monthly highs rose ${r.max_temp.d.toFixed(2)} °C per decade`, `95% confidence interval ${r.max_temp.ci[0].toFixed(2)} to ${r.max_temp.ci[1].toFixed(2)} °C, about ${(r.max_temp.d * 5.2).toFixed(1)} °C over ${D.period[0]}–${D.period[1]}. ${sum.max_temp.warming_or_wetter} of ${sum.max_temp.stations} long-record stations warmed, ${sum.max_temp.significant_up} significantly.`],
    [`Days warmed faster than nights`, `Monthly lows rose ${r.min_temp.d.toFixed(2)} °C per decade, about half the rate of the highs. Three coastal or hill stations (Rangamati, Sandwip, Hatiya) even cooled.`],
    [`May to October carry the warming`, `Monthly highs in the monsoon and post-monsoon months climbed ${Math.min(...D.monthly.max.slice(4, 10)).toFixed(2)}–${Math.max(...D.monthly.max.slice(4, 10)).toFixed(2)} °C per decade; January to March barely moved.`],
    [`No clear trend in how much rain falls`, `Yearly rainfall changed by ${fmt(r.annual_rain_mm.d, 0)} mm per decade (p = ${r.annual_rain_mm.p}), well within normal year-to-year swings. The monsoon's share slipped slightly, but not significantly (p = ${r.monsoon_share.p}).`],
  ];
  const ol = $("findings");
  for (const [b, s] of items) {
    const li = document.createElement("li");
    li.innerHTML = `<b>${b}</b><span>${s}</span>`;
    ol.appendChild(li);
  }
})();

// ---------- Map ----------
let mapVar = "max_temp";
let selected = "Dhaka";
const LON = [88.0, 92.7], LAT = [20.6, 26.7];
const px = lon => 20 + (lon - LON[0]) / (LON[1] - LON[0]) * 360;
const py = lat => 460 - (lat - LAT[0]) / (LAT[1] - LAT[0]) * 440;

function drawMap() {
  const svg = $("map");
  svg.innerHTML = "";
  for (const ring of D.outline) el("path", { d: "M" + ring.map(([x, y]) => `${px(x).toFixed(1)},${py(y).toFixed(1)}`).join("L") + "Z", class: "land" }, svg);
  const rows = D.stations[mapVar];
  const unit = mapVar === "rain" ? "mm" : "°C";
  const max = mapVar === "rain" ? 150 : 0.6;
  const sorted = [...rows].sort((a, b) => a.lat - b.lat);
  for (const r of sorted) {
    const c = el("circle", { cx: px(r.lon), cy: py(r.lat), r: 8, fill: diverging(r.d, max), class: `dot${r.p < 0.05 ? " sig" : ""}${r.s === selected ? " selected" : ""}`, tabindex: 0, role: "button", "aria-label": `${r.s}: ${fmt(r.d, mapVar === "rain" ? 0 : 2)} ${unit} per decade` }, svg);
    const html = `<b>${r.s}</b>${fmt(r.d, mapVar === "rain" ? 0 : 2)} ${unit} per decade<br>${r.n} years, ${r.p < 0.05 ? "significant" : "not significant"} (${pval(r.p)})`;
    c.addEventListener("pointermove", e => showTip(e, html));
    c.addEventListener("pointerleave", hideTip);
    const pick = () => { selected = r.s; $("station-select").value = r.s; drawMap(); drawStation(); };
    c.addEventListener("click", pick);
    c.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(); } });
  }
  for (const name of ["Dhaka", "Rangpur", "Sylhet", "Khulna", "Teknaf"]) {
    const r = rows.find(x => x.s === name);
    if (r) el("text", { x: px(r.lon) + 11, y: py(r.lat) + 4, class: "map-label" }, svg).textContent = name;
  }
  const s = D.summary[mapVar];
  const label = { max_temp: "monthly highs", min_temp: "monthly lows", rain: "yearly rainfall" }[mapVar];
  $("map-summary").textContent = mapVar === "rain"
    ? `${s.significant_up} of ${s.stations} stations got significantly wetter and ${s.significant_down} significantly drier; the rest show no clear change.`
    : `${s.warming_or_wetter} of ${s.stations} stations show rising ${label}; ${s.significant_up} of those trends are significant.`;
  $("legend").innerHTML = `<span>${mapVar === "rain" ? "−150 mm" : "−0.6 °C"}</span><span class="ramp" style="background:linear-gradient(90deg,${RAMP.join(",")})"></span><span>${mapVar === "rain" ? "+150 mm" : "+0.6 °C"} per decade</span>`;
}
$("map-vars").addEventListener("click", e => {
  const b = e.target.closest("button[data-var]");
  if (!b) return;
  mapVar = b.dataset.var;
  [...$("map-vars").children].forEach(x => x.setAttribute("aria-pressed", x === b));
  drawMap();
  drawStation();
});

// ---------- Station explorer (raw CSV) ----------
let STATION_YEARS = null;
const sel = $("station-select");
const allStations = [...new Set(Object.values(D.stations).flat().map(r => r.s))].sort();
for (const s of allStations) sel.add(new Option(s, s));
sel.value = selected;
sel.addEventListener("change", () => { selected = sel.value; drawMap(); drawStation(); });

async function loadRaw() {
  const text = await (await fetch(D.source)).text();
  const [head, ...lines] = text.trim().split("\n");
  const cols = head.split(",");
  const idx = n => cols.indexOf(n);
  const [iS, iY, iM, iX, iN, iR] = ["Station_Names", "Year", "Month", "Max_Temp", "Min_Temp", "Rainfall"].map(idx);
  const by = new Map();
  for (const line of lines) {
    const c = line.split(",");
    const key = `${c[iS]}|${c[iY]}`;
    if (!by.has(key)) by.set(key, { s: c[iS], y: +c[iY], hi: [], lo: [], rain: [] });
    const o = by.get(key);
    if (c[iX] !== "") o.hi.push(+c[iX]);
    if (c[iN] !== "") o.lo.push(+c[iN]);
    if (c[iR] !== "") o.rain.push(+c[iR]);
  }
  const mean = a => a.reduce((s, v) => s + v, 0) / a.length;
  STATION_YEARS = [...by.values()].map(o => ({
    s: o.s, y: o.y,
    max_temp: o.hi.length >= 10 ? mean(o.hi) : null,
    min_temp: o.lo.length >= 10 ? mean(o.lo) : null,
    rain: o.rain.length === 12 ? o.rain.reduce((s, v) => s + v, 0) : null,
  }));
}

function drawStation() {
  const svg = $("station-chart");
  const note = $("station-note");
  if (!STATION_YEARS) return;
  const label = { max_temp: "average of the monthly highs", min_temp: "average of the monthly lows", rain: "total rainfall" }[mapVar];
  const unit = mapVar === "rain" ? " mm" : " °C";
  const pts = STATION_YEARS.filter(r => r.s === selected && r[mapVar] !== null).map(r => [r.y, r[mapVar]]).sort((a, b) => a[0] - b[0]);
  const trend = D.stations[mapVar].find(r => r.s === selected);
  note.textContent = trend
    ? `${selected}: ${label} each year. Trend ${fmt(trend.d, mapVar === "rain" ? 0 : 2)}${unit} per decade over ${D.period[0]}–${D.period[1]} (${trend.p < 0.05 ? "significant" : "not significant"}, ${pval(trend.p)}).`
    : `${selected}: ${label} each year. Too few years between ${D.period[0]} and ${D.period[1]} for a trend.`;
  svg.innerHTML = "";
  if (!pts.length) return;
  const W = 760, H = 300, L = 52, R = 16, T = 16, B = 32;
  const x0 = 1948, x1 = 2013;
  const vals = pts.map(p => p[1]);
  let lo = Math.min(...vals), hi = Math.max(...vals);
  const pad = (hi - lo) * 0.12 || 1; lo -= pad; hi += pad;
  const x = v => L + (v - x0) / (x1 - x0) * (W - L - R);
  const y = v => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
  const step = mapVar === "rain" ? (hi - lo > 2000 ? 500 : 250) : (hi - lo > 4 ? 1 : 0.5);
  for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) {
    el("line", { x1: L, x2: W - R, y1: y(v), y2: y(v), class: "grid" }, svg);
    el("text", { x: L - 8, y: y(v) + 4, class: "axis", "text-anchor": "end" }, svg).textContent = mapVar === "rain" ? Math.round(v) : v.toFixed(1);
  }
  for (let yr = 1950; yr <= 2010; yr += 10) el("text", { x: x(yr), y: H - 10, class: "axis", "text-anchor": "middle" }, svg).textContent = yr;
  el("polyline", { points: pts.map(p => `${x(p[0])},${y(p[1])}`).join(" "), fill: "none", stroke: "#8a99a5", "stroke-width": 1.5 }, svg);
  for (const [yr, v] of pts) {
    const c = el("circle", { cx: x(yr), cy: y(v), r: 4, fill: "#10202b", stroke: "#fff", "stroke-width": 1.5 }, svg);
    c.addEventListener("pointermove", e => showTip(e, `<b>${yr}</b>${mapVar === "rain" ? Math.round(v) : v.toFixed(1)}${unit}`));
    c.addEventListener("pointerleave", hideTip);
  }
  if (trend) {
    // Theil-Sen line through the median point of the trend period.
    const p = pts.filter(q => q[0] >= D.period[0]);
    const slope = trend.d / 10;
    const resid = p.map(q => q[1] - slope * q[0]).sort((a, b) => a - b);
    const b0 = resid[Math.floor(resid.length / 2)];
    const color = mapVar === "rain" ? (slope > 0 ? "#2166ac" : "#b2182b") : (slope > 0 ? "#b2182b" : "#2166ac");
    el("line", { x1: x(D.period[0]), y1: y(b0 + slope * D.period[0]), x2: x(D.period[1]), y2: y(b0 + slope * D.period[1]), stroke: color, "stroke-width": 3, "stroke-linecap": "round" }, svg);
  }
}

// ---------- Seasons ----------
(function seasons() {
  const svg = $("season-chart");
  const W = 760, H = 280, L = 48, R = 12, T = 14, B = 30;
  const all = [...D.monthly.max_ci.flat(), ...D.monthly.min_ci.flat()];
  const lo = Math.min(-0.1, Math.floor(Math.min(...all) * 10) / 10), hi = Math.ceil(Math.max(...all) * 10) / 10;
  const y = v => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
  const band = (W - L - R) / 12;
  for (let v = Math.ceil(lo * 10) / 10; v <= hi + 1e-9; v += 0.1) {
    el("line", { x1: L, x2: W - R, y1: y(v), y2: y(v), class: Math.abs(v) < 1e-9 ? "zero" : "grid" }, svg);
    el("text", { x: L - 8, y: y(v) + 4, class: "axis", "text-anchor": "end" }, svg).textContent = v.toFixed(1);
  }
  MONTHS.forEach((m, i) => {
    const cx = L + band * i + band / 2;
    el("text", { x: cx, y: H - 10, class: "axis", "text-anchor": "middle" }, svg).textContent = m;
    [["max", "#c2452f", -9], ["min", "#3a78b5", 9]].forEach(([k, color, off]) => {
      const v = D.monthly[k][i], [c0, c1] = D.monthly[`${k}_ci`][i];
      const x0 = cx + off - 7;
      const top = Math.min(y(v), y(0)), h = Math.abs(y(v) - y(0));
      const g = el("g", {}, svg);
      el("rect", { x: x0, y: top, width: 14, height: Math.max(1, h), rx: 2, fill: color }, g);
      el("line", { x1: cx + off, x2: cx + off, y1: y(c0), y2: y(c1), stroke: "#10202b", "stroke-width": 1.2 }, g);
      el("rect", { x: x0 - 3, y: T, width: 20, height: H - T - B, fill: "transparent" }, g);
      g.addEventListener("pointermove", e => showTip(e, `<b>${m}, monthly ${k === "max" ? "highs" : "lows"}</b>${fmt(v)} °C per decade<br>95% CI ${c0.toFixed(2)} to ${c1.toFixed(2)}`));
      g.addEventListener("pointerleave", hideTip);
    });
  });
})();

// ---------- Monsoon table and text ----------
(function monsoon() {
  const r = D.rates;
  $("rain-lede").textContent = `Monsoon rainfall (June to September) changed by ${fmt(r.monsoon_rain_mm.d, 0)} mm per decade, with a 95% interval from ${r.monsoon_rain_mm.ci[0].toFixed(0)} to ${r.monsoon_rain_mm.ci[1].toFixed(0)} mm: no detectable trend. Its share of the year's rain fell from about 74% in the 1960s to about 70%, as more rain arrived before and after the monsoon, but that drift isn't statistically significant (p = ${r.monsoon_share.p}).`;
  $("decade-rows").innerHTML = D.decades.map(d => `<tr><td>${d.decade}s</td><td>${Math.round(d.monsoon_rain_mm).toLocaleString()} mm</td><td>${d.monsoon_share_pct.toFixed(1)}%</td><td>${d.pct_months_over_40c.toFixed(1)}%</td><td>${d.pct_months_low_under_10c.toFixed(1)}%</td></tr>`).join("");
  const q = D.quality;
  $("quality-text").textContent = `No duplicate or out-of-range readings were found. Real readings have one decimal place; ${q.filled_values.Max_Temp.pct}% of highs, ${q.filled_values.Min_Temp.pct}% of lows and ${q.filled_values.Rainfall.pct}% of rainfall values carry long decimals, the mark of values someone filled in. Dropping them changes the warming rate from ${D.rates.max_temp.d.toFixed(3)} to ${D.rates.max_temp_no_filled.d.toFixed(3)} °C per decade. Sunshine hours (about a third filled) were left out.`;
})();

drawMap();
loadRaw()
  .then(drawStation)
  .catch(() => { $("station-note").textContent = "The raw station data couldn't be loaded. The map and charts above still show every result."; });
