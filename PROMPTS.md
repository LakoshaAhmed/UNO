# PROMPTS.md

The prompts I gave AI assistants while working on my UNO game in Python. The first version of the game was made with ChatGPT (see "Earlier prompts" at the end), and everything after that was made with Claude. Each prompt is followed by a short note on what changed.

## AI used

| | |
|---|---|
| **AI assistant** | Claude, made by Anthropic |
| **Model** | Claude Opus 5.5 (`claude-opus-5-5`) |
| **Where** | Claude app (claude.ai) |
| **First version** | ChatGPT, made by OpenAI |

---

## 1. Remove the hard-coded numbers

**Attached:** `cards.py`, `game.py`, `main.py`, `gui.py`

**Prompt:**

````
 in the code there a lot of standard stuff for example

```python
border_radius=12 we need remove these stuff from the code and make it in the device it self for the operation i mean
```
````

**Result:**
- Created `settings.py` with all the fixed values: window size, colors, rounded corners, font sizes, card sizes, timings and screen positions.
- `gui.py` now uses names instead of numbers (for example `border_radius=BUTTON_RADIUS`).
- Added two small helpers so the same centering math isn't repeated.
- `game.py` now uses `STARTING_CARDS` and `LOG_SIZE`.
- Checked that the game draws exactly the same as before.

---

## 2. Check my files

**Attached:** `main.py`, `settings.py`, `cards.py`, `game.py`, `gui.py`

**Prompt:**

```
these are my files after your edit
```

**Result:** All files were correct except `game.py`, which was still the old version with `7` and `6` written in the code.

---

## 3. Get all the final files

**Prompt:**

```
change and give all files after your changes
```

**Result:** Updated `game.py` to use `STARTING_CARDS` and `LOG_SIZE` from `settings.py`, and got all 5 files back.

---

## 4. Maximize button not working

**Attached:** screenshot of the window's title bar buttons

**Prompt:**

```
why after running the code this button does not work
```

**Result:** The window was created with a fixed size, so Windows disabled the maximize button. Added `pygame.SCALED | pygame.RESIZABLE` to `set_mode` in `gui.py`, so the window can be maximized and the game scales to fit.

---

## 5. Black bars on the sides

**Attached:** screenshot of the maximized game

**Prompt:**

```
why there is black parts now
```

**Result:** The game was 1100 × 720, a different shape from the 16:9 screen, so scaling left black bars. Changed `W, H` in `settings.py` to `1280, 720` (16:9).

---

## 6. Black bars still there, but smaller

**Attached:** screenshot of the maximized game

**Prompt:**

```
now it is just smaller
```

**Result:** The thin bars that remain come from the taskbar and title bar using some of the screen. Added **F11** to switch fullscreen on and off in `gui.py`, which fills the screen completely.

---

## 7. Algorithmic bot

**Prompt:**

```
i need Algorithmic bot for my game
```

**Result:**
- Created `bot.py`. It scores every card it can play and plays the one with the highest score.
- Its rules:
  1. Stay in its strongest color.
  2. Save Wild cards for later.
  3. Attack a player close to UNO with Skip, +2 and +4.
  4. Don't Reverse the turn back to a player who is about to win.
  5. With 2 players, every action card means "play again".
  6. Play high numbers first.
- The point values are in `settings.py` and were chosen by testing simulated games.
- In 30,000 test games against the old random bot, it won:
  - 54% of 2-player games (fair share 50%)
  - 39% of 3-player games (fair share 33%)
  - 30% of 4-player games (fair share 25%)
- `game.py` now calls `bot.take_turn` and `bot.choose_color`.

---

## 8. This file

**Prompt:**

```
make a PROMPTS.md contains all the  promtos i used make uno by python and all others promtos i told u about uno
```

**Result:** Created this `PROMPTS.md`.

---

## 9. AI opponent (LLM)

**Prompt:**

```
we need to add these AI opponent: bot uses external LLM API for decision-making (via your prompt)

* Player can choose: play against algorithmic bot or against AI to my game what do u think
```

**Result:** Started building an AI opponent that asks an LLM which card to play, with a menu to choose between the algorithmic bot and the AI.

---

## 10. Cost

**Prompt:**

```
is this free ?
```

**Result:** The Claude API is paid (about $0.002–0.003 per game), so it is not free.

---

## 11. Stop

**Prompt:**

```
stop
```

**Result:** Work was stopped before any files were changed.

---

## 12. Use Groq's free API

**Prompt:**

```
use only free API GET IT FROM GROQ
```

**Result:**
- Created `ai_bot.py`. The AI opponent uses Groq's free API with the `openai/gpt-oss-20b` model.
- New menu screen "Play against?" with two buttons: **Algorithmic bot** and **AI (LLM)**. It only appears when there are computer players.
- The API key is read from the `GROQ_API_KEY` environment variable and is never written in the code. Without a key, the AI button is greyed out.
- The AI is asked in a background thread, so the window doesn't freeze. The screen shows "AI 1 is thinking...".
- Every answer is checked. If it's not one of the allowed cards, or the API fails, the algorithmic bot plays that move. After 3 errors in a row the AI is switched off for the rest of the game.
- If Groq's free limit is reached, the bot plays and the AI waits before asking again.
- The AI's short reason for each move is shown in the game log, for example `AI 1: "Attack the leader now"`.
- The AI settings (model, timeout and so on) are in `settings.py`.

### The prompt the game sends to the AI

**System prompt** (the same every turn):

```
You are playing the card game UNO and you want to win.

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
Answer in JSON: {"card": <number from the list>, "color": "<Red, Green, Blue or Yellow for a Wild card, otherwise null>", "reason": "<why, at most 6 words>"}
```

**Game state** (built fresh every turn), for example:

```
Top card: Red 7
Current color: Red
Players after you, in order: Ahmed (2 cards), AI 2 (6 cards)
Your hand (5 cards): Red 3, Blue Skip, Red Draw Two, Wild, Green 9
Your colors: Red 2, Green 1, Blue 1, Yellow 0, Wild 1
What happened last:
- Ahmed played Red 7.
Cards you are allowed to play:
1: Red 3
2: Red Draw Two
3: Wild
```

The answer is forced into this JSON shape: `{"card": 2, "color": null, "reason": "Attack Ahmed, he has 2 cards"}`.

---

## 13. Where to put the API key

**Prompt:**

```
I HAVE THE API where should i write it
```

**Result:** Explained how to save the key as a Windows environment variable (`GROQ_API_KEY`).

---

## 14. API key in a Python file

**Prompt:**

```
no i want to add the API to the python file not to my system
```

**Result:** Created `api_key.py`, where the key is pasted as `GROQ_API_KEY = "..."`. `ai_bot.py` reads the key from this file, or from the environment variable if the file is empty. The key is kept in its own file so it is easy to remove before sharing the project.

---

## 15. How many levels?

**Prompt:**

```
in my game how many levels we can play against
```

**Result:** Explained that there were no difficulty levels yet, only two kinds of opponent: the algorithmic bot and the AI (LLM). Suggested adding Easy, Medium and Hard.

---

## 16. Random mode and difficulty levels

**Prompts:**

```
in algorithm bot add 1 more mode to make it play random
```

```
i also want this If you want real difficulty levels, I could add them. For example:

* Easy: plays a random legal card.
* Medium: the current bot.
* Hard: the bot plus card counting,
```

**Result:**
- The algorithmic bot now has 3 levels. After choosing **Algorithmic bot**, a new screen "Bot level?" shows **Easy**, **Medium** and **Hard**.
  - **Easy:** plays a random card it is allowed to play (and a random color for Wild cards).
  - **Medium:** the bot from prompt 7.
  - **Hard:** counts cards and looks ahead. It knows which cards it has not seen yet, and remembers who drew a card because they could not play (they probably have none of that color). For every move it could make, it imagines 150 games where the unseen cards are shared out at random, plays them to the end, and makes the move that won clearly more often. It never looks at the real hands of the other players.
- Card counting on its own (preferring colors that were mostly played) only won about 50% against Medium, so look-ahead was added to make Hard really harder.
- Hard thinks in a background thread, so the window does not freeze (about 0.07 seconds per move on average).
- `game.py` now remembers who drew a card on their turn (`draw_for_turn` and `lacks`), and `computer_turn` takes the level.
- New values in `settings.py`: `BOT_LEVELS`, `DEFAULT_BOT_LEVEL`, `HARD_SIMULATIONS`, `HARD_MAX_TURNS`, `HARD_MIN_GAIN` and the sizes of the level buttons.
- Test games between the levels:

| Match | 2 players | 3 players | 4 players |
|---|---|---|---|
| Medium vs Easy | Medium wins 64% | 59% | 61% |
| Hard vs Medium | Hard wins 59% | 52% | 53% |

---

## 17. AI against the algorithmic bot

**Prompt:**

```
make it is possible to choose ai play against the algorthim bot
```

**Result:**
- The "Play against?" screen has a third button, **AI vs Bot**. The computer players are then a mix: AI 1, Computer 1, AI 2, Computer 2... (they take turns being AI and bot). After it, you choose the bot's level (Easy, Medium or Hard).
- AI vs Bot needs at least 2 computer players and a Groq key; otherwise the button is greyed out with a hint.
- "How many human players?" now also has **0**. With 0 humans the game starts right away and you watch the computers play, for example AI against the Hard bot. All players are shown at the top.
- `game.py`: `UnoGame` now takes a list of computer player names.
- `gui.py`: remembers which computer player is the AI and which is the bot, and lets each one play its own way.

---

## 18. Statistics and replays

**Prompt:**

```
add Game statistics: history, win rate, graphs and Replay system: saving and replaying games
```

**Result:**
- **Statistics:** every finished game is saved in `uno_stats.json` (date, players and their type, winner, turns, time). A new **Statistics** button on the first menu opens a screen with 3 tabs:
  - **Win rate:** games, wins and win rate for each player type (Human, Easy bot, Medium bot, Hard bot, AI) and for each human player name, plus the number of games, average turns and average time.
  - **Graphs:** a bar chart of the win rate by player type, and a line chart of the turns per game for the last 30 games. Both are drawn with pygame, so nothing new to install.
  - **History:** the finished games, newest first, 8 per page, with a **Watch** button for each one.
- **Replays:** the table is saved after every move, and when the game ends the whole game is saved in the `replays` folder (the newest 50 are kept). The replay viewer shows every player's cards face up, the top card, the color, the direction and the log, with the buttons **|<** (start), **<** (one move back), **Play/Pause**, **>** (one move forward), **>|** (end) and **Back**. The game-over screen has a new **Watch replay** button.
- New files: `stats.py` (history and win rates), `replay.py` (recording, saving and loading), `gui_stats.py` (the Statistics and replay screens) and `drawing.py` (the text and card drawing helpers, moved out of `gui.py` so both screens can use them).
- All new sizes, positions and colors are in `settings.py`.

---

## 19. Telegram bot

**Prompt:**

```
i need to make Telegram bot for playing via messenger
```

**Result:** A Telegram bot for playing UNO in a private chat against the computer players.
- New file `telegram_bot.py`. Run it with `python telegram_bot.py`, then send `/new` to your bot in Telegram.
- Commands: `/new` (new game), `/stats` (win rates), `/quit` (stop the game), `/help`.
- Buttons ask for the number of players (2–4), the opponent (Algorithmic bot, AI, or AI vs Bot) and the bot level (Easy, Medium, Hard).
- One message shows the table: top card, color, direction, how many cards each computer player has, the last moves and your cards. It is edited after every move. Your playable cards are buttons, plus a **Draw** button; a Wild card asks for the color, and a playable drawn card asks "Play it?".
- It uses the same `game.py`, `bot.py` and `ai_bot.py` as the window version, and finished games are saved in the same statistics and replays, so you can watch Telegram games in the window version.
- The token from @BotFather goes in the new file `telegram_token.py` (or the `TELEGRAM_BOT_TOKEN` environment variable). Only Python's standard library is used, so nothing to install.
- Telegram settings are in `settings.py`.
- Small fix in `cards.py`: a plain Wild card is now called "Wild" instead of "Wild Wild" in the log.
- Tested offline with a fake Telegram server: 12 full games in every mode, plus old buttons, unplayable cards and all commands.

---

## 20. Tutorial

**Prompt:**

```
do Tutorial mode / interactive tutorial
```

**Result:**
- New **Tutorial** button on the first menu, next to **Statistics**.
- 7 short lessons. Each one sets up a small table where you make one real move yourself, against the "Teacher":
  1. Match the color
  2. Match the number
  3. Skip (and what Reverse does)
  4. Draw Two
  5. Wild cards (and Wild +4); after choosing a color it tells you if it was a good choice
  6. Drawing a card when nothing fits, and playing the drawn card
  7. UNO! and winning with your last card
- A panel on the right explains the lesson and the task. After a wrong click it shows a hint; after the right move it says "Well done!", explains what happened and shows **Next lesson** (or **Menu** to leave at any time).
- The hands are chosen so that only the cards the lesson is about can be played.
- New file `tutorial.py` with the lessons (easy to change or add more). `gui.py` shows the panel, `drawing.py` got a helper that wraps long text into lines, and the new sizes and colors are in `settings.py`.
- Tutorial games are not counted in the statistics.

---

## Earlier prompts

The first version of the game (`cards.py`, `game.py`, `gui.py`, `main.py`) was made with **ChatGPT**, before the Claude prompts above.

### A. Make the UNO game

**Prompt:** I asked ChatGPT to make an UNO game in Python.

**Result:** ChatGPT made the first version of the game, but it got the number of players wrong.

### B. Fix the number of players

**Prompt:** I told ChatGPT to make the game for 2 to 4 players.

**Result:** The game was changed to allow 2 to 4 players.

### C. Make the GUI

**Prompt:** I asked ChatGPT to make a GUI for the game using pygame.

**Result:** ChatGPT made `gui.py`, the game window built with pygame. This is the version I then gave to Claude in prompt 1.
