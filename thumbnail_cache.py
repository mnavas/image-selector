"""Background thumbnail loading for the filmstrips.

Thumbnails are decoded off the UI thread (QThreadPool) with Pillow's JPEG
draft mode — it decodes a 24 MP JPEG at 1/8 scale, so a card dump of hundreds
of photos stays responsive — and EXIF orientation is applied so portrait shots
stand upright. Only the cells the strip actually paints are requested, so a
long folder loads as you scroll.

Workers hand back QImage (thread-safe); the QPixmap is made on the UI thread.
"""
from __future__ import annotations

from collections import OrderedDict
from pathlib import Path

from PyQt6.QtCore import QObject, QRunnable, QThreadPool, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap

_MAX_ENTRIES = 600
THUMB_H = 160          # decode height; cells draw it scaled down (crisp on HiDPI)


def load_thumb_image(path: Path, height: int = THUMB_H) -> QImage | None:
    """Decode a small, upright thumbnail of `path`. None if unreadable."""
    try:
        from PIL import Image, ImageOps
        with Image.open(path) as im:
            im.draft("RGB", (height * 3, height))      # JPEG: fast reduced decode
            im = ImageOps.exif_transpose(im)
            im = im.convert("RGB")
            w, h = im.size
            new_w = max(1, round(w * height / h))
            im = im.resize((new_w, height), Image.Resampling.BILINEAR)
            data = im.tobytes("raw", "RGB")
            qimg = QImage(data, new_w, height, new_w * 3, QImage.Format.Format_RGB888)
            return qimg.copy()                         # own the buffer
    except Exception:
        return None


class _Job(QRunnable):
    def __init__(self, loader: "ThumbnailLoader", key: str):
        super().__init__()
        self._loader, self._key = loader, key

    def run(self) -> None:
        img = load_thumb_image(Path(self._key))
        self._loader._done.emit(self._key, img if img is not None else QImage())


class ThumbnailLoader(QObject):
    """Shared by both strips. get() returns a pixmap or None (and queues it)."""

    loaded = pyqtSignal(str)              # path — repaint cells showing it
    _done = pyqtSignal(str, QImage)       # worker → UI thread

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._cache: OrderedDict[str, QPixmap | None] = OrderedDict()
        self._pending: set[str] = set()
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(3)
        self._done.connect(self._on_done)

    def get(self, path: Path) -> QPixmap | None:
        key = str(path)
        if key in self._cache:
            self._cache.move_to_end(key)
            return self._cache[key]
        if key not in self._pending:
            self._pending.add(key)
            self._pool.start(_Job(self, key))
        return None

    def failed(self, path: Path) -> bool:
        """True once a load finished without a usable image."""
        return self._cache.get(str(path), 0) is None

    def invalidate(self, path: Path) -> None:
        self._cache.pop(str(path), None)
        self.loaded.emit(str(path))

    def _on_done(self, key: str, img: QImage) -> None:
        self._pending.discard(key)
        self._cache[key] = None if img.isNull() else QPixmap.fromImage(img)
        if len(self._cache) > _MAX_ENTRIES:
            self._cache.popitem(last=False)
        self.loaded.emit(key)

    def wait(self, msecs: int = 5000) -> bool:
        """Block until queued loads finish (tests / screenshots)."""
        return self._pool.waitForDone(msecs)


# Backwards-compatible synchronous cache (kept for any external caller).
class ThumbnailCache:
    def __init__(self) -> None:
        self._cache: OrderedDict[tuple[str, int], QPixmap] = OrderedDict()

    def get(self, path: Path, height: int) -> QPixmap:
        key = (str(path), height)
        if key not in self._cache:
            img = load_thumb_image(path, height)
            px = QPixmap.fromImage(img) if img is not None else QPixmap()
            self._cache[key] = px
            if len(self._cache) > 200:
                self._cache.popitem(last=False)
        self._cache.move_to_end(key)
        return self._cache[key]

    def invalidate(self, path: Path) -> None:
        for k in [k for k in self._cache if k[0] == str(path)]:
            del self._cache[k]
