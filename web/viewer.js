const NS = "http://www.w3.org/2000/svg";
const $ = (id) => document.getElementById(id);
const plates = [$("plate0"), $("plate1")];
let games = [], game, shown = 0, timer = null;

function el(name, attrs) {
  const e = document.createElementNS(NS, name);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  return e;
}

function drawPlate(svg, view, shared) {
  svg.replaceChildren(el("circle", { class: "plate", cx: 215, cy: 215, r: 210 }));
  for (const d of view) {
    svg.append(el("circle", {
      class: "star" + (shared.has(d.id) ? "" : " lone"),
      cx: d.x, cy: d.y, r: d.size, fill: `rgb(${d.shade},${d.shade},${d.shade})`,
    }));
  }
}

// A quick pen loop around the chosen star. Slightly open, like a hand-drawn circle.
function mark(player, id) {
  const d = game.views[player].find((s) => s.id === id);
  const r = d.size + 11;
  const path = `M ${d.x - r * 0.6} ${d.y - r * 0.9} A ${r} ${r * 0.93} 0 1 1 ${d.x - r * 0.95} ${d.y - r * 0.3}`;
  plates[player].append(el("path", { class: "mark", d: path, pathLength: 100 }));
}

function load(i) {
  stop();
  game = games[i];
  shown = 0;
  const ids = game.views.map((v) => new Set(v.map((d) => d.id)));
  const shared = new Set([...ids[0]].filter((x) => ids[1].has(x)));
  plates.forEach((p, k) => drawPlate(p, game.views[k], shared));
  $("chat").replaceChildren();
  $("result").hidden = true;
  $("step").disabled = $("play").disabled = false;
  step();  // open with the first two messages, so the page never starts empty
  step();
}

function step() {
  const e = game.events[shown++];
  if (!e) return finish();
  const li = document.createElement("li");
  const who = e.player ? "B" : "A";
  if (e.player) li.className = "b";
  if (e.action === "select") {
    li.classList.add("pick");
    li.textContent = `Player ${who} picked a star`;
    mark(e.player, e.data);
  } else {
    const b = document.createElement("b");
    b.textContent = `Player ${who}`;
    li.append(b, e.data);
  }
  $("chat").append(li);
  $("chat").scrollTop = $("chat").scrollHeight;
  if (shown >= game.events.length) finish();
}

function finish() {
  stop();
  $("result").textContent = game.won ? "Same star. They win." : "Different stars. They lose.";
  $("result").hidden = false;
  $("step").disabled = $("play").disabled = true;
  if (!game.won) reveal(true);
  $("chat").scrollTop = $("chat").scrollHeight;
}

function reveal(on) {
  document.body.classList.toggle("reveal", on);
  $("reveal").setAttribute("aria-pressed", on);
}

function stop() {
  clearTimeout(timer);
  timer = null;
  $("play").textContent = "Play";
}

function play() {
  step();
  const next = game.events[shown];
  if (!next) return;
  $("play").textContent = "Pause";
  timer = setTimeout(play, 900 + Math.min(next.data.length * 14, 2200));
}

$("play").onclick = () => (timer ? stop() : play());
$("step").onclick = () => { stop(); step(); };
$("restart").onclick = () => { reveal(false); load($("game").selectedIndex); };
$("reveal").onclick = () => reveal(!document.body.classList.contains("reveal"));
$("game").onchange = () => { reveal(false); load($("game").selectedIndex); };

const data = await (await fetch("games.json")).json();
games = data.games;
$("about").textContent = data.about;
$("game").append(...games.map((g, i) => new Option(`${i + 1} (${g.shared} of 7 shared)`)));
load(0);
