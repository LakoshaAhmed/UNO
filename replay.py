# ============================================================
# REPLAY
# Saves a game so it can be watched again later.
#
# While a game is played, the Recorder takes a "snapshot" of the
# table after every move: every player's cards, the top card, the
# color, the direction, whose turn it is and the last log lines.
# When the game ends, all snapshots are saved in one JSON file in
# the replays folder. The replay viewer (gui_stats.py) shows them
# one after another.
# ============================================================
import json
import os
import time

from settings import REPLAY_FOLDER, REPLAY_MAX_SAVED, LOG_LINES

# The replays folder is next to this file, wherever the game is started from.
FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), REPLAY_FOLDER)


def card_data(card):
    """A card as JSON data: ["Red", "7"]. Rebuild it with Card(*data)."""
    return [card.color, card.value]


def snapshot(game):
    """Everything the replay viewer needs to draw the table right now."""
    return {
        "hands": [[card_data(card) for card in p.hand] for p in game.players],
        "top": card_data(game.current_card()),
        "color": game.current_color,
        "direction": game.direction,
        "current": game.current_player,
        "log": game.log[-LOG_LINES:],
        "winner": game.players.index(game.winner) if game.winner else None,
    }


class Recorder:
    """Records one game. Call add() after every move and save() at the end."""

    def __init__(self, game, player_types):
        self.players = [{"name": p.name, "type": t} for p, t in zip(game.players, player_types)]
        self.date = time.strftime("%Y-%m-%d %H:%M")
        self.started = time.time()
        self.frames = [snapshot(game)]

    def add(self, game):
        self.frames.append(snapshot(game))

    def seconds(self):
        """How long the game has lasted so far."""
        return round(time.time() - self.started)

    def save(self):
        """Writes the replay file and returns its name (or None if it failed)."""
        try:
            os.makedirs(FOLDER, exist_ok=True)
            base = time.strftime("%Y%m%d_%H%M%S")
            name, number = f"{base}.json", 1
            while os.path.exists(os.path.join(FOLDER, name)):     # two games in one second
                number += 1
                name = f"{base}_{number}.json"
            data = {"date": self.date, "players": self.players, "frames": self.frames}
            with open(os.path.join(FOLDER, name), "w", encoding="utf-8") as file:
                json.dump(data, file)
            delete_old()
            return name
        except OSError:
            return None


def exists(name):
    return bool(name) and os.path.exists(os.path.join(FOLDER, name))


def load(name):
    """The saved replay as a dict, or None if it is missing or broken."""
    try:
        with open(os.path.join(FOLDER, name), encoding="utf-8") as file:
            return json.load(file)
    except (OSError, ValueError):
        return None


def delete_old():
    """Keeps only the newest REPLAY_MAX_SAVED replays."""
    names = sorted(n for n in os.listdir(FOLDER) if n.endswith(".json"))
    for name in names[:-REPLAY_MAX_SAVED]:
        os.remove(os.path.join(FOLDER, name))
