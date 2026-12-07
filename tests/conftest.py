"""Shared fixtures. pygame always runs headless (SDL dummy drivers)."""

from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

from collections.abc import Callable, Iterator
from pathlib import Path

import pygame
import pytest

MakeImage = Callable[..., Path]


@pytest.fixture
def make_image() -> MakeImage:
    """Write a solid-colour image file and return its path."""

    def _make(
        path: Path, size: tuple[int, int] = (64, 48), color: tuple[int, int, int] = (200, 50, 50)
    ) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        surface = pygame.Surface(size)
        surface.fill(color)
        pygame.image.save(surface, str(path))
        return path

    return _make


@pytest.fixture
def screen() -> Iterator[pygame.Surface]:
    """A headless pygame display."""
    pygame.init()
    surface = pygame.display.set_mode((1280, 800))
    yield surface
    pygame.quit()
