UNO

The UNO card game, made in Python. This README explains every part of the game and every option you can choose.

1. Starting the Game
pip install pygame
python main.py

Press F11 at any time to switch fullscreen on and off. You can also resize or maximize the window, and the game scales to fit.

2. The Menus (Your Options)

When the game opens, you go through these screens one by one. Every screen except the first has a Back button.

Screen 1: Total number of players
Option	Meaning
2, 3 or 4	How many players are at the table in total (humans and computers together)
Tutorial	Starts the interactive tutorial (see section 6)
Statistics	Opens the statistics and replays (see section 7)
Screen 2: How many human players?
Option	Meaning
0	Watch mode: only computer players play, and you watch
1	You against the computer players
2–4	Several people on the same computer. The remaining seats are computer players

If every player is human, the next screen is skipped.

Screen 3: Play against?

This screen only appears when there are computer players.

Option	Meaning
Algorithmic bot	The computer players are our bot (see section 5.1)
AI (LLM)	The computer players are the AI, which asks a language model which card to play (see section 5.2)
AI vs Bot	A mix of both, taking turns: AI 1, Computer 1, AI 2, Computer 2…
AI (LLM) is greyed out until you add a Groq API key (see section 8).
AI vs Bot also needs at least 2 computer players.
Screen 4: Bot level?

This screen appears after choosing Algorithmic bot or AI vs Bot.

Option	Meaning
Easy	Plays a random card it is allowed to play
Medium	Chooses its card with smart rules
Hard	Counts cards and looks ahead
Screen 5: Player names

Each human player types a name (up to 14 characters) and presses Enter. Leave it empty to get a default name ("Player 1", "Player 2"…). With 0 humans this screen is skipped and the game starts right away.

Computer players are named automatically: Computer 1, Computer 2… for bots and AI 1, AI 2… for the AI.

3. Playing a Game
3.1 The table
Part	Where	What it shows
Opponents	Top	Each opponent's name, number of cards and face-down cards. The player whose turn it is has a gold frame. "UNO!" appears when someone has one card left
Turn banner	Above the piles	"It's name's turn." or "name is thinking..." while a computer player decides
Draw pile	Center left	Click it to draw a card
Discard pile	Center	The top card
Color dot	Center right	The color in play now (important after a Wild card)
Direction	Under the piles	"Clockwise >>" or "<< Counter-clockwise"
Message log	Left	The last 5 moves, for example "Ahmed played Red 7."
Your hand	Bottom	Your cards. Cards you can play are lifted up, cards you can't play are darker
3.2 Your turn
Click a card to play it. It must match the top card's color or number/symbol, or be a Wild card. Clicking a card you can't play shows "That card cannot be played."
Click the draw pile to draw one card. You can draw even if you have a card you could play.
If the drawn card can be played, a pop-up shows it and asks Play or Keep.
If it can't be played, your turn ends.
3.3 Choosing a color

When you play a Wild or Wild +4, a pop-up shows four buttons: Red, Green, Blue and Yellow. Click the color you want.

3.4 Pass the device

With 2 or more human players, a black screen says "Pass the device to name" before each human's turn, so nobody sees the other players' cards. The next player clicks I'm ready.

3.5 Game over

When someone has no cards left, "name WINS!" appears with three buttons:

Button	What it does
Play again	Goes back to the first menu
Watch replay	Watches the game you just played
Quit	Closes the game

The game is saved automatically in the statistics and replays.

4. The Rules in Our Game
4.1 Cards (108)
Cards	Count
Numbers 0–9 in Red, Green, Blue and Yellow (one 0 and two of each 1–9 per color)	76
Skip, Reverse and Draw Two (two of each per color)	24
Wild	4
Wild Draw Four	4
4.2 Start
Every player gets 7 cards.
One card is turned over to start the discard pile. A Wild +4 is never used as the first card. If the first card is a Wild, a random color is chosen.
4.3 What each card does
Card	Effect
Number	No effect
Skip	The next player misses their turn
Reverse	The direction changes. With 2 players it works like Skip
Draw Two (+2)	The next player draws 2 cards and misses their turn
Wild	You choose the new color
Wild Draw Four (+4)	You choose the new color, and the next player draws 4 cards and misses their turn
4.4 Other rules
If the draw pile runs out, the discard pile (except the top card) is shuffled into a new draw pile.
The first player with no cards left wins.
5. Computer Players
5.1 Algorithmic bot

Easy

Plays a random card it is allowed to play, and picks a random color for Wild cards.

Medium Gives every card it can play points and plays the card with the most points. Its rules:

Stay in the color it has the most cards of.
Save Wild cards for later.
Attack a player who is close to UNO with Skip, +2 or +4.
Don't Reverse the turn back to a player who is about to win.
With 2 players, every action card means "play again".
Play high numbers first.

Hard

Remembers every card it has seen, so it knows which cards are still hidden.
Remembers when a player drew a card instead of playing, because that player probably has no card of that color.
For every move it could make, it imagines 150 games with the hidden cards shared out at random, plays them to the end, and chooses the move that wins clearly more often.
It never looks at the other players' real cards.

Test results (thousands of simulated games):

Match	2 players	3 players	4 players
Medium vs Easy	Medium wins 64%	59%	61%
Hard vs Medium	Hard wins 59%	52%	53%
5.2 AI (LLM)
On its turn, the AI sends the game state (top card, color, its hand, other players' card counts, the last moves and the cards it is allowed to play) to the openai/gpt-oss-20b model on Groq's free API.
The model answers with the card to play, the color for a Wild card, and a short reason. The reason appears in the message log, for example AI 1: "Attack the leader now".
The window doesn't freeze while it thinks, and the banner shows "AI 1 is thinking...".
Safety: if the answer isn't an allowed card, or the internet or API fails, the algorithmic bot plays that move. After 3 errors in a row, the bot plays for the AI for the rest of the game. If Groq's free limit is reached, the AI waits 20 seconds before asking again.
6. Tutorial

Click Tutorial on the first menu. There are 7 lessons, and in each one you make a real move against the "Teacher":

Match the color
Match the number
Skip (and what Reverse does)
Draw Two
Wild cards and Wild +4 (it tells you if your color choice was a good one)
Drawing a card when nothing fits, and playing the drawn card
UNO! and winning with your last card
A panel on the right explains the lesson and your task.
After a wrong click, it shows a hint.
After the right move, it says "Well done!" and explains what happened.
Buttons: Next lesson, Menu (leave at any time), and Play a game after the last lesson.
Tutorial games are not counted in the statistics.
7. Statistics and Replays

Click Statistics on the first menu. Every finished game (in the window or in Telegram) is saved in uno_stats.json.

7.1 Tabs
Tab	What it shows
Win rate	Games, wins and win rate for each player type (Human, Easy bot, Medium bot, Hard bot, AI) and for human players by name, plus the total games, average turns and average time
Graphs	A bar chart of win rate by player type, and a line chart of turns per game for the last 30 games
History	All finished games, newest first, 8 per page: date, players, winner, turns, and a Watch button
7.2 Replays

Every finished game is saved in the replays folder (the newest 50 are kept). Open a replay from History → Watch or from Watch replay after a game.

The replay shows every player's cards face up, the top card, the color, the direction and the log.

Button	What it does
|<	Go to the start
<	One move back
Play / Pause	Plays the moves automatically
>	One move forward
>|	Go to the end
Back	Leave the replay
8. AI Setup (Optional)
Get a free key at https://console.groq.com/keys
Paste it in api_key.py:
python
GROQ_API_KEY = "your key here"

or set the GROQ_API_KEY environment variable.

9. Telegram Bot (Optional)

Play UNO in a private Telegram chat with the same rules, bots and AI as the window version.

Setup
In Telegram, talk to @BotFather, send /newbot and follow the steps to get a token.
Paste the token in telegram_token.py, or set the TELEGRAM_BOT_TOKEN environment variable.
Run python telegram_bot.py and keep it running while you play.
Open your bot in Telegram and send /new.
Commands
Command	What it does
/new	Start a new game
/stats	Show the win rates
/quit	Stop the current game
/help	Show the help message
Options and playing
Buttons ask for the number of players (2–4, you included), the opponent (Algorithmic bot, AI, or AI vs Bot) and the bot level (Easy, Medium, Hard).
One message shows the table: top card, color, direction, each computer player's card count (with UNO!), the last moves and your cards. It updates after every move.
Your playable cards are buttons, plus a Draw a card button. Cards are shown with emojis, for example 🟥 7, 🟦 Skip, ⬛ +4.
A Wild card asks for a color, and a playable drawn card asks Play or Keep it.
When the game ends, you get New game and Statistics buttons. The game is saved, so you can watch its replay in the window version.
10. Settings

All the fixed values are in settings.py, so you can change how the game looks and plays without touching the other code. For example:

Setting	Default	Meaning
STARTING_CARDS	7	Cards each player gets
PLAYER_CHOICES	(2, 3, 4)	Player counts in the first menu
DEFAULT_BOT_LEVEL	"Medium"	The default bot level
COMPUTER_DELAY	1100	Milliseconds before a computer player moves
HARD_SIMULATIONS	150	Imagined games per move for the Hard bot (more = stronger but slower)
AI_MODEL	"openai/gpt-oss-20b"	The model the AI uses on Groq
REPLAY_MAX_SAVED	50	How many replays are kept

It also has the window size, colors, fonts, card sizes and screen positions.

11. Files
File	What it does
main.py	Starts the game
gui.py	Menus, the table and input
game.py	The game rules and state
cards.py	Cards, the deck and players
bot.py	The algorithmic bot (Easy, Medium, Hard)
ai_bot.py	The AI opponent
tutorial.py	The tutorial lessons
stats.py	Saves games and works out win rates
replay.py	Records, saves and loads replays
gui_stats.py	The Statistics and replay screens
drawing.py	Helpers for drawing text and cards
telegram_bot.py	The Telegram version
settings.py	All the settings
api_key.py	Your Groq key (keep it private)
telegram_token.py	Your Telegram token (keep it private)
PROMPTS.md	The prompts used to build the game with Claude
