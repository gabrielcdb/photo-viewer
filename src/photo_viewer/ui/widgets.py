"""Small pygame helpers shared by the viewer and the sorter."""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import TypeVar

import pygame

log = logging.getLogger(__name__)

T = TypeVar("T")

Color = tuple[int, int, int]

# Palette (kept from the original project).
BLACK: Color = (0, 0, 0)
WHITE: Color = (255, 255, 255)
RED: Color = (255, 0, 0)
GREEN: Color = (0, 255, 0)
GREY: Color = (55, 55, 55)
CREAM: Color = (253, 241, 184)
AMBER: Color = (200, 145, 0)
BURNT_ORANGE: Color = (204, 85, 0)
VANILLA: Color = (225, 206, 154)
PINK: Color = (254, 150, 160)

TAG_SELECTED = GREEN
TAG_UNSELECTED = AMBER
TAG_TEXT = BLACK
BUTTON = BURNT_ORANGE
BUTTON_TEXT = VANILLA
ACCENT = PINK


def fit_size(box: tuple[int, int], size: tuple[int, int]) -> tuple[int, int]:
    """Largest size with the aspect ratio of ``size`` that fits inside ``box``.

    Images smaller than the box are not enlarged.
    """
    box_w, box_h = box
    w, h = size
    if w <= 0 or h <= 0:
        return (0, 0)
    scale = min(box_w / w, box_h / h, 1.0)
    return (max(1, round(w * scale)), max(1, round(h * scale)))


def grid_layout(
    items: Sequence[T],
    origin: tuple[int, int],
    width: int,
    cell: tuple[int, int],
    gap: int = 8,
) -> list[tuple[T, pygame.Rect]]:
    """Lay ``items`` out left-to-right, top-to-bottom in cells of size ``cell``."""
    cell_w, cell_h = cell
    columns = max(1, (width + gap) // (cell_w + gap))
    x0, y0 = origin
    return [
        (
            item,
            pygame.Rect(
                x0 + (i % columns) * (cell_w + gap), y0 + (i // columns) * (cell_h + gap), *cell
            ),
        )
        for i, item in enumerate(items)
    ]


def clamp_scroll(offset: int, content_height: int, view_height: int) -> int:
    """Clamp a scroll offset so the content never scrolls out of view."""
    return max(0, min(offset, max(0, content_height - view_height)))


@cache
def font(size: int) -> pygame.font.Font:
    return pygame.font.Font(None, size)


def draw_text(
    surface: pygame.Surface, text: str, size: int, pos: tuple[int, int], color: Color
) -> pygame.Rect:
    rendered = font(size).render(text, True, color)
    return surface.blit(rendered, pos)


@dataclass
class Button:
    """A clickable rectangle registered while drawing a frame."""

    rect: pygame.Rect
    label: str
    on_click: Callable[[], None]
    on_right_click: Callable[[], None] | None = None


def draw_button(
    surface: pygame.Surface,
    rect: pygame.Rect,
    label: str,
    bg: Color = BUTTON,
    fg: Color = BUTTON_TEXT,
    text_size: int = 28,
) -> None:
    pygame.draw.rect(surface, bg, rect, border_radius=4)
    text = font(text_size).render(label, True, fg)
    surface.blit(text, text.get_rect(center=rect.center))


def hit(buttons: Iterable[Button], pos: tuple[int, int]) -> Button | None:
    """The last-drawn (top-most) button under ``pos``."""
    found = None
    for button in buttons:
        if button.rect.collidepoint(pos):
            found = button
    return found


def load_image(path: Path) -> pygame.Surface | None:
    """Load an image, returning None (and logging) if it cannot be decoded."""
    try:
        image = pygame.image.load(str(path))
    except (pygame.error, OSError) as exc:
        log.warning("Cannot load %s: %s", path, exc)
        return None
    if pygame.display.get_surface() is not None:
        image = image.convert_alpha() if image.get_alpha() else image.convert()
    return image


def scaled(image: pygame.Surface, box: tuple[int, int]) -> pygame.Surface:
    size = fit_size(box, image.get_size())
    if size == image.get_size():
        return image
    return pygame.transform.smoothscale(image, size)


def draw_text_box(
    surface: pygame.Surface, rect: pygame.Rect, text: str, color: Color, now: float
) -> pygame.Rect:
    """Draw a single-line text input with a blinking caret; it grows with the text."""
    rendered = font(36).render(text, True, color)
    box = pygame.Rect(rect.x, rect.y, max(rect.w, rendered.get_width() + 16), rect.h)
    pygame.draw.rect(surface, color, box, 2)
    surface.blit(rendered, (box.x + 6, box.y + (box.h - rendered.get_height()) // 2))
    if now % 1.0 < 0.5:
        caret_x = box.x + 8 + rendered.get_width()
        pygame.draw.rect(surface, color, (caret_x, box.y + 5, 3, box.h - 10))
    return box


def apply_key_to_text(text: str, event: pygame.event.Event) -> str:
    """Edit ``text`` according to a KEYDOWN event (backspace or printable char)."""
    if event.key == pygame.K_BACKSPACE:
        return text[:-1]
    char = getattr(event, "unicode", "")
    if char and char.isprintable():
        return text + char
    return text
