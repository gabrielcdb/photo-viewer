from pathlib import Path

import pytest

from photo_viewer.library import Library
from photo_viewer.sorter_state import SorterSession


def make_session(tmp_path: Path, *inbox_names: str, retag: bool = False) -> SorterSession:
    lib_dir = tmp_path / "lib"
    lib_dir.mkdir()
    (lib_dir / "0_cat_garden_tiny.png").touch()
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    pending = []
    for name in inbox_names:
        (inbox / name).touch()
        pending.append(inbox / name)
    return SorterSession(Library(lib_dir), pending, retag=retag)


def test_known_tags_exclude_size_tags(tmp_path):
    session = make_session(tmp_path, "a.png")
    assert session.visible_tags == ["cat", "garden"]


def test_search_filters_by_prefix(tmp_path):
    session = make_session(tmp_path, "a.png")
    session.search_text = "Ga"
    assert session.visible_tags == ["garden"]


def test_add_tag_sanitizes_and_selects(tmp_path):
    session = make_session(tmp_path, "a.png")
    session.search_text = "Red Car"
    assert session.add_tag() == "red-car"
    assert session.selected == {"red-car"}
    assert session.search_text == ""


@pytest.mark.parametrize("text", ["", "   ", "tiny", "42", "___"])
def test_add_tag_rejects_invalid(tmp_path, text):
    session = make_session(tmp_path, "a.png")
    assert session.add_tag(text) is None
    assert session.selected == set()


def test_toggle_and_forget(tmp_path):
    session = make_session(tmp_path, "a.png")
    session.toggle("cat")
    assert session.selected == {"cat"}
    session.toggle("cat")
    assert session.selected == set()
    session.toggle("garden")
    session.forget_tag("garden")
    assert "garden" not in session.visible_tags
    assert session.selected == set()


def test_commit_files_images_in_order(tmp_path):
    session = make_session(tmp_path, "a.png", "b.jpg")
    assert session.remaining == 2
    session.toggle("cat")
    first = session.commit((100, 100))
    assert first.name == "1_cat_tiny.png"
    assert session.selected == set()  # reset for the next image
    assert session.current.name == "b.jpg"
    second = session.commit((3000, 2000))
    assert second.name == "2_large.jpg"
    assert session.done
    assert session.filed == [first, second]
    with pytest.raises(RuntimeError):
        session.commit((1, 1))


def test_commit_marked_for_deletion_removes_file(tmp_path):
    session = make_session(tmp_path, "a.png")
    image = session.current
    session.toggle_delete()
    assert session.commit((10, 10)) is None
    assert not image.exists()
    assert session.deleted == [image]
    assert session.filed == []


def test_retag_preselects_existing_tags_and_keeps_number(tmp_path):
    lib_dir = tmp_path / "lib"
    lib_dir.mkdir()
    image = lib_dir / "5_cat_garden_tiny.png"
    image.touch()
    session = SorterSession(Library(lib_dir), [image], retag=True)
    assert session.selected == {"cat", "garden"}  # size tag not re-selected
    session.toggle("garden")
    new = session.commit((10, 10))
    assert new.name == "5_cat_tiny.png"


def test_unsorted_file_names_do_not_create_tags(tmp_path):
    session = make_session(tmp_path, "IMG_0042.jpg", "holiday_beach.png")
    assert session.visible_tags == ["cat", "garden"]
