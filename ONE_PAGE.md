# A crossword engine that learns

**In short.** The engine runs five rounds unattended, and its estimates of what each persona can solve change after every
game. Those estimates do predict unseen games better than chance. I could not show that they lead to better puzzles than
the same engine without learning, and I found out why.

## Did it improve?

| Words solved | Round 1 | 2 | 3 | 4 | 5 | Final 1 | Final 2 | Final 3 |
|---|---|---|---|---|---|---|---|---|
| Sports fan | 5 | 7 | 5 | 6 | 7 | 7 | 6 | 8 |
| Entertainment fan | 6 | 6 | 5 | 5 | 8 | 6 | 7 | 6 |
| Current affairs fan | 7 | 5 | 5 | 5 | 7 | 7 | 6 | 5 |

In the finals, 5 of 9 plays land on 5-6 and every miss is too easy. Round scores mix learning with how hard a day's news
is, so I also ran an untrained creator on the same unseen days, with the same clue pool and player. Over 6 matched
puzzles, the learned creator's plays landed 0.56 words from the target on average and the untrained creator's 0.61. The
gain of 0.06 has a 95% bootstrap interval of -0.61 to +0.61. **That is a tie.** I planned 12 pairs; the free API quota ended the run at 6. Three of the six days were also used while designing the
engine; the other three are the final days, so the learned puzzles there are the finals themselves.

**Did it learn anything?** Yes. Its forecasts for the three finals, made before play, score a log loss of 0.41. Always
saying 50% scores 0.69, and always quoting the solve rate from the rounds scores 0.50.

**Why no better puzzles?** Replaying every recorded play showed that both creators made nearly the same puzzles. My planner hedges, so it
picks about five easy and two or three hard clues before it has learned anything. The learned creator also underrated
difficult words: where it gave less than an even chance, it predicted 32% and 54% were solved, so the finals came out easy.

## Key choices

- **Learning is a small statistical model, not a prompt that rewrites itself.** A Bayesian logistic regression estimates
  each persona's chance on a word from 8 features, such as clue level and own topic. Everything starts at 50%.
- **Difficulty is a dial.** Each answer gets an easy, tricky and hard clue. On one test grid, personas solved 20 of 24 with
  easy clues and 3 of 24 with hard ones. A random-restart search then picks words, clues and layout together.
- **Different models write and play.** Gemini 3.6 Flash writes, 3.1 Flash-Lite checks each clue against its article, and
  3.5 Flash-Lite plays, so no model solves its own clues.
- **News18** for the news: its robots.txt allows crawling and it lists every article by date.

## What I rejected

- **My first learner**, with 48 weights. It lurched between extremes ([log](outputs/first_attempt/improvement_log.md)) and
  predicted unseen rounds worse than a coin toss. I rebuilt it and started again on five new days.
- **Feeding "clues that worked" back into the prompt.** With so few plays, it praised weak clues.
- **Test-playing puzzles before release.** It would hit the target easily, but that is filtering, not learning.
- **Local 3B models.** They solved 0-3 of 8 words.

## What the creator learned

Easy clues get solved even off-topic (50% to 83% after round 1). Hard clues depend on whether the persona follows the topic
(69% on their own after round 2, 39% on another after round 3). Some beliefs still swing with the day ([log](outputs/improvement_log.md)).

## Where the player is unlike a person

It recalls everything it "read" perfectly, by word overlap. It knows far more than a typical sports fan. It never tires,
never enjoys a joke, and always answers the same way.

## Known weak spots

Final 1 has two words from one arrest and two from the Cuba strikes, and the clue for ODIS names another answer, MORTAZA. A few answers are dull
(DECEMBER, FEBRUARY) and a few clues flat (GANGULY). Grids have only 7 to 10 crossings. Learning
changes which clues get picked, not how they are written.
The clue checker sometimes returned incomplete replies, which this version treats as rejected clues, so some days had fewer
words to choose from. Next: fix those, and test on more days, since five rounds is little data to learn from.
