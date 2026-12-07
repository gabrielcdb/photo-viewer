"""State of the sorter: tag images one by one and file them into the library."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from photo_viewer.library import Library, delete_image
from photo_viewer.tags import SIZE_TAGS, parse_filename, sanitize_tag


@dataclass
class SorterSession:
    """Walks through ``pending`` images, letting the user pick tags for each.

    In normal mode the images come from an inbox folder and are moved into the
    library when committed. In *retag* mode the images already live in the
    library: they are renamed in place and keep their number.
    """

    library: Library
    pending: list[Path]
    retag: bool = False
    known_tags: set[str] = field(default_factory=set)
    selected: set[str] = field(default_factory=set)
    search_text: str = ""
    marked_for_deletion: bool = False
    position: int = 0
    filed: list[Path] = field(default_factory=list)
    deleted: list[Path] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.known_tags |= {t for t in self.library.tags if t not in SIZE_TAGS}
        if self.retag:
            # Unsorted files (e.g. IMG_0042.jpg) have no meaningful tags; sorted ones do.
            for image in self.pending:
                self.known_tags |= set(parse_filename(image.name).user_tags)
        self._preselect()

    # -- navigation -------------------------------------------------------
    @property
    def current(self) -> Path | None:
        return self.pending[self.position] if self.position < len(self.pending) else None

    @property
    def done(self) -> bool:
        return self.current is None

    @property
    def remaining(self) -> int:
        return max(len(self.pending) - self.position, 0)

    def _preselect(self) -> None:
        """When retagging, start from the tags the image already has."""
        self.selected = set()
        self.marked_for_deletion = False
        self.search_text = ""
        if self.retag and self.current is not None:
            self.selected = set(parse_filename(self.current.name).user_tags)

    # -- tag editing -------------------------------------------------------
    @property
    def visible_tags(self) -> list[str]:
        """Known tags matching the search box prefix, sorted."""
        prefix = sanitize_tag(self.search_text) if self.search_text else ""
        return sorted(t for t in self.known_tags if t.startswith(prefix))

    def toggle(self, tag: str) -> None:
        if tag in self.selected:
            self.selected.discard(tag)
        else:
            self.selected.add(tag)
            self.search_text = ""

    def add_tag(self, text: str | None = None) -> str | None:
        """Create (and select) a tag from ``text`` or the search box content."""
        tag = sanitize_tag(self.search_text if text is None else text)
        self.search_text = ""
        if not tag or tag in SIZE_TAGS or tag.isdigit():
            return None
        self.known_tags.add(tag)
        self.selected.add(tag)
        return tag

    def forget_tag(self, tag: str) -> None:
        """Remove a tag from the list of proposals (does not touch files)."""
        self.known_tags.discard(tag)
        self.selected.discard(tag)

    def toggle_delete(self) -> None:
        self.marked_for_deletion = not self.marked_for_deletion

    # -- committing --------------------------------------------------------
    def commit(self, size: tuple[int, int]) -> Path | None:
        """Apply the current choice to the current image and move to the next.

        ``size`` is the (width, height) of the current image, used for the
        size tag. Returns the new path, or None if the image was deleted.
        """
        image = self.current
        if image is None:
            raise RuntimeError("No image left to sort")
        result: Path | None
        if self.marked_for_deletion:
            delete_image(image)
            self.deleted.append(image)
            result = None
            self.library.scan()
        else:
            tags = sorted(self.selected)
            if self.retag:
                result = self.library.retag(image, tags, size)
            else:
                result = self.library.add(image, tags, size)
            self.filed.append(result)
        self.position += 1
        self._preselect()
        return result
