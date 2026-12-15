# Decisions

1. **OneCommon is the main dataset, not PhotoBook.** It has real failures (23%) on thousands of different
   boards. PhotoBook's difficulty signal mostly comes from one effect. It is also text-only, so it is cheap.
2. **PhotoBook stays as a side test.** Does AI fall into the same one-sided-highlight trap people do?
3. **Portal 2 is cut.** 18 pairs and a 3D world: a lot of work for little evidence.
4. **Our game uses OneCommon's mechanic with a night-sky theme.** Dots become stars, two telescopes see
   overlapping patches of sky. What we learn from 6,760 human games should then carry over.
5. **AI pairs must beat simple board features,** not just chance. Otherwise the AI adds nothing.
6. **Predictions for our own game are committed to git before anyone plays.**
7. **One small Python package and numbered experiments.** Folders get created when needed, not up front.
