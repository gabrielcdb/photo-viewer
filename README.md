# photo-viewer

[![CI](https://github.com/gabrielcdb/photo-viewer/actions/workflows/ci.yml/badge.svg)](https://github.com/gabrielcdb/photo-viewer/actions/workflows/ci.yml)

A small desktop tool to **tag photos** and then **browse them by tag**, written in Python with
[pygame-ce](https://pyga.me/).

There is no database: tags are stored in the file names themselves, so a photo library is just a
folder that stays readable by any other program and survives copies, backups and cloud sync.

```
Photos/
  0_orange_round_tiny.png
  2_bug_pink_round_tiny.png
  12_beach_holiday-2020_large.jpg
  └┬┘ └──────────┬─────────┘ └─┬─┘
 number    your tags        size tag (computed)
```

| Viewer | Sorter |
| --- | --- |
| ![Viewer](docs/viewer.png) | ![Sorter](docs/sorter.png) |

## Features

**Sorter** (`photo-viewer sort`)
- Shows the unsorted images of a folder one by one.
- Pick existing tags, or type a new one; the tag list is filtered as you type.
- On *Done* the image is renamed `<number>_<tags>_<size>.<ext>` and moved into the library.
  The number is always unique, the size tag (`tiny`, `small`, `medium`, `large`) is computed from
  the resolution.
- *DELETE* marks an image to be deleted instead of filed.

**Viewer** (`photo-viewer view`)
- Lists every tag of the library, with a search box to filter the list.
- Select tags to show the images that have **all** of them as a scrollable thumbnail grid.
- Click a thumbnail to display it large, use the arrow keys to move between results.
- Slideshow with five speeds, and a *Random* button.
- *Change tags* reopens the sorter on the displayed image to edit its tags (it keeps its number).

## Installation

Requires Python 3.10+.

```bash
git clone https://github.com/gabrielcdb/photo-viewer.git
cd photo-viewer
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -e .
```

## Usage

Try the viewer on the bundled example library:

```bash
photo-viewer view examples/library
```

Sort your own photos: put them in a folder and run the sorter there. Sorted images go to a
`Photos/` sub-folder by default.

```bash
photo-viewer sort ~/Pictures/to-sort                     # files into ~/Pictures/to-sort/Photos
photo-viewer sort ~/Pictures/to-sort --library ~/Pictures/library
photo-viewer view ~/Pictures/library
```

`python -m photo_viewer ...` works too. Common options:

| Option | Meaning |
| --- | --- |
| `--size WIDTHxHEIGHT` | initial window size (default `1600x900`; the window is resizable) |
| `-v`, `--verbose` | log every file that is moved, renamed or deleted |
| `--max-frames N` | quit after N frames (used for automated tests) |
| `--screenshot FILE` | save the last frame as a PNG |

### Controls

| | Sorter | Viewer |
| --- | --- | --- |
| Type | filter tags / write a new tag | filter the tag list |
| `Enter` | create the typed tag | clear the search box |
| `Tab` | done: file the image, show the next | |
| `Left` / `Right` | | previous / next result |
| `Space` | | start / stop the slideshow |
| Left click | toggle a tag, press a button | toggle a tag, open a thumbnail, press a button |
| Right click | remove a tag from the proposals | |
| Mouse wheel | scroll the tag list | scroll the tag list or thumbnails |
| `Esc` | quit | quit |

## Project structure

```
src/photo_viewer/
  tags.py           file-name format: parse/build names, size tags, tag sanitising
  library.py        file-system logic: list images, tag index, AND filter, file/retag/delete
  sorter_state.py   sorter session (pure state machine, no pygame)
  viewer_state.py   viewer state: selection, results, navigation, slideshow timing
  ui/
    widgets.py      drawing helpers, layout (grid, fit-to-box, scrolling), image loading
    base.py         immediate-mode app loop (event dispatch, buttons, max-frames, screenshot)
    sorter.py       sorter window
    viewer.py       viewer window
  __main__.py       command-line interface
examples/library/   eight small sample images
scripts/screenshots.py  regenerates the README screenshots headlessly
```

The pygame windows only draw the state objects and translate input into method calls, so all the
behaviour (filtering, numbering, renaming, slideshow timing...) is tested without a display.

## Testing

```bash
pip install -e .[dev]
ruff check . && ruff format --check .
pytest
```

- `tests/unit/` - pure logic: file-name format, library index and filtering, sorter and viewer
  state, layout helpers, CLI parsing.
- `tests/integration/` - generate real images in a temporary folder and drive the actual pygame
  windows headlessly (SDL `dummy` video driver): a full sorting session, the viewer's filter,
  navigation and slideshow controls, the *Change tags* round trip, and the CLI entry point.

No real display is needed: `tests/conftest.py` sets `SDL_VIDEODRIVER=dummy`, and CI runs on
Ubuntu with Python 3.11-3.13.

## License

[MIT](LICENSE)
