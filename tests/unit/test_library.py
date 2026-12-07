from pathlib import Path

import pytest

from photo_viewer.library import Library, delete_image, list_images


def touch(directory: Path, *names: str) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)
    paths = [directory / name for name in names]
    for path in paths:
        path.touch()
    return paths


def test_list_images_sorts_numerically_and_skips_other_files(tmp_path):
    touch(tmp_path, "10_a.png", "2_b.jpg", "notes.txt", "zeta.png", "Alpha.png")
    names = [p.name for p in list_images(tmp_path)]
    assert names == ["2_b.jpg", "10_a.png", "Alpha.png", "zeta.png"]


def test_list_images_of_missing_folder_is_empty(tmp_path):
    assert list_images(tmp_path / "nope") == []


def test_tags_and_and_filter(tmp_path):
    touch(tmp_path, "0_cat_garden_tiny.png", "1_cat_tiny.png", "2_dog_garden_large.jpg")
    lib = Library(tmp_path)
    assert lib.tags == ["cat", "dog", "garden", "large", "tiny"]
    assert [p.name for p in lib.filter(["cat"])] == ["0_cat_garden_tiny.png", "1_cat_tiny.png"]
    assert [p.name for p in lib.filter(["cat", "garden"])] == ["0_cat_garden_tiny.png"]
    assert lib.filter([]) == []
    assert lib.filter(["unknown"]) == []


def test_next_number_uses_max_not_count(tmp_path):
    # Numbers 0 and 5 exist: counting files would give 2 and could collide later.
    touch(tmp_path, "0_a.png", "5_b.png", "photo.png")
    assert Library(tmp_path).next_number() == 6
    assert Library(tmp_path / "empty").next_number() == 0


def test_add_moves_and_renames(tmp_path):
    inbox = tmp_path / "inbox"
    (src,) = touch(inbox, "IMG_001.JPG")
    lib = Library(tmp_path / "lib")
    touch(lib.root, "3_old.png")
    lib.scan()
    new = lib.add(src, ["sea", "tiny", "boat"], (2000, 1200))
    assert new == lib.root / "4_sea_boat_large.jpg"
    assert new.exists() and not src.exists()
    assert "sea" in lib.tags


def test_retag_keeps_number(tmp_path):
    (img,) = touch(tmp_path, "7_cat_tiny.png")
    lib = Library(tmp_path)
    new = lib.retag(img, ["dog"], (10, 10))
    assert new.name == "7_dog_tiny.png"
    assert not img.exists()
    assert lib.tags == ["dog", "tiny"]


def test_retag_unchanged_is_noop(tmp_path):
    (img,) = touch(tmp_path, "7_cat_tiny.png")
    assert Library(tmp_path).retag(img, ["cat"], (10, 10)) == img
    assert img.exists()


def test_retag_refuses_to_overwrite(tmp_path):
    a, _ = touch(tmp_path, "7_cat_tiny.png", "7_dog_tiny.png")
    with pytest.raises(FileExistsError):
        Library(tmp_path).retag(a, ["dog"], (10, 10))


def test_delete_image(tmp_path):
    (img,) = touch(tmp_path, "x.png")
    delete_image(img)
    assert not img.exists()
