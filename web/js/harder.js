// Two skies, lined up. Which one do AI pairs lose more often?
import { $, Plate, loadSkies } from "./sky.js";

const skies = await loadSkies();
const loss = (s) => s.lost / s.of;
const any = () => skies[Math.floor(Math.random() * skies.length)];
const buttons = [$("harder-0"), $("harder-1")];
let pair, right = 0, played = 0;

function next() {
  do pair = [any(), any()]; while (Math.abs(loss(pair[0]) - loss(pair[1])) < 0.3);
  pair.forEach((sky, i) => {
    new Plate(buttons[i].querySelector("svg"), sky, 0, { label: `Sky ${i ? "B" : "A"}, both views lined up` }).line(false);
    buttons[i].disabled = false;
    buttons[i].className = "choice";
    buttons[i].querySelector(".loss").textContent = `Sky ${i ? "B" : "A"}`;
  });
  $("harder-said").textContent = "Click the one AI pairs lost more.";
  $("harder-why").textContent = played ? `You have ${right} of ${played}.` : "";
  $("harder-next").hidden = true;
}

function guess(i) {
  const hard = loss(pair[0]) > loss(pair[1]) ? 0 : 1;
  played++;
  right += i === hard;
  buttons.forEach((b, k) => {
    b.disabled = true;
    b.classList.add(k === hard ? "hard" : "easy");
    b.querySelector(".loss").textContent = `AI pairs lost ${pair[k].lost} of ${pair[k].of}`;
  });
  const shared = pair.map((s) => s.shared.size);
  $("harder-said").textContent = i === hard ? "Right." : "Not this time.";
  $("harder-why").textContent = (shared[hard] < shared[1 - hard]
    ? `The harder sky has ${shared[hard]} shared stars. The other has ${shared[1 - hard]}.`
    : "The number of shared stars would not have told you.") + ` You have ${right} of ${played}.`;
  $("harder-next").hidden = false;
}

buttons.forEach((b, i) => (b.onclick = () => guess(i)));
$("harder-next").onclick = next;
next();
