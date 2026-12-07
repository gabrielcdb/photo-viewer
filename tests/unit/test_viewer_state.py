import random
from pathlib import Path

import pytest

from photo_viewer.library import Library
from photo_viewer.viewer_state import SLIDESHOW_INTERVALS, ViewerState

NAMES = ["0_cat_garden_tiny.png", "1_cat_tiny.png", "2_dog_garden_large.png", "3_cat_large.png"]


@pytest.fixture
def state(tmp_path: Path) -> ViewerState:
    for name in NAMES:
        (tmp_path / name).touch()
    return ViewerState(Library(tmp_path))


def names(paths):
    return [p.name for p in paths]


def test_initially_nothing_selected(state):
    assert state.results == []
    assert state.current is None
    assert state.visible_tags == ["cat", "dog", "garden", "large", "tiny"]


def test_search_prefix(state):
    state.search_text = "ga"
    assert state.visible_tags == ["garden"]


def test_toggle_tags_filters_with_and(state):
    state.toggle_tag("cat")
    assert names(state.results) == [NAMES[0], NAMES[1], NAMES[3]]
    state.toggle_tag("garden")
    assert names(state.results) == [NAMES[0]]
    state.toggle_tag("cat")
    assert names(state.results) == [NAMES[0], NAMES[2]]
    state.reset_tags()
    assert state.results == [] and state.selected == []


def test_navigation_does_not_wrap(state):
    state.toggle_tag("cat")
    assert state.current is None
    state.next()  # nothing opened yet: no-op
    assert state.current is None
    state.open(state.results[0])
    state.previous()
    assert state.index == 0
    state.next()
    state.next()
    state.next()
    assert state.index == 2
    assert state.current_tags == ("cat", "large")


def test_filter_change_keeps_current_image_if_still_matching(state):
    state.toggle_tag("cat")
    state.open(state.results[2])  # 3_cat_large
    state.toggle_tag("large")
    assert state.current.name == "3_cat_large.png"
    state.toggle_tag("tiny")  # cat+large+tiny: no match
    assert state.current is None


def test_filter_change_falls_back_to_first_result(state):
    state.toggle_tag("cat")
    state.open(state.results[1])  # 1_cat_tiny
    state.toggle_tag("large")
    assert state.current.name == "3_cat_large.png"


def test_random(state):
    state.random()  # no results: no-op
    assert state.index is None
    state.toggle_tag("cat")
    state.random(random.Random(1))
    assert state.index in range(3)


def test_slideshow_wraps_and_respects_interval(state):
    state.toggle_tag("cat")
    state.toggle_slideshow(now=0)
    assert not state.slideshow  # nothing displayed yet
    state.open(state.results[2])
    state.set_speed(3)
    state.toggle_slideshow(now=100.0)
    assert state.slideshow
    assert not state.tick(100.5)
    assert state.tick(101.0)
    assert state.index == 0  # wrapped
    assert state.tick(102.0)
    assert state.index == 1


def test_set_speed_validation(state):
    for level in SLIDESHOW_INTERVALS:
        state.set_speed(level)
        assert state.interval == SLIDESHOW_INTERVALS[level]
    with pytest.raises(ValueError):
        state.set_speed(9)


def test_rescan_follows_renamed_image(state, tmp_path):
    state.toggle_tag("cat")
    state.open(state.results[0])
    old = state.current
    new = old.with_name("0_cat_tiny.png")
    old.rename(new)
    state.rescan(new)
    assert state.current == new
    assert "garden" in state.library.tags  # still used by 2_dog_garden_large
