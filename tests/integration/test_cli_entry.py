"""Run the installed command-line entry point."""

import subprocess
import sys
from pathlib import Path

import pytest

from photo_viewer.__main__ import main

pytestmark = pytest.mark.gui


def test_module_help():
    out = subprocess.run(
        [sys.executable, "-m", "photo_viewer", "--help"], capture_output=True, text=True, check=True
    )
    assert "view" in out.stdout and "sort" in out.stdout


def test_view_command(tmp_path: Path, make_image):
    make_image(tmp_path / "lib" / "0_a_tiny.png")
    shot = tmp_path / "out.png"
    args = ["view", str(tmp_path / "lib"), "--max-frames", "2", "--screenshot", str(shot)]
    assert main(args) == 0
    assert shot.exists()


def test_sort_command_defaults_library_inside_inbox(tmp_path: Path, make_image, capsys):
    make_image(tmp_path / "a.png")
    assert main(["sort", str(tmp_path), "--max-frames", "2", "--size", "800x600"]) == 0
    assert "Filed 0 image(s)" in capsys.readouterr().out
    assert (tmp_path / "a.png").exists()  # nothing filed without user input
