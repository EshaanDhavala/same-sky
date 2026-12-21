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
8. **AI players get words, not numbers.** Shared dots have identical size and shade values in both views, so
   raw numbers would let AIs match dots in a way no person could. They see "small, dark gray" instead.
9. **Messages that quote private dot numbers or coordinates are blocked,** and the player has to try again.
10. **The theme is old astronomy photos: dark stars on light plates.** Real photographic plates are negatives,
    so this keeps human chat like "the big black one" correct on screen.
11. **Local models first.** They are free and Qwen3.5 runs on the laptop through llama.cpp. Claude stays an option.
12. **The public site only shows boards we generated,** never OneCommon's.
13. **Both players must speak before anyone picks.** AI pairs kept picking after one message. In 6,732 of 6,759
    human games both people spoke first.
14. **Broken-off games are counted separately,** never as failed puzzles.
15. **Talk or pick is decided before the message is written,** and a player can say which dot it is picking. In
    72% of human games the first person to pick also sent the last message.
16. **Bulk games and training run on Kaggle's free GPUs.** Uploads are private. For games we send boards only,
    never whether people won.
17. **The baseline is the strongest simple model we found,** not the first one. Beating a weak one proves nothing.
18. **The model trained on human games uses their plain chat format:** no rules prompt, no private thoughts.
    It learns from lost games too, because the goal is to play like people, mistakes included.
19. **No "thinking" mode for the small model.** With it on, all 40 trial games hit the 4,000-token reply limit
    before the model finished a turn.
20. **Fine-tune Qwen3 4B, not its base version.** The base version's stop marker is blank, so it could not learn
    to end a message. Training now refuses to start if the marker is not unique.
21. **Choose the AI's randomness by its win rate on our own boards,** not by how well it predicts human failure. Tuning
    on the human answers would flatter the result.
22. **PhotoBook's real rounds were not played,** because the free models failed a limit set beforehand. A trap result
    from players who cannot play the game would mean nothing.
23. **The locked boards are opened in two halves.** The owner wants to test today's AI now and a bigger one later. Each
    gets boards it has never touched. The price is a wider margin of error on each test.
24. **The bigger AI is Qwen3 14B, the biggest we have shown can train on Kaggle's free GPUs.** It is the last model
    version we try on the dev boards. Trying until one passes would only find luck.
25. **The public site shows the first clean games on each sky, not the best ones.** A game is left out only if a message
    is rude, looks personal, or copies a whole human message of 45 letters or more. Of 20,000 games, 20 were, all for copying.
26. **The two-player mode has no server and records nothing.** Collecting human games would need consent and the owner's OK.
27. **The 400 skies on the site are public,** so phase 4 must use fresh boards, not seeds 3000-3399.
28. **The bigger AI's batches run in two halves.** The first full training ran out of GPU memory at step 150 of 2,144. Each
    batch of 4 now runs as two pieces of 2, weighted so the update is the same as before, so the rules in 008 still hold.
    A test on the 240 longest chats peaked at 14.2 of 14.6 GB without failing.
29. **The project is now "why doesn't this work?"** The owner chose this on 2026-12-21 after the bigger AI also missed.
    We keep the original bar and results as they are, and explain them instead of trying more models.
