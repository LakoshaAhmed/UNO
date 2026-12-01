# ============================================================
# SETTINGS
# All the fixed numbers (sizes, colors, radii, timings, positions)
# live here, so the game code only uses names. To change how the
# game looks or feels, change a value in this file.
# ============================================================


# ---------------- window ----------------
WINDOW_TITLE = "UNO"
W, H = 1280, 720                 # 16:9, same shape as most screens
FPS = 60


# ---------------- colors ----------------
COLOR_RGB = {
    "Red": (206, 45, 45),
    "Green": (46, 160, 74),
    "Blue": (40, 96, 205),
    "Yellow": (236, 192, 30),
}
BG = (22, 92, 62)
BG_DARK = (14, 60, 41)
WHITE = (255, 255, 255)
BLACK = (20, 20, 20)
GOLD = (255, 215, 0)

SOFT_TEXT = (210, 230, 220)      # hints and small info lines
LOG_TEXT = (225, 240, 232)       # message log
ERROR_TEXT = (255, 200, 200)     # "That card cannot be played."

CARD_BACK = (25, 25, 25)
CARD_BACK_OVAL = (206, 45, 45)

BUTTON_COLOR = (240, 240, 240)
BUTTON_DISABLED = (120, 120, 120)
BUTTON_HOVER_LIGHTEN = 25        # how much brighter a button gets on hover
BUTTON_BORDER = 2

PASS_SCREEN_BG = (0, 0, 0)
OVERLAY_ALPHA = 170              # dark layer behind pop-ups (0-255)
CARD_DIM_ALPHA = 120             # dark layer on cards you cannot play


# ---------------- rounded corners ----------------
CARD_RADIUS = 10
CARD_INNER_RADIUS = 8
BUTTON_RADIUS = 12
PANEL_RADIUS = 12
HIGHLIGHT_RADIUS = 14
INPUT_RADIUS = 12


# ---------------- fonts ----------------
FONT_NAME = "arial,helvetica,dejavusans"

FONT_TITLE = 110
FONT_WINNER = 80
FONT_PASS = 54
FONT_POPUP_TITLE = 48
FONT_DREW_TITLE = 44
FONT_SUBTITLE = 38
FONT_INPUT = 36
FONT_TURN = 30
FONT_QUESTION = 30
FONT_FLASH = 28
FONT_BUTTON = 26
FONT_CARD_COUNT = 26
FONT_OPPONENT_NAME = 24
FONT_SMALL = 22
FONT_LOG = 20
FONT_HINT = 20
FONT_LABEL = 18
FONT_CARD_CORNER = 13
FONT_WILD_CORNER = 14


# ---------------- cards ----------------
CARD_W, CARD_H = 84, 126
CARD_BORDER = 4                  # white edge around the colored part
CARD_CORNER_TEXT_POS = (5, 3)    # small label in the top-left corner

CARD_OVAL_SIZE = (0.82, 0.58)    # white oval, as a share of the card
CARD_BACK_OVAL_SIZE = (0.8, 0.5)
WILD_SQUARE_SIZE = (0.78, 0.58)  # 4-color square on wild cards

MIN_CARD_FONT = 12
MIN_CARD_FONT_BIG = 14


# ---------------- timings (milliseconds) ----------------
FIRST_TURN_DELAY = 500
COMPUTER_DELAY = 1100
FLASH_TIME = 1500
CURSOR_BLINK = 500


# ---------------- menus ----------------
PLAYER_CHOICES = (2, 3, 4)
MAX_NAME_LENGTH = 14

TITLE_Y = 170
SUBTITLE_Y = 300
MENU_BUTTON_Y = 360
MENU_BUTTON_SIZE = (120, 90)
MENU_BUTTON_GAP = 30
BACK_BUTTON_Y = 500
BACK_BUTTON_SIZE = (140, 50)

NAME_BOX_Y = 350
NAME_BOX_SIZE = (440, 70)
NAME_HINT_Y = 460


# ---------------- table ----------------
TABLE_CENTER_Y = 330
TURN_BANNER_Y = 215

DRAW_PILE_OFFSET_X = -130        # from the middle of the screen
DISCARD_OFFSET_X = 50
PILE_STACK_OFFSETS = (4, 2, 0)   # makes the draw pile look like a stack
PILE_LABEL_GAP = 18

COLOR_DOT_OFFSET_X = 170
COLOR_DOT_RADIUS = 28
COLOR_DOT_BORDER = 3
COLOR_DOT_LABEL_GAP = 46
DIRECTION_TEXT_GAP = 105

LOG_LINES = 5
LOG_POS = (20, 190)
LOG_LINE_HEIGHT = 26

FLASH_Y_FROM_BOTTOM = 190
HIDDEN_HAND_Y_FROM_BOTTOM = 80


# ---------------- opponents ----------------
OPPONENT_TOP = 20
OPPONENT_PANEL_SIZE = (300, 150)
OPPONENT_HIGHLIGHT = 8           # gold frame around whoever is playing
OPPONENT_NAME_Y = 20
OPPONENT_CARDS_Y = 50
OPPONENT_CARD_SIZE = (36, 54)
OPPONENT_CARD_STEP = 24
OPPONENT_MAX_SHOWN = 8
OPPONENT_EXTRA_POS = (130, 80)   # the "+3" text
OPPONENT_UNO_Y = 130


# ---------------- your hand ----------------
HAND_SIDE_MARGIN = 120
HAND_CARD_GAP = 10
HAND_BOTTOM_GAP = 28
PLAYABLE_LIFT = 14
HOVER_LIFT = 28
HAND_LABEL_POS = (20, 32)        # x, distance from bottom
HAND_HINT_Y_FROM_BOTTOM = 14


# ---------------- pop-ups ----------------
PASS_TEXT_Y = 300
READY_BUTTON_Y = 400
READY_BUTTON_SIZE = (220, 70)

COLOR_TITLE_Y = 250
COLOR_BUTTON_Y = 310
COLOR_BUTTON_SIZE = (130, 100)
COLOR_BUTTON_GAP = 20

DREW_TITLE_Y = 220
DREW_CARD_Y = 260
DREW_QUESTION_Y = 430
DREW_BUTTON_Y = 470
DREW_BUTTON_SIZE = (150, 60)
DREW_BUTTON_GAP = 20

WINNER_Y = 280
END_BUTTON_Y = 400
END_BUTTON_SIZE = (170, 70)
END_BUTTON_GAP = 20


# ---------------- game rules ----------------
STARTING_CARDS = 7
LOG_SIZE = 6


# ---------------- computer player (bot.py) ----------------
# Points the bot gives a card. It plays the card with the most points.
# These values were chosen by testing thousands of simulated games.
BOT_COLOR_WEIGHT = 5        # for each card left in the color that will be in play
BOT_NUMBER_WEIGHT = 1       # times the number on the card (play high numbers first)
BOT_ACTION_BONUS = 5        # Skip, Reverse, +2, +4
BOT_ATTACK_BONUS = 80       # hurting a player who is close to UNO
BOT_EXTRA_TURN_BONUS = 30   # any action card with 2 players = play again
BOT_SAVE_WILD = 50          # minus points: keep Wild cards for later
BOT_DANGER_CARDS = 2        # a player with this many cards or fewer is close to UNO

# Bot levels, chosen in the menu:
#   Easy   = plays a random card it is allowed to play
#   Medium = the point rules above
#   Hard   = card counting + looking ahead (the values below)
BOT_LEVELS = ("Easy", "Medium", "Hard")
DEFAULT_BOT_LEVEL = "Medium"

# Hard level only (card counting + looking ahead):
HARD_SIMULATIONS = 150      # imagined games for each possible move (more = stronger, slower)
HARD_MAX_TURNS = 300        # an imagined game longer than this counts as a loss
HARD_MIN_GAIN = 0.05        # only change the Medium move if another wins 5% more imagined games

# ---------------- AI opponent (ai_bot.py) ----------------
# The AI asks an LLM on Groq (free API) which card to play.
# Your API key goes in api_key.py (or in an environment variable
# with the name below). Get a free key at https://console.groq.com/keys
AI_KEY_ENV = "GROQ_API_KEY"
AI_API_URL = "https://api.groq.com/openai/v1/chat/completions"
AI_MODEL = "openai/gpt-oss-20b"   # fast model on Groq's free plan
AI_REASONING = "low"              # how hard the model thinks: low = fast answers
AI_MAX_TOKENS = 400               # longest answer allowed (thinking included)
AI_TIMEOUT = 15                   # seconds to wait before giving up
AI_MAX_FAILURES = 3               # after this many errors in a row, the bot takes over
AI_WAIT_IF_LIMITED = 20           # seconds to pause the AI if Groq says "too many requests"
AI_REASON_LENGTH = 40             # longest AI comment shown in the message log

BOT_PLAYER_NAME = "Computer"     # computer players are called "Computer 1", "Computer 2"...
AI_PLAYER_NAME = "AI"            # ...or "AI 1", "AI 2"...

OPPONENT_BUTTON_SIZE = (300, 90)  # Algorithmic bot / AI (LLM) / AI vs Bot buttons
OPPONENT_BUTTON_GAP = 40
OPPONENT_HINT_Y = 480

LEVEL_BUTTON_SIZE = (220, 90)    # Easy / Medium / Hard buttons
LEVEL_BUTTON_GAP = 30
LEVEL_HINT_Y = 470


# ---------------- statistics (stats.py, gui_stats.py) ----------------
STATS_FILE = "uno_stats.json"    # saved next to the game files
STATS_BUTTON_SIZE = (220, 50)    # "Statistics" button on the first menu
STATS_TABS = ("Win rate", "Graphs", "History")
STATS_TITLE_Y = 55
STATS_TAB_Y = 95
STATS_TAB_SIZE = (180, 50)
STATS_TAB_GAP = 20
STATS_TOP = 185                  # where the content of a tab starts
STATS_ROW_HEIGHT = 40
STATS_COLUMNS = (260, 600, 760, 900)   # x of each table column
STATS_MAX_NAMES = 3              # human players shown in the win-rate tab
STATS_BACK_Y = 650

TYPE_COLORS = {                  # bar colors in the win-rate graph
    "Human": (255, 215, 0),
    "Easy bot": (46, 160, 74),
    "Medium bot": (40, 96, 205),
    "Hard bot": (206, 45, 45),
    "AI": (170, 110, 220),
}
BAR_CHART_RECT = (50, 170, 570, 460)    # x, y, width, height
LINE_CHART_RECT = (660, 170, 570, 460)
CHART_PADDING = 45               # space between the frame and the plot
CHART_TITLE_SPACE = 30           # extra space for the chart title
CHART_TITLE_GAP = 28             # title distance from the top of the frame
CHART_LABEL_GAP = 16             # labels next to bars and axes
CHART_AXIS = (150, 190, 170)
CHART_AXIS_WIDTH = 2
CHART_LINE_WIDTH = 3
CHART_POINT_RADIUS = 4
BAR_GAP_SHARE = 0.35             # empty space between bars, as a share of each slot
GRAPH_LAST_GAMES = 30            # games shown in the line graph

HISTORY_PAGE_SIZE = 8
HISTORY_COLUMNS = (50, 240, 790, 960)   # date, players, winner, turns
HISTORY_ROW_HEIGHT = 46
WATCH_BUTTON_X = 1060
WATCH_BUTTON_SIZE = (130, 36)
PAGE_BUTTON_Y = 598
PAGE_BUTTON_SIZE = (120, 44)
PAGE_BUTTON_GAP = 120            # between the two page buttons


# ---------------- replays (replay.py, gui_stats.py) ----------------
REPLAY_FOLDER = "replays"        # saved next to the game files
REPLAY_MAX_SAVED = 50            # older replays are deleted
REPLAY_STEP_DELAY = 900          # milliseconds between moves when playing

REPLAY_ROW_X = 20                # one row per player, on the left
REPLAY_ROW_TOP = 20
REPLAY_ROW_SIZE = (860, 120)
REPLAY_ROW_STEP = 128            # distance between rows
REPLAY_NAME_POS = (16, 8)        # inside a row
REPLAY_CARDS_Y = 34              # inside a row
REPLAY_CARD_SIZE = (54, 80)
REPLAY_CARD_STEP = 60            # distance between cards (less if many cards)

REPLAY_SIDE_X = 1075             # middle of the info panel on the right
REPLAY_TOP_CARD_Y = 30
REPLAY_COLOR_Y = 190
REPLAY_DIRECTION_Y = 220
REPLAY_MOVE_Y = 260
REPLAY_LOG_POS = (900, 300)
REPLAY_WINNER_Y = 470
FONT_REPLAY_WINNER = 34

REPLAY_CONTROLS_Y = 600
REPLAY_CONTROL_SIZE = (110, 56)
REPLAY_CONTROL_GAP = 16
END_BUTTON_THREE_GAP = 30        # game over: Play again / Watch replay / Quit
END_BUTTON_WIDE = (220, 70)


# ---------------- Telegram bot (telegram_bot.py) ----------------
# Your bot token goes in telegram_token.py (or in an environment
# variable with the name below). Get one from @BotFather in Telegram.
TELEGRAM_TOKEN_ENV = "TELEGRAM_BOT_TOKEN"
TELEGRAM_API_URL = "https://api.telegram.org/bot{token}/{method}"
TELEGRAM_POLL_TIMEOUT = 30       # seconds Telegram may wait before answering "no news"
TELEGRAM_RETRY_DELAY = 5         # seconds to wait after a connection error
TELEGRAM_CARDS_PER_ROW = 4       # card buttons in one row
TELEGRAM_LOG_LINES = 5           # last moves shown above your cards
TELEGRAM_AI_WAIT = 20            # seconds to wait for the AI before the bot plays instead
TELEGRAM_AI_CHECK = 0.1          # seconds between "has the AI answered?" checks
CARD_EMOJI = {"Red": "🟥", "Green": "🟩", "Blue": "🟦", "Yellow": "🟨", "Wild": "⬛"}


# ---------------- tutorial (tutorial.py) ----------------
TUTORIAL_PLAYER_NAME = "Student"
TUTORIAL_TEACHER_NAME = "Teacher"
TUTORIAL_PANEL_RECT = (870, 185, 390, 360)   # x, y, width, height (right side of the table)
TUTORIAL_PADDING = 16
TUTORIAL_LINE_HEIGHT = 24
TUTORIAL_PARAGRAPH_GAP = 8
TUTORIAL_BORDER = 3
TUTORIAL_HINT_TEXT = (255, 170, 170)          # shown after a wrong click
TUTORIAL_DONE_TEXT = (170, 255, 190)          # "Well done!"
TUTORIAL_BUTTON_SIZE = (170, 46)
TUTORIAL_BUTTON_GAP = 18
MENU_SMALL_BUTTON_GAP = 30                    # "Tutorial" and "Statistics" on the first menu
