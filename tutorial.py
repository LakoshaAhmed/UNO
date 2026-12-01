# ============================================================
# TUTORIAL
# Interactive lessons that teach the rules of UNO.
#
# Every lesson sets up a small, fixed table (your cards, the top
# card, the Teacher's cards) where you make ONE move yourself.
# The hands are chosen so that only the cards the lesson is about
# can be played. When the move is done, the panel explains what
# happened and you go to the next lesson.
#
# A card is written as text: "Red 5", "Blue Skip", "Green Draw Two",
# "Wild", "Wild Draw Four".
# ============================================================
from cards import Card
from game import UnoGame
from settings import TUTORIAL_PLAYER_NAME, TUTORIAL_TEACHER_NAME

LESSONS = [
    {
        "title": "Match the color",
        "text": "Goal of UNO: be the first player with no cards left.\n"
                "On your turn you play ONE card on the top card. "
                "It must have the same COLOR or the same NUMBER.\n"
                "Cards you can play are raised.",
        "task": "Play your red card.",
        "hint": "The top card is red, so look for a red card.",
        "top": "Red 5", "hand": ["Blue 7", "Red 2", "Green 9", "Yellow 1"],
        "success": "Your red 2 is the new top card. Now the next player must match it.",
    },
    {
        "title": "Match the number",
        "text": "You have no blue card. But a card with the same NUMBER "
                "can be played too, even in another color.",
        "task": "Play the card with the same number as the top card.",
        "hint": "The top card is a 7. Find your other 7.",
        "top": "Blue 7", "hand": ["Red 3", "Yellow 9", "Green 7", "Green 1"],
        "success": "The color is now green, because you played a green 7.",
    },
    {
        "title": "Skip",
        "text": "Action cards do something special.\n"
                "SKIP: the next player misses their turn.\n"
                "REVERSE: the direction changes (with 2 players it works like Skip).",
        "task": "Play the Skip card.",
        "hint": "The Skip card is yellow, like the top card.",
        "top": "Yellow 4", "hand": ["Red 8", "Yellow Skip", "Blue 2"],
        "success": "The Teacher misses a turn, so in a real game you would play again!",
    },
    {
        "title": "Draw Two",
        "text": "DRAW TWO (+2): the next player draws 2 cards AND misses their turn. "
                "It is great against a player who is close to winning.",
        "task": "Play the +2 card and watch the Teacher's cards.",
        "hint": "The +2 card is green, like the top card.",
        "top": "Green 6", "hand": ["Blue 5", "Green Draw Two", "Red 1"],
        "success": "Look at the top of the screen: the Teacher has 2 more cards now.",
    },
    {
        "title": "Wild cards",
        "text": "A WILD card can be played on ANY card. Then you choose the new color.\n"
                "WILD +4 also makes the next player draw 4 cards.\n"
                "Tip: choose the color you have the most cards of.",
        "task": "Play the Wild card, then choose a color.",
        "hint": "Only the black Wild card fits here.",
        "top": "Blue 3", "hand": ["Red 6", "Wild", "Yellow 8", "Red 9"],
        "success": "The color is now {color}. {tip}",
    },
    {
        "title": "Drawing a card",
        "text": "No card fits? Then click the DRAW pile to take one card.\n"
                "If the new card fits, you may play it right away.",
        "task": "None of your cards fit. Click the draw pile.",
        "hint": "None of your cards can be played. Click the DRAW pile.",
        "top": "Green 2", "hand": ["Red 4", "Blue 8", "Yellow 6"],
        "draw": "Green 5",         # the card you will draw
        "success": "You drew a card. When it fits, you can play it at once; "
                   "otherwise your turn is over.",
    },
    {
        "title": "UNO! and winning",
        "text": "When a player has only ONE card left, everybody sees \"UNO!\" "
                "Watch out for them!\nPlay your last card to win the game.",
        "task": "Play your last card.",
        "hint": "Your red 1 fits on the red 9.",
        "top": "Red 9", "hand": ["Red 1"], "teacher_cards": 3,
        "success": "You have no cards left: YOU WIN! That is all you need to know. Have fun!",
    },
]


def make_card(text):
    """"Red 5" -> Card("Red", "5"), "Wild" -> Card("Wild", "Wild")."""
    color, _, value = text.partition(" ")
    return Card(color, value or color)


def build_game(lesson):
    """A game set up exactly like the lesson says."""
    game = UnoGame([TUTORIAL_PLAYER_NAME], 2, [TUTORIAL_TEACHER_NAME])
    student, teacher = game.players
    student.hand = [make_card(text) for text in lesson["hand"]]
    if "teacher_cards" in lesson:
        teacher.hand = teacher.hand[:lesson["teacher_cards"]]
    top = make_card(lesson["top"])
    game.discard_pile = [top]
    game.current_color = top.color
    game.current_player = 0
    game.direction = 1
    if "draw" in lesson:
        game.draw_pile.cards.append(make_card(lesson["draw"]))   # the next card drawn
    game.log = [f"Lesson: {lesson['title']}"]
    return game


def success_text(lesson, game):
    """The text shown after the move. Fills in {color} and {tip} for the Wild lesson."""
    student = game.players[0]
    best = max(("Red", "Green", "Blue", "Yellow"),
               key=lambda c: sum(1 for card in student.hand if card.color == c))
    tip = ("Good choice: you have the most cards of that color." if game.current_color == best
           else f"Tip: {best} would be better, you have the most {best.lower()} cards.")
    return lesson["success"].format(color=game.current_color, tip=tip)
