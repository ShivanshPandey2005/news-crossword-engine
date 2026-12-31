"""Crossword engine. Standard library only.

  python run.py loop                 5 rounds with automatic learning between them
  python run.py final                the learned creator on 3 unseen days -> final-1..3.json
  python run.py evaluate             learned vs untrained creator on the same unseen days
  python run.py replay               repeat the submitted run from outputs/: no network, no key
Dates default to the days before today; override with --days 2026-12-23 2026-12-24 ...
"""
import argparse, json, math, random, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
import check_puzzle
from crossword import creator, llm
from crossword.news import edition
from crossword.player import PERSONAS, play

OUT = Path("outputs")
STATE = OUT / "creator_state.json"


def play_all(puzzle, news):
    """The referee: holds the answers, shows each persona only clues and shapes."""
    answers = {w["id"]: w["answer"] for w in puzzle["words"]}
    clues = {w["id"]: {"clue": w["clue"], "cells": [
        (w["row"] + i * (w["direction"] == "down"), w["col"] + i * (w["direction"] == "across"))
        for i in range(len(w["answer"]))]} for w in puzzle["words"]}
    with ThreadPoolExecutor(3 if llm.BASE else 1) as pool:        # personas never see each other's play
        puzzle["plays"] = list(pool.map(lambda p: play(p, clues, news, lambda k, g: answers[k] == g), PERSONAS))
    errors = check_puzzle.check(puzzle)
    if errors:
        raise RuntimeError(f"{puzzle['puzzle_id']} fails check_puzzle.py: {errors}")
    return {p["persona"]: p["words_solved"] for p in puzzle["plays"]}


def miss(solved):
    """Average distance from the 5-6 target band; 0 is perfect."""
    return round(sum(max(5 - s, s - 6, 0) for s in solved.values()) / len(solved), 2)


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def forecast(pairs):
    """How good were the chances the creator gave before the game? Always saying 50% scores 0.693 and 0.25."""
    pairs = [(min(max(p, 0.01), 0.99), y) for p, y in pairs]
    return {"words": len(pairs), "log_loss": round(-sum(math.log(p if y else 1 - p) for p, y in pairs) / len(pairs), 3),
            "brier": round(sum((p - y) ** 2 for p, y in pairs) / len(pairs), 3)}


def solve_rate(state):
    """Share of all words solved so far: a forecast that knows the average but nothing about clues or personas."""
    return sum(r[2] for r in state["rows"]) / len(state["rows"])


def outcomes(puzzle, notes):
    """(chance given before the game, solved?) for every word and persona."""
    answers = {w["id"]: w["answer"] for w in puzzle["words"]}
    return [(n["p"][p["persona"]], any(a["word"] == wid and a["guess"] == answers[wid] for a in p["attempts"]))
            for p in puzzle["plays"] for wid, n in notes["words"].items()]


def keep_pool(day, notes):
    """The checked clues each puzzle was planned from (no article text), so `replay` can plan it again."""
    path = OUT / "pools" / f"{day}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(notes["pool"], ensure_ascii=False) + "\n", encoding="utf-8")


def make(day, pid, state, seed=0):
    news = edition(day)
    puzzle, notes = creator.create(news, day, pid, state, seed)
    return puzzle, notes, play_all(puzzle, news)


def loop(days):
    state, log, later, naive = creator.new_state(), [], [], []
    for n, day in enumerate(days, 1):
        t = time.time()
        puzzle, notes, solved = make(day, f"round-{n}", state)
        if n > 1:                                      # round 1 is 50% by design, so it proves nothing
            later += outcomes(puzzle, notes)
            naive += [(solve_rate(state), y) for _, y in outcomes(puzzle, notes)]
        state, changes = creator.learn(state, puzzle, notes)
        save(OUT / "rounds" / f"round-{n}.json", puzzle)
        keep_pool(day, notes)
        log.append({"round": n, "news_date": day, "words_solved": solved, "distance_from_target": miss(solved),
                    "creator_expected": notes["expected"], "clue_mix": {k: sum(w["kind"] == k for w in notes["words"].values())
                                                                        for k in creator.KINDS},
                    "forecast": forecast(outcomes(puzzle, notes)), "changes": changes})
        save(OUT / "improvement_log.json", log)
        save(STATE, state)
        md = ["# Improvement log", "", "Written by `run.py loop`. Target: each persona solves 5 or 6 of 8.", ""]
        for e in log:
            md += [f"## Round {e['round']} ({e['news_date']})", "",
                   "Solved: " + ", ".join(f"{k} {v}" for k, v in e["words_solved"].items())
                   + f". Average distance from target: {e['distance_from_target']}", "",
                   "Clues it chose: " + ", ".join(f"{v} {k}" for k, v in e["clue_mix"].items()), "", f"Forecast made before the game: log loss {e['forecast']['log_loss']}, Brier {e['forecast']['brier']}"
                   " (always saying 50% scores 0.693 and 0.25; lower is better)", "",
                   "What happened, and what the creator changed for the next puzzle:", ""]
            md += [f"- {c}" for c in e["changes"]] + [""]
        if later:
            f, g = forecast(later), forecast(naive)
            md += ["## Did the learner beat a coin toss?", "",
                   f"Rounds 2 to {n}, {f['words']} words forecast before they were played: log loss {f['log_loss']} against 0.693, "
                   f"Brier {f['brier']} against 0.25.", "",
                   f"A harder baseline, always quoting the share of words solved so far: log loss {g['log_loss']}, Brier {g['brier']}.", ""]
        (OUT / "improvement_log.md").write_text("\n".join(md), encoding="utf-8")
        print(f"round {n} {day} {solved} miss={miss(solved)} ({time.time() - t:.0f}s)", flush=True)


def unseen(days):
    if not STATE.exists():
        sys.exit("nothing learned yet: run `python run.py loop` first")
    seen = {e["news_date"] for e in json.loads((OUT / "improvement_log.json").read_text())}
    if seen & set(days):
        sys.exit(f"these days were used for learning: {sorted(seen & set(days))}")


def final(days):
    unseen(days)
    state = json.loads(STATE.read_text())
    for n, day in enumerate(days, 1):
        puzzle, notes, solved = make(day, f"final-{n}", state)
        save(OUT / f"final-{n}.json", puzzle)
        keep_pool(day, notes)
        print(f"final-{n} {day} {solved} miss={miss(solved)} PASS", flush=True)


def replay():
    """Plan every submitted puzzle again from its saved clues, referee the recorded guesses, and learn again."""
    load = lambda f: json.loads((OUT / f).read_text(encoding="utf-8"))
    log, state, held_out = load("improvement_log.json"), creator.new_state(), []
    finals = sorted(OUT.glob("final-*.json"))
    for name in [f"rounds/round-{e['round']}.json" for e in log] + [f.name for f in finals]:
        saved = load(name)
        pool = load(f"pools/{saved['news_date']}.json")
        puzzle, notes = creator.create(pool["articles"], saved["news_date"], saved["puzzle_id"], state, pool=pool)
        puzzle["plays"] = saved["plays"]
        errors = check_puzzle.check(puzzle)
        if puzzle != saved or errors:
            sys.exit(f"{name}: DIFFERENT from the submitted puzzle {errors}")
        if name.startswith("rounds"):
            state, changes = creator.learn(state, puzzle, notes)
            if changes != log[state["rounds_seen"] - 1]["changes"]:
                sys.exit(f"{name}: learned something DIFFERENT from the log")
        else:
            held_out += outcomes(puzzle, notes)
        print(f"{name}: same puzzle, passes check_puzzle.py", {p["persona"]: p["words_solved"] for p in puzzle["plays"]}, flush=True)
    if state != load("creator_state.json"):
        sys.exit("final creator state is DIFFERENT")
    print("creator state and log: same")
    print("forecasts on the finals, never learned from:", forecast(held_out), "(always 50%: 0.693 and 0.25)")
    print("  always quoting the solve rate in the rounds:", forecast([(solve_rate(state), y) for _, y in held_out]))


def bootstrap(gains, n=10000):
    """95% interval for the mean gain, resampling whole puzzle pairs (one puzzle's three plays are not independent)."""
    rng = random.Random(0)
    means = sorted(sum(rng.choices(gains, k=len(gains))) / len(gains) for _ in range(n))
    return [round(means[int(n * q)], 3) for q in (0.025, 0.975)]


def summarise(rows, planned, stopped):
    keys = [{(x["day"], x["seed"]) for x in rows if x["creator"] == c} for c in ("untrained", "learned")]
    pairs = keys[0] & keys[1]                          # only days both creators finished
    summary = {"complete": stopped is None, "stopped_by": stopped, "pairs": len(pairs), "pairs_planned": planned}
    far = {}
    for name in ("untrained", "learned"):
        r = [x for x in rows if x["creator"] == name and (x["day"], x["seed"]) in pairs]
        plays = [s for x in r for s in x["words_solved"].values()]
        far[name] = {(x["day"], x["seed"]): sum(max(5 - s, s - 6, 0) for s in x["words_solved"].values()) / 3 for x in r}
        if plays:
            summary[name] = {"plays": len(plays), "plays_on_target": sum(s in (5, 6) for s in plays),
                             "mean_distance": round(sum(max(5 - s, s - 6, 0) for s in plays) / len(plays), 3),
                             "mean_solved": round(sum(plays) / len(plays), 2)}
    if pairs:
        gains = [far["untrained"][k] - far["learned"][k] for k in sorted(pairs)]
        summary["distance_saved_by_learning"] = {"mean": round(sum(gains) / len(gains), 3), "bootstrap_95": bootstrap(gains)}
    return summary


def evaluate(days, seeds):
    """Same days, same clue pool, same player, same code. The only difference is what the loop learned."""
    unseen(days)
    learned, rows, stopped = json.loads(STATE.read_text()), [], None
    try:
        for seed in range(seeds):
            for day in days:
                for name, state in (("untrained", creator.new_state()), ("learned", learned)):
                    _, _, solved = make(day, "eval", state, seed)
                    rows.append({"creator": name, "day": day, "seed": seed, "words_solved": solved, "distance": miss(solved)})
                    print(rows[-1], flush=True)
    except RuntimeError as err:                        # usually a daily quota: report what we have, and say so
        stopped = str(err)
    summary = summarise(rows, len(days) * seeds, stopped)
    save(OUT / "evaluation.json", {"summary": summary, "puzzles": rows})
    print(json.dumps(summary, indent=2))
    if stopped:
        sys.exit("comparison incomplete; run the same command again later and it resumes from saved replies")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["loop", "final", "evaluate", "replay"])
    ap.add_argument("--days", nargs="+")
    ap.add_argument("--seeds", type=int, default=2)
    a = ap.parse_args()
    if a.command == "replay":
        sys.exit(replay())
    ago = lambda *ns: [str(date.today() - timedelta(n)) for n in ns]
    days = a.days or (ago(8, 7, 6, 5, 4) if a.command == "loop" else ago(3, 2, 1))
    print(f"creator={llm.CREATOR} player={llm.PLAYER} days={days}", flush=True)
    {"loop": loop, "final": final}[a.command](days) if a.command != "evaluate" else evaluate(days, a.seeds)
