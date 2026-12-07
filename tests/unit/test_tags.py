from pathlib import Path

import pytest

from photo_viewer.tags import (
    SIZE_TAGS,
    build_filename,
    is_image,
    parse_filename,
    sanitize_tag,
    size_tag,
)


def test_parse_filename_splits_key_tags_and_extension():
    parsed = parse_filename("12_cat_garden_large.jpg")
    assert parsed.key == "12"
    assert parsed.number == 12
    assert parsed.tags == ("cat", "garden", "large")
    assert parsed.user_tags == ("cat", "garden")
    assert parsed.extension == ".jpg"


def test_parse_filename_ignores_empty_and_duplicate_tags():
    assert parse_filename("3__cat_cat_dog.png").tags == ("cat", "dog")


def test_parse_filename_without_tags_or_number():
    parsed = parse_filename("holiday.png")
    assert parsed.key == "holiday"
    assert parsed.number is None
    assert parsed.tags == ()


@pytest.mark.parametrize("name", ["0_a_b_tiny.png", "42_x.jpg", "7.gif"])
def test_build_is_inverse_of_parse(name):
    assert parse_filename(name).filename == name


def test_build_filename_lowercases_extension_and_dedupes():
    assert build_filename(5, ["a", "b", "a", ""], ".PNG") == "5_a_b.png"


@pytest.mark.parametrize(
    ("size", "expected"),
    [
        ((100, 100), "tiny"),
        ((680, 500), "tiny"),
        ((681, 500), "small"),
        ((1080, 1000), "small"),
        ((1081, 1000), "medium"),
        ((1920, 1079), "medium"),
        ((1920, 1080), "large"),
        ((4000, 3000), "large"),
    ],
)
def test_size_tag_thresholds(size, expected):
    assert size_tag(*size) == expected
    assert expected in SIZE_TAGS


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Cat", "cat"),
        ("  red car ", "red-car"),
        ("snake_case", "snake-case"),
        ("a/b\\c", "a-b-c"),
        ("été", "été"),
        ("___", ""),
        ("", ""),
    ],
)
def test_sanitize_tag(raw, expected):
    assert sanitize_tag(raw) == expected


def test_is_image(tmp_path: Path):
    (tmp_path / "a.PNG").touch()
    (tmp_path / "b.txt").touch()
    (tmp_path / "dir.jpg").mkdir()
    assert is_image(tmp_path / "a.PNG")
    assert not is_image(tmp_path / "b.txt")
    assert not is_image(tmp_path / "dir.jpg")
    assert not is_image(tmp_path / "missing.png")
