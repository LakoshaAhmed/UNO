# ============================================================
# BOT
# The computer player. It has three levels:
#
#   Easy    Plays a random card from the ones it is allowed to play.
#   Medium  For every card it is allowed to play it calculates a
#           score using simple rules (1-6 below), then plays the card
#           with the highest score.
#   Hard    Card counting + looking ahead (rules 7-9 below).
#
# Rules:
#   1. Stay in the color it has the most cards of (more moves later).
#   2. Keep Wild cards for when it really needs them.
#   3. Attack a player who is close to UNO with +2, +4 and Skip.
#   4. Do not Reverse the turn back to a player who is close to UNO.
#   5. With 2 players, every action card means "play again".
#   6. Get rid of high numbers first.
#   Hard only:
#   7. Count the cards: it knows which cards it has not seen yet (not
#      in the discard pile and not in its own hand).
#   8. Remember who drew a card because they could not play: they
#      probably have no card of that color.
#   9. Look ahead: for every move it could make, it imagines many
#      games. In each one the unseen cards are shared out at random
#      (using rule 8), and everybody plays like the Medium bot until
#      someone wins. It makes the move that won the most imagined
#      games. It never looks at the real hands of other players.
#
# All the point values are in settings.py.
# ============================================================
import random
import threading

from cards import Deck, Player
from settings import (BOT_COLOR_WEIGHT, BOT_NUMBER_WEIGHT, BOT_ACTION_BONUS,
                      BOT_ATTACK_BONUS, BOT_EXTRA_TURN_BONUS, BOT_SAVE_WILD,
                      BOT_DANGER_CARDS, HARD_SIMULATIONS, HARD_MAX_TURNS,
                      HARD_MIN_GAIN)


# ---------------- helpers ----------------
def player_after(game, steps):
    """The player `steps` places away from the current one (negative = before)."""
    index = (game.current_player + steps * game.direction) % len(game.players)
    return game.players[index]


def color_counts(hand):
    """How many cards of each color are in a hand (wild cards are not counted)."""
    counts = {color: 0 for color in Deck.COLORS}
    for card in hand:
        if card.color in counts:
            counts[card.color] += 1
    return counts


def in_danger(player):
    """True if this player is close to winning."""
    return len(player.hand) <= BOT_DANGER_CARDS


def pick_best(options, score):
    """The option with the highest score. Ties are broken randomly."""
    scores = {option: score(option) for option in options}
    top = max(scores.values())
    return random.choice([option for option, s in scores.items() if s == top])


# ---------------- choosing a card (Medium) ----------------
def score_card(game, player, card):
    counts = color_counts(player.hand)
    next_player = player_after(game, 1)
    previous_player = player_after(game, -1)
    two_players = len(game.players) == 2
    score = 0

    # Rule 1: how many cards of the new color we still hold after this move
    if card.is_wild():
        cards_left_in_color = max(counts.values())   # we will choose our best color
    else:
        cards_left_in_color = counts[card.color] - 1
    score += cards_left_in_color * BOT_COLOR_WEIGHT

    # Rule 2: keep wild cards for later
    if card.is_wild():
        score -= BOT_SAVE_WILD

    # Rules 3, 4, 5: action cards
    if card.value in ("Skip", "Reverse", "Draw Two", "Draw Four"):
        score += BOT_ACTION_BONUS

        if card.value in ("Skip", "Draw Two", "Draw Four") and in_danger(next_player):
            score += BOT_ATTACK_BONUS
            if card.value == "Draw Four":
                score += BOT_ATTACK_BONUS              # +4 is the strongest attack

        if card.value == "Reverse" and not two_players:
            if in_danger(previous_player):
                score -= BOT_ATTACK_BONUS              # would give them the turn
            elif in_danger(next_player):
                score += BOT_ATTACK_BONUS              # turn goes away from them

        if two_players:
            score += BOT_EXTRA_TURN_BONUS              # opponent is skipped: we play again

    # Rule 6: play high numbers first
    if card.value.isdigit():
        score += int(card.value) * BOT_NUMBER_WEIGHT

    return score


# ---------------- card counting + looking ahead (Hard) ----------------
def unseen_pool(game, player):
    """Rule 7 (card counting): the cards we have NOT seen. These are all
    the cards that are not in the discard pile and not in our hand, so
    they are in the draw pile or in the other players' hands.
    We only use them as a shuffled pile, so we never peek at real hands."""
    pool = list(game.draw_pile.cards)
    for other in game.players:
        if other is not player:
            pool += other.hand
    random.shuffle(pool)
    return pool


def deal_guess(pool, size, lacks):
    """Rule 8: a guess of one opponent's hand, taken from the unseen cards.
    Cards of a color they probably do not have are given to them last."""
    likely = [card for card in pool if card.color not in lacks]
    unlikely = [card for card in pool if card.color in lacks]
    hand = (likely + unlikely)[:size]
    for card in hand:
        pool.remove(card)
    return hand


def imagine_game(game, player):
    """A copy of the game where the other players' hands are a guess.
    Returns (the copy, our player in the copy)."""
    copy = object.__new__(type(game))
    copy.__dict__.update(game.__dict__)          # direction, color, ...
    pool = unseen_pool(game, player)
    copy.players, copy.lacks, me = [], {}, None
    for real in game.players:
        twin = Player(real.name, False)
        if real is player:
            twin.hand = list(real.hand)
            me = twin
        else:
            twin.hand = deal_guess(pool, len(real.hand), game.lacks[real])
        copy.players.append(twin)
        copy.lacks[twin] = set(game.lacks[real])
    copy.draw_pile = object.__new__(Deck)
    copy.draw_pile.cards = pool                  # what is left is the draw pile
    copy.discard_pile = list(game.discard_pile)
    copy.log, copy.winner, copy.awaiting_color = [], None, False
    return copy, me


def we_win(game, player, index, color):
    """Rule 9: imagine one game where we make this move and then
    everybody plays like the Medium bot. True if we win it."""
    copy, me = imagine_game(game, player)
    copy.play_card(me, index, color)
    for _ in range(HARD_MAX_TURNS):
        copy.end_turn()
        if copy.winner:
            return copy.winner is me
        take_turn(copy, copy.players[copy.current_player], "Medium")
    return False                                 # took too long: count as a loss


def hard_pick(game, player, playable):
    """Tries every possible move (each Wild with each color) in the same
    imagined games. Returns the (index, color) to play: the Medium bot's
    move, unless another move won clearly more imagined games."""
    moves, seen = [], set()
    for index in playable:
        card = player.hand[index]
        if (card.color, card.value) in seen:
            continue                             # same card twice: try it once
        seen.add((card.color, card.value))
        colors = Deck.COLORS if card.is_wild() else [None]
        moves += [(index, color) for color in colors]
    if len(moves) == 1:
        return moves[0]

    # Every move is tested on the same imagined games (same seeds), so
    # the comparison is fair and luck does not decide the move.
    seeds = [random.random() for _ in range(HARD_SIMULATIONS)]
    saved = random.getstate()
    wins = {}
    for move in moves:
        wins[move] = 0
        for seed in seeds:
            random.seed(seed)
            wins[move] += we_win(game, player, *move)
    random.setstate(saved)

    # Start from the Medium bot's move, and only change it if another
    # move won clearly more imagined games (less luck in the choice).
    medium = pick_best(moves, lambda move: score_card(game, player, player.hand[move[0]]))
    if player.hand[medium[0]].is_wild():
        medium = (medium[0], choose_color(player))
    best = pick_best(moves, lambda move: wins[move])
    if wins[best] - wins[medium] >= HARD_MIN_GAIN * HARD_SIMULATIONS:
        return best
    return medium


# ---------------- choosing a color (Medium) ----------------
def choose_color(player):
    """After a Wild or +4: the color we hold the most cards of."""
    counts = color_counts(player.hand)
    return pick_best(Deck.COLORS, lambda color: counts[color])


# ---------------- full turn ----------------
def pick_card(game, player, playable, level):
    """Returns (hand index, color for a Wild or None)."""
    if level == "Easy":
        index = random.choice(playable)
        card = player.hand[index]
        return index, random.choice(Deck.COLORS) if card.is_wild() else None

    if level == "Hard":
        return hard_pick(game, player, playable)

    index = pick_best(playable, lambda i: score_card(game, player, player.hand[i]))
    return index, None                     # Medium: game.py calls choose_color()


def take_turn(game, player, level="Medium"):
    playable = game.get_playable_cards(player)
    if not playable:
        card = game.draw_for_turn(player)
        if card is None:
            return
        game.say(f"{player.name} drew a card.")
        if not game.can_play(card):
            return
        playable = [len(player.hand) - 1]  # the card we just drew

    index, color = pick_card(game, player, playable, level)
    game.play_card(player, index, color)


# ---------------- thinking in the background (Hard) ----------------
class HardMove:
    """The Hard bot needs a moment to think. It thinks in a background
    thread so the window does not freeze. Check `done` to see if it is ready."""

    def __init__(self, game, player):
        self.playable = game.get_playable_cards(player)
        self.result = None                    # (index, color) when ready
        self.done = not self.playable         # nothing to think about: it will draw
        if self.playable:
            threading.Thread(target=self._run, args=(game, player), daemon=True).start()

    def _run(self, game, player):
        self.result = hard_pick(game, player, self.playable)
        self.done = True

    def play(self, game, player):
        if self.result is None:
            take_turn(game, player, "Hard")   # no playable card: draw one
        else:
            game.play_card(player, *self.result)
