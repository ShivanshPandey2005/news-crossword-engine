"""Player agent: three fixed personas, no memory between puzzles, never shown answers.

It gets a View (clues, lengths, letters already confirmed) and a `check` callback that only
says right or wrong, as a crossword app does. That is also what makes "misses in a row" countable.
"""
import re
from . import llm
from .text import Recall

PERSONAS = {   # persona: (topic read in full, description, misses in a row before giving up)
    "sports_fan": ("sports", "a sports fan who follows cricket, football and other sports", 3),
    "entertainment_fan": ("entertainment", "an entertainment fan who follows films, music and celebrities", 4),
    "current_affairs_fan": ("current_affairs", "a current affairs fan who follows politics, business and tech", 6)}
SCHEMA = {"type": "object", "properties": {"guesses": {"type": "array", "maxItems": 3, "items": {"type": "string"}}},
          "required": ["guesses"]}
PROMPT = """You are {who}, solving a crossword about today's news.
What this clue reminds you of from today's reading:
{memory}

Clue: {clue}
Answer: one word, {n} letters. Letters so far: {pattern}

Give up to 3 single-word guesses, best first, each exactly {n} letters. Use an empty list if you have no idea."""


def reading(edition, topic):
    """Full articles in the persona's topic (as passages); only headlines for everything else."""
    out = []
    for a in edition:
        out.append(a["title"])
        if a["topic"] == topic:
            sents = re.split(r"(?<=[.!?])\s+", a["body"])
            out += [" ".join(sents[i:i + 2]) for i in range(0, len(sents), 2)]
    return out


def play(persona, clues, edition, check):
    """clues: {id: {"clue", "cells"}}. check(id, guess) -> bool. Returns the play record."""
    topic, who, limit = PERSONAS[persona]
    memory = Recall(reading(edition, topic))
    recalled = {k: memory.top(c["clue"], 4) for k, c in clues.items()}
    letters, solved, attempts, streak = {}, set(), [], 0
    tried = {}                                        # word -> pattern at the last try
    pattern = lambda k: "".join(letters.get(tuple(c), "_") for c in clues[k]["cells"])
    while streak < limit:
        # A word is worth (another) try if it is new or a crossing has added a letter since.
        todo = [k for k in clues if k not in solved and tried.get(k) != pattern(k)]
        if not todo:
            break
        # Start with what feels most familiar; letters already in place help too.
        def appeal(k):
            p = pattern(k)
            return (recalled[k][0][0] if recalled[k] else 0) + 6 * (1 - p.count("_") / len(p))
        k = max(todo, key=lambda w: (w not in tried, appeal(w)))
        p = tried[k] = pattern(k)
        notes = "\n".join("- " + t[:400] for _, t in recalled[k]) or "- (nothing comes to mind)"
        reply = llm.ask(PROMPT.format(who=who, memory=notes, clue=clues[k]["clue"], n=len(p),
                                      pattern=" ".join(p)), SCHEMA, llm.PLAYER, max_tokens=80)
        old = {a["guess"] for a in attempts if a["word"] == k}
        guess = ""
        for g in reply.get("guesses") or []:
            g = re.sub(r"[^A-Z]", "", str(g).upper())  # anyone can see when a word does not fit
            if g not in old and re.fullmatch(p.replace("_", "[A-Z]"), g):
                guess = g
                break
        attempts.append({"word": k, "guess": guess})
        if guess and check(k, guess):
            solved.add(k)
            streak = 0
            letters.update({tuple(c): ch for c, ch in zip(clues[k]["cells"], guess)})
        else:
            streak += 1
    return {"persona": persona, "attempts": attempts, "gave_up": streak >= limit, "words_solved": len(solved)}
