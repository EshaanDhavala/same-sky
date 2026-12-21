// The result, drawn from data/results.json, which comes straight from the saved experiment results.
import { $, el, html } from "./sky.js";

const r = await (await fetch("data/results.json")).json();
const pct = (v) => `${Math.round(v * 100)}%`;
const signed = (v) => (v < 0 ? "−" : "+") + Math.abs(v).toFixed(3);
const text = (svg, x, y, s, cls = "", anchor = "start") => {
  const t = el("text", { x, y, class: cls, "text-anchor": anchor }, svg);
  t.textContent = s;
  return t;
};
const table = (id, head, rows) => $(id).append(html("table", {},
  html("thead", {}, html("tr", {}, ...head.map((h) => html("th", { textContent: h, scope: "col" })))),
  html("tbody", {}, ...rows.map((row) => html("tr", {}, ...row.map((c) => html("td", { textContent: c })))))));

function tipFor(svg, marks) { // one tooltip per chart; the whole column or row is the target
  const box = svg.parentElement, tip = box.querySelector(".tip");
  for (const m of marks) {
    m.hit.onpointerenter = m.hit.onpointermove = () => {
      const k = svg.clientWidth / svg.viewBox.baseVal.width;
      tip.textContent = m.say;
      tip.hidden = false;
      const half = tip.offsetWidth / 2 + 4;
      tip.style.left = `${Math.min(Math.max(m.x * k, half), box.clientWidth - half)}px`;
      tip.style.top = `${m.y * k - 8}px`;
      svg.querySelectorAll(".on").forEach((e) => e.classList.remove("on"));
      m.mark?.classList.add("on");
    };
    m.hit.onpointerleave = () => { tip.hidden = true; m.mark?.classList.remove("on"); };
  }
}

function fifths() {
  const svg = $("fifths"), w = svg.parentElement.clientWidth, h = 300, base = h - 46, top = 34, max = 0.5;
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  svg.replaceChildren();
  const slot = w / 5, bar = Math.min(96, slot - 10), y = (v) => base - (v / max) * (base - top), marks = [];
  const names = w < 480 ? ["Safest", "", "Middle", "", "Riskiest"] : ["Safest fifth", "Second", "Middle", "Fourth", "Riskiest fifth"];
  r.fifths.forEach((v, i) => {
    const x = slot * i + (slot - bar) / 2, t = y(v);
    const mark = el("path", { class: "bar", d: `M${x},${base} V${t + 4} Q${x},${t} ${x + 4},${t} H${x + bar - 4} Q${x + bar},${t} ${x + bar},${t + 4} V${base} Z` }, svg);
    text(svg, x + bar / 2, t - 9, pct(v), "value", "middle");
    text(svg, x + bar / 2, base + 24, names[i], "tick", "middle");
    const hit = el("rect", { class: "hit", x: slot * i, y: 0, width: slot, height: h }, svg);
    marks.push({ hit, mark, x: x + bar / 2, y: t - 22, say: `People failed ${(v * 100).toFixed(1)}% of these boards` });
  });
  el("line", { class: "axis", x1: 0, x2: w, y1: base + 0.5, y2: base + 0.5 }, svg);
  const avg = y(r.human_fail_rate);
  el("line", { class: "rule", x1: 0, x2: w, y1: avg, y2: avg }, svg);
  text(svg, 0, avg - 7, `All boards ${pct(r.human_fail_rate)}`, "tick");
  tipFor(svg, marks);
}

function gains() {
  const svg = $("gains"), w = svg.parentElement.clientWidth, narrow = w < 560, label = narrow ? 0 : 214, row = narrow ? 64 : 50;
  const top = 44, h = top + r.tries.length * row + 30, lo = -0.03, hi = 0.05;
  const x = (v) => label + 8 + ((v - lo) / (hi - lo)) * (w - label - 24);
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  svg.replaceChildren();
  const marks = [];
  for (const [v, s, cls] of [[0, "No help", "axis"], [0.03, "My bar", "goal"]]) {
    el("line", { class: cls, x1: x(v), x2: x(v), y1: top - 12, y2: h - 26 }, svg);
    text(svg, x(v), top - 20, s, cls === "goal" ? "goal-text" : "tick", "middle");
  }
  for (const v of [-0.02, 0, 0.02, 0.04]) text(svg, x(v), h - 6, v ? signed(v).slice(0, 5) : "0", "tick", "middle");
  r.tries.forEach((t, i) => {
    const cy = top + row * i + (narrow ? 44 : row / 2), [g, a, b] = t.gain;
    text(svg, 0, narrow ? cy - 18 : cy + 5, t.name, "name");
    el("line", { class: "range", x1: x(a), x2: x(b), y1: cy, y2: cy }, svg);
    const mark = el("circle", { class: "point", cx: x(g), cy, r: 6 }, svg);
    const hit = el("rect", { class: "hit", x: 0, y: cy - row / 2, width: w, height: row }, svg);
    marks.push({ hit, mark, x: x(g), y: cy - 8, say: `${signed(g)} (likely ${signed(a)} to ${signed(b)}), ${t.boards} boards` });
  });
  tipFor(svg, marks);
}

function climb() {
  const svg = $("climb"), w = svg.parentElement.clientWidth, h = 250, left = 44, right = 46, top = 18, base = h - 44;
  const x = (k) => left + (Math.log(k) / Math.log(50)) * (w - left - right), y = (v) => base - ((v - 0.5) / 0.2) * (base - top);
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  svg.replaceChildren();
  for (const v of [0.5, 0.6, 0.7]) {
    el("line", { class: v === 0.5 ? "axis" : "grid", x1: left, x2: w - right, y1: y(v), y2: y(v) }, svg);
    text(svg, left - 8, y(v) + 4, v.toFixed(1), "tick", "end");
  }
  el("polyline", { class: "curve", points: r.games_per_board.map(([k, v]) => `${x(k)},${y(v)}`).join(" ") }, svg);
  const marks = r.games_per_board.map(([k, v], i, all) => {
    const mark = el("circle", { class: "point", cx: x(k), cy: y(v), r: 5 }, svg);
    if ([1, 5, 10, 50].includes(k)) text(svg, x(k), base + 22, k, "tick", "middle");
    if (i === 0 || i === all.length - 1) text(svg, x(k), y(v) - 13, v.toFixed(2), "value", "middle");
    const a = i ? (x(all[i - 1][0]) + x(k)) / 2 : 0, b = i < all.length - 1 ? (x(all[i + 1][0]) + x(k)) / 2 : w;
    return { hit: el("rect", { class: "hit", x: a, y: 0, width: b - a, height: h }, svg), mark, x: x(k), y: y(v) - (i % (all.length - 1) ? 8 : 24),
      say: `${k} game${k > 1 ? "s" : ""} per board: ${v.toFixed(3)}` };
  });
  text(svg, (left + w - right) / 2, h - 2, "AI games played on each board", "tick", "middle");
  tipFor(svg, marks);
}

const y3 = r.why;
const lostNames = { one_pick_not_shared: "One picked a star the other couldn’t see", both_shared_but_different: "Both picked shared stars, but different ones", neither_pick_shared: "Neither pick was shared" };

function room() {
  const svg = $("room"), w = svg.parentElement.clientWidth, narrow = w < 560, label = narrow ? 0 : 214, row = narrow ? 64 : 50;
  const rows = [["Board facts", y3.facts, "Simple facts about the board, no AI"], ["Facts + bigger AI", y3.with_ai, "Board facts with the bigger AI added"],
    ["Best possible", y3.best, `Estimate, if people vary like the AI does (${y3.extra_variation} on the log-odds scale)`]];
  const top = 44, h = top + rows.length * row + 30, lo = 0.64, hi = 0.74;
  const x = (v) => label + 8 + ((v - lo) / (hi - lo)) * (w - label - 24);
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  svg.replaceChildren();
  el("line", { class: "goal", x1: x(y3.bar), x2: x(y3.bar), y1: top - 12, y2: h - 26 }, svg);
  text(svg, x(y3.bar), top - 20, "My bar", "goal-text", "middle");
  for (const v of [0.65, 0.7]) text(svg, x(v), h - 6, v.toFixed(2), "tick", "middle");
  const marks = rows.map(([name, v, say], i) => {
    const cy = top + row * i + (narrow ? 44 : row / 2);
    text(svg, 0, narrow ? cy - 18 : cy + 5, name, "name");
    el("line", { class: "range", x1: x(y3.facts), x2: x(v), y1: cy, y2: cy }, svg);
    const mark = el("circle", { class: "point", cx: x(v), cy, r: 6 }, svg);
    text(svg, x(v) + 12, cy + 5, (i === 2 ? "about " : "") + v.toFixed(3), "tick halo");
    return { hit: el("rect", { class: "hit", x: 0, y: cy - row / 2, width: w, height: row }, svg), mark, x: x(v), y: cy - 8, say: `${v.toFixed(3)}. ${say}` };
  });
  tipFor(svg, marks);
}

function power() {
  const svg = $("power"), w = svg.parentElement.clientWidth, h = 280, base = h - 62, top = 34;
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  svg.replaceChildren();
  const slot = w / y3.pass.length, bar = Math.min(84, slot - 12), y = (v) => base - v * (base - top), marks = [];
  const who = { 0.011: "4B", 0.022: "Bigger AI", 0.03: "The bar" };
  y3.pass.forEach(([g, c], i) => {
    const x = slot * i + (slot - bar) / 2, t = y(c);
    const mark = el("path", { class: "bar", d: `M${x},${base} V${t + 4} Q${x},${t} ${x + 4},${t} H${x + bar - 4} Q${x + bar},${t} ${x + bar},${t + 4} V${base} Z` }, svg);
    text(svg, x + bar / 2, t - 9, pct(c), "value", "middle");
    text(svg, x + bar / 2, base + 22, signed(g), "tick", "middle");
    if (who[g]) text(svg, x + bar / 2, base + 42, who[g], "tick", "middle");
    marks.push({ hit: el("rect", { class: "hit", x: slot * i, y: 0, width: slot, height: h }, svg), mark, x: x + bar / 2, y: t - 22,
      say: `A real gain of ${signed(g)} passes ${pct(c)} of the time` });
  });
  el("line", { class: "axis", x1: 0, x2: w, y1: base + 0.5, y2: base + 0.5 }, svg);
  tipFor(svg, marks);
}

function lost() {
  const svg = $("lost"), w = svg.parentElement.clientWidth, keys = Object.keys(lostNames), group = 92, top = 12;
  const h = top + keys.length * group, left = 0, x = (v) => left + v * (w - 60) / 0.65;
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  svg.replaceChildren();
  const marks = [];
  keys.forEach((k, i) => {
    const y0 = top + i * group;
    text(svg, 0, y0 + 14, lostNames[k], "name");
    [["people", "People", "bar"], ["ai", "AI", "bar ai"]].forEach(([who, name, cls], j) => {
      const v = y3.lost[who][k], y = y0 + 26 + j * 26, wd = Math.max(2, x(v) - left);
      const mark = el("rect", { class: cls, x: left, y, width: wd, height: 20, rx: 4 }, svg);
      text(svg, left + wd + 8, y + 15, `${name} ${pct(v)}`, "tick");
      marks.push({ hit: el("rect", { class: "hit", x: 0, y: y - 3, width: w, height: 26 }, svg), mark, x: left + wd / 2, y: y - 4,
        say: `${name}: ${(v * 100).toFixed(1)}% of lost games` });
    });
  });
  tipFor(svg, marks);
}

table("room-table", ["", "Score"], [["Board facts", y3.facts.toFixed(3)], ["Facts + bigger AI", y3.with_ai.toFixed(3)], ["My bar", y3.bar.toFixed(3)], ["Best possible (estimate)", y3.best.toFixed(3)]]);
table("power-table", ["Real gain", "Chance to pass"], y3.pass.map(([g, c]) => [signed(g), pct(c)]));
table("lost-table", ["Lost games where…", "People", "Bigger AI"], Object.entries(lostNames).map(([k, n]) => [n, pct(y3.lost.people[k]), pct(y3.lost.ai[k])]));
$("why-best").textContent = y3.best.toFixed(2);
table("fifths-table", ["Boards, by AI losses", "People who failed"], r.fifths.map((v, i) => [["Safest fifth", "Second", "Middle", "Fourth", "Riskiest fifth"][i], `${(v * 100).toFixed(1)}%`]));
table("gains-table", ["AI", "Boards", "AI wins", "Score alone", "Help added", "Likely range"],
  r.tries.map((t) => [t.name, t.boards, pct(t.wins), t.alone.toFixed(3), signed(t.gain[0]), `${signed(t.gain[1])} to ${signed(t.gain[2])}`]));
table("climb-table", ["Games per board", "Score"], r.games_per_board.map(([k, v]) => [k, v.toFixed(3)]));
let last = 0;
new ResizeObserver(([e]) => {
  const w = Math.round(e.contentRect.width);
  if (w && w !== last) { last = w; fifths(); gains(); climb(); room(); power(); lost(); }
}).observe($("found"));
$("site-games").textContent = r.site.games.toLocaleString("en-US");
$("site-boards").textContent = r.site.boards;
