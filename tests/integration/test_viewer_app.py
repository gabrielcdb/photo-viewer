"""Drive the viewer window headlessly on a library of generated images."""

from pathlib import Path

import pygame
import pytest

from photo_viewer.library import Library
from photo_viewer.ui.viewer import ViewerApp, run_viewer
from photo_viewer.viewer_state import ViewerState

pytestmark = pytest.mark.gui

EXAMPLES = Path(__file__).resolve().parents[2] / "examples" / "library"


@pytest.fixture
def library(tmp_path: Path, make_image) -> Library:
    root = tmp_path / "Photos"
    make_image(root / "0_cat_garden_tiny.png", color=(200, 0, 0))
    make_image(root / "1_cat_tiny.png", color=(0, 200, 0))
    make_image(root / "2_dog_garden_tiny.png", color=(0, 0, 200))
    return Library(root)


def key(k: int, char: str = "") -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k, unicode=char, mod=0)


def test_filter_open_and_navigate(screen, library: Library):
    app = ViewerApp(screen, ViewerState(library))
    app.draw(0.0)
    app.click(app.find_button("cat").rect.center)
    app.update(0.0)
    app.draw(0.0)
    assert [p.name for p in app.state.results] == ["0_cat_garden_tiny.png", "1_cat_tiny.png"]
    assert set(app.thumbnails) == set(app.state.results)

    app.click(app.find_button("1_cat_tiny.png").rect.center)
    app.draw(0.0)
    assert app.state.current.name == "1_cat_tiny.png"
    # The big image is drawn in the centre region.
    assert screen.get_at(app.regions["image"].center)[:3] == (0, 200, 0)

    app.handle_event(key(pygame.K_LEFT))
    assert app.state.current.name == "0_cat_garden_tiny.png"
    app.click(app.find_button("Speed 5").rect.center)
    app.click(app.find_button("Auto show").rect.center)
    assert app.state.slideshow and app.state.speed == 5
    app.click(app.find_button("Reset tags").rect.center)
    assert app.state.current is None and not app.state.slideshow


def test_typing_filters_tag_list(screen, library: Library):
    app = ViewerApp(screen, ViewerState(library))
    for char in "Ga":
        app.handle_event(key(0, char))
    app.draw(0.0)
    labels = {b.label for b in app.buttons}
    assert "garden" in labels and "cat" not in labels
    app.handle_event(key(pygame.K_RETURN))
    assert app.state.search_text == ""


def test_change_tags_round_trip(screen, library: Library):
    """'Change tags' opens the sorter on the current image, then reloads the library."""
    state = ViewerState(library)
    app = ViewerApp(screen, state)
    state.toggle_tag("dog")
    state.open(state.results[0])
    app.draw(0.0)
    # Queue the sorter's input: add a "bird" tag and validate.
    for char in "bird":
        pygame.event.post(key(0, char))
    pygame.event.post(key(pygame.K_RETURN))
    pygame.event.post(key(pygame.K_TAB))
    app.click(app.find_button("Change tags").rect.center)
    assert app.running
    assert state.current.name == "2_bird_dog_garden_tiny.png"
    assert "bird" in library.tags


def test_run_viewer_on_examples(tmp_path: Path):
    shot = tmp_path / "viewer.png"
    run_viewer(EXAMPLES, (1280, 720), max_frames=3, screenshot=shot)
    assert pygame.image.load(str(shot)).get_size() == (1280, 720)
