"""Tag encoding in file names.

Sorted photos are stored as ``<number>_<tag1>_<tag2>_..._<size>.<ext>``: the
first underscore-separated token is a unique number, the remaining tokens are
tags. One of the tags is an automatically computed *size tag* describing the
image resolution (``tiny``, ``small``, ``medium`` or ``large``).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

IMAGE_EXTENSIONS = frozenset({".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"})

SIZE_TAGS = ("tiny", "small", "medium", "large")

_FULL_HD = 1920 * 1080
_SMALL_MAX = 1080 * 1000
_TINY_MAX = 680 * 500

_INVALID_TAG_CHARS = re.compile(r"[^\w\-]+")


def is_image(path: Path) -> bool:
    """Return True if ``path`` is a regular file with a supported image extension."""
    return path.suffix.lower() in IMAGE_EXTENSIONS and path.is_file()


def size_tag(width: int, height: int) -> str:
    """Classify an image resolution into one of :data:`SIZE_TAGS`."""
    pixels = width * height
    if pixels >= _FULL_HD:
        return "large"
    if pixels > _SMALL_MAX:
        return "medium"
    if pixels > _TINY_MAX:
        return "small"
    return "tiny"


def sanitize_tag(text: str) -> str:
    """Normalise user input into a tag usable inside a file name.

    Tags are lower-cased, whitespace and invalid characters become ``-`` and
    underscores (the tag separator) are not allowed. Returns ``""`` if nothing
    usable is left.
    """
    tag = _INVALID_TAG_CHARS.sub("-", text.strip().lower()).replace("_", "-")
    return tag.strip("-")


@dataclass(frozen=True)
class TaggedName:
    """The parsed components of a sorted file name."""

    key: str
    tags: tuple[str, ...]
    extension: str

    @property
    def number(self) -> int | None:
        """The numeric identifier, or None if the key is not a number."""
        return int(self.key) if self.key.isdigit() else None

    @property
    def user_tags(self) -> tuple[str, ...]:
        """Tags chosen by the user (all tags except size tags)."""
        return tuple(t for t in self.tags if t not in SIZE_TAGS)

    @property
    def filename(self) -> str:
        return build_filename(self.key, self.tags, self.extension)


def parse_filename(name: str) -> TaggedName:
    """Split a file name into its key, tags and extension.

    >>> parse_filename("12_cat_garden_large.jpg")
    TaggedName(key='12', tags=('cat', 'garden', 'large'), extension='.jpg')
    """
    path = Path(name)
    key, *tags = path.stem.split("_")
    # Remove empty tokens (double underscores) and duplicates, keep order.
    unique = tuple(dict.fromkeys(t for t in tags if t))
    return TaggedName(key=key, tags=unique, extension=path.suffix)


def build_filename(key: str | int, tags: list[str] | tuple[str, ...], extension: str) -> str:
    """Build a file name from its components (inverse of :func:`parse_filename`)."""
    parts = [str(key), *dict.fromkeys(t for t in tags if t)]
    return "_".join(parts) + extension.lower()
