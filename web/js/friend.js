// Two people, two phones, one sky. Nothing is sent anywhere: both links draw the same skies, and a secret word says
// which star you picked.
import { $, Plate, html, loadSkies, random, shuffled } from "./sky.js";

const WORDS = ("anchor apple arrow bacon badge banjo basket beach bell bicycle blanket bottle bread bridge broom bucket butter "
  + "button cabin cactus camera candle canoe carpet castle cheese cherry clock cloud coffee comet cookie copper cradle crayon "
  + "curtain daisy desert diamond dolphin donut dragon drum eagle engine feather fiddle flag flute forest fossil garden giraffe "
  + "glove guitar hammer harbor helmet honey igloo island jacket jungle kettle kitten ladder lantern lemon lobster magnet mango "
  + "maple marble medal mitten monkey mountain muffin napkin needle noodle ocean olive onion orange otter paddle pancake panda "
  + "parrot peanut pencil penguin pepper piano pickle pillow pirate pizza planet pocket popcorn potato pumpkin puzzle rabbit "
  + "radio raven ribbon river robot rocket saddle salad sandal scarf shovel skate spider spoon squirrel statue sugar sunset "
  + "table teapot tiger toaster tomato tractor trumpet tulip tunnel turtle umbrella vacuum velvet violin waffle wagon walnut "
  + "whale whistle window yogurt zebra zipper").split(" ");
const ROUNDS = 5;
const ask = new URLSearchParams(location.search);
const code = Number(ask.get("s")), seat = { a: 0, b: 1 }[ask.get("seat")];
const link = (s, who) => `${location.origin}${location.pathname}?s=${s}&seat=${who}`;

if (!Number.isInteger(code) || code < 1 || seat === undefined) {
  $("setup").hidden = false;
  const s = 1 + Math.floor(Math.random() * 999999);
  $("friend-link").value = link(s, "b");
  $("my-link").href = link(s, "a");
  $("copy").onclick = async () => {
    try { await navigator.clipboard.writeText($("friend-link").value); $("copy").textContent = "Copied"; }
    catch { $("friend-link").select(); $("copy").textContent = "Press copy on your keyboard"; }
  };
  new Plate($("setup-plate"), (await loadSkies())[s % 7], 0, { label: "Two overlapping views of one sky" }).line();
  if (navigator.share) {
    $("share").hidden = false;
    $("share").onclick = () => navigator.share({ title: "Same Sky", text: "Call me and open this. We each see part of the same sky.", url: $("friend-link").value }).catch(() => {});
  }
} else {
  $("table").hidden = false;
  const rnd = random(code), set = shuffled(await loadSkies(), rnd).slice(0, ROUNDS);
  let round = 0, won = 0;
  const pips = $("pips");
  pips.append(...set.map(() => html("li")));

  const start = () => {
    const sky = set[round], words = new Map();
    const pool = shuffled(WORDS, random(code * 31 + round));
    [...new Set(sky.views.flat().map((s) => s.id))].sort((a, b) => a - b).forEach((id, i) => words.set(id, pool[i]));
    $("round").textContent = `Sky ${round + 1} of ${ROUNDS}`;
    for (const id of ["confirm", "word-step", "end-step"]) $(id).hidden = true;
    $("talk-step").hidden = false;
    $("my-caption").textContent = "Your view";
    let chosen;
    const plate = new Plate($("my-plate"), sky, seat, {
      label: "Your view of the sky",
      onpick: (s) => {
        chosen = s.id;
        plate.marks.replaceChildren();
        plate.mark(chosen, "me");
        $("confirm").hidden = false;
      },
    });
    $("confirm").onclick = () => {
      plate.lock();
      $("talk-step").hidden = $("confirm").hidden = true;
      $("word-step").hidden = false;
      $("my-word").textContent = words.get(chosen);
      // All seven words your friend could have, A to Z, so the order gives nothing away.
      $("their-words").replaceChildren(...[...words].filter(([id]) => sky.views[1 - seat].some((s) => s.id === id))
        .sort((a, b) => a[1].localeCompare(b[1])).map(([id, w]) => html("button", { textContent: w, onclick: () => end(id) })));
      $("word-step").focus();
    };
    async function end(theirs) {
      $("word-step").hidden = true;
      const same = theirs === chosen;
      won += same;
      pips.children[round].className = same ? "won" : "lost";
      pips.children[round].textContent = same ? "Won" : "Lost";
      $("my-caption").textContent = "Both views, lined up. Faded stars are visible to only one of you.";
      await plate.line();
      plate.mark(theirs, "them", same ? 8 : 0);
      const expected = set.reduce((t, s) => t + s.won / s.of, 0);
      const over = round === ROUNDS - 1;
      $("verdict").textContent = same ? "Same star. You both win." : "Different stars.";
      $("verdict-detail").textContent = `${same ? "" : "Your friend’s pick is circled in blue. "}AI pairs won this sky ${sky.won} times out of ${sky.of}.`
        + (over ? ` You two won ${won} of ${ROUNDS}. An average AI pair would win ${expected.toFixed(1)} of these ${ROUNDS}.` : "");
      $("onward").textContent = over ? "Play five new skies" : "Next sky";
      $("onward").onclick = () => {
        if (over) { location.href = location.pathname; return; }
        round++;
        start();
      };
      $("end-step").hidden = false;
    }
  };
  start();
}
