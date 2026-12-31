# A crossword engine that learns

Two agents. The **creator** turns one day's news into a 9×9, 8-word crossword. The **player** solves it as three
fixed personas. The creator improves from nothing but how the player played, aiming for every persona to solve 5 or 6.

See [ONE_PAGE.md](ONE_PAGE.md) for choices and results, and [outputs/improvement_log.md](outputs/improvement_log.md)
for what it learned. To play the puzzles yourself, open `outputs/play.html` in a browser.

## Run it

Needs Python 3.9+ (`python3` on a Mac) and nothing else: there are no packages to install.

```bash
cp .env.example .env        # paste a Gemini API key (or point it at any OpenAI-compatible API)
python run.py loop          # all 5 rounds, learning on its own in between
python run.py final         # the learned creator on 3 unseen days -> outputs/final-1..3.json
python run.py evaluate      # learned vs untrained creator on the same unseen days
python make_page.py         # outputs/play.html
python check_puzzle.py outputs/final-*.json
python -m unittest          # offline tests
```

By default `loop` uses the days from 8 to 4 days ago, and `final` the last 3. Choose others with
`--days 2026-12-15 2026-12-16 ...`. `final` and `evaluate` refuse any day the loop learned from.

A puzzle takes 2-3 minutes on Gemini's free tier, mostly waiting on rate limits. Replies are cached in `data/`, so an
interrupted run picks up where it stopped. If a daily quota runs out, the run stops and names the quota; run the same
command again after it resets. One full `loop` + `final` + `evaluate` needs more than one day of free quota.

## Check the submitted run without a key

```bash
python run.py replay        # about 15 seconds: no key, no network
```

This plans all eight puzzles again from their saved clues (`outputs/pools/`), checks that each one matches the submitted
file, puts the recorded guesses through the learner, and confirms it reaches the same log and final state. It does not
fetch news or call a model.

To repeat those parts too, with the models' saved answers in `replies.json` (about three minutes, still no key):

```bash
cp .env.example .env        # leave the key empty
python run.py loop --days 2026-12-15 2026-12-16 2026-12-17 2026-12-18 2026-12-19
python run.py final --days 2026-12-28 2026-12-29 2026-12-30
git status --short outputs  # prints nothing: every file came out the same
```

This downloads the articles from News18, which refuses some networks; if so, the run says so and points to `replay`. If
an article has been edited since, the request no longer matches and the run asks for a key. Other days call the models live.

## How it works

```
news.py     a day's edition: up to 42 real articles, 14 per topic, checked against their publish date
creator.py  1. write     one request: 3 answers per article, each with an easy, tricky and hard clue
            2. verify    open-book check: does the clue lead back to the answer? would an editor print it?
            3. plan      2,500 random grid attempts; keep the best chance of all personas landing on 5-6
            4. learn     add who solved what, refit, plan the next puzzle with the new estimates
learner.py  the solver model: a small Bayesian logistic regression that starts out knowing nothing
grid.py     fits 8 connected words in 9×9 with no accidental words
player.py   three personas; each recalls only what it would have read, then guesses
run.py      referee, rounds, logs and the learned-vs-untrained comparison
```

**What the player can see.** Clues, word lengths and letters it has already confirmed. The referee in `run.py` holds the
answers and replies only "right" or "wrong", like the check button in a crossword app. Outside its own topic a persona
has only headlines. It keeps nothing between puzzles.

**What the creator can see.** The attempts, after the game. It never test-plays a puzzle before release, and never sees
what a persona read or recalled.

News comes from News18's public dated sitemap. Article text stays in the git-ignored `data/` folder; the repo has only
headlines, links, and the models' clues and guesses.
