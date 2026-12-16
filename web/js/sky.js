// Shared pieces: loading the skies, drawing a plate, lining two plates up, and the chat.
const NS = "http://www.w3.org/2000/svg";
export const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
export const $ = (id) => document.getElementById(id);

export function el(name, attrs = {}, parent) {
  const e = document.createElementNS(NS, name);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  parent?.append(e);
  return e;
}

export function html(name, props = {}, ...kids) {
  const e = Object.assign(document.createElement(name), props);
  e.append(...kids);
  return e;
}

// Same random numbers from the same seed, so two people with one link get the same skies.
export function random(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function shuffled(list, rnd = Math.random) {
  const out = [...list];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(rnd() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

let skies;
export function loadSkies() {
  skies ??= fetch("data/boards.json").then((r) => {
    if (!r.ok) throw new Error(`boards.json: ${r.status}`);
    return r.json();
  }).then((rows) => rows.map((b) => {
    const views = b.v.map((v) => v.map(([id, x, y, size, shade]) => ({ id, x, y, size, shade })));
    const other = new Map(views[1].map((s) => [s.id, s]));
    const both = views[0].filter((s) => other.has(s.id));
    const twin = other.get(both[0].id);
    return {
      n: b.n, views, won: b.won, of: b.of, lost: b.of - b.won, picks: b.picks,
      shared: new Set(both.map((s) => s.id)),
      shift: { x: both[0].x - twin.x, y: both[0].y - twin.y }, // add to a star in view B to get its place in view A
      games: b.games.map((g) => ({
        events: g.e.map(([player, what]) => (typeof what === "number" ? { player, star: what } : { player, text: what })),
      })),
    };
  }));
  return skies;
}

const word = (value, scale) => scale.find(([limit]) => value <= limit)[1];
const third = (v, low, mid, high) => (v < 145 ? low : v > 285 ? high : mid);
export const describe = (s) => [
  word(s.size, [[8, "small"], [10, "medium"], [11, "large"], [99, "very large"]]),
  word(s.shade, [[78, "black"], [115, "dark gray"], [153, "medium gray"], [999, "light gray"]]) + " star,",
  `${third(s.y, "top", "middle", "bottom")} ${third(s.x, "left", "center", "right")}`,
].join(" ");

// Photo grain, drawn once and reused, so moving a plate stays cheap.
let grain;
function grainUrl() {
  if (grain) return grain;
  const c = html("canvas", { width: 160, height: 160 }), g = c.getContext("2d"), d = g.createImageData(160, 160), rnd = random(7);
  for (let i = 0; i < d.data.length; i += 4) {
    d.data[i] = d.data[i + 1] = d.data[i + 2] = rnd() < 0.5 ? 30 : 255;
    d.data[i + 3] = rnd() * 26;
  }
  g.putImageData(d, 0, 0);
  return (grain = c.toDataURL());
}

let count = 0;
const CENTER = 215, R = 208;

/** One plate in an <svg>. Call line() to slide the partner's plate in so the shared stars sit on top of each other. */
export class Plate {
  constructor(svg, sky, seat, { onpick, label, heat } = {}) {
    Object.assign(this, { svg, sky, seat, onpick });
    this.stars = sky.views[seat];
    this.theirs = sky.views[1 - seat];
    const sign = seat ? -1 : 1;
    this.off = { x: sky.shift.x * sign, y: sky.shift.y * sign }; // partner's coordinates plus this gives mine
    cancelAnimationFrame(this.frame);
    svg.replaceChildren();
    svg.setAttribute("viewBox", "0 0 430 430");
    svg.setAttribute("role", onpick ? "group" : "img");
    svg.setAttribute("aria-label", label ?? `A view with 7 stars: ${this.stars.map(describe).join("; ")}`);
    const id = `p${count++}`;
    const defs = el("defs", {}, svg);
    const pat = el("pattern", { id: `${id}g`, width: 160, height: 160, patternUnits: "userSpaceOnUse" }, defs);
    el("image", { href: grainUrl(), width: 160, height: 160 }, pat);
    el("circle", { cx: CENTER, cy: CENTER, r: R }, el("clipPath", { id: `${id}c` }, defs));
    this.back = el("g", { class: "partner", visibility: "hidden" }, svg);
    el("circle", { class: "plate far", cx: CENTER, cy: CENTER, r: R }, this.back);
    el("circle", { class: "plate", cx: CENTER, cy: CENTER, r: R }, svg);
    this.lens = el("g", { "clip-path": `url(#${id}c)`, visibility: "hidden" }, svg);
    this.lensDot = el("circle", { class: "plate both", cx: CENTER, cy: CENTER, r: R }, this.lens);
    el("circle", { fill: `url(#${id}g)`, cx: CENTER, cy: CENTER, r: R, "pointer-events": "none" }, svg);
    const ticks = el("g", { class: "ticks" }, svg);
    for (let a = 0; a < 360; a += 15) {
      const t = (a * Math.PI) / 180, long = a % 90 ? 5 : 11;
      el("line", { x1: CENTER + Math.cos(t) * (R - 4), y1: CENTER + Math.sin(t) * (R - 4),
        x2: CENTER + Math.cos(t) * (R - 4 - long), y2: CENTER + Math.sin(t) * (R - 4 - long) }, ticks);
    }
    this.heat = el("g", { class: "heat" }, svg);
    if (heat) this.stars.forEach((s, i) => {
      if (heat[i]) el("circle", { cx: s.x, cy: s.y, r: s.size + 2 + Math.sqrt(heat[i]) * 34 }, this.heat);
    });
    this.farStars = el("g", { class: "stars far", opacity: 0 }, svg);
    for (const s of this.theirs) if (!sky.shared.has(s.id)) this.star(this.farStars, s);
    this.own = el("g", { class: "stars" }, svg);
    for (const s of this.stars) {
      const c = this.star(this.own, s);
      if (onpick) this.choosable(c, s);
    }
    this.marks = el("g", { class: "marks" }, svg);
    if (onpick) {
      this.halo = el("circle", { class: "halo", r: 0, visibility: "hidden" }, svg);
      svg.onpointermove = (e) => this.aim(this.nearest(e));
      svg.onpointerleave = () => this.aim(null);
      svg.onclick = (e) => this.pick(this.nearest(e));
      svg.classList.add("live");
    }
  }

  star(parent, s) {
    return el("circle", { class: this.sky.shared.has(s.id) ? "star" : "star lone", cx: s.x, cy: s.y, r: s.size,
      fill: `rgb(${s.shade},${s.shade},${s.shade})` }, parent);
  }

  choosable(c, s) {
    c.setAttribute("tabindex", 0);
    c.setAttribute("role", "button");
    c.setAttribute("aria-label", `Pick the ${describe(s)}`);
    c.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); this.pick(s); } };
    c.onfocus = () => this.aim(s);
    c.onblur = () => this.aim(null);
  }

  nearest(e) { // the whole area around a star counts, so small stars are easy to hit with a finger
    const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(this.svg.getScreenCTM().inverse());
    const far = (s) => Math.hypot(s.x - p.x, s.y - p.y);
    const s = this.stars.reduce((a, b) => (far(b) < far(a) ? b : a));
    return far(s) < 38 ? s : null;
  }

  aim(s) {
    if (!this.onpick) return;
    this.halo.setAttribute("visibility", s ? "visible" : "hidden");
    if (s) for (const [k, v] of [["cx", s.x], ["cy", s.y], ["r", s.size + 9]]) this.halo.setAttribute(k, v);
    this.svg.style.cursor = s ? "pointer" : "";
  }

  pick(s) { if (s && this.onpick) this.onpick(s); }

  lock() {
    this.aim(null);
    if (this.svg.contains(document.activeElement)) document.activeElement.blur();
    this.onpick = null;
    this.svg.onclick = this.svg.onpointermove = this.svg.onpointerleave = null;
    this.svg.classList.remove("live");
    this.svg.style.cursor = "";
    for (const c of this.own.children) for (const a of ["tabindex", "role", "aria-label"]) c.removeAttribute(a);
  }

  /** A quick pen loop. who is "me" or "them". Two loops on one star get different sizes so both stay visible. */
  mark(id, who, grow = 0) {
    let s = this.stars.find((x) => x.id === id), parent = this.marks;
    if (!s) { // only the partner can see this one, so the loop travels with their plate
      s = this.theirs.find((x) => x.id === id);
      s = { ...s, x: s.x + this.off.x, y: s.y + this.off.y };
    }
    const r = s.size + 11 + grow;
    el("path", { class: `mark ${who}`, pathLength: 100,
      d: `M ${s.x - r * 0.6} ${s.y - r * 0.9} A ${r} ${r * 0.93} 0 1 1 ${s.x - r * 0.95} ${s.y - r * 0.3}` }, parent);
  }

  place(t) { // t = 0: partner's plate out of sight. t = 1: lined up.
    const len = Math.hypot(this.off.x, this.off.y) || 1, away = (1 - t) * 260;
    const x = this.off.x * (1 + away / len), y = this.off.y * (1 + away / len), move = `translate(${x} ${y})`;
    this.back.setAttribute("transform", move);
    this.farStars.setAttribute("transform", move);
    this.lensDot.setAttribute("transform", move);
    this.farStars.setAttribute("opacity", t);
    this.back.setAttribute("opacity", Math.min(1, t * 1.6));
    const x0 = Math.min(0, this.off.x), y0 = Math.min(0, this.off.y);
    const w = 430 + Math.abs(this.off.x), h = 430 + Math.abs(this.off.y), side = Math.max(w, h);
    const end = [x0 - (side - w) / 2, y0 - (side - h) / 2, side], now = [0, 0, 430].map((v, i) => v + (end[i] - v) * t);
    this.svg.setAttribute("viewBox", `${now[0]} ${now[1]} ${now[2]} ${now[2]}`);
  }

  line(animate = true) {
    this.back.setAttribute("visibility", "visible");
    this.lens.setAttribute("visibility", "visible");
    this.svg.classList.add("lined");
    if (calm || !animate) { this.place(1); return Promise.resolve(); }
    return new Promise((done) => {
      let start;
      const tick = (now) => {
        start ??= now;
        const t = Math.min(1, Math.max(0, (now - start) / 750));
        this.place(1 - (1 - t) ** 3);
        if (t < 1) this.frame = requestAnimationFrame(tick); else done();
      };
      this.frame = requestAnimationFrame(tick);
    });
  }
}

export function chatLine(event, names) {
  const li = html("li", { className: event.player === names.me ? "mine" : "" });
  if ("star" in event) {
    li.classList.add("pick");
    li.textContent = `${names[event.player]} picked a star`;
  } else {
    li.append(html("b", { textContent: names[event.player] }), event.text);
  }
  return li;
}
