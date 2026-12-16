// Take the AI's seat: read a real chat between two copies of the AI, then make the last pick yourself.
import { $, Plate, calm, chatLine, loadSkies, shuffled } from "./sky.js";

const skies = shuffled((await loadSkies()).filter((s) => s.games.length));
let at = -1, timers = [];
const score = { you: 0, ai: 0, played: 0 };

function next() {
  timers.forEach(clearTimeout);
  timers = [];
  const sky = skies[++at % skies.length], game = sky.games[0];
  const seat = 1 - game.events[0].player; // you are the one who was spoken to first
  const names = { [seat]: "Your seat", [1 - seat]: "Partner", me: seat };
  const star = (p) => game.events.find((e) => e.player === p && "star" in e).star;
  const theirs = star(1 - seat), aiPick = star(seat);

  const plate = new Plate($("seat-plate"), sky, seat, {
    label: "Your view of the sky. Choose the star you think your partner picked.",
    onpick: (s) => finish(s.id),
  });
  $("seat-caption").textContent = "Your view. Your partner’s view is shifted, so a star near your top edge can be lower down in theirs.";
  $("seat-result").hidden = true;
  $("seat-ask").hidden = false;
  $("seat-next").textContent = "Skip this one";
  $("seat-next").classList.remove("main");
  const chat = $("seat-chat");
  chat.replaceChildren();
  game.events.filter((e) => e.text).forEach((e, i) => {
    const show = () => { chat.append(chatLine(e, names)); chat.scrollTop = chat.scrollHeight; };
    if (calm || i === 0) show(); else timers.push(setTimeout(show, i * 420));
  });

  async function finish(mine) {
    plate.lock();
    const won = mine === theirs, aiWon = aiPick === theirs;
    score.played++;
    score.you += won;
    score.ai += aiWon;
    plate.mark(mine, "me");
    $("seat-caption").textContent = "Both views, lined up. Faded stars are visible to only one of you.";
    await plate.line();
    plate.mark(theirs, "them", won ? 8 : 0);
    $("seat-ask").hidden = true;
    $("seat-verdict").textContent = won ? "Same star. You win." : "Different stars. You lose this one.";
    $("seat-detail").textContent = `${won ? "" : sky.shared.has(theirs) ? "Your partner’s pick is circled in blue. " : "Your partner picked a star you can’t see, circled in blue. "}`
      + `The AI in your seat ${aiWon ? "got it right" : "got it wrong"}. AI pairs won this sky ${sky.won} times out of ${sky.of}.`;
    $("seat-score").textContent = `You ${score.you} of ${score.played}. AI in your seat ${score.ai} of ${score.played}.`;
    $("seat-result").hidden = false;
    $("seat-next").textContent = "Next sky";
    $("seat-next").classList.add("main");
  }
}

$("seat-next").onclick = next;
next();
