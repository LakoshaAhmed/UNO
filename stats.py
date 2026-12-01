# ============================================================
# STATS
# Game history and win rates.
#
# Every finished game is added to a history file (JSON). Each entry
# stores the date, the players (name + type), who won, how many
# turns and seconds it took, and the name of its replay file.
# Player types: "Human", "Easy bot", "Medium bot", "Hard bot", "AI".
# ============================================================
import json
import os

from settings import STATS_FILE, BOT_LEVELS

# The stats file is next to this file, wherever the game is started from.
FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), STATS_FILE)

PLAYER_TYPES = ["Human"] + [f"{level} bot" for level in BOT_LEVELS] + ["AI"]


def load_history():
    """All finished games, oldest first. Empty if there is no file yet."""
    try:
        with open(FILE, encoding="utf-8") as file:
            history = json.load(file)
        return history if isinstance(history, list) else []
    except (OSError, ValueError):
        return []


def add_game(recorder, winner_index, replay_name):
    """Adds one finished game to the history file."""
    history = load_history()
    history.append({
        "date": recorder.date,
        "players": recorder.players,
        "winner": winner_index,
        "turns": len(recorder.frames) - 1,
        "seconds": recorder.seconds(),
        "replay": replay_name,
    })
    try:
        with open(FILE, "w", encoding="utf-8") as file:
            json.dump(history, file, indent=1)
    except OSError:
        pass                                   # could not save: the game still works


def winner_name(game):
    return game["players"][game["winner"]]["name"]


def win_rates(history):
    """[(player type, wins, games), ...] for every type that has played.
    Two Medium bots in one game count as 2 games for "Medium bot"."""
    table = {}
    for game in history:
        for index, player in enumerate(game["players"]):
            row = table.setdefault(player["type"], [0, 0])
            row[1] += 1
            if index == game["winner"]:
                row[0] += 1
    order = PLAYER_TYPES + [t for t in table if t not in PLAYER_TYPES]
    return [(t, table[t][0], table[t][1]) for t in order if t in table]


def win_rates_by_name(history):
    """The same for each human player name, most games first."""
    table = {}
    for game in history:
        for index, player in enumerate(game["players"]):
            if player["type"] == "Human":
                row = table.setdefault(player["name"], [0, 0])
                row[1] += 1
                if index == game["winner"]:
                    row[0] += 1
    rows = [(name, wins, games) for name, (wins, games) in table.items()]
    return sorted(rows, key=lambda row: -row[2])


def summary(history):
    """Number of games, average turns and average seconds per game."""
    games = len(history)
    if games == 0:
        return {"games": 0, "turns": 0, "seconds": 0}
    return {
        "games": games,
        "turns": sum(g["turns"] for g in history) / games,
        "seconds": sum(g["seconds"] for g in history) / games,
    }
