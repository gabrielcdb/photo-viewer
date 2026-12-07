"""State of the viewer: tag filter, current image and slideshow (no GUI code)."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from pathlib import Path

from photo_viewer.library import Library
from photo_viewer.tags import parse_filename

# Slideshow speed levels (1 = slowest) -> seconds between two images.
SLIDESHOW_INTERVALS: dict[int, float] = {1: 5.0, 2: 3.0, 3: 1.0, 4: 0.5, 5: 0.25}
DEFAULT_SPEED = 3


@dataclass
class ViewerState:
    """Selected tags, filtered results and the image currently displayed."""

    library: Library
    selected: list[str] = field(default_factory=list)
    search_text: str = ""
    results: list[Path] = field(default_factory=list)
    index: int | None = None
    slideshow: bool = False
    speed: int = DEFAULT_SPEED
    last_advance: float = 0.0

    # -- tag filter --------------------------------------------------------
    @property
    def visible_tags(self) -> list[str]:
        """Library tags starting with the search text."""
        return [t for t in self.library.tags if t.startswith(self.search_text)]

    def toggle_tag(self, tag: str) -> None:
        if tag in self.selected:
            self.selected.remove(tag)
        else:
            self.selected.append(tag)
        self._refresh_results()

    def reset_tags(self) -> None:
        self.selected.clear()
        self._refresh_results()

    def rescan(self, current: Path | None = None) -> None:
        """Reload the library (e.g. after a retag) and keep showing ``current``."""
        self.library.scan()
        self.selected = [t for t in self.selected if t in self.library.index]
        self._refresh_results()
        if current is not None and current in self.results:
            self.index = self.results.index(current)

    def _refresh_results(self) -> None:
        """Re-run the filter, keeping the displayed image if it still matches."""
        shown = self.current
        self.results = self.library.filter(self.selected)
        if shown is not None and shown in self.results:
            self.index = self.results.index(shown)
        elif self.index is not None and self.results:
            self.index = 0
        else:
            self.index = None
            self.slideshow = False

    # -- navigation ----------------------------------------------------------
    @property
    def current(self) -> Path | None:
        if self.index is None or not self.results:
            return None
        return self.results[self.index]

    @property
    def current_tags(self) -> tuple[str, ...]:
        image = self.current
        return parse_filename(image.name).tags if image else ()

    def open(self, image: Path) -> None:
        self.index = self.results.index(image)

    def next(self) -> None:
        if self.index is not None and self.index + 1 < len(self.results):
            self.index += 1

    def previous(self) -> None:
        if self.index is not None and self.index > 0:
            self.index -= 1

    def random(self, rng: random.Random | None = None) -> None:
        if self.results:
            self.index = (rng or random).randrange(len(self.results))

    # -- slideshow ---------------------------------------------------------------
    @property
    def interval(self) -> float:
        return SLIDESHOW_INTERVALS[self.speed]

    def toggle_slideshow(self, now: float = 0.0) -> None:
        if self.current is None:
            self.slideshow = False
            return
        self.slideshow = not self.slideshow
        self.last_advance = now

    def set_speed(self, level: int) -> None:
        if level not in SLIDESHOW_INTERVALS:
            raise ValueError(f"Speed must be one of {sorted(SLIDESHOW_INTERVALS)}")
        self.speed = level

    def tick(self, now: float) -> bool:
        """Advance the slideshow if its interval elapsed (wraps around).

        Returns True when the displayed image changed.
        """
        if not self.slideshow or self.index is None or not self.results:
            return False
        if now - self.last_advance < self.interval:
            return False
        self.last_advance = now
        self.index = (self.index + 1) % len(self.results)
        return True
