"""Regenerate docs/*.png headlessly from the example library.

Usage: python scripts/screenshots.py
"""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from photo_viewer.library import Library, list_images
from photo_viewer.sorter_state import SorterSession
from photo_viewer.ui.sorter import SorterApp
from photo_viewer.ui.viewer import ViewerApp
from photo_viewer.viewer_state import ViewerState

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples" / "library"
DOCS = ROOT / "docs"
SIZE = (1280, 720)


def viewer_screenshot(screen: pygame.Surface) -> None:
    state = ViewerState(Library(EXAMPLES))
    app = ViewerApp(screen, state)
    state.toggle_tag("bug")
    state.open(state.results[1])
    for _ in range(5):  # let thumbnails load
        app.update(0.0)
    app.draw(0.0)
    pygame.image.save(screen, str(DOCS / "viewer.png"))


def sorter_screenshot(screen: pygame.Surface) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        inbox = Path(tmp)
        library = inbox / "Photos"
        library.mkdir()
        for image in list_images(EXAMPLES)[:5]:
            shutil.copy(image, library / image.name)
        shutil.copy(EXAMPLES / "7_bug_green_round_tiny.png", inbox / "IMG_0042.png")
        session = SorterSession(Library(library), list_images(inbox))
        session.toggle("bug")
        session.toggle("round")
        session.search_text = "gr"
        session.add_tag("green")
        app = SorterApp(screen, session)
        app.draw(0.25)
        pygame.image.save(screen, str(DOCS / "sorter.png"))


def main() -> None:
    DOCS.mkdir(exist_ok=True)
    pygame.init()
    try:
        screen = pygame.display.set_mode(SIZE)
        viewer_screenshot(screen)
        sorter_screenshot(screen)
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
