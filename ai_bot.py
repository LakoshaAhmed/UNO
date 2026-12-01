# ============================================================
# AI BOT
# A computer player that asks an LLM which card to play, using
# Groq's free API. How one turn works:
#   1. Describe the game in words (the prompt).
#   2. Send it to Groq in a background thread, so the window
#      does not freeze while the AI is thinking.
#   3. Check the answer: it must be one of the cards we are allowed
#      to play. If the answer is wrong, or the API fails, the
#      algorithmic bot (bot.py) makes this move instead.
# Only Python's standard library is used, so nothing to install.
# ============================================================
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request

import bot
from cards import Deck
from settings import (AI_KEY_ENV, AI_API_URL, AI_MODEL, AI_REASONING, AI_MAX_TOKENS,
                      AI_TIMEOUT, AI_MAX_FAILURES, AI_WAIT_IF_LIMITED, AI_REASON_LENGTH)


# ---------------- the prompt we give the AI ----------------
SYSTEM_PROMPT = """You are playing the card game UNO and you want to win.

Rules:
- You can play a card if it has the current color, or the same value as the top card, or if it is a Wild card.
- Skip: the next player misses their turn.
- Reverse: the direction changes. With 2 players it works like Skip.
- Draw Two: the next player draws 2 cards and misses their turn.
- Wild: you choose the new color.
- Wild Draw Four: you choose the new color, and the next player draws 4 cards and misses their turn.
- The first player with no cards left wins.

Good strategy:
- Stay in the color you have the most cards of.
- Keep Wild cards for when you have no other good move.
- If the next player has very few cards, attack them with Skip, Draw Two or Wild Draw Four.
- When you choose a color, choose the one you have the most cards of.

You get the game state and a numbered list of the cards you are allowed to play. Choose one.
Answer in JSON: {"card": <number from the list>, "color": "<Red, Green, Blue or Yellow for a Wild card, otherwise null>", "reason": "<why, at most 6 words>"}"""

# Forces the answer into exactly this shape (Groq "structured outputs").
ANSWER_FORMAT = {
    "type": "json_schema",
    "json_schema": {
        "name": "uno_move",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "card": {"type": "integer"},
                "color": {"type": ["string", "null"]},
                "reason": {"type": "string"},
            },
            "required": ["card", "color", "reason"],
            "additionalProperties": False,
        },
    },
}


# ---------------- is the AI ready? ----------------
_failures = 0          # errors in a row; after AI_MAX_FAILURES the bot takes over
_paused_until = 0      # time when we may ask again after "too many requests"


def api_key():
    """Your Groq key: from api_key.py, or else from the GROQ_API_KEY environment variable."""
    try:
        from api_key import GROQ_API_KEY
    except ImportError:              # api_key.py was deleted
        GROQ_API_KEY = ""
    return (GROQ_API_KEY or os.environ.get(AI_KEY_ENV, "")).strip()


def is_available():
    """True if an API key was found, so the AI can be chosen in the menu."""
    return bool(api_key())


def reset():
    """Call at the start of every game."""
    global _failures, _paused_until
    _failures = 0
    _paused_until = 0


# ---------------- 1. describing the game ----------------
def card_name(card):
    return "Wild" if card.value == "Wild" else str(card)


def describe_game(game, player, playable):
    """The game as the AI player sees it, written in plain words."""
    hand = player.hand
    counts = bot.color_counts(hand)
    wilds = sum(1 for card in hand if card.is_wild())
    order = [bot.player_after(game, step) for step in range(1, len(game.players))]

    lines = [
        f"Top card: {card_name(game.current_card())}",
        f"Current color: {game.current_color}",
        "Players after you, in order: "
        + ", ".join(f"{p.name} ({len(p.hand)} cards)" for p in order),
        f"Your hand ({len(hand)} cards): " + ", ".join(card_name(c) for c in hand),
        "Your colors: " + ", ".join(f"{c} {n}" for c, n in counts.items()) + f", Wild {wilds}",
        "What happened last:",
    ]
    lines += [f"- {message}" for message in game.log[-4:]]
    lines.append("Cards you are allowed to play:")
    lines += [f"{number}: {card_name(hand[i])}" for number, i in enumerate(playable, start=1)]
    return "\n".join(lines)


# ---------------- 2. asking Groq ----------------
class RateLimited(Exception):
    def __init__(self, wait):
        self.wait = wait


def ask_llm(prompt):
    """Sends the prompt to Groq and returns the AI's answer as text."""
    body = {
        "model": AI_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "response_format": ANSWER_FORMAT,
        "reasoning_effort": AI_REASONING,
        "include_reasoning": False,           # we only need the final answer
        "max_completion_tokens": AI_MAX_TOKENS,
    }
    request = urllib.request.Request(
        AI_API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key()}",
            "Content-Type": "application/json",
            "User-Agent": "uno-game/1.0",     # Groq can block Python's default name
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=AI_TIMEOUT) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        if error.code == 429:                 # free plan limit reached
            wait = error.headers.get("retry-after")
            raise RateLimited(float(wait) if wait else AI_WAIT_IF_LIMITED)
        raise
    return data["choices"][0]["message"]["content"] or ""


# ---------------- 3. checking the answer ----------------
def parse_answer(text, hand, playable):
    """Turns the AI's answer into (hand index, color, reason).
    Raises ValueError if the answer breaks the rules."""
    found = re.search(r"\{.*\}", text, re.DOTALL)
    if not found:
        raise ValueError("no JSON in answer")
    answer = json.loads(found.group(0))

    number = int(answer.get("card"))
    if not 1 <= number <= len(playable):
        raise ValueError(f"card {number} is not in the list")
    index = playable[number - 1]

    color = None
    if hand[index].is_wild():
        color = str(answer.get("color") or "").strip().capitalize()
        if color not in Deck.COLORS:
            color = None                      # no good color: the bot will choose one

    reason = " ".join(str(answer.get("reason") or "").split())
    if len(reason) > AI_REASON_LENGTH:
        reason = reason[:AI_REASON_LENGTH - 3] + "..."
    return index, color, reason


def short_error(error):
    if isinstance(error, urllib.error.HTTPError):
        return f"API error {error.code}"
    if isinstance(error, urllib.error.URLError):
        return "no connection"
    if isinstance(error, TimeoutError):
        return "too slow"
    if isinstance(error, (ValueError, TypeError, KeyError, IndexError)):
        return "bad answer"
    return "error"


# ---------------- one AI move ----------------
class AIMove:
    """Asks the AI in a background thread. Check `done` to see if it has answered."""

    def __init__(self, game, player, playable):
        self.hand = list(player.hand)
        self.playable = playable
        self.prompt = describe_game(game, player, playable)
        self.result = None           # (index, color, reason) when the AI answered well
        self.error = None            # short text if something went wrong
        self.limited = False         # True if Groq said "too many requests"
        self.done = False
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        global _paused_until
        try:
            self.result = parse_answer(ask_llm(self.prompt), self.hand, self.playable)
        except RateLimited as error:
            self.limited = True
            self.error = "free limit reached"
            _paused_until = time.time() + error.wait
        except Exception as error:
            self.error = short_error(error)
        self.done = True


def start_move(game, player):
    """Starts asking the AI. Returns None when there is nothing to decide
    (no playable card, or only one normal card), or when the AI is paused or off."""
    playable = game.get_playable_cards(player)
    nothing_to_decide = not playable or (
        len(playable) == 1 and not player.hand[playable[0]].is_wild())
    if nothing_to_decide or _failures >= AI_MAX_FAILURES or time.time() < _paused_until:
        return None
    return AIMove(game, player, playable)


def play_move(game, player, move):
    """Plays the AI's answer, or lets the algorithmic bot play if there is none."""
    global _failures
    if move is None:
        bot.take_turn(game, player)
        return

    if move.error:
        game.say(f"{player.name}: {move.error}, bot plays.")
        if not move.limited:          # waiting for the free limit is not a real error
            _failures += 1
            if _failures == AI_MAX_FAILURES:
                game.say("AI switched off, the bot plays now.")
        bot.take_turn(game, player)
        return

    _failures = 0
    index, color, reason = move.result
    if reason:
        game.say(f'{player.name}: "{reason}"')
    game.play_card(player, index, color)
