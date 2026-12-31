# Improvement log

Written by `run.py loop`. Target: each persona solves 5 or 6 of 8.

## Round 1 (2026-12-23)

Solved: sports_fan 4, entertainment_fan 2, current_affairs_fan 3. Average distance from target: 2.0

What the creator changed:

- sports_fan: predicted 4.0, solved 4 (too hard). Now believes: current_affairs makes words harder than thought (-1.42); sports makes words easier than thought (+1.32); long_answer makes words harder than thought (-0.71)
- entertainment_fan: predicted 4.0, solved 2 (too hard). Now believes: current_affairs makes words harder than thought (-1.21); entertainment makes words easier than thought (+1.11); easy_clue makes words harder than thought (-0.91)
- current_affairs_fan: predicted 4.0, solved 3 (too hard). Now believes: long_answer makes words harder than thought (-1.10); easy_clue makes words harder than thought (-1.02); sports makes words easier than thought (+0.94)
- Clue prompt now shows 4 clues that worked and 2 that nobody solved

## Round 2 (2026-12-24)

Solved: sports_fan 2, entertainment_fan 2, current_affairs_fan 2. Average distance from target: 3.0

What the creator changed:

- sports_fan: predicted 4.6, solved 2 (too hard). Now believes: clue_echoes_headline makes words easier than thought (+0.72); is_name makes words easier than thought (+0.70); answer_in_headline makes words easier than thought (+0.63)
- entertainment_fan: predicted 4.2, solved 2 (too hard). Now believes: current_affairs makes words easier than thought (+1.24); sports makes words harder than thought (-1.07); long_answer makes words easier than thought (+0.79)
- current_affairs_fan: predicted 5.4, solved 2 (too hard). Now believes: clue_echoes_headline makes words easier than thought (+1.16); current_affairs makes words easier than thought (+0.92); sports makes words harder than thought (-0.92)
- Clue prompt now shows 4 clues that worked and 3 that nobody solved

## Round 3 (2026-12-25)

Solved: sports_fan 7, entertainment_fan 8, current_affairs_fan 7. Average distance from target: 1.33

What the creator changed:

- sports_fan: predicted 5.1, solved 7 (too easy). Now believes: answer_in_headline makes words easier than thought (+0.86); easy_clue makes words harder than thought (-0.59); current_affairs makes words easier than thought (+0.51)
- entertainment_fan: predicted 2.8, solved 8 (too easy). Now believes: answer_in_headline makes words easier than thought (+1.45); base makes words easier than thought (+0.97); easy_clue makes words harder than thought (-0.91)
- current_affairs_fan: predicted 3.7, solved 7 (too easy). Now believes: answer_in_headline makes words easier than thought (+1.00); easy_clue makes words harder than thought (-0.72); base makes words easier than thought (+0.37)
- Clue prompt now shows 4 clues that worked and 3 that nobody solved

## Round 4 (2026-12-26)

Solved: sports_fan 3, entertainment_fan 4, current_affairs_fan 5. Average distance from target: 1.0

What the creator changed:

- sports_fan: predicted 5.9, solved 3 (too hard). Now believes: is_name makes words harder than thought (-1.90); clue_echoes_article makes words easier than thought (+1.45); long_answer makes words easier than thought (+0.98)
- entertainment_fan: predicted 5.0, solved 4 (too hard). Now believes: clue_echoes_article makes words easier than thought (+1.52); is_name makes words harder than thought (-1.03); current_affairs makes words harder than thought (-0.60)
- current_affairs_fan: predicted 5.3, solved 5 (on target). Now believes: clue_echoes_article makes words easier than thought (+1.14); is_name makes words harder than thought (-0.77); answer_in_headline makes words easier than thought (+0.69)
- Clue prompt now shows 4 clues that worked and 3 that nobody solved

## Round 5 (2026-12-27)

Solved: sports_fan 8, entertainment_fan 8, current_affairs_fan 8. Average distance from target: 2.0

What the creator changed:

- sports_fan: predicted 5.5, solved 8 (too easy). Now believes: easy_clue makes words easier than thought (+1.33); hard_clue makes words harder than thought (-0.66); crossed_letters makes words easier than thought (+0.52)
- entertainment_fan: predicted 5.3, solved 8 (too easy). Now believes: easy_clue makes words easier than thought (+1.38); hard_clue makes words harder than thought (-0.67); crossed_letters makes words easier than thought (+0.52)
- current_affairs_fan: predicted 5.6, solved 8 (too easy). Now believes: easy_clue makes words easier than thought (+1.20); hard_clue makes words harder than thought (-0.63); clue_echoes_headline makes words harder than thought (-0.62)
- Clue prompt now shows 4 clues that worked and 3 that nobody solved
