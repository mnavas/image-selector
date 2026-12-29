# Image Selector

A keyboard-driven desktop tool for triaging and organizing photos. Load a source library and an album folder, browse images with arrow keys, and move or delete them without ever touching the mouse.

![Triage view](docs/main.jpg)

*Triage view — browse, move, and delete with the keyboard.*

![Edit mode](docs/edit.jpg)

*Edit mode — non-destructive adjustments, 20 film simulations, crop, and rotate.*

## Features

- Two-panel layout: **Library** (source) and **Album** (destination) shown side by side as **photo filmstrips** — real thumbnails, loaded in the background so big card dumps stay fast; the active strip is lit, the other dims
- One clear main action that follows the active side — **Keep in Album ↑** / **Back to Library ↓** — and every button shows its key
- A short confirmation after each move, trash, rotate or undo ("Moved to Album · IMG_0003.jpg — Ctrl+Z to undo")
- **Shortcuts sheet** — press `?` or `F1`
- **Print check** for the album: pick 4R or Instax and photos that need cropping get a red ring and ✂
- Large preview with **zoom** (mouse wheel, cursor-centred) and **pan** (left-drag); double-click to reset
- **Multi-language interface** — English, Español, Português, and Deutsch. Auto-detected from the system locale on first launch; switchable anytime from the 🌐 button next to the folder controls
- **Edit mode** — enter with `E`, full-screen non-destructive editor with live preview
  - Colour adjustments: Brightness, Contrast, Exposure, Saturation, Shadows, Highlights
  - **Look grid** — every film simulation and camera profile shown as a small preview of *your* photo; click one, or press **↑ / ↓ to step through them** and watch the live preview change
  - **10 camera picture profiles**: Standard, Vivid, Neutral, Faithful, Flat/Log, Landscape, Portrait, Monochrome, plus High/Low Contrast presets
  - **20 Fujifilm-inspired film simulations**: Provia, Velvia, Astia, Classic Chrome, Classic Neg, Acros, Eterna, Sepia, Faded/Matte, Cross Process, Fortia SP, Neopan 1600, T64, Pro 800Z, Pro 400H, Pro 160C, Pro 160S, Superia 1600, Superia 400, Superia 100
  - **Auto adjustments**: Normalize (CLAHE), Auto Levels, Auto Tone, Auto White Balance
  - **Filter visibility manager** — hide filters you never use via the ⚙ Manage button; preference is remembered between sessions
  - **AI Edit** — type a prompt ("warm cinematic look", "too dark fix it") and all sliders update automatically. Uses Claude (Anthropic API key) or a local **Ollama** vision model — no cloud account needed if Ollama is running
  - Interactive **crop tool** — free-form drag handles (no locked aspect ratio) with rule-of-thirds grid; each handle moves only its own edge, and the view auto-resets to fit-window when you enter crop mode so what you see always matches what you're dragging
  - Rotate left / right inside edit mode (non-destructive, applied at save time)
  - **Save As** dialog pre-filled with original filename; extension auto-inherited if omitted
  - Original file creation date always preserved on save
- Quick rotate 90° CW with `R` — saves in-place immediately, atomically (temp file + rename), so a failed write never corrupts the original
- Unicode-safe file paths — filenames with accents, ñ, or non-Latin characters load and save correctly on every platform
- Keyboard-first workflow — navigate, move, and delete without leaving the keyboard
- File creation dates preserved on every move and save
- Deletes go to the system trash, not permanent deletion
- Single-level undo for moves
- Lazy EXIF loading — handles large card dumps without blocking the UI
- Remembers last used folders, language, and filter preferences between sessions

## Keyboard Shortcuts

### Triage mode

| Key | Action |
|-----|--------|
| `←` / `→` | Previous / next image in focused panel |
| `↑` | Move current image from Library → Album |
| `↓` | Move current image from Album → Library |
| `Tab` | Switch focus between Library and Album panels |
| `?` / `F1` | Show all keyboard shortcuts |
| Double-click a thumbnail | Open it in edit mode |
| `Del` / `Backspace` | Send current image to trash |
| `Ctrl+Z` | Undo last move |
| `E` | Open edit mode for the current image |
| `R` | Quick rotate 90° CW and save in-place |
| Mouse wheel | Zoom in / out (cursor-centred) |
| Left drag | Pan while zoomed |
| Double-click | Reset zoom |

### Edit mode

| Key | Action |
|-----|--------|
| `Ctrl+S` | Save As |
| `↑` / `↓` | Previous / next filter (live preview) |
| `Esc` | Back to triage (discard edits) |
| `Enter` | Confirm crop (when crop tool is active) |
| `Esc` | Cancel crop (when crop tool is active) |

## Installation

```bash
git clone https://github.com/mnavas/image-selector.git
cd image-selector
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Install as an app

**Windows 10 or 11**

1. [Download the ZIP](https://github.com/mnavas/image-selector/archive/refs/heads/main.zip), right-click it, choose **Extract All**, and put the folder where it can stay.
2. Double-click **install.bat**. If Windows says it protected your PC, click **More info**, then **Run anyway**.
3. Open **Image Selector** from the Start menu.

**Mac**

In Terminal:

```bash
curl -fsSL https://github.com/mnavas/image-selector/archive/main.tar.gz | tar xz && bash image-selector-main/install.command
```

Then press ⌘ Space, type **Image Selector** and press Return.

**Linux**

```bash
git clone https://github.com/mnavas/image-selector.git
cd image-selector
./install-desktop.sh
```

On Windows and Mac the installer brings its own Python and keeps everything inside
this folder (`.tools` and `.venv`). To update, do the same steps again. To take the icon away,
run `install.bat --remove` or `bash install.command --remove`; then delete the folder.

`./install-desktop.sh --remove` removes it on Linux.

`launch.sh` checks the Python environment on every start and rebuilds it with
`./setup-venv.sh` if it is missing or broken (for example after a system Python
upgrade), so the app keeps working from the app grid.

For platform-specific system dependencies, desktop launcher setup, and Windows / macOS notes see **[docs/installation.md](docs/installation.md)**.

## Project Structure

```
image_selector/
├── main.py                  # Entry point
├── app_controller.py        # Action logic and UI coordination
├── config.py                # JSON config (~/.config/image_selector/)
├── i18n.py                  # Static translations (en/es/pt/de) + locale detection
├── img_io.py                # Unicode-safe imread/imwrite (accented filenames, ñ, CJK, ...)
├── image_collection.py      # Folder scanner and image list model
├── file_ops.py              # Move, trash, undo with timestamp preservation
├── thumbnail_cache.py       # LRU OpenCV thumbnail cache
├── edit_ops.py              # Pure OpenCV image editing functions + EditState
├── film_luts.py             # Fujifilm-inspired film simulation functions
├── ai_edit.py               # AI edit helpers — encoding, API calls, response parsing
├── mcp_server.py            # MCP server for Claude Code integration
├── widgets/
│   ├── main_window.py       # Main window, keyboard handling, menus
│   ├── preview_widget.py    # Zoomable/pannable image preview (QPainter)
│   ├── edit_panel.py        # Full-screen edit mode overlay
│   ├── thumbnail_strip.py   # Scrollable filename-strip
│   └── info_bar.py          # Filename / date / size / position bar
├── requirements.txt
└── docs/
    ├── installation.md
    ├── user-guide.md
    ├── architecture.md
    └── versioning/
        ├── v0.0.1/
        ├── v0.0.2/
        └── v0.0.3/
```

## Roadmap

- HEIC support (`pillow-heif`), RAW support (`rawpy`), batch editing

## Changelog

### v1.3.1

- **Editor redesign.** Looks are a grid of live previews of the current photo (they follow the Quick-fix you pick); hide unused ones with *Manage*.
- Clear sections — Quick fix · Look · Adjustments · AI edit — with a fixed *This photo's edits* footer (Copy / Paste / Apply to album).
- Sliders show their value in teal when changed; **double-click a slider to reset it** (undoable); *Reset all* sits in the section header.
- Header: Back (Esc), name + *edited* badge, undo/redo, hold-to-compare (\\), rotate, Crop, and Save As (Ctrl+S) as the one main action. The crop ratio picker and Apply Crop only appear while cropping, and Save As waits until the crop is applied.

### v1.3.0

- **Sorting screen redesign.** Filmstrips show real thumbnails (background loading, EXIF-upright), the active strip is lit and the other dimmed with a "Tab to switch" hint, and counts sit in each strip header.
- One contextual main button (Keep in Album ↑ / Back to Library ↓); key hints on every button; Undo greys out when there's nothing to undo.
- Toast confirmations for move, copy, trash, rotate and undo; a hint when ↑/↓ is pressed on the wrong side.
- `?` / `F1` shortcuts sheet; double-click a thumbnail to edit it.
- Slim header with Library → Album folder buttons (full path on hover).
- Print check runs as soon as you pick 4R / Instax; failing photos get a red ring + ✂.
- Empty-folder messages and a first-launch welcome explaining the two folders.
- New strings in English, Spanish, Portuguese and German.

### v1.2.1

**Fixes**

- **Starts again after Ubuntu's Python 3.14 upgrade** — the old `.venv` pointed at the removed Python 3.12. `launch.sh` now rebuilds a missing or broken venv automatically (`./setup-venv.sh` does it by hand).
- **AI-edit bridge works on fresh installs** — `requirements.txt` now pins `mcp<2`; mcp 2.x renamed the `FastMCP` API that `mcp_server.py` uses.

**New**

- **Install as an app** — `./install-desktop.sh` adds Image Selector to the app grid with its own icon (and `--remove` takes it out).

### v1.2.0

**New features**

- **Camera picture profiles** — Standard, Vivid, Neutral, Faithful, Flat/Log, Landscape, Portrait, Monochrome, plus High/Low Contrast tone presets, alongside the 20 film simulations.
- **Filters are now a dropdown** instead of a long radio list — and in edit mode you can press **↑ / ↓ to cycle through every filter** with the live preview updating, so you can compare looks quickly without the mouse. (Arrow keys keep triage move-to-album/library behaviour outside edit mode.) Hidden-filter management and the AI-edit filter list include the new profiles too.

### v1.1.0

**New features**

- **Multi-language UI** — English, Español, Português, and Deutsch. The app detects the system locale on first launch and picks a matching language automatically (falling back to English for unsupported locales); it can be changed anytime from the 🌐 button next to the folder controls or from **File → Language**, and the choice is remembered between sessions.
- **Unicode-safe file I/O** — image loading and saving now goes through `img_io.py`, which reads/writes via byte buffers (`np.fromfile` + `cv2.imdecode`/`imencode`) instead of handing raw paths to OpenCV. This fixes a real bug on Windows, where OpenCV silently fails to open or save files whose paths contain accented letters, ñ, or other non-ASCII characters.

**Bug fixes**

- **Crop tool was quietly recentring instead of resizing from one side.** Dragging a single edge handle (e.g. the right-middle handle) previously also shifted the opposite edge, making the crop shrink toward the centre no matter which handle you grabbed. The resize logic is now fully free-form: each handle moves only the edge(s) it controls, and the opposite edge/corner never moves. (This also removes the locked-aspect-ratio behaviour the crop tool had before — crop is now a free rectangle, like most photo editors.)
- **Crop handles were unreliable to grab.** Hit-testing picked whichever handle came first in an internal list when handles were close together (small crop rects), so a click aimed at a mid-edge handle could silently grab a corner instead. It now always picks the handle actually closest to the click.
- **Crop coordinates could desync from what was visible on screen.** If you zoomed or panned the preview before entering crop mode, the crop tool kept computing positions against the zoomed/panned view, so what you saw and what you were actually dragging didn't match. Entering crop mode now always resets the view to fit-window first.
- **Quick rotate (`R` key) could corrupt the file on a failed write.** It used to write the rotated image directly over the original; if the write failed partway (e.g. disk full), the original could be left corrupted. It now writes to a temporary file first and renames it into place atomically, exactly like Save As already did — plus proper Unicode-safe I/O for the path.
