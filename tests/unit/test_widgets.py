import pytest

from photo_viewer.ui.widgets import clamp_scroll, fit_size, grid_layout


@pytest.mark.parametrize(
    ("box", "size", "expected"),
    [
        ((800, 600), (400, 300), (400, 300)),  # never enlarged
        ((800, 600), (1600, 600), (800, 300)),  # too wide
        ((800, 600), (400, 1200), (200, 600)),  # too tall
        ((800, 600), (1600, 1600), (600, 600)),  # both
        ((800, 600), (0, 10), (0, 0)),
    ],
)
def test_fit_size_keeps_aspect_ratio(box, size, expected):
    assert fit_size(box, size) == expected


def test_grid_layout_wraps_rows():
    cells = grid_layout(["a", "b", "c"], (10, 20), width=210, cell=(100, 30), gap=10)
    rects = [tuple(rect) for _, rect in cells]
    assert rects == [(10, 20, 100, 30), (120, 20, 100, 30), (10, 60, 100, 30)]


def test_grid_layout_has_at_least_one_column():
    cells = grid_layout(["a", "b"], (0, 0), width=5, cell=(100, 30))
    assert [r.x for _, r in cells] == [0, 0]


@pytest.mark.parametrize(
    ("offset", "content", "view", "expected"),
    [(-10, 500, 100, 0), (50, 500, 100, 50), (900, 500, 100, 400), (30, 50, 100, 0)],
)
def test_clamp_scroll(offset, content, view, expected):
    assert clamp_scroll(offset, content, view) == expected
