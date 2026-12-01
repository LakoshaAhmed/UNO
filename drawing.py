# ============================================================
# DRAWING
# Small helpers to draw text and cards. Used by gui.py (the game)
# and gui_stats.py (statistics and replays).
# ============================================================
import pygame

from settings import *


_font_cache = {}


def font(size, bold=True):
    key = (size, bold)
    if key not in _font_cache:
        _font_cache[key] = pygame.font.SysFont(FONT_NAME, size, bold=bold)
    return _font_cache[key]


def draw_text(surf, text, size, color, center=None, topleft=None, bold=True):
    img = font(size, bold).render(text, True, color)
    rect = img.get_rect()
    if center:
        rect.center = center
    elif topleft:
        rect.topleft = topleft
    surf.blit(img, rect)
    return rect


def centered_rect(cx, cy, size):
    """A rectangle of the given (width, height) centered on (cx, cy)."""
    rect = pygame.Rect(0, 0, *size)
    rect.center = (cx, cy)
    return rect


def scaled_rect(area, ratio):
    """A rectangle centered in `area`, sized as a share of it."""
    return centered_rect(area.centerx, area.centery, (area.w * ratio[0], area.h * ratio[1]))


def draw_card(surf, card, rect, face_up=True, dim=False):
    pygame.draw.rect(surf, WHITE, rect, border_radius=CARD_RADIUS)
    inner = rect.inflate(-2 * CARD_BORDER, -2 * CARD_BORDER)
    corner = (inner.left + CARD_CORNER_TEXT_POS[0], inner.top + CARD_CORNER_TEXT_POS[1])

    if not face_up:
        pygame.draw.rect(surf, CARD_BACK, inner, border_radius=CARD_INNER_RADIUS)
        pygame.draw.ellipse(surf, CARD_BACK_OVAL, scaled_rect(inner, CARD_BACK_OVAL_SIZE))
        draw_text(surf, "UNO", max(MIN_CARD_FONT, rect.w // 4), GOLD, center=inner.center)
        return

    label = card.label()

    if card.is_wild():
        pygame.draw.rect(surf, BLACK, inner, border_radius=CARD_INNER_RADIUS)
        square = scaled_rect(inner, WILD_SQUARE_SIZE)
        quarters = [
            (square.left, square.top), (square.centerx, square.top),
            (square.left, square.centery), (square.centerx, square.centery),
        ]
        for (qx, qy), col in zip(quarters, COLOR_RGB.values()):
            pygame.draw.rect(surf, col, (qx, qy, square.w // 2, square.h // 2))
        size = max(MIN_CARD_FONT_BIG, rect.w // 3 + (6 if len(label) <= 2 else -4))
        draw_text(surf, label, size, WHITE, center=inner.center)
        draw_text(surf, "+4" if card.value == "Draw Four" else "W", FONT_WILD_CORNER, WHITE,
                  topleft=corner)
    else:
        base = COLOR_RGB[card.color]
        pygame.draw.rect(surf, base, inner, border_radius=CARD_INNER_RADIUS)
        pygame.draw.ellipse(surf, WHITE, scaled_rect(inner, CARD_OVAL_SIZE))
        if len(label) <= 2:
            size = max(MIN_CARD_FONT_BIG, rect.w // 2 + 4)
        else:
            size = max(MIN_CARD_FONT, rect.w // 4 + 2)
        draw_text(surf, label, size, base, center=inner.center)
        draw_text(surf, label, FONT_CARD_CORNER, WHITE, topleft=corner)

    if dim:
        shade = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(shade, (0, 0, 0, CARD_DIM_ALPHA), shade.get_rect(), border_radius=CARD_RADIUS)
        surf.blit(shade, rect.topleft)


def wrap_text(text, size, width, bold=False):
    """Splits text into lines that fit in `width` pixels.
    A "\n" in the text starts a new paragraph (returned as an empty line)."""
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split():
            test = f"{line} {word}".strip()
            if font(size, bold).size(test)[0] <= width or not line:
                line = test
            else:
                lines.append(line)
                line = word
        lines.append(line)
        lines.append("")                      # space between paragraphs
    return lines[:-1]
