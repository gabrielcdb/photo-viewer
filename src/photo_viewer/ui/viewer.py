"""Viewer window: filter the library by tags, browse thumbnails, run a slideshow.

Layout (left to right): tag panel (search box, tag list, tags of the current
image), the current image with slideshow controls, and a thumbnail grid of
the images matching the selected tags.
"""

from __future__ import annotations

import time
from pathlib import Path

import pygame

from photo_viewer.library import Library
from photo_viewer.sorter_state import SorterSession
from photo_viewer.ui.base import BaseApp
from photo_viewer.ui.widgets import (
    ACCENT,
    BLACK,
    BUTTON,
    BUTTON_TEXT,
    CREAM,
    GREEN,
    GREY,
    TAG_SELECTED,
    TAG_TEXT,
    TAG_UNSELECTED,
    VANILLA,
    Button,
    clamp_scroll,
    draw_button,
    draw_text,
    draw_text_box,
    font,
    grid_layout,
    load_image,
    scaled,
)
from photo_viewer.viewer_state import SLIDESHOW_INTERVALS, ViewerState

TAG_CELL = (115, 24)
THUMB = 150
THUMBS_LOADED_PER_FRAME = 4
SCROLL_STEP = 50


class ViewerApp(BaseApp):
    caption = "Photo viewer"

    def __init__(self, screen: pygame.Surface, state: ViewerState) -> None:
        super().__init__(screen)
        self.state = state
        self.thumbnails: dict[Path, pygame.Surface | None] = {}
        self._big: tuple[Path, tuple[int, int], pygame.Surface | None] | None = None

    # -- layout ---------------------------------------------------------------
    @property
    def regions(self) -> dict[str, pygame.Rect]:
        w, h = self.screen.get_size()
        left = int(w * 0.23)
        center = int(w * 0.44)
        split = int(h * 0.6)
        return {
            "tags": pygame.Rect(0, 100, left, split - 100),
            "image_tags": pygame.Rect(0, split + 40, left, h - split - 100),
            "image": pygame.Rect(left, 0, center, h - 60),
            "controls": pygame.Rect(left, h - 60, center, 60),
            "thumbs": pygame.Rect(left + center, 0, w - left - center, h),
            "left": pygame.Rect(0, 0, left, h),
            "left_bottom": pygame.Rect(0, split, left, h - split),
        }

    # -- input ------------------------------------------------------------------
    def on_key(self, event: pygame.event.Event) -> None:
        state = self.state
        if event.key == pygame.K_ESCAPE:
            self.quit()
        elif event.key == pygame.K_RETURN:
            state.search_text = ""
        elif event.key == pygame.K_BACKSPACE:
            state.search_text = state.search_text[:-1]
        elif event.key == pygame.K_LEFT:
            state.previous()
        elif event.key == pygame.K_RIGHT:
            state.next()
        elif event.key == pygame.K_SPACE:
            state.toggle_slideshow(time.monotonic())
        else:
            char = getattr(event, "unicode", "")
            if char and char.isprintable():
                state.search_text += char.lower()
                self.scroll["tags"] = 0

    def on_scroll(self, pos: tuple[int, int], dy: int) -> None:
        for name in ("tags", "image_tags", "thumbs"):
            if self.regions[name].collidepoint(pos):
                step = SCROLL_STEP * (2 if name == "thumbs" else 1)
                self.scroll[name] = max(0, self.scroll.get(name, 0) - dy * step)

    def change_tags(self) -> None:
        """Open the sorter on the current image, then reload the library."""
        from photo_viewer.ui.sorter import SorterApp

        image = self.state.current
        if image is None:
            return
        session = SorterSession(self.state.library, [image], retag=True)
        keep_going = SorterApp(self.screen, session).run()
        new_path = session.filed[-1] if session.filed else None
        self.thumbnails.clear()
        self._big = None
        self.state.rescan(new_path)
        pygame.display.set_caption(self.caption)
        if not keep_going:
            self.quit()

    # -- frame --------------------------------------------------------------------
    def update(self, now: float) -> None:
        self.state.tick(now)
        # Load a few thumbnails per frame so the UI stays responsive.
        missing = [p for p in self.state.results if p not in self.thumbnails]
        for path in missing[:THUMBS_LOADED_PER_FRAME]:
            image = load_image(path)
            self.thumbnails[path] = scaled(image, (THUMB, THUMB)) if image else None

    def draw(self, now: float) -> None:
        self.buttons = []
        regions = self.regions
        screen = self.screen
        screen.fill(BLACK)
        pygame.draw.rect(screen, GREY, regions["left"])
        pygame.draw.rect(screen, VANILLA, regions["left_bottom"])
        pygame.draw.rect(screen, GREY, regions["thumbs"])

        self._draw_search(now)
        self._draw_tag_list(regions["tags"])
        self._draw_current_image(regions["image"])
        self._draw_image_tags(regions["image_tags"])
        self._draw_controls(regions["controls"])
        self._draw_thumbnails(regions["thumbs"])

    def _draw_search(self, now: float) -> None:
        left = self.regions["left"]
        draw_text(self.screen, "Search tags", 36, (10, 12), ACCENT)
        box = pygame.Rect(10, 45, max(80, left.w - 150), 40)
        draw_text_box(self.screen, box, self.state.search_text, ACCENT, now)
        reset = pygame.Rect(left.right - 130, 47, 120, 36)
        draw_button(self.screen, reset, "Reset tags")
        self.buttons.append(Button(reset, "Reset tags", self._reset_tags))

    def _reset_tags(self) -> None:
        self.state.reset_tags()
        self.scroll["thumbs"] = 0

    def _toggle(self, tag: str) -> None:
        self.state.toggle_tag(tag)
        self.scroll["thumbs"] = 0

    def _draw_tags(self, area: pygame.Rect, tags: list[str], scroll_key: str) -> None:
        cells = grid_layout(tags, (area.x + 10, area.y), area.w - 20, TAG_CELL)
        content = cells[-1][1].bottom - area.y if cells else 0
        offset = clamp_scroll(self.scroll.get(scroll_key, 0), content, area.h)
        self.scroll[scroll_key] = offset
        self.screen.set_clip(area)
        for tag, rect in cells:
            rect = rect.move(0, -offset)
            if not rect.colliderect(area):
                continue
            color = TAG_SELECTED if tag in self.state.selected else TAG_UNSELECTED
            pygame.draw.rect(self.screen, color, rect)
            draw_text(self.screen, tag, 24, (rect.x + 3, rect.y + 4), TAG_TEXT)
            self.buttons.append(Button(rect.clip(area), tag, lambda t=tag: self._toggle(t)))
        self.screen.set_clip(None)

    def _draw_tag_list(self, area: pygame.Rect) -> None:
        self._draw_tags(area, self.state.visible_tags, "tags")

    def _draw_image_tags(self, area: pygame.Rect) -> None:
        if self.state.current is None:
            return
        draw_text(self.screen, "Tags of this image", 28, (10, area.y - 30), BLACK)
        self._draw_tags(area, list(self.state.current_tags), "image_tags")
        button = pygame.Rect(10, area.bottom + 15, 160, 34)
        draw_button(self.screen, button, "Change tags")
        self.buttons.append(Button(button, "Change tags", self.change_tags))

    def _draw_current_image(self, area: pygame.Rect) -> None:
        current = self.state.current
        if current is None:
            message = "Select tags" if not self.state.results else "Click a thumbnail"
            text = font(40).render(message, True, CREAM)
            self.screen.blit(text, text.get_rect(center=area.center))
            return
        box = (area.w - 20, area.h - 20)
        if self._big is None or self._big[:2] != (current, box):
            image = load_image(current)
            self._big = (current, box, scaled(image, box) if image else None)
        surface = self._big[2]
        if surface is not None:
            self.screen.blit(surface, surface.get_rect(center=area.center))
        draw_text(self.screen, current.name, 24, (area.x + 10, area.y + 8), CREAM)

    def _draw_controls(self, area: pygame.Rect) -> None:
        state = self.state
        if state.current is None:
            return
        y = area.y + 12
        show = pygame.Rect(area.x + 10, y, 130, 34)
        if state.slideshow:
            draw_button(self.screen, show, "Auto show", GREEN, BLACK)
        else:
            draw_button(self.screen, show, "Auto show")
        self.buttons.append(
            Button(show, "Auto show", lambda: state.toggle_slideshow(time.monotonic()))
        )
        x = show.right + 15
        for level in SLIDESHOW_INTERVALS:
            rect = pygame.Rect(x, y, 34, 34)
            bg = BUTTON if level == state.speed else BLACK
            draw_button(self.screen, rect, str(level), bg, BUTTON_TEXT, 34)
            self.buttons.append(
                Button(rect, f"Speed {level}", lambda lv=level: state.set_speed(lv))
            )
            x += 40
        rnd = pygame.Rect(x + 15, y, 110, 34)
        draw_button(self.screen, rnd, "Random")
        self.buttons.append(Button(rnd, "Random", state.random))

    def _draw_thumbnails(self, area: pygame.Rect) -> None:
        results = self.state.results
        if not results:
            return
        cells = grid_layout(results, (area.x + 10, area.y + 10), area.w - 20, (THUMB, THUMB))
        content = cells[-1][1].bottom - area.y + 10
        offset = clamp_scroll(self.scroll.get("thumbs", 0), content, area.h)
        self.scroll["thumbs"] = offset
        self.screen.set_clip(area)
        for path, rect in cells:
            rect = rect.move(0, -offset)
            if not rect.colliderect(area):
                continue
            thumb = self.thumbnails.get(path)
            if thumb is not None:
                self.screen.blit(thumb, thumb.get_rect(center=rect.center))
            if path == self.state.current:
                pygame.draw.rect(self.screen, ACCENT, rect, 3)
            self.buttons.append(
                Button(rect.clip(area), path.name, lambda p=path: self.state.open(p))
            )
        self.screen.set_clip(None)


def run_viewer(
    library_dir: Path,
    size: tuple[int, int] = (1600, 900),
    max_frames: int | None = None,
    screenshot: Path | None = None,
) -> None:
    pygame.init()
    try:
        screen = pygame.display.set_mode(size, pygame.RESIZABLE)
        pygame.key.set_repeat(400, 80)
        ViewerApp(screen, ViewerState(Library(library_dir))).run(max_frames, screenshot)
    finally:
        pygame.quit()
