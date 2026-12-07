"""Drive the sorter window headlessly on a folder of generated images."""

from pathlib import Path

import pygame
import pytest

from photo_viewer.library import Library, list_images
from photo_viewer.sorter_state import SorterSession
from photo_viewer.ui.sorter import SorterApp, run_sorter

pytestmark = pytest.mark.gui


def key(k: int, char: str = "") -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k, unicode=char, mod=0)


def type_text(app: SorterApp, text: str) -> None:
    for char in text:
        app.handle_event(key(pygame.key.key_code(char) if char.isalnum() else 0, char))


@pytest.fixture
def inbox(tmp_path: Path, make_image) -> Path:
    make_image(tmp_path / "inbox" / "beach.png", (2000, 1200), (30, 120, 220))
    make_image(tmp_path / "inbox" / "cat.jpg", (300, 200), (220, 180, 40))
    make_image(tmp_path / "inbox" / "blurry.bmp", (800, 600), (90, 90, 90))
    (tmp_path / "inbox" / "readme.txt").write_text("not an image")
    return tmp_path / "inbox"


def test_full_sorting_session(screen, inbox: Path):
    library = Library(inbox / "Photos")
    session = SorterSession(library, list_images(inbox))
    app = SorterApp(screen, session)
    app.draw(0.0)
    assert session.current.name == "beach.png"  # natural order: names without numbers

    # beach.png: create two tags with the keyboard, file it with Tab.
    type_text(app, "sea")
    app.handle_event(key(pygame.K_RETURN))
    type_text(app, "Holiday 2020")
    app.handle_event(key(pygame.K_RETURN))
    app.handle_event(key(pygame.K_TAB))
    app.draw(0.0)
    assert session.current.name == "blurry.bmp"

    # blurry.bmp: mark for deletion with the mouse.
    app.click(app.find_button("DELETE").rect.center)
    app.click(app.find_button("Done").rect.center)
    app.draw(0.0)

    # cat.jpg: reuse an existing tag by clicking it.
    app.click(app.find_button("sea").rect.center)
    app.click(app.find_button("Done").rect.center)

    assert not app.running
    assert session.done
    assert sorted(p.name for p in library.root.iterdir()) == [
        "0_holiday-2020_sea_large.png",
        "1_sea_tiny.jpg",
    ]
    assert sorted(p.name for p in inbox.iterdir()) == ["Photos", "readme.txt"]


def test_right_click_forgets_tag_but_not_buttons(screen, inbox: Path, make_image):
    make_image(inbox / "Photos" / "0_old_tiny.png")
    session = SorterSession(Library(inbox / "Photos"), list_images(inbox))
    app = SorterApp(screen, session)
    app.draw(0.0)
    # Right-clicking a button used to crash the original program.
    app.click(app.find_button("Done").rect.center, button=3)
    app.click(app.find_button("old").rect.center, button=3)
    app.draw(0.0)
    assert "old" not in session.visible_tags
    assert session.current.name == "beach.png"


def test_run_sorter_headless(inbox: Path, tmp_path: Path):
    shot = tmp_path / "shot.png"
    session = run_sorter(inbox, tmp_path / "lib", (1024, 700), max_frames=3, screenshot=shot)
    assert session is not None and not session.filed
    assert pygame.image.load(str(shot)).get_size() == (1024, 700)


def test_unreadable_image_does_not_crash(screen, tmp_path: Path):
    bad = tmp_path / "inbox" / "broken.png"
    bad.parent.mkdir()
    bad.write_bytes(b"not a png")
    session = SorterSession(Library(tmp_path / "lib"), [bad])
    app = SorterApp(screen, session)
    app.draw(0.0)
    app.done()
    assert session.filed[0].name == "0_tiny.png"
