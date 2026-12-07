"""Sorter window: show each unsorted image, pick its tags and file it.

Controls: type to filter tags (Enter creates the typed tag), click a tag to
toggle it, right-click a tag to remove it from the proposals, Tab or "Done"
files the image, "DELETE" marks it for deletion instead.
"""

from __future__ import annotations

from pathlib import Path

import pygame

from photo_viewer.library import Library, list_images
from photo_viewer.sorter_state import SorterSession
from photo_viewer.ui.base import BaseApp
from photo_viewer.ui.widgets import (
    ACCENT,
    BLACK,
    CREAM,
    GREY,
    RED,
    TAG_SELECTED,
    TAG_TEXT,
    TAG_UNSELECTED,
    WHITE,
    Button,
    clamp_scroll,
    draw_button,
    draw_text,
    draw_text_box,
    grid_layout,
    load_image,
    scaled,
)

TAG_CELL = (200, 40)
SCROLL_STEP = 50


class SorterApp(BaseApp):
    caption = "Photo sorter"

    def __init__(self, screen: pygame.Surface, session: SorterSession) -> None:
        super().__init__(screen)
        self.session = session
        self._image: tuple[Path, tuple[int, int], pygame.Surface | None] | None = None
        self._original_size: tuple[int, int] = (0, 0)

    @property
    def regions(self) -> dict[str, pygame.Rect]:
        w, h = self.screen.get_size()
        split = int(w * 0.47)
        return {
            "image": pygame.Rect(0, 0, split, h),
            "panel": pygame.Rect(split, 0, w - split, h),
            "tags": pygame.Rect(split + 30, 200, w - split - 60, h - 220),
        }

    # -- actions ------------------------------------------------------------
    def done(self) -> None:
        """File (or delete) the current image and show the next one."""
        if self.session.current is None:
            return
        self._ensure_image_loaded()
        self.session.commit(self._original_size)
        self.scroll["tags"] = 0
        if self.session.done:
            self.running = False

    def on_key(self, event: pygame.event.Event) -> None:
        session = self.session
        if event.key == pygame.K_ESCAPE:
            self.quit()
        elif event.key == pygame.K_TAB:
            self.done()
        elif event.key == pygame.K_RETURN:
            session.add_tag()
        elif event.key == pygame.K_BACKSPACE:
            session.search_text = session.search_text[:-1]
        else:
            char = getattr(event, "unicode", "")
            if char and char.isprintable():
                session.search_text += char
                self.scroll["tags"] = 0

    def on_scroll(self, pos: tuple[int, int], dy: int) -> None:
        if self.regions["tags"].collidepoint(pos):
            self.scroll["tags"] = max(0, self.scroll.get("tags", 0) - dy * SCROLL_STEP)

    # -- drawing --------------------------------------------------------------------
    def _ensure_image_loaded(self) -> pygame.Surface | None:
        current = self.session.current
        if current is None:
            return None
        box = self.regions["image"].inflate(-40, -40).size
        if self._image is None or self._image[:2] != (current, box):
            image = load_image(current)
            self._original_size = image.get_size() if image else (0, 0)
            self._image = (current, box, scaled(image, box) if image else None)
        return self._image[2]

    def draw(self, now: float) -> None:
        self.buttons = []
        session = self.session
        regions = self.regions
        screen = self.screen
        screen.fill(BLACK, regions["image"])
        screen.fill(GREY, regions["panel"])
        if session.current is None:
            return

        image = self._ensure_image_loaded()
        if image is not None:
            screen.blit(image, image.get_rect(center=regions["image"].center))
        else:
            draw_text(screen, "Cannot read this image", 40, (40, 40), RED)

        x0 = regions["panel"].x + 30
        draw_text(screen, "Add a new tag", 44, (x0, 20), ACCENT)
        box = draw_text_box(screen, pygame.Rect(x0, 60, 260, 44), session.search_text, ACCENT, now)

        add = pygame.Rect(box.right + 15, 60, 80, 44)
        draw_button(screen, add, "Add", WHITE, ACCENT, 40)
        self.buttons.append(Button(add, "Add", lambda: session.add_tag()))

        done = pygame.Rect(add.right + 15, 60, 90, 44)
        draw_button(screen, done, "Done", WHITE, ACCENT, 40)
        self.buttons.append(Button(done, "Done", self.done))

        delete = pygame.Rect(done.right + 15, 60, 130, 44)
        if session.marked_for_deletion:
            draw_button(screen, delete, "DELETE", RED, WHITE, 40)
        else:
            draw_button(screen, delete, "DELETE", CREAM, ACCENT, 40)
        self.buttons.append(Button(delete, "DELETE", session.toggle_delete))

        label = f"{session.current.name}   ({session.remaining} left)"
        draw_text(screen, label, 32, (x0, 125), ACCENT)
        if session.retag:
            draw_text(screen, "Editing tags of a library image", 26, (x0, 160), CREAM)

        self._draw_tags(regions["tags"])

    def _draw_tags(self, area: pygame.Rect) -> None:
        session = self.session
        cells = grid_layout(session.visible_tags, area.topleft, area.w, TAG_CELL, gap=12)
        content = cells[-1][1].bottom - area.y if cells else 0
        offset = clamp_scroll(self.scroll.get("tags", 0), content, area.h)
        self.scroll["tags"] = offset
        self.screen.set_clip(area)
        for tag, rect in cells:
            rect = rect.move(0, -offset)
            if not rect.colliderect(area):
                continue
            color = TAG_SELECTED if tag in session.selected else TAG_UNSELECTED
            pygame.draw.rect(self.screen, color, rect)
            draw_text(self.screen, tag, 36, (rect.x + 6, rect.y + 8), TAG_TEXT)
            self.buttons.append(
                Button(
                    rect.clip(area),
                    tag,
                    on_click=lambda t=tag: session.toggle(t),
                    on_right_click=lambda t=tag: session.forget_tag(t),
                )
            )
        self.screen.set_clip(None)


def run_sorter(
    inbox: Path,
    library_dir: Path,
    size: tuple[int, int] = (1600, 900),
    max_frames: int | None = None,
    screenshot: Path | None = None,
) -> SorterSession | None:
    """Sort the images of ``inbox`` into ``library_dir``. Returns the session."""
    pending = list_images(inbox)
    if not pending:
        return None
    session = SorterSession(Library(library_dir), pending)
    pygame.init()
    try:
        screen = pygame.display.set_mode(size, pygame.RESIZABLE)
        pygame.key.set_repeat(400, 80)
        SorterApp(screen, session).run(max_frames, screenshot)
    finally:
        pygame.quit()
    return session
