"""File-system operations on a photo library (no GUI code here)."""

from __future__ import annotations

import logging
import shutil
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from photo_viewer.tags import (
    SIZE_TAGS,
    build_filename,
    is_image,
    parse_filename,
    size_tag,
)

log = logging.getLogger(__name__)


def list_images(directory: Path) -> list[Path]:
    """Return the images directly inside ``directory``, sorted by name.

    A missing directory yields an empty list.
    """
    if not directory.is_dir():
        return []
    return sorted((p for p in directory.iterdir() if is_image(p)), key=_natural_key)


def _natural_key(path: Path) -> tuple[int, int, str]:
    """Sort numbered files numerically (2 before 10), others alphabetically."""
    parsed = parse_filename(path.name)
    number = parsed.number
    return (0, number, path.name) if number is not None else (1, 0, path.name.lower())


@dataclass
class Library:
    """A folder of sorted photos whose file names encode their tags."""

    root: Path
    images: list[Path] = field(default_factory=list)
    index: dict[str, list[Path]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.root = Path(self.root)
        self.scan()

    def scan(self) -> None:
        """(Re)read the folder and rebuild the tag index."""
        self.images = list_images(self.root)
        self.index = {}
        for image in self.images:
            for tag in parse_filename(image.name).tags:
                self.index.setdefault(tag, []).append(image)

    @property
    def tags(self) -> list[str]:
        """All tags present in the library, sorted alphabetically."""
        return sorted(self.index)

    def filter(self, selected: Iterable[str]) -> list[Path]:
        """Images carrying *all* the selected tags (empty selection -> no result)."""
        selected = list(selected)
        if not selected:
            return []
        wanted = set(selected)
        return [img for img in self.images if wanted.issubset(parse_filename(img.name).tags)]

    def next_number(self) -> int:
        """The smallest number greater than every number already used."""
        numbers = [n for img in self.images if (n := parse_filename(img.name).number) is not None]
        return max(numbers, default=-1) + 1

    def add(self, source: Path, tags: Iterable[str], size: tuple[int, int]) -> Path:
        """Move ``source`` into the library, renamed after its tags.

        The size tag is computed from ``size`` (width, height) and appended.
        Returns the new path.
        """
        self.root.mkdir(parents=True, exist_ok=True)
        user_tags = [t for t in tags if t not in SIZE_TAGS]
        name = build_filename(self.next_number(), [*user_tags, size_tag(*size)], source.suffix)
        destination = self.root / name
        log.info("Filing %s as %s", source.name, name)
        shutil.move(str(source), destination)
        self.scan()
        return destination

    def retag(self, image: Path, tags: Iterable[str], size: tuple[int, int]) -> Path:
        """Rename an image already in the library with new tags, keeping its number."""
        parsed = parse_filename(image.name)
        user_tags = [t for t in tags if t not in SIZE_TAGS]
        destination = image.with_name(
            build_filename(parsed.key, [*user_tags, size_tag(*size)], parsed.extension)
        )
        if destination != image:
            if destination.exists():
                raise FileExistsError(destination)
            log.info("Retagging %s as %s", image.name, destination.name)
            image.rename(destination)
        self.scan()
        return destination


def delete_image(path: Path) -> None:
    """Permanently delete an image file."""
    log.info("Deleting %s", path)
    path.unlink()
