"""Command-line entry point: ``photo-viewer view`` and ``photo-viewer sort``."""

from __future__ import annotations

import argparse
import contextlib
import logging
import os
import sys
from pathlib import Path

from photo_viewer import __version__

DEFAULT_LIBRARY = "Photos"


def _size(text: str) -> tuple[int, int]:
    try:
        width, height = (int(v) for v in text.lower().split("x"))
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected WIDTHxHEIGHT, got {text!r}") from None
    if width < 640 or height < 480:
        raise argparse.ArgumentTypeError("window must be at least 640x480")
    return width, height


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="photo-viewer",
        description="Sort photos with tags stored in their file names, then browse them by tag.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("-v", "--verbose", action="store_true", help="log file operations")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--size", type=_size, default=(1600, 900), help="window size, e.g. 1920x1080"
    )
    common.add_argument("--max-frames", type=int, help="quit after N frames (for testing)")
    common.add_argument("--screenshot", type=Path, help="save the last frame to this PNG file")

    sub = parser.add_subparsers(dest="command", required=True)
    view = sub.add_parser("view", parents=[common], help="browse a library by tags")
    view.add_argument(
        "library",
        nargs="?",
        type=Path,
        default=Path(DEFAULT_LIBRARY),
        help=f"library folder (default: ./{DEFAULT_LIBRARY})",
    )
    sort = sub.add_parser("sort", parents=[common], help="tag the images of a folder")
    sort.add_argument(
        "inbox", nargs="?", type=Path, default=Path(), help="folder of unsorted images (default: .)"
    )
    sort.add_argument(
        "--library",
        type=Path,
        help=f"where sorted images are moved (default: INBOX/{DEFAULT_LIBRARY})",
    )
    return parser


def _enable_dpi_awareness() -> None:
    """Avoid blurry scaling on high-DPI Windows displays."""
    if sys.platform == "win32":
        import ctypes

        with contextlib.suppress(AttributeError, OSError):
            ctypes.windll.user32.SetProcessDPIAware()


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )
    _enable_dpi_awareness()
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    # Imported lazily so `--help` works without initialising pygame.
    if args.command == "view":
        from photo_viewer.ui.viewer import run_viewer

        if not args.library.is_dir():
            print(f"Library folder not found: {args.library}", file=sys.stderr)
            return 1
        run_viewer(args.library, args.size, args.max_frames, args.screenshot)
        return 0

    from photo_viewer.ui.sorter import run_sorter

    library = args.library or args.inbox / DEFAULT_LIBRARY
    session = run_sorter(args.inbox, library, args.size, args.max_frames, args.screenshot)
    if session is None:
        print(f"No image to sort in {args.inbox.resolve()}", file=sys.stderr)
        return 1
    print(f"Filed {len(session.filed)} image(s), deleted {len(session.deleted)}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
