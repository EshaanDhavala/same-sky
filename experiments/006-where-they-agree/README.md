# 006: where do the AI and people agree?

Looking around after the misses in 003 and 005, on the same 774 dev boards. This is not a test and proves nothing on its own.

**What it shows**

- **The AI finds hard boards for the same reasons people do.** On the six board facts shown (of the 17 the baseline
  uses), AI losses and human losses always lean the same way: fewer shared dots, views shifted further, and
  eye-catching dots only one player can see.
- **Its ranking is useful.** People failed 9% of the fifth of boards the AI found safest and 39% of the fifth it found
  riskiest.
- **But it mostly knows what the simple facts already say,** which is why adding it to them gains so little. The AI leans
  on those facts much harder than people do. Shared dots: -0.57 for the AI, -0.20 for people.
- **More games will not fix it.** At 50 games a board the AI's risk is already 85-97% reliable.

Each board was played by about one human pair, so much of human failure may be luck that no method could predict. We
cannot measure how much.

Run: `python run.py` (needs the games from 003 and 005).
