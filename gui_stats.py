# ============================================================
# STATISTICS AND REPLAY SCREENS
# The screens that are not the game itself:
#   - Statistics, with 3 tabs: Win rate, Graphs, History
#   - the replay viewer, which shows a saved game move by move
# App (gui.py) inherits this class, so `self` is the App.
# ============================================================
import math

import pygame

import replay
import stats
from cards import Card
from drawing import draw_text, draw_card
from settings import *


class StatsScreens:

    # ============================================================
    # STATISTICS
    # ============================================================
    def open_stats(self):
        self.history = stats.load_history()
        self.history_page = 0
        self.state = "stats"

    def draw_stats(self):
        draw_text(self.screen, "Statistics", FONT_POPUP_TITLE, GOLD, center=(W // 2, STATS_TITLE_Y))
        bw, bh = STATS_TAB_SIZE
        x = (W - (len(STATS_TABS) * bw + (len(STATS_TABS) - 1) * STATS_TAB_GAP)) // 2
        for tab in STATS_TABS:
            color = GOLD if tab == self.stats_tab else BUTTON_COLOR
            self.add_button(pygame.Rect(x, STATS_TAB_Y, bw, bh), tab, f"tab:{tab}", color=color)
            x += bw + STATS_TAB_GAP

        if not self.history:
            draw_text(self.screen, "No finished games yet. Play a game first!", FONT_SUBTITLE,
                      WHITE, center=(W // 2, H // 2))
        elif self.stats_tab == "Win rate":
            self.draw_win_rate_tab()
        elif self.stats_tab == "Graphs":
            self.draw_graphs_tab()
        else:
            self.draw_history_tab()

        rect = pygame.Rect((W - BACK_BUTTON_SIZE[0]) // 2, STATS_BACK_Y, *BACK_BUTTON_SIZE)
        self.add_button(rect, "Back", "menu")

    # ---------------- tab 1: win rate ----------------
    def draw_stats_table(self, top, headers, rows):
        """A simple table. Returns the y just below it."""
        for x, text in zip(STATS_COLUMNS, headers):
            draw_text(self.screen, text, FONT_SMALL, GOLD, topleft=(x, top))
        for r, row in enumerate(rows, start=1):
            for x, text in zip(STATS_COLUMNS, row):
                draw_text(self.screen, text, FONT_SMALL, WHITE,
                          topleft=(x, top + r * STATS_ROW_HEIGHT), bold=False)
        return top + (len(rows) + 1) * STATS_ROW_HEIGHT

    def draw_win_rate_tab(self):
        s = stats.summary(self.history)
        draw_text(self.screen, f"Games played: {s['games']}     Average length: {s['turns']:.0f} turns"
                  f"     Average time: {s['seconds']:.0f} seconds",
                  FONT_SMALL, SOFT_TEXT, center=(W // 2, STATS_TOP), bold=False)

        rows = [(kind, str(games), str(wins), f"{wins / games:.0%}")
                for kind, wins, games in stats.win_rates(self.history)]
        y = self.draw_stats_table(STATS_TOP + STATS_ROW_HEIGHT // 2,
                            ("Player type", "Games", "Wins", "Win rate"), rows)

        humans = stats.win_rates_by_name(self.history)[:STATS_MAX_NAMES]
        if humans:
            rows = [(name, str(games), str(wins), f"{wins / games:.0%}")
                    for name, wins, games in humans]
            self.draw_stats_table(y + STATS_ROW_HEIGHT // 2, ("Human player", "Games", "Wins", "Win rate"), rows)

    # ---------------- tab 2: graphs ----------------
    def draw_graphs_tab(self):
        rates = [(kind, wins / games) for kind, wins, games in stats.win_rates(self.history)]
        self.draw_bar_chart(pygame.Rect(BAR_CHART_RECT), "Win rate by player type", rates)

        turns = [game["turns"] for game in self.history[-GRAPH_LAST_GAMES:]]
        self.draw_line_chart(pygame.Rect(LINE_CHART_RECT),
                             f"Turns per game (last {len(turns)} games)", turns)

    def chart_frame(self, area, title):
        """Draws the chart background, title and axes. Returns the plot area."""
        pygame.draw.rect(self.screen, BG_DARK, area, border_radius=PANEL_RADIUS)
        draw_text(self.screen, title, FONT_SMALL, WHITE, center=(area.centerx, area.top + CHART_TITLE_GAP))
        plot = pygame.Rect(area.left + CHART_PADDING, area.top + CHART_PADDING + CHART_TITLE_SPACE,
                           area.w - 2 * CHART_PADDING, area.h - 2 * CHART_PADDING - CHART_TITLE_SPACE)
        pygame.draw.line(self.screen, CHART_AXIS, plot.bottomleft, plot.bottomright, CHART_AXIS_WIDTH)
        pygame.draw.line(self.screen, CHART_AXIS, plot.bottomleft, plot.topleft, CHART_AXIS_WIDTH)
        return plot

    def draw_bar_chart(self, area, title, values):
        """values: [(label, number from 0 to 1), ...]"""
        plot = self.chart_frame(area, title)
        slot = plot.w / len(values)
        bar_w = slot * (1 - BAR_GAP_SHARE)
        for i, (label, rate) in enumerate(values):
            height = rate * plot.h
            bar = pygame.Rect(plot.left + i * slot + (slot - bar_w) / 2, plot.bottom - height, bar_w, height)
            pygame.draw.rect(self.screen, TYPE_COLORS.get(label, WHITE), bar)
            draw_text(self.screen, f"{rate:.0%}", FONT_LABEL, WHITE,
                      center=(bar.centerx, bar.top - CHART_LABEL_GAP))
            draw_text(self.screen, label, FONT_LABEL, SOFT_TEXT,
                      center=(bar.centerx, plot.bottom + CHART_LABEL_GAP), bold=False)

    def draw_line_chart(self, area, title, values):
        """values: numbers, oldest first."""
        plot = self.chart_frame(area, title)
        if len(values) < 2:
            draw_text(self.screen, "Play at least 2 games to see this graph", FONT_LABEL, SOFT_TEXT,
                      center=plot.center, bold=False)
            return
        top = max(values) or 1
        step = plot.w / (len(values) - 1)
        points = [(plot.left + i * step, plot.bottom - v / top * plot.h) for i, v in enumerate(values)]
        pygame.draw.lines(self.screen, GOLD, False, points, CHART_LINE_WIDTH)
        for point in points:
            pygame.draw.circle(self.screen, GOLD, point, CHART_POINT_RADIUS)

        label_x = plot.left - CHART_LABEL_GAP
        draw_text(self.screen, str(top), FONT_LABEL, SOFT_TEXT, center=(label_x, plot.top), bold=False)
        draw_text(self.screen, "0", FONT_LABEL, SOFT_TEXT, center=(label_x, plot.bottom), bold=False)
        label_y = plot.bottom + CHART_LABEL_GAP
        draw_text(self.screen, "older", FONT_LABEL, SOFT_TEXT, center=(plot.left, label_y), bold=False)
        draw_text(self.screen, "newer", FONT_LABEL, SOFT_TEXT, center=(plot.right, label_y), bold=False)

    # ---------------- tab 3: history ----------------
    def history_pages(self):
        return max(1, math.ceil(len(self.history) / HISTORY_PAGE_SIZE))

    def draw_history_tab(self):
        newest_first = list(reversed(self.history))
        page = min(self.history_page, self.history_pages() - 1)
        start = page * HISTORY_PAGE_SIZE
        shown = newest_first[start:start + HISTORY_PAGE_SIZE]

        for x, text in zip(HISTORY_COLUMNS, ("Date", "Players", "Winner", "Turns")):
            draw_text(self.screen, text, FONT_SMALL, GOLD, topleft=(x, STATS_TOP))
        for r, game in enumerate(shown, start=1):
            y = STATS_TOP + r * HISTORY_ROW_HEIGHT
            players = " vs ".join(p["name"] for p in game["players"])
            row = (game["date"], players, stats.winner_name(game), str(game["turns"]))
            for x, text in zip(HISTORY_COLUMNS, row):
                draw_text(self.screen, text, FONT_LOG, WHITE, topleft=(x, y), bold=False)
            if replay.exists(game.get("replay")):
                rect = pygame.Rect(WATCH_BUTTON_X, y - (WATCH_BUTTON_SIZE[1] - FONT_LOG) // 2,
                                   *WATCH_BUTTON_SIZE)
                self.add_button(rect, "Watch", f"watch:{game['replay']}", color=GOLD)

        # pages
        pw, ph = PAGE_BUTTON_SIZE
        draw_text(self.screen, f"Page {page + 1} of {self.history_pages()}", FONT_SMALL, WHITE,
                  center=(W // 2, PAGE_BUTTON_Y + ph // 2))
        if page > 0:
            self.add_button(pygame.Rect(W // 2 - PAGE_BUTTON_GAP - pw, PAGE_BUTTON_Y, pw, ph),
                            "Newer", "page:-1")
        if page < self.history_pages() - 1:
            self.add_button(pygame.Rect(W // 2 + PAGE_BUTTON_GAP, PAGE_BUTTON_Y, pw, ph),
                            "Older", "page:1")

    # ============================================================
    # REPLAY VIEWER
    # ============================================================
    def open_replay(self, name, back_to):
        """Starts watching a saved game. back_to = the screen to return to."""
        data = replay.load(name)
        if data is None:
            return
        self.replay = data
        self.replay_step = 0
        self.replay_playing = True
        self.replay_next = self.now() + REPLAY_STEP_DELAY
        self.replay_back = back_to
        self.state = "replay"

    def replay_last_step(self):
        return len(self.replay["frames"]) - 1

    def update_replay(self):
        """Moves one step forward every REPLAY_STEP_DELAY while playing."""
        if not self.replay_playing or self.now() < self.replay_next:
            return
        if self.replay_step < self.replay_last_step():
            self.replay_step += 1
            self.replay_next = self.now() + REPLAY_STEP_DELAY
        else:
            self.replay_playing = False             # reached the end

    def replay_control(self, action):
        last = self.replay_last_step()
        if action == "play":
            if not self.replay_playing and self.replay_step == last:
                self.replay_step = 0                # at the end: start again
            self.replay_playing = not self.replay_playing
            self.replay_next = self.now() + REPLAY_STEP_DELAY
            return
        self.replay_playing = False                 # moving by hand pauses
        if action == "first":
            self.replay_step = 0
        elif action == "prev":
            self.replay_step = max(0, self.replay_step - 1)
        elif action == "next":
            self.replay_step = min(last, self.replay_step + 1)
        elif action == "last":
            self.replay_step = last
        elif action == "back":
            self.state = self.replay_back

    def draw_replay(self):
        frame = self.replay["frames"][self.replay_step]
        players = self.replay["players"]

        # one row per player, every hand face up
        for i, (info, hand) in enumerate(zip(players, frame["hands"])):
            row = pygame.Rect(REPLAY_ROW_X, REPLAY_ROW_TOP + i * REPLAY_ROW_STEP, *REPLAY_ROW_SIZE)
            if i == frame["current"] and frame["winner"] is None:
                pygame.draw.rect(self.screen, GOLD, row.inflate(OPPONENT_HIGHLIGHT, OPPONENT_HIGHLIGHT),
                                 border_radius=HIGHLIGHT_RADIUS)
            pygame.draw.rect(self.screen, BG_DARK, row, border_radius=PANEL_RADIUS)
            draw_text(self.screen, f"{info['name']}  ({info['type']})  -  {len(hand)} cards",
                      FONT_SMALL, WHITE, topleft=(row.left + REPLAY_NAME_POS[0], row.top + REPLAY_NAME_POS[1]))

            cw, ch = REPLAY_CARD_SIZE
            space = row.w - 2 * REPLAY_NAME_POS[0] - cw
            step = min(REPLAY_CARD_STEP, space / (len(hand) - 1)) if len(hand) > 1 else 0
            for k, data in enumerate(hand):
                rect = pygame.Rect(row.left + REPLAY_NAME_POS[0] + k * step, row.top + REPLAY_CARDS_Y, cw, ch)
                draw_card(self.screen, Card(*data), rect)

        # info panel on the right
        top = pygame.Rect(REPLAY_SIDE_X - CARD_W // 2, REPLAY_TOP_CARD_Y, CARD_W, CARD_H)
        draw_card(self.screen, Card(*frame["top"]), top)
        draw_text(self.screen, f"Color: {frame['color']}", FONT_SMALL,
                  COLOR_RGB.get(frame["color"], WHITE), center=(REPLAY_SIDE_X, REPLAY_COLOR_Y))
        arrow = "Clockwise  >>" if frame["direction"] == 1 else "<<  Counter-clockwise"
        draw_text(self.screen, arrow, FONT_LABEL, SOFT_TEXT, center=(REPLAY_SIDE_X, REPLAY_DIRECTION_Y),
                  bold=False)
        draw_text(self.screen, f"Move {self.replay_step} of {self.replay_last_step()}", FONT_TURN, GOLD,
                  center=(REPLAY_SIDE_X, REPLAY_MOVE_Y))
        for i, message in enumerate(frame["log"]):
            draw_text(self.screen, message, FONT_LOG, LOG_TEXT, bold=False,
                      topleft=(REPLAY_LOG_POS[0], REPLAY_LOG_POS[1] + i * LOG_LINE_HEIGHT))
        if frame["winner"] is not None:
            draw_text(self.screen, f"{players[frame['winner']]['name']} WINS!", FONT_REPLAY_WINNER, GOLD,
                      center=(REPLAY_SIDE_X, REPLAY_WINNER_Y))

        # controls
        controls = [("|<", "first"), ("<", "prev"),
                    ("Pause" if self.replay_playing else "Play", "play"),
                    (">", "next"), (">|", "last"), ("Back", "back")]
        bw, bh = REPLAY_CONTROL_SIZE
        x = (W - (len(controls) * bw + (len(controls) - 1) * REPLAY_CONTROL_GAP)) // 2
        for text, action in controls:
            color = GOLD if action == "play" else BUTTON_COLOR
            self.add_button(pygame.Rect(x, REPLAY_CONTROLS_Y, bw, bh), text, f"replay:{action}", color=color)
            x += bw + REPLAY_CONTROL_GAP
