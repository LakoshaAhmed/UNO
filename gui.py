import sys
import pygame

import ai_bot
import bot
import replay
import stats
import tutorial
from drawing import draw_text, centered_rect, draw_card, wrap_text
from game import UnoGame
from gui_stats import StatsScreens
from settings import *


# ============================================================
# APP (screens, input, game loop)
# ============================================================
class App(StatsScreens):
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(WINDOW_TITLE)
        self.screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
        self.clock = pygame.time.Clock()

        self.state = "menu_players"
        self.total_players = PLAYER_CHOICES[0]
        self.human_count = 1
        self.names = []
        self.name_input = ""
        self.opponent = "bot"     # "bot" = algorithmic bot, "ai" = LLM on Groq, "mix" = both
        self.kinds = {}          # computer player -> "ai" or "bot"
        self.bot_level = DEFAULT_BOT_LEVEL   # "Easy", "Medium" or "Hard"
        self.ai_move = None      # the AI's answer we are waiting for
        self.hard_move = None    # the Hard bot's move while it is thinking
        self.game = None
        self.buttons = []        # (rect, key)
        self.hand_rects = []
        self.draw_pile_rect = pygame.Rect(0, 0, 0, 0)
        self.action_time = 0
        self.flash_msg = ""
        self.flash_until = 0
        self.recorder = None     # records the game for the replay
        self.last_replay = None  # replay file of the game that just ended
        self.history = []        # finished games, for the Statistics screen
        self.stats_tab = STATS_TABS[0]
        self.history_page = 0
        self.replay = None       # the replay being watched
        self.replay_step = 0
        self.replay_playing = False
        self.replay_next = 0
        self.replay_back = "menu_players"
        self.tutorial = None     # number of the lesson, or None outside the tutorial
        self.tutorial_hint = False   # True after a wrong click: show the hint

    # ---------------- helpers ----------------
    def now(self):
        return pygame.time.get_ticks()

    def flash(self, text, ms=FLASH_TIME):
        self.flash_msg = text
        self.flash_until = self.now() + ms

    def add_button(self, rect, text, key, color=BUTTON_COLOR, text_color=BLACK, enabled=True):
        mouse = pygame.mouse.get_pos()
        hover = rect.collidepoint(mouse) and enabled
        col = color
        if hover:
            col = tuple(min(255, c + BUTTON_HOVER_LIGHTEN) for c in color)
        if not enabled:
            col = BUTTON_DISABLED
        pygame.draw.rect(self.screen, col, rect, border_radius=BUTTON_RADIUS)
        pygame.draw.rect(self.screen, BLACK, rect, BUTTON_BORDER, border_radius=BUTTON_RADIUS)
        draw_text(self.screen, text, FONT_BUTTON, text_color, center=rect.center)
        if enabled:
            self.buttons.append((rect, key))

    def add_button_row(self, y, size, gap, buttons):
        """Buttons side by side, centered on the screen.
        `buttons` is a list of (text, key, color)."""
        bw, bh = size
        x = (W - (len(buttons) * bw + (len(buttons) - 1) * gap)) // 2
        for text, key, color in buttons:
            self.add_button(pygame.Rect(x, y, bw, bh), text, key, color=color)
            x += bw + gap

    def add_button_pair(self, y, size, gap, left, right):
        """Two buttons side by side, centered on the screen.
        `left` and `right` are (text, key, color)."""
        bw, bh = size
        for x, (text, key, color) in ((W // 2 - gap - bw, left), (W // 2 + gap, right)):
            self.add_button(pygame.Rect(x, y, bw, bh), text, key, color=color)

    def human_count_in_game(self):
        return sum(1 for p in self.game.players if p.is_human)

    def viewer(self):
        """Which human's hand is shown at the bottom (None if nobody is human)."""
        g = self.game
        cur = g.players[g.current_player]
        if cur.is_human:
            return cur
        for p in g.players:
            if p.is_human:
                return p
        return None

    def computer_count(self):
        return self.total_players - self.human_count

    def computer_kinds(self):
        """What each computer player is: "ai" or "bot".
        With "AI vs Bot" they take turns: AI, bot, AI, ..."""
        if self.opponent == "mix":
            return ["ai" if i % 2 == 0 else "bot" for i in range(self.computer_count())]
        return [self.opponent] * self.computer_count()

    def hand_visible(self):
        g = self.game
        if self.state == "pass":
            return False
        if self.human_count_in_game() == 1:
            return True
        return g.players[g.current_player].is_human

    # ---------------- game flow ----------------
    def start_tutorial(self, number):
        """Sets up lesson `number` of tutorial.py."""
        self.tutorial = number
        self.tutorial_hint = False
        self.game = tutorial.build_game(tutorial.LESSONS[number])
        self.kinds = {self.game.players[1]: "bot"}
        self.recorder = None
        self.ai_move = self.hard_move = None
        self.state = "playing"

    def lesson(self):
        return tutorial.LESSONS[self.tutorial]

    def start_game(self):
        kinds = self.computer_kinds()
        names, numbers = [], {"ai": 0, "bot": 0}
        for kind in kinds:
            numbers[kind] += 1
            name = AI_PLAYER_NAME if kind == "ai" else BOT_PLAYER_NAME
            names.append(f"{name} {numbers[kind]}")        # "AI 1", "Computer 1", ...
        self.game = UnoGame(self.names, self.total_players, names)
        computers = [p for p in self.game.players if not p.is_human]
        self.kinds = dict(zip(computers, kinds))
        types = [self.player_type(p) for p in self.game.players]
        self.recorder = replay.Recorder(self.game, types)
        self.last_replay = None
        self.ai_move = None
        self.hard_move = None
        ai_bot.reset()
        self.game.say("Game starts!")
        self.after_turn(first=True)

    def player_type(self, player):
        """For the statistics: "Human", "Easy bot", "Medium bot", "Hard bot" or "AI"."""
        if player.is_human:
            return "Human"
        if self.kinds[player] == "ai":
            return "AI"
        return f"{self.bot_level} bot"

    def save_finished_game(self):
        """Saves the replay and adds the game to the statistics."""
        g = self.game
        self.last_replay = self.recorder.save()
        stats.add_game(self.recorder, g.players.index(g.winner), self.last_replay)

    def after_turn(self, first=False):
        g = self.game
        if g.winner:
            self.save_finished_game()
            self.state = "game_over"
            return
        p = g.players[g.current_player]
        if p.is_human and self.human_count_in_game() > 1:
            self.state = "pass"
        else:
            self.state = "playing"
        self.action_time = self.now() + (FIRST_TURN_DELAY if first else COMPUTER_DELAY)
        kind = self.kinds.get(p)                     # None for humans
        if kind == "ai":
            self.ai_move = ai_bot.start_move(g, p)   # start asking while we wait
        if kind == "bot" and self.bot_level == "Hard":
            self.hard_move = bot.HardMove(g, p)      # start thinking while we wait

    def finish_turn(self):
        if self.tutorial is not None:
            self.state = "tutorial_done"             # the lesson's move is done
            return
        self.game.end_turn()
        self.recorder.add(self.game)                 # one replay step per move
        self.after_turn()

    def after_play(self):
        if self.game.awaiting_color:
            self.state = "choose_color"
        else:
            self.finish_turn()

    def human_play_index(self, index):
        g = self.game
        player = g.players[g.current_player]
        g.play_card(player, index)
        self.after_play()

    def human_draw(self):
        g = self.game
        player = g.players[g.current_player]
        card = g.draw_for_turn(player)
        if card is None:
            g.say("No cards available.")
            self.finish_turn()
            return
        g.say(f"You drew: {card}")
        if g.can_play(card):
            self.state = "draw_decision"
        else:
            self.finish_turn()

    def update(self):
        if self.state == "replay":
            self.update_replay()
        if self.state == "playing" and self.game and self.tutorial is None:
            g = self.game
            player = g.players[g.current_player]
            if player.is_human or self.now() < self.action_time:
                return
            if self.kinds[player] == "ai":
                if self.ai_move and not self.ai_move.done:
                    return                           # the AI is still thinking
                ai_bot.play_move(g, player, self.ai_move)
                self.ai_move = None
            elif self.hard_move:
                if not self.hard_move.done:
                    return                           # the Hard bot is still thinking
                self.hard_move.play(g, player)
                self.hard_move = None
            else:
                g.computer_turn(player, self.bot_level)
            self.finish_turn()

    # ---------------- events ----------------
    def handle_event(self, event):
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            pygame.display.toggle_fullscreen()
            return

        if self.state == "menu_names" and event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN:
                self.confirm_name()
            elif event.key == pygame.K_BACKSPACE:
                self.name_input = self.name_input[:-1]
            elif (event.unicode and event.unicode.isprintable()
                  and len(self.name_input) < MAX_NAME_LENGTH):
                self.name_input += event.unicode
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            for rect, key in self.buttons:
                if rect.collidepoint(pos):
                    self.handle_button(key)
                    return

            if self.state == "playing" and self.game:
                g = self.game
                player = g.players[g.current_player]
                if not player.is_human:
                    return
                if self.draw_pile_rect.collidepoint(pos):
                    if self.tutorial is not None and "draw" not in self.lesson():
                        self.flash("In this lesson, play a card instead.")
                        self.tutorial_hint = True
                        return
                    self.human_draw()
                    return
                playable = g.get_playable_cards(player)
                for i in reversed(range(len(self.hand_rects))):
                    if self.hand_rects[i].collidepoint(pos):
                        if i in playable:
                            self.human_play_index(i)
                        else:
                            self.flash("That card cannot be played.")
                            self.tutorial_hint = True
                        return

    def ask_names(self):
        """Go to the name screen, or start right away if nobody is human."""
        if self.human_count == 0:
            self.start_game()                 # watch the computers play
        else:
            self.state = "menu_names"

    def confirm_name(self):
        name = self.name_input.strip() or f"Player {len(self.names) + 1}"
        self.names.append(name)
        self.name_input = ""
        if len(self.names) >= self.human_count:
            self.start_game()

    def handle_button(self, key):
        if key.startswith("total:"):
            self.total_players = int(key.split(":")[1])
            self.state = "menu_humans"
        elif key.startswith("humans:"):
            self.human_count = int(key.split(":")[1])
            self.names = []
            self.name_input = ""
            if self.human_count < self.total_players:
                self.state = "menu_opponent"   # there are computer players
            else:
                self.state = "menu_names"
        elif key.startswith("opponent:"):
            self.opponent = key.split(":")[1]
            # the algorithmic bot has levels; the AI alone does not
            if self.opponent == "ai":
                self.ask_names()
            else:
                self.state = "menu_level"
        elif key.startswith("level:"):
            self.bot_level = key.split(":")[1]
            self.ask_names()
        elif key == "back":
            self.state = "menu_players"
        elif key == "pass_ready":
            self.state = "playing"
        elif key.startswith("color:"):
            self.game.set_color(key.split(":")[1])
            self.finish_turn()
        elif key == "play_drawn":
            g = self.game
            self.human_play_index(len(g.players[g.current_player].hand) - 1)
        elif key == "keep_drawn":
            self.finish_turn()
        elif key == "again":
            self.state = "menu_players"
            self.game = None
        elif key == "quit":
            pygame.quit()
            sys.exit()
        elif key == "stats":
            self.open_stats()
        elif key == "menu":
            self.state = "menu_players"
            self.tutorial = None
            self.game = None
        elif key == "tutorial":
            self.start_tutorial(0)
        elif key == "tutorial_next":
            self.start_tutorial(self.tutorial + 1)
        elif key.startswith("tab:"):
            self.stats_tab = key.split(":")[1]
            self.history_page = 0
        elif key.startswith("page:"):
            self.history_page += int(key.split(":")[1])
        elif key.startswith("watch:"):
            self.open_replay(key.split(":")[1], back_to="stats")
        elif key == "watch_last":
            self.open_replay(self.last_replay, back_to="game_over")
        elif key.startswith("replay:"):
            self.replay_control(key.split(":")[1])

    # ---------------- drawing ----------------
    def draw(self):
        self.buttons = []
        self.hand_rects = []
        self.screen.fill(BG)

        if self.state == "menu_players":
            opts = [(f"{n}", f"total:{n}") for n in PLAYER_CHOICES]
            self.draw_menu("UNO", "Total number of players", opts)
            self.add_button_row(BACK_BUTTON_Y, STATS_BUTTON_SIZE, MENU_SMALL_BUTTON_GAP,
                                [("Tutorial", "tutorial", GOLD), ("Statistics", "stats", GOLD)])
        elif self.state == "stats":
            self.draw_stats()
        elif self.state == "replay":
            self.draw_replay()
        elif self.state == "menu_humans":
            opts = [(f"{n}", f"humans:{n}") for n in range(0, self.total_players + 1)]
            self.draw_menu("UNO", "How many human players? (0 = watch)", opts, back=True)
        elif self.state == "menu_opponent":
            self.draw_opponent_menu()
        elif self.state == "menu_level":
            self.draw_level_menu()
        elif self.state == "menu_names":
            self.draw_name_entry()
        else:
            self.draw_table()
            if self.state == "pass":
                self.draw_pass_screen()
            elif self.state == "choose_color":
                self.draw_color_picker()
            elif self.state == "draw_decision":
                self.draw_draw_decision()
            elif self.state == "game_over":
                self.draw_game_over()
            if self.tutorial is not None and self.state in ("playing", "tutorial_done"):
                self.draw_tutorial_panel()

        pygame.display.flip()

    def draw_menu(self, title, subtitle, options, back=False):
        draw_text(self.screen, title, FONT_TITLE, GOLD, center=(W // 2, TITLE_Y))
        draw_text(self.screen, subtitle, FONT_SUBTITLE, WHITE, center=(W // 2, SUBTITLE_Y))
        bw, bh = MENU_BUTTON_SIZE
        n = len(options)
        total = n * bw + (n - 1) * MENU_BUTTON_GAP
        x = (W - total) // 2
        for label, key in options:
            self.add_button(pygame.Rect(x, MENU_BUTTON_Y, bw, bh), label, key)
            x += bw + MENU_BUTTON_GAP
        if back:
            rect = pygame.Rect((W - BACK_BUTTON_SIZE[0]) // 2, BACK_BUTTON_Y, *BACK_BUTTON_SIZE)
            self.add_button(rect, "Back", "back")

    def draw_opponent_menu(self):
        draw_text(self.screen, "UNO", FONT_TITLE, GOLD, center=(W // 2, TITLE_Y))
        draw_text(self.screen, "Play against?", FONT_SUBTITLE, WHITE, center=(W // 2, SUBTITLE_Y))
        bw, bh = OPPONENT_BUTTON_SIZE
        gap = OPPONENT_BUTTON_GAP
        y = MENU_BUTTON_Y
        ai_ready = ai_bot.is_available()
        mix_ready = ai_ready and self.computer_count() >= 2   # needs 1 AI + 1 bot
        buttons = [("Algorithmic bot", "opponent:bot", True),
                   ("AI (LLM)", "opponent:ai", ai_ready),
                   ("AI vs Bot", "opponent:mix", mix_ready)]
        x = (W - (len(buttons) * bw + (len(buttons) - 1) * gap)) // 2
        for text, key, enabled in buttons:
            self.add_button(pygame.Rect(x, y, bw, bh), text, key, enabled=enabled)
            x += bw + gap
        if not ai_ready:
            hint = "To play against the AI, paste your Groq key in api_key.py"
        elif not mix_ready:
            hint = "AI vs Bot needs at least 2 computer players"
        else:
            hint = "AI vs Bot: the computer players are AI and algorithmic bots, taking turns"
        draw_text(self.screen, hint, FONT_SMALL, SOFT_TEXT, center=(W // 2, OPPONENT_HINT_Y),
                  bold=False)
        rect = pygame.Rect((W - BACK_BUTTON_SIZE[0]) // 2, BACK_BUTTON_Y, *BACK_BUTTON_SIZE)
        self.add_button(rect, "Back", "back")

    def draw_level_menu(self):
        draw_text(self.screen, "UNO", FONT_TITLE, GOLD, center=(W // 2, TITLE_Y))
        draw_text(self.screen, "Bot level?", FONT_SUBTITLE, WHITE, center=(W // 2, SUBTITLE_Y))
        bw, bh = LEVEL_BUTTON_SIZE
        n = len(BOT_LEVELS)
        x = (W - (n * bw + (n - 1) * LEVEL_BUTTON_GAP)) // 2
        for level in BOT_LEVELS:
            self.add_button(pygame.Rect(x, MENU_BUTTON_Y, bw, bh), level, f"level:{level}")
            x += bw + LEVEL_BUTTON_GAP
        draw_text(self.screen, "Easy: random cards   Medium: smart rules   Hard: counts cards and looks ahead",
                  FONT_SMALL, SOFT_TEXT, center=(W // 2, LEVEL_HINT_Y), bold=False)
        rect = pygame.Rect((W - BACK_BUTTON_SIZE[0]) // 2, BACK_BUTTON_Y, *BACK_BUTTON_SIZE)
        self.add_button(rect, "Back", "back")

    def draw_tutorial_panel(self):
        """The lesson text on the right side of the table."""
        lesson = self.lesson()
        panel = pygame.Rect(TUTORIAL_PANEL_RECT)
        pygame.draw.rect(self.screen, BG_DARK, panel, border_radius=PANEL_RADIUS)
        pygame.draw.rect(self.screen, GOLD, panel, TUTORIAL_BORDER, border_radius=PANEL_RADIUS)
        width = panel.w - 2 * TUTORIAL_PADDING
        x = panel.left + TUTORIAL_PADDING
        y = panel.top + TUTORIAL_PADDING

        title = f"Lesson {self.tutorial + 1} of {len(tutorial.LESSONS)}: {lesson['title']}"
        draw_text(self.screen, title, FONT_SMALL, GOLD, topleft=(x, y))
        y += TUTORIAL_LINE_HEIGHT + TUTORIAL_PARAGRAPH_GAP

        done = self.state == "tutorial_done"
        if done:
            parts = [("Well done!", TUTORIAL_DONE_TEXT, True),
                     (tutorial.success_text(lesson, self.game), WHITE, False)]
        else:
            parts = [(lesson["text"], WHITE, False), (lesson["task"], GOLD, True)]
            if self.tutorial_hint:
                parts.append((f"Hint: {lesson['hint']}", TUTORIAL_HINT_TEXT, False))
        for text, color, bold in parts:
            for line in wrap_text(text, FONT_LOG, width, bold):
                if line:
                    draw_text(self.screen, line, FONT_LOG, color, topleft=(x, y), bold=bold)
                    y += TUTORIAL_LINE_HEIGHT
                else:
                    y += TUTORIAL_PARAGRAPH_GAP
            y += TUTORIAL_PARAGRAPH_GAP

        buttons = [("Menu", "menu", BUTTON_COLOR)]
        if done and self.tutorial + 1 < len(tutorial.LESSONS):
            buttons.insert(0, ("Next lesson", "tutorial_next", GOLD))
        elif done:
            buttons.insert(0, ("Play a game", "menu", GOLD))
        bw, bh = TUTORIAL_BUTTON_SIZE
        bx = panel.centerx - (len(buttons) * bw + (len(buttons) - 1) * TUTORIAL_BUTTON_GAP) // 2
        by = panel.bottom - TUTORIAL_PADDING - bh
        for text, key, color in buttons:
            self.add_button(pygame.Rect(bx, by, bw, bh), text, key, color=color)
            bx += bw + TUTORIAL_BUTTON_GAP

    def draw_name_entry(self):
        idx = len(self.names) + 1
        draw_text(self.screen, "UNO", FONT_TITLE, GOLD, center=(W // 2, TITLE_Y))
        draw_text(self.screen, f"Enter the name of human player {idx}", FONT_SUBTITLE, WHITE,
                  center=(W // 2, SUBTITLE_Y))
        box = pygame.Rect((W - NAME_BOX_SIZE[0]) // 2, NAME_BOX_Y, *NAME_BOX_SIZE)
        pygame.draw.rect(self.screen, WHITE, box, border_radius=INPUT_RADIUS)
        cursor = "|" if (self.now() // CURSOR_BLINK) % 2 == 0 else ""
        draw_text(self.screen, self.name_input + cursor, FONT_INPUT, BLACK, center=box.center)
        draw_text(self.screen, "Press Enter to confirm (leave blank for a default name)",
                  FONT_SMALL, SOFT_TEXT, center=(W // 2, NAME_HINT_Y), bold=False)

    def draw_table(self):
        g = self.game
        viewer = self.viewer()
        cur = g.players[g.current_player]

        # Opponents along the top (everybody, if nobody is human)
        others = [p for p in g.players if p is not viewer]
        slot_w = W // max(1, len(others))
        for i, p in enumerate(others):
            cx = slot_w * i + slot_w // 2
            self.draw_opponent(p, cx, OPPONENT_TOP, p is cur)

        # Center: draw pile + discard pile
        cy = TABLE_CENTER_Y
        self.draw_pile_rect = centered_rect(W // 2 + DRAW_PILE_OFFSET_X, cy, (CARD_W, CARD_H))
        for off in PILE_STACK_OFFSETS:
            draw_card(self.screen, None, self.draw_pile_rect.move(-off, -off), face_up=False)
        draw_text(self.screen, "DRAW", FONT_LABEL, WHITE,
                  center=(self.draw_pile_rect.centerx, self.draw_pile_rect.bottom + PILE_LABEL_GAP))

        top_rect = centered_rect(W // 2 + DISCARD_OFFSET_X, cy, (CARD_W, CARD_H))
        draw_card(self.screen, g.current_card(), top_rect)

        # Current color indicator
        dot = (W // 2 + COLOR_DOT_OFFSET_X, cy)
        col = COLOR_RGB.get(g.current_color, WHITE)
        pygame.draw.circle(self.screen, col, dot, COLOR_DOT_RADIUS)
        pygame.draw.circle(self.screen, WHITE, dot, COLOR_DOT_RADIUS, COLOR_DOT_BORDER)
        draw_text(self.screen, g.current_color, FONT_LABEL, WHITE,
                  center=(dot[0], cy + COLOR_DOT_LABEL_GAP))

        arrow = "Clockwise  >>" if g.direction == 1 else "<<  Counter-clockwise"
        draw_text(self.screen, arrow, FONT_SMALL, SOFT_TEXT,
                  center=(W // 2, cy + DIRECTION_TEXT_GAP), bold=False)

        # Message log
        for i, msg in enumerate(g.log[-LOG_LINES:]):
            draw_text(self.screen, msg, FONT_LOG, LOG_TEXT,
                      topleft=(LOG_POS[0], LOG_POS[1] + i * LOG_LINE_HEIGHT), bold=False)

        # Turn banner
        if self.state not in ("game_over", "tutorial_done"):
            thinking = any(move is not None and not move.done
                           for move in (self.ai_move, self.hard_move))
            banner = f"{cur.name} is thinking..." if thinking else f"It's {cur.name}'s turn."
            draw_text(self.screen, banner, FONT_TURN, GOLD,
                      center=(W // 2, TURN_BANNER_Y))

        # Player hand
        if viewer is None:
            draw_text(self.screen, "You are watching the computers play", FONT_CARD_COUNT,
                      WHITE, center=(W // 2, H - HIDDEN_HAND_Y_FROM_BOTTOM))
        elif self.hand_visible():
            self.draw_hand(viewer, cur)
        else:
            draw_text(self.screen, f"{viewer.name}'s cards: {len(viewer.hand)}", FONT_CARD_COUNT,
                      WHITE, center=(W // 2, H - HIDDEN_HAND_Y_FROM_BOTTOM))

        if self.now() < self.flash_until:
            draw_text(self.screen, self.flash_msg, FONT_FLASH, ERROR_TEXT,
                      center=(W // 2, H - FLASH_Y_FROM_BOTTOM))

    def draw_opponent(self, p, cx, top, is_current):
        pw, ph = OPPONENT_PANEL_SIZE
        panel = pygame.Rect(cx - pw // 2, top, pw, ph)
        if is_current:
            pygame.draw.rect(self.screen, GOLD, panel.inflate(OPPONENT_HIGHLIGHT, OPPONENT_HIGHLIGHT),
                             border_radius=HIGHLIGHT_RADIUS)
        pygame.draw.rect(self.screen, BG_DARK, panel, border_radius=PANEL_RADIUS)
        draw_text(self.screen, f"{p.name}  ({len(p.hand)})", FONT_OPPONENT_NAME, WHITE,
                  center=(cx, top + OPPONENT_NAME_Y))

        small_w, small_h = OPPONENT_CARD_SIZE
        shown = min(len(p.hand), OPPONENT_MAX_SHOWN)
        total = small_w + OPPONENT_CARD_STEP * (shown - 1) if shown else 0
        x0 = cx - total // 2
        for i in range(shown):
            r = pygame.Rect(x0 + i * OPPONENT_CARD_STEP, top + OPPONENT_CARDS_Y, small_w, small_h)
            draw_card(self.screen, None, r, face_up=False)

        extra = len(p.hand) - OPPONENT_MAX_SHOWN
        if extra > 0:
            draw_text(self.screen, f"+{extra}", FONT_LOG, GOLD,
                      center=(cx + OPPONENT_EXTRA_POS[0], top + OPPONENT_EXTRA_POS[1]))
        if len(p.hand) == 1:
            draw_text(self.screen, "UNO!", FONT_SMALL, GOLD, center=(cx, top + OPPONENT_UNO_Y))

    def draw_hand(self, viewer, cur):
        g = self.game
        hand = viewer.hand
        n = len(hand)
        if n == 0:
            return
        avail = W - HAND_SIDE_MARGIN
        step = min(CARD_W + HAND_CARD_GAP, (avail - CARD_W) / (n - 1)) if n > 1 else 0
        total = CARD_W + step * (n - 1)
        x0 = (W - total) / 2
        y = H - CARD_H - HAND_BOTTOM_GAP
        my_turn = (viewer is cur) and self.state == "playing"
        playable = set(g.get_playable_cards(viewer)) if my_turn else set()

        mouse = pygame.mouse.get_pos()
        rects = [pygame.Rect(int(x0 + i * step), y, CARD_W, CARD_H) for i in range(n)]
        hover_idx = None
        if my_turn:
            for i in reversed(range(n)):
                if rects[i].collidepoint(mouse):
                    hover_idx = i
                    break

        for i, r in enumerate(rects):
            lift = 0
            if my_turn and i in playable:
                lift = -PLAYABLE_LIFT
            if i == hover_idx and i in playable:
                lift = -HOVER_LIFT
            rects[i] = r.move(0, lift)
            draw_card(self.screen, hand[i], rects[i], dim=(my_turn and i not in playable))
        self.hand_rects = rects

        draw_text(self.screen, f"{viewer.name}'s cards", FONT_SMALL, WHITE,
                  topleft=(HAND_LABEL_POS[0], H - HAND_LABEL_POS[1]), bold=False)
        if my_turn:
            draw_text(self.screen, "Click a card to play it, or click the draw pile",
                      FONT_HINT, SOFT_TEXT, center=(W // 2, H - HAND_HINT_Y_FROM_BOTTOM), bold=False)

    def dim_background(self):
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((0, 0, 0, OVERLAY_ALPHA))
        self.screen.blit(shade, (0, 0))

    def draw_pass_screen(self):
        g = self.game
        self.screen.fill(PASS_SCREEN_BG)
        p = g.players[g.current_player]
        draw_text(self.screen, f"Pass the device to {p.name}", FONT_PASS, WHITE,
                  center=(W // 2, PASS_TEXT_Y))
        rect = pygame.Rect((W - READY_BUTTON_SIZE[0]) // 2, READY_BUTTON_Y, *READY_BUTTON_SIZE)
        self.add_button(rect, "I'm ready", "pass_ready", color=GOLD)

    def draw_color_picker(self):
        self.dim_background()
        draw_text(self.screen, "Choose a color", FONT_POPUP_TITLE, WHITE, center=(W // 2, COLOR_TITLE_Y))
        bw, bh = COLOR_BUTTON_SIZE
        n = len(COLOR_RGB)
        x = (W - (n * bw + (n - 1) * COLOR_BUTTON_GAP)) // 2
        for name, rgb in COLOR_RGB.items():
            self.add_button(pygame.Rect(x, COLOR_BUTTON_Y, bw, bh), name, f"color:{name}", color=rgb,
                            text_color=WHITE if name != "Yellow" else BLACK)
            x += bw + COLOR_BUTTON_GAP

    def draw_draw_decision(self):
        g = self.game
        card = g.players[g.current_player].hand[-1]
        self.dim_background()
        draw_text(self.screen, f"You drew: {card}", FONT_DREW_TITLE, WHITE, center=(W // 2, DREW_TITLE_Y))
        draw_card(self.screen, card, pygame.Rect((W - CARD_W) // 2, DREW_CARD_Y, CARD_W, CARD_H))
        draw_text(self.screen, "Do you want to play it?", FONT_QUESTION, WHITE,
                  center=(W // 2, DREW_QUESTION_Y))
        self.add_button_pair(DREW_BUTTON_Y, DREW_BUTTON_SIZE, DREW_BUTTON_GAP,
                             ("Play", "play_drawn", GOLD), ("Keep", "keep_drawn", BUTTON_COLOR))

    def draw_game_over(self):
        self.dim_background()
        draw_text(self.screen, f"{self.game.winner.name} WINS!", FONT_WINNER, GOLD,
                  center=(W // 2, WINNER_Y))
        buttons = [("Play again", "again", GOLD)]
        if replay.exists(self.last_replay):
            buttons.append(("Watch replay", "watch_last", BUTTON_COLOR))
        buttons.append(("Quit", "quit", BUTTON_COLOR))
        self.add_button_row(END_BUTTON_Y, END_BUTTON_WIDE, END_BUTTON_THREE_GAP, buttons)

    # ---------------- main loop ----------------
    def run(self):
        while True:
            for event in pygame.event.get():
                self.handle_event(event)
            self.update()
            self.draw()
            self.clock.tick(FPS)
