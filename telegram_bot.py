# ============================================================
# TELEGRAM BOT
# Play UNO in Telegram, in a private chat with the bot, against
# the algorithmic bot (Easy / Medium / Hard) or the AI.
#
# How to run it:
#   1. In Telegram, talk to @BotFather, send /newbot and follow the
#      steps. You get a token like 123456:ABC-DEF...
#   2. Paste the token in telegram_token.py.
#   3. Run:  python telegram_bot.py   (keep it running while you play)
#   4. In Telegram, open your bot and send /new
#
# How it works:
#   - The bot asks Telegram for new messages and button presses
#     ("long polling"), forever.
#   - Every chat has its own game. The game rules are the same
#     game.py the window version uses, and the computer players
#     are the same bot.py and ai_bot.py.
#   - One message shows the table. It is edited after every move,
#     and your playable cards are buttons under it.
#   - Finished games are saved in the same statistics and replays
#     as the window version (stats.py, replay.py).
# Only Python's standard library is used, so nothing to install.
# ============================================================
import json
import os
import time
import urllib.error
import urllib.request

import ai_bot
import replay
import stats
from cards import Deck
from game import UnoGame
from settings import (TELEGRAM_TOKEN_ENV, TELEGRAM_API_URL, TELEGRAM_POLL_TIMEOUT,
                      TELEGRAM_RETRY_DELAY, TELEGRAM_CARDS_PER_ROW, TELEGRAM_LOG_LINES,
                      TELEGRAM_AI_WAIT, TELEGRAM_AI_CHECK, CARD_EMOJI, PLAYER_CHOICES, BOT_LEVELS,
                      MAX_NAME_LENGTH, AI_PLAYER_NAME, BOT_PLAYER_NAME)

HELP_TEXT = """UNO bot 🃏

/new - start a new game
/stats - win rates of all finished games
/quit - stop the current game
/help - this message

Tap your cards to play them. A Wild card asks for a color.
If you cannot (or do not want to) play, tap Draw."""


# ============================================================
# TALKING TO TELEGRAM
# ============================================================
class TelegramError(Exception):
    pass


def token():
    """Your bot token: from telegram_token.py, or else from the environment variable."""
    try:
        from telegram_token import TELEGRAM_BOT_TOKEN
    except ImportError:
        TELEGRAM_BOT_TOKEN = ""
    return (TELEGRAM_BOT_TOKEN or os.environ.get(TELEGRAM_TOKEN_ENV, "")).strip()


def api(method, **params):
    """Calls one Telegram Bot API method and returns its result."""
    url = TELEGRAM_API_URL.format(token=token(), method=method)
    request = urllib.request.Request(url, data=json.dumps(params).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=TELEGRAM_POLL_TIMEOUT + 10) as response:
            answer = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:      # Telegram explains the error in the body
        try:
            answer = json.loads(error.read().decode("utf-8"))
        except ValueError:
            raise TelegramError(f"HTTP {error.code}")
    if not answer.get("ok"):
        raise TelegramError(answer.get("description", "unknown error"))
    return answer["result"]


def keyboard(rows):
    """rows: [[(text, data), ...], ...] -> Telegram inline buttons."""
    return {"inline_keyboard": [[{"text": text, "callback_data": data} for text, data in row]
                                for row in rows]}


def in_rows(buttons, per_row):
    return [buttons[i:i + per_row] for i in range(0, len(buttons), per_row)]


# ============================================================
# SHOWING CARDS
# ============================================================
SHORT_VALUES = {"Draw Two": "+2", "Draw Four": "+4"}


def card_text(card):
    """A card as short text, for example 🟥 7, 🟦 Skip, ⬛ +4."""
    return f"{CARD_EMOJI[card.color]} {SHORT_VALUES.get(card.value, card.value)}"


# ============================================================
# ONE GAME IN ONE CHAT
# ============================================================
class ChatGame:
    """The game (or the setup questions) of one Telegram chat."""

    def __init__(self, chat_id, name):
        self.chat_id = chat_id
        self.name = name[:MAX_NAME_LENGTH] or "You"
        self.message_id = None     # the message we keep editing
        self.state = "players"     # players, opponent, level, playing, color, drawn, over
        self.total_players = PLAYER_CHOICES[0]
        self.opponent = "bot"      # "bot", "ai" or "mix" (AI vs Bot)
        self.level = BOT_LEVELS[1]
        self.game = None
        self.kinds = {}            # computer player -> "ai" or "bot"
        self.recorder = None

    # ---------------- sending ----------------
    def show(self, text, rows):
        """Edits our message, or sends a new one if that is not possible."""
        markup = keyboard(rows)
        if self.message_id is not None:
            try:
                api("editMessageText", chat_id=self.chat_id, message_id=self.message_id,
                    text=text, reply_markup=markup)
                return
            except TelegramError as error:
                if "not modified" in str(error):
                    return
        message = api("sendMessage", chat_id=self.chat_id, text=text, reply_markup=markup)
        self.message_id = message["message_id"]

    def new_message(self, text, rows):
        """Sends a fresh message (the old one keeps its text, without buttons)."""
        self.message_id = None
        self.show(text, rows)

    # ---------------- setup questions ----------------
    def ask_players(self):
        self.state = "players"
        buttons = [(f"{n} players", f"players:{n}") for n in PLAYER_CHOICES]
        self.new_message("New UNO game 🃏\nHow many players, you included?", [buttons])

    def ask_opponent(self):
        self.state = "opponent"
        rows = [[("🤖 Algorithmic bot", "opp:bot")]]
        if ai_bot.is_available():
            rows.append([("🧠 AI (LLM)", "opp:ai")])
            if self.total_players - 1 >= 2:
                rows.append([("🧠 AI vs 🤖 Bot", "opp:mix")])
        self.show(f"{self.total_players} players. Play against?", rows)

    def ask_level(self):
        self.state = "level"
        buttons = [(level, f"level:{level}") for level in BOT_LEVELS]
        self.show("Bot level?\nEasy: random cards\nMedium: smart rules\n"
                  "Hard: counts cards and looks ahead", [buttons])

    # ---------------- starting ----------------
    def start(self):
        computers = self.total_players - 1
        if self.opponent == "mix":
            kinds = ["ai" if i % 2 == 0 else "bot" for i in range(computers)]
        else:
            kinds = [self.opponent] * computers
        names, numbers = [], {"ai": 0, "bot": 0}
        for kind in kinds:
            numbers[kind] += 1
            names.append(f"{AI_PLAYER_NAME if kind == 'ai' else BOT_PLAYER_NAME} {numbers[kind]}")

        self.game = UnoGame([self.name], self.total_players, names)
        self.kinds = dict(zip(self.game.players[1:], kinds))
        types = ["Human"] + ["AI" if k == "ai" else f"{self.level} bot" for k in kinds]
        self.recorder = replay.Recorder(self.game, types)
        ai_bot.reset()
        self.game.say("Game starts!")
        self.state = "playing"
        self.computers_play()          # in case a computer player starts
        self.show_table()

    # ---------------- the table ----------------
    def me(self):
        return self.game.players[0]

    def table_text(self, footer):
        g = self.game
        arrow = "➡️ clockwise" if g.direction == 1 else "⬅️ counter-clockwise"
        lines = [f"Top card: {card_text(g.current_card())}    "
                 f"Color: {CARD_EMOJI[g.current_color]} {g.current_color}",
                 f"Direction: {arrow}", ""]
        for p in g.players[1:]:
            uno = "  UNO!" if len(p.hand) == 1 else ""
            turn = "  ⏳" if p is g.players[g.current_player] and not g.winner else ""
            lines.append(f"{p.name}: {len(p.hand)} cards{uno}{turn}")
        lines += ["", "Last moves:"]
        lines += [f"• {message}" for message in g.log[-TELEGRAM_LOG_LINES:]]
        hand = " ".join(card_text(c) for c in self.me().hand) or "none"
        lines += ["", f"Your cards ({len(self.me().hand)}): {hand}", "", footer]
        return "\n".join(lines)

    def show_table(self, note=""):
        g = self.game
        if g.winner:
            self.finish()
            return
        if self.state == "color":
            rows = [[(f"{CARD_EMOJI[c]} {c}", f"color:{c}") for c in Deck.COLORS[:2]],
                    [(f"{CARD_EMOJI[c]} {c}", f"color:{c}") for c in Deck.COLORS[2:]]]
            self.show(self.table_text("🎨 Choose a color:"), rows)
            return
        if self.state == "drawn":
            card = self.me().hand[-1]
            rows = [[(f"Play {card_text(card)}", "playdrawn"), ("Keep it", "keep")]]
            self.show(self.table_text(f"You drew {card_text(card)}. Play it?"), rows)
            return
        playable = g.get_playable_cards(self.me())
        buttons = [(card_text(self.me().hand[i]), f"play:{i}") for i in playable]
        rows = in_rows(buttons, TELEGRAM_CARDS_PER_ROW) + [[("🂠 Draw a card", "draw")]]
        footer = "👉 Your turn: tap a card to play it, or draw."
        if not playable:
            footer = "👉 Your turn: you have no card to play, so draw."
        self.show(self.table_text(f"{note}\n{footer}".strip()), rows)

    # ---------------- your moves ----------------
    def play(self, index):
        g = self.game
        if index not in g.get_playable_cards(self.me()):
            return "That card cannot be played."
        g.play_card(self.me(), index)
        self.after_my_move()

    def choose_color(self, color):
        self.game.set_color(color)
        self.state = "playing"
        self.end_my_turn()

    def draw(self):
        g = self.game
        card = g.draw_for_turn(self.me())
        if card is None:
            g.say("No cards available.")
            self.end_my_turn()
            return
        g.say(f"{self.name} drew a card.")
        if g.can_play(card):
            self.state = "drawn"
            self.show_table()
        else:
            self.end_my_turn(note=f"You drew {card_text(card)}.")

    def play_drawn(self):
        self.state = "playing"
        self.game.play_card(self.me(), len(self.me().hand) - 1)
        self.after_my_move()

    def after_my_move(self):
        if self.game.awaiting_color:          # a Wild card: ask for the color first
            self.state = "color"
            self.show_table()
        else:
            self.end_my_turn()

    def end_my_turn(self, note=""):
        self.state = "playing"
        self.next_turn()
        self.computers_play()
        self.show_table(note)

    # ---------------- computer moves ----------------
    def next_turn(self):
        self.game.end_turn()
        self.recorder.add(self.game)              # one replay step per move

    def computers_play(self):
        """The computer players play until it is your turn again (or someone won)."""
        g = self.game
        while not g.winner and g.current_player != 0:
            player = g.players[g.current_player]
            if self.kinds[player] == "ai":
                move = ai_bot.start_move(g, player)
                waited = 0
                while move and not move.done and waited < TELEGRAM_AI_WAIT:
                    time.sleep(TELEGRAM_AI_CHECK)
                    waited += TELEGRAM_AI_CHECK
                ai_bot.play_move(g, player, move if move and move.done else None)
            else:
                g.computer_turn(player, self.level)
            self.next_turn()

    # ---------------- the end ----------------
    def finish(self):
        g = self.game
        self.state = "over"
        name = self.recorder.save()
        stats.add_game(self.recorder, g.players.index(g.winner), name)
        title = "🎉 You win!" if g.winner is self.me() else f"😢 {g.winner.name} wins."
        rows = [[("🃏 New game", "new"), ("📊 Statistics", "stats")]]
        self.show(self.table_text(f"{title}\nThe game was saved: you can watch the replay "
                                  f"in the window version (Statistics > History)."), rows)

    # ---------------- buttons ----------------
    def press(self, data):
        """Handles a button press. Returns a short text to pop up, or None."""
        action, _, value = data.partition(":")
        if action == "new":
            self.ask_players()
        elif action == "stats":
            send_stats(self.chat_id)
        elif self.state == "players" and action == "players":
            self.total_players = int(value)
            self.ask_opponent()
        elif self.state == "opponent" and action == "opp":
            self.opponent = value
            if value == "ai":
                self.start()
            else:
                self.ask_level()
        elif self.state == "level" and action == "level":
            self.level = value
            self.start()
        elif self.state == "playing" and action == "play":
            return self.play(int(value))
        elif self.state == "playing" and action == "draw":
            self.draw()
        elif self.state == "color" and action == "color":
            self.choose_color(value)
        elif self.state == "drawn" and action == "playdrawn":
            self.play_drawn()
        elif self.state == "drawn" and action == "keep":
            self.end_my_turn()
        else:
            return "This button is old. Use the newest message."
        return None


# ============================================================
# COMMANDS
# ============================================================
games = {}          # chat id -> ChatGame


def send_stats(chat_id):
    history = stats.load_history()
    if not history:
        api("sendMessage", chat_id=chat_id, text="No finished games yet. Send /new to play!")
        return
    s = stats.summary(history)
    lines = [f"📊 Statistics: {s['games']} games, "
             f"{s['turns']:.0f} turns on average", ""]
    for kind, wins, played in stats.win_rates(history):
        lines.append(f"{kind}: {wins} wins / {played} games ({wins / played:.0%})")
    api("sendMessage", chat_id=chat_id, text="\n".join(lines))


def on_message(message):
    chat = message["chat"]
    if chat.get("type") != "private":
        return                                  # this bot plays in private chats only
    chat_id = chat["id"]
    command = message.get("text", "").split("@")[0].split(" ")[0].lower()
    name = message.get("from", {}).get("first_name", "You")

    if command in ("/start", "/help"):
        api("sendMessage", chat_id=chat_id, text=HELP_TEXT)
    elif command == "/new":
        games[chat_id] = ChatGame(chat_id, name)
        games[chat_id].ask_players()
    elif command == "/stats":
        send_stats(chat_id)
    elif command == "/quit":
        games.pop(chat_id, None)
        api("sendMessage", chat_id=chat_id, text="Game stopped. Send /new to play again.")
    else:
        api("sendMessage", chat_id=chat_id, text="Send /new to start a game, or /help.")


def on_button(query):
    message = query.get("message", {})
    chat_id = message.get("chat", {}).get("id")
    chat_game = games.get(chat_id)
    popup = None
    if chat_game is None or message.get("message_id") != chat_game.message_id:
        if query.get("data") == "new":            # "New game" on an old message still works
            chat_game = games[chat_id] = ChatGame(chat_id, query["from"].get("first_name", "You"))
            chat_game.ask_players()
        elif query.get("data") == "stats":
            send_stats(chat_id)
        else:
            popup = "This game is over. Send /new to play."
    else:
        popup = chat_game.press(query.get("data", ""))
    api("answerCallbackQuery", callback_query_id=query["id"], **({"text": popup} if popup else {}))


# ============================================================
# MAIN LOOP
# ============================================================
def handle(update):
    if "message" in update:
        on_message(update["message"])
    elif "callback_query" in update:
        on_button(update["callback_query"])


def main():
    if not token():
        print("No Telegram token. Paste it in telegram_token.py (get one from @BotFather).")
        return
    me = api("getMe")
    print(f"UNO bot @{me['username']} is running. Press Ctrl+C to stop.")
    offset = 0
    while True:
        try:
            updates = api("getUpdates", offset=offset, timeout=TELEGRAM_POLL_TIMEOUT,
                          allowed_updates=["message", "callback_query"])
        except (TelegramError, OSError) as error:   # no internet, Telegram down, ...
            print("Telegram error:", error)
            time.sleep(TELEGRAM_RETRY_DELAY)
            continue
        for update in updates:
            offset = update["update_id"] + 1
            try:
                handle(update)
            except (TelegramError, OSError) as error:
                print("Could not answer:", error)    # skip it, keep the bot running


if __name__ == "__main__":
    main()
