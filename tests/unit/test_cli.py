import pytest

from photo_viewer.__main__ import build_parser, main


def test_parse_view_defaults():
    args = build_parser().parse_args(["view"])
    assert args.command == "view"
    assert str(args.library) == "Photos"
    assert args.size == (1600, 900)


def test_parse_sort_with_options(tmp_path):
    args = build_parser().parse_args(
        ["sort", str(tmp_path), "--library", str(tmp_path / "lib"), "--size", "1920x1080"]
    )
    assert args.inbox == tmp_path
    assert args.library == tmp_path / "lib"
    assert args.size == (1920, 1080)


@pytest.mark.parametrize("size", ["big", "100x100", "10x"])
def test_invalid_size_is_rejected(size):
    with pytest.raises(SystemExit):
        build_parser().parse_args(["view", "--size", size])


def test_command_is_required():
    with pytest.raises(SystemExit):
        build_parser().parse_args([])


def test_view_missing_library_fails(tmp_path, capsys):
    assert main(["view", str(tmp_path / "missing")]) == 1
    assert "not found" in capsys.readouterr().err


def test_sort_empty_inbox_fails(tmp_path, capsys):
    assert main(["sort", str(tmp_path)]) == 1
    assert "No image to sort" in capsys.readouterr().err
