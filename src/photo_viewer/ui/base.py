"""Common main-loop plumbing for the pygame applications."""

from __future__ import annotations

import time
from pathlib import Path

import pygame

from photo_viewer.ui.widgets import Button, font, hit


class BaseApp:
    """Immediate-mode app: buttons are re-registered on every :meth:`draw`."""

    caption = "Photo viewer"
    fps = 30

    def __init__(self, screen: pygame.Surface) -> None:
        self.screen = screen
        self.buttons: list[Button] = []
        self.running = True
        self.quit_requested = False
        self.scroll: dict[str, int] = {}
        # Fonts become invalid after pygame.quit(); start each app with a fresh cache.
        font.cache_clear()

    # -- to override -------------------------------------------------------
    def on_key(self, event: pygame.event.Event) -> None:
        """Handle a KEYDOWN event."""

    def on_scroll(self, pos: tuple[int, int], dy: int) -> None:
        """Handle a mouse wheel movement (``dy`` > 0 means scrolling up)."""

    def update(self, now: float) -> None:
        """Advance time-based state."""

    def draw(self, now: float) -> None:
        raise NotImplementedError

    # -- input ---------------------------------------------------------------
    def quit(self) -> None:
        self.running = False
        self.quit_requested = True

    def click(self, pos: tuple[int, int], button: int = 1) -> bool:
        """Dispatch a click to the button under ``pos``. Returns True if one was hit."""
        target = hit(self.buttons, pos)
        if target is None:
            return False
        if button == 1:
            target.on_click()
        elif button == 3 and target.on_right_click is not None:
            target.on_right_click()
        return True

    def find_button(self, label: str) -> Button:
        """The first registered button with this label (handy in tests)."""
        for button in self.buttons:
            if button.label == label:
                return button
        raise LookupError(label)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.quit()
        elif event.type == pygame.KEYDOWN:
            self.on_key(event)
        elif event.type == pygame.MOUSEBUTTONUP and event.button in (1, 3):
            self.click(event.pos, event.button)
        elif event.type == pygame.MOUSEWHEEL:
            self.on_scroll(pygame.mouse.get_pos(), event.y)

    # -- loop ------------------------------------------------------------------
    def step(self, now: float | None = None) -> None:
        now = time.monotonic() if now is None else now
        for event in pygame.event.get():
            self.handle_event(event)
            if not self.running:
                return
        self.update(now)
        self.draw(now)
        pygame.display.flip()

    def run(self, max_frames: int | None = None, screenshot: Path | None = None) -> bool:
        """Run until the app stops or ``max_frames`` frames were rendered.

        Returns False if the user closed the window.
        """
        pygame.display.set_caption(self.caption)
        clock = pygame.time.Clock()
        frames = 0
        while self.running and (max_frames is None or frames < max_frames):
            self.step()
            frames += 1
            clock.tick(self.fps)
        if screenshot is not None:
            screenshot.parent.mkdir(parents=True, exist_ok=True)
            pygame.image.save(self.screen, str(screenshot))
        return not self.quit_requested
