// Every sky as one dot, placed by how often AI pairs lost it. Pick a dot to see where the AI looked.
import { $, Plate, chatLine, el, html, loadSkies } from "./sky.js";

const skies = [...(await loadSkies())].sort((a, b) => a.lost - b.lost || a.shared.size - b.shared.size || a.n - b.n);
const svg = $("field"), tip = $("field-tip"), box = svg.parentElement;
let spots = [], current;

function draw() {
  const width = box.clientWidth, phone = width < 620;
  const of = skies[0].of, step = of > 20 ? (phone ? 2 : 1) : 1, cols = Math.floor(of / step) + 1;
  const left = 4, gap = (width - left * 2) / cols, r = Math.min(6.5, gap / 2 - 0.8);
  const stacks = Array(cols).fill(0);
  spots = skies.map((s) => {
    const c = Math.min(cols - 1, Math.floor(s.lost / step));
    return { s, x: left + gap * (c + 0.5), k: stacks[c]++ };
  });
  const rise = r * 2 + 1.6, height = Math.max(...stacks) * rise + 44;
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  svg.style.height = `${height}px`;
  svg.replaceChildren();
  const base = height - 34;
  el("line", { class: "axis", x1: left, x2: width - left, y1: base + 1, y2: base + 1 }, svg);
  for (const share of [0, 0.25, 0.5, 0.75, 1]) {
    const x = left + gap * (Math.min(cols - 1, (share * of) / step) + 0.5);
    const t = el("text", { class: "tick", x, y: base + 22, "text-anchor": share === 0 ? "start" : share === 1 ? "end" : "middle" }, svg);
    if (share === 0) t.setAttribute("x", left);
    if (share === 1) t.setAttribute("x", width - left);
    t.textContent = share === 0 ? "Never lost" : share === 1 ? "Always lost" : `${share * 100}%`;
  }
  for (const p of spots) {
    p.y = base - 2 - r - p.k * rise;
    p.dot = el("circle", { class: `dot shared${p.s.shared.size}`, cx: p.x, cy: p.y, r }, svg);
  }
  if (current) select(current, false);
}

const nearest = (e) => {
  const b = svg.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top;
  const far = (p) => Math.hypot(p.x - x, p.y - y), p = spots.reduce((a, q) => (far(q) < far(a) ? q : a));
  return far(p) < 26 ? p : null;
};
svg.onpointermove = (e) => {
  const p = nearest(e);
  tip.hidden = !p;
  svg.style.cursor = p ? "pointer" : "";
  if (!p) return;
  tip.textContent = `Lost ${p.s.lost} of ${p.s.of}. ${p.s.shared.size} shared stars.`;
  tip.style.left = `${Math.min(Math.max(p.x, 92), box.clientWidth - 92)}px`;
  tip.style.top = `${p.y - 12}px`;
};
svg.onpointerleave = () => (tip.hidden = true);
svg.onclick = (e) => { const p = nearest(e); if (p) select(p.s); };
svg.onkeydown = (e) => {
  const move = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
  if (!move) return;
  e.preventDefault();
  select(skies[(skies.indexOf(current) + move + skies.length) % skies.length]);
};

function select(sky, fresh = true) {
  current = sky;
  for (const p of spots) p.dot.classList.toggle("on", p.s === sky);
  if (!fresh) return;
  $("sky-title").textContent = `AI pairs lost this sky ${sky.lost} times out of ${sky.of}`;
  $("sky-facts").textContent = `${sky.shared.size} of the 7 stars in each view are shared. Bigger red circles were picked more often.`;
  const tabs = $("sky-games");
  tabs.replaceChildren(...sky.games.map((g, i) => {
    const b = html("button", { textContent: `Game ${i + 1}`, onclick: () => game(i) });
    return b;
  }));
  game(0);
}

function game(i) {
  const sky = current, g = sky.games[i], names = { 0: "Player A", 1: "Player B", me: 1 };
  [...$("sky-games").children].forEach((b, k) => b.setAttribute("aria-pressed", k === i));
  const plates = [0, 1].map((seat) => new Plate($(`sky-${seat}`), sky, seat, {
    heat: sky.picks[seat].map((n) => n / sky.of), label: `Player ${seat ? "B" : "A"}’s view` }));
  $("sky-chat").replaceChildren(...g.events.map((e) => chatLine(e, names)));
  const picks = g.events.filter((e) => "star" in e);
  for (const e of picks) plates[e.player].mark(e.star, e.player ? "them" : "me");
  $("sky-end").textContent = picks[0].star === picks[1].star ? "Same star. They won this game." : "Different stars. They lost this game.";
}

$("sky-easy").onclick = () => select(skies[Math.floor(Math.random() * 12)]);
$("sky-hard").onclick = () => select(skies[skies.length - 1 - Math.floor(Math.random() * 12)]);
$("sky-any").onclick = () => select(skies[Math.floor(Math.random() * skies.length)]);
let last = 0;
new ResizeObserver(() => { if (box.clientWidth !== last) { last = box.clientWidth; draw(); } }).observe(box);
draw();
select(skies[Math.floor(skies.length / 2)]);
