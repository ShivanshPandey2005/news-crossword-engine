# Improvement log

Written by `run.py loop`. Target: each persona solves 5 or 6 of 8.

## Round 1 (2026-12-15)

Solved: sports_fan 5, entertainment_fan 6, current_affairs_fan 7. Average distance from target: 0.33

Clues it chose: 5 easy, 0 tricky, 3 hard

Forecast made before the game: log loss 0.693, Brier 0.25 (always saying 50% scores 0.693 and 0.25; lower is better)

What happened, and what the creator changed for the next puzzle:

- sports_fan: predicted 4.0, solved 5 (on target)
- entertainment_fan: predicted 4.0, solved 6 (on target)
- current_affairs_fan: predicted 4.0, solved 7 (too easy)
- Changed its estimate for "easy clue on their own topic": 50% -> 90% chance of being solved
- Changed its estimate for "easy clue on another topic": 50% -> 83% chance of being solved
- Changed its estimate for "tricky clue on their own topic": 50% -> 76% chance of being solved
- Changed its estimate for "answer is an ordinary word": 50% -> 74% chance of being solved

## Round 2 (2026-12-16)

Solved: sports_fan 7, entertainment_fan 6, current_affairs_fan 5. Average distance from target: 0.33

Clues it chose: 5 easy, 0 tricky, 3 hard

Forecast made before the game: log loss 0.581, Brier 0.196 (always saying 50% scores 0.693 and 0.25; lower is better)

What happened, and what the creator changed for the next puzzle:

- sports_fan: predicted 5.4, solved 7 (too easy)
- entertainment_fan: predicted 5.6, solved 6 (on target)
- current_affairs_fan: predicted 5.9, solved 5 (on target)
- Changed its estimate for "hard clue on their own topic": 63% -> 69% chance of being solved
- Changed its estimate for "answer only in the article body": 71% -> 76% chance of being solved
- Changed its estimate for "answer printed in the headline": 70% -> 66% chance of being solved
- Changed its estimate for "answer is a name": 67% -> 69% chance of being solved

## Round 3 (2026-12-17)

Solved: sports_fan 5, entertainment_fan 5, current_affairs_fan 5. Average distance from target: 0.0

Clues it chose: 5 easy, 1 tricky, 2 hard

Forecast made before the game: log loss 0.566, Brier 0.177 (always saying 50% scores 0.693 and 0.25; lower is better)

What happened, and what the creator changed for the next puzzle:

- sports_fan: predicted 5.9, solved 5 (on target)
- entertainment_fan: predicted 5.9, solved 5 (on target)
- current_affairs_fan: predicted 5.8, solved 5 (on target)
- Changed its estimate for "answer is an ordinary word": 73% -> 62% chance of being solved
- Changed its estimate for "hard clue on another topic": 50% -> 39% chance of being solved
- Changed its estimate for "tricky clue on another topic": 61% -> 50% chance of being solved
- Changed its estimate for "answer printed in the headline": 66% -> 59% chance of being solved

## Round 4 (2026-12-18)

Solved: sports_fan 6, entertainment_fan 5, current_affairs_fan 5. Average distance from target: 0.0

Clues it chose: 5 easy, 1 tricky, 2 hard

Forecast made before the game: log loss 0.352, Brier 0.1 (always saying 50% scores 0.693 and 0.25; lower is better)

What happened, and what the creator changed for the next puzzle:

- sports_fan: predicted 5.5, solved 6 (on target)
- entertainment_fan: predicted 5.4, solved 5 (on target)
- current_affairs_fan: predicted 5.6, solved 5 (on target)
- Changed its estimate for "tricky clue on another topic": 50% -> 43% chance of being solved
- Changed its estimate for "answer printed in the headline": 59% -> 52% chance of being solved
- Changed its estimate for "tricky clue on their own topic": 75% -> 68% chance of being solved
- Changed its estimate for "answer is an ordinary word": 62% -> 55% chance of being solved

## Round 5 (2026-12-19)

Solved: sports_fan 7, entertainment_fan 8, current_affairs_fan 7. Average distance from target: 1.33

Clues it chose: 5 easy, 1 tricky, 2 hard

Forecast made before the game: log loss 0.338, Brier 0.104 (always saying 50% scores 0.693 and 0.25; lower is better)

What happened, and what the creator changed for the next puzzle:

- sports_fan: predicted 5.8, solved 7 (too easy)
- entertainment_fan: predicted 5.4, solved 8 (too easy)
- current_affairs_fan: predicted 5.5, solved 7 (too easy)
- Changed its estimate for "tricky clue on another topic": 43% -> 54% chance of being solved
- Changed its estimate for "tricky clue on their own topic": 68% -> 79% chance of being solved
- Changed its estimate for "answer is an ordinary word": 55% -> 65% chance of being solved
- Changed its estimate for "hard clue on their own topic": 60% -> 69% chance of being solved

## Did the learner beat a coin toss?

Rounds 2 to 5, 96 words forecast before they were played: log loss 0.459 against 0.693, Brier 0.144 against 0.25.

A harder baseline, always quoting the share of words solved so far: log loss 0.583, Brier 0.196.
