"""Offline tests, no network or model: python -m unittest"""
import inspect, json, random, unittest
from pathlib import Path
from unittest import mock
import check_puzzle
from crossword import creator, grid, learner, llm, player
from crossword.learner import PERSONAS

WORDS = """KOHLI GILL BUMRAH STOKES TROPHY WICKET SERIES CAPTAIN BUDGET PUNJAB TRIBAL SESSION PARTY LANKA KASHMIR
GOVINDA TRAILER FINALE KING RAMAYANA SALMAN MYSAA ASANSOL PARCEL MERGER TARIFF ROCKET SENSEX MEDAL STADIUM""".split()
TOPICS = ("sports", "entertainment", "current_affairs")


def items():
    out = []
    for n, w in enumerate(WORDS):
        it = creator.Item(w, n, TOPICS[n % 3])
        x = lambda kind: [1.0, 0.0, 0.0, 0.5, 1.0, float(kind == "easy"), float(kind == "hard"), 0.0]
        it.clues = [{"text": f"{k} clue", "kind": k, "score": 4, "x": x(k)} for k in creator.KINDS]
        out.append(it)
    return out


class Engine(unittest.TestCase):
    def test_every_grid_passes_the_official_checker(self):
        rng, made = random.Random(0), 0
        for _ in range(2000):
            got = grid.build(items(), rng)
            if not got:
                continue
            made += 1
            rows, ids = grid.number(*got)
            p = {"puzzle_id": "t", "news_date": "2026-12-20", "grid": rows, "words": [
                {"id": k, "direction": "down" if dr else "across", "row": r + 1, "col": c + 1, "answer": i.answer,
                 "clue": "-", "topic": i.topic, "source": {"url": "http://x", "published_date": "2026-12-20"}}
                for k, (i, r, c, dr, dc) in ids.items()],
                "plays": [{"persona": q, "attempts": [], "gave_up": False, "words_solved": 0} for q in PERSONAS]}
            self.assertEqual(check_puzzle.check(p), [])
        self.assertGreater(made, 50)

    def test_untrained_creator_knows_nothing(self):
        w = learner.fit([])
        self.assertTrue(all(learner.predict(w, q, items()[0].clues[0]["x"]) == 0.5 for q in PERSONAS))

    def test_learner_finds_that_hard_clues_are_hard(self):
        easy, hard = items()[0].clues[0]["x"], items()[0].clues[2]["x"]
        w = learner.fit([(q, easy, 1) for q in PERSONAS] * 5 + [(q, hard, 0) for q in PERSONAS] * 5)
        for q in PERSONAS:
            self.assertGreater(learner.predict(w, q, easy), learner.predict(w, q, hard) + 0.3)

    def test_planner_hedges(self):
        """Knowing easy ~ always solved and hard ~ never solved, the plan should mix them."""
        easy, hard = items()[0].clues[0]["x"], items()[0].clues[2]["x"]
        m = learner.fit([(q, easy, 1) for q in PERSONAS] * 20 + [(q, hard, 0) for q in PERSONAS] * 20)
        rng, placed = random.Random(1), None
        while not placed:
            placed = grid.build(items(), rng)
        _, pick, _ = creator.Planner(m).choose(placed[0])
        kinds = [w[0].clues[j]["kind"] for w, j in zip(placed[0], pick)]
        self.assertTrue(1 <= kinds.count("hard") <= 4, kinds)

    def test_creator_never_uses_the_player(self):
        """Building a puzzle calls only the writing and checking models, and never touches the player module."""
        asked = []

        def fake(prompt, schema, model, **kw):
            asked.append(model)
            if "Allowed answers" in prompt:
                return {"items": [{"article": n, "answer": w, **{k + "_clue": "Seen near the old harbour" for k in creator.KINDS}}
                                  for n, w in enumerate(WORDS)]}
            return {"answers": [{"number": n, "answer": w, "score": 4} for n, w in enumerate(
                [w for w in order for _ in creator.KINDS], 1)]}
        news = [{"id": n, "topic": TOPICS[n % 3], "title": f"{w.title()} seen", "body": f"{w.title()} was near the old harbour. " * 3, "url": "http://x"}
                for n, w in enumerate(WORDS)]
        order = [WORDS[n] for t in range(3) for n in range(t, len(WORDS), 3)]
        with mock.patch.object(llm, "ask", fake), mock.patch.object(llm, "BATCH", 100), \
                mock.patch.object(llm, "CREATOR", "writer"), mock.patch.object(llm, "CHECKER", "checker"), \
                mock.patch.object(llm, "PLAYER", "player"), mock.patch.object(creator, "ARTICLES_PER_TOPIC", 10), \
                mock.patch.object(creator, "verify", lambda items, byid: [c.update(score=4) for i in items for c in i.clues] and items):
            puzzle, _ = creator.create(news, "2026-12-20", "t", creator.new_state(), tries=600)
        self.assertEqual(len(puzzle["words"]), 8)
        self.assertEqual(puzzle["plays"], [])
        self.assertNotIn("player", asked)
        self.assertNotIn("player", inspect.getsource(creator).split('"""')[2])

    def test_learning_depends_only_on_attempts(self):
        x = {q: items()[0].clues[0]["x"] for q in PERSONAS}
        puzzle = {"words": [{"id": "1A", "answer": "KOHLI"}], "plays": [
            {"persona": q, "attempts": [{"word": "1A", "guess": g}], "gave_up": False, "words_solved": int(g == "KOHLI")}
            for q, g in zip(PERSONAS, ("KOHLI", "", "SMITH"))]}
        notes = {"words": {"1A": {"x": x}}, "expected": dict.fromkeys(PERSONAS, 1)}
        state, _ = creator.learn(creator.new_state(), puzzle, notes)
        self.assertEqual([r[2] for r in state["rows"]], [1, 0, 0])

    def test_personas_match_the_brief(self):
        self.assertEqual({k: (v[0], v[2]) for k, v in player.PERSONAS.items()}, {
            "sports_fan": ("sports", 3), "entertainment_fan": ("entertainment", 4), "current_affairs_fan": ("current_affairs", 6)})

    def test_player_is_never_sent_an_answer(self):
        sent = []
        clues = {"1A": {"clue": "Run machine", "cells": [(1, i) for i in range(1, 6)]}}
        with mock.patch.object(llm, "ask", lambda prompt, *a, **k: sent.append(prompt) or {"guesses": ["WRONG"]}):
            r = player.play("sports_fan", clues, [{"topic": "sports", "title": "Match ends", "body": "It rained."}], lambda k, g: g == "KOHLI")
        self.assertTrue(sent and all("KOHLI" not in p.upper() for p in sent))
        self.assertEqual(r["words_solved"], 0)

    def test_band_probability(self):
        self.assertAlmostEqual(learner.in_band([1] * 5 + [0] * 3), 1)
        self.assertAlmostEqual(learner.in_band([1] * 8), 0)

    def test_persona_reads_only_headlines_outside_its_topic(self):
        news = [{"topic": "sports", "title": "S", "body": "Sports body."}, {"topic": "entertainment", "title": "E", "body": "Film body."}]
        self.assertEqual(player.reading(news, "sports"), ["S", "Sports body.", "E"])

    def test_half_names_are_skipped_but_surnames_kept(self):
        a = {"title": "Kohli Shines As India Beat Sri Lanka", "body": "Virat Kohli was superb. Kohli hit 90. Sri Lanka lost. "
             "Sri Lanka will meet India again. Virat Kohli rests."}
        words, names = creator.allowed_answers(a)
        self.assertIn("kohli", words)
        self.assertIn("kohli", names)
        self.assertNotIn("sri", words)
        self.assertNotIn("virat", words)

    def test_clue_leak_is_rejected(self):
        a = {"title": "Stokes named captain", "body": "Ben Stokes will lead the team."}
        self.assertFalse(creator.clue_ok("Stokes will lead the team next", "stokes", a))
        self.assertTrue(creator.clue_ok("Ben who will lead the team", "stokes", a))

    def test_submitted_log_follows_from_the_recorded_plays(self):
        """Repeat all five learning steps from outputs/: same predictions, same changes, same final state."""
        load = lambda f: json.loads(Path("outputs", f).read_text(encoding="utf-8"))
        final, state = load("creator_state.json"), creator.new_state()
        for entry in load("improvement_log.json"):
            puzzle, model = load(f"rounds/round-{entry['round']}.json"), learner.fit(state["rows"])
            rows, notes = iter(final["rows"][len(state["rows"]):]), {}
            for play in puzzle["plays"]:
                for wid in dict.fromkeys(a["word"] for a in play["attempts"]):
                    notes.setdefault(wid, {"x": {}})["x"][play["persona"]] = next(rows)[1]
            expected = {who: round(sum(round(learner.predict(model, who, n["x"][who]), 2) for n in notes.values()), 1)
                        for who in PERSONAS}
            self.assertEqual(expected, entry["creator_expected"])
            state, changes = creator.learn(state, puzzle, {"words": notes, "expected": expected})
            self.assertEqual(changes, entry["changes"])
        self.assertEqual(state, final)


if __name__ == "__main__":
    unittest.main()
