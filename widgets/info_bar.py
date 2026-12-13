from __future__ import annotations

from PyQt6.QtWidgets import QHBoxLayout, QLabel, QWidget

from i18n import tr
from image_collection import ImageCollection, ImageEntry, image_dimensions
from widgets import theme


class InfoBar(QWidget):
    """One slim line under the preview: what the photo is on the left, where
    you are on the right ("3 of 48 · Library")."""

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 2)
        lay.setSpacing(10)
        self._name = QLabel(tr("no_image"))
        self._name.setStyleSheet(f"color: {theme.TEXT}; font-size: 13px; font-weight: 600;")
        self._meta = QLabel("")
        self._meta.setStyleSheet(f"color: {theme.MUTED}; font-size: 12px;")
        self._where = QLabel("")
        self._where.setStyleSheet(f"color: {theme.MUTED}; font-size: 12px;")
        lay.addWidget(self._name)
        lay.addWidget(self._meta)
        lay.addStretch()
        lay.addWidget(self._where)

    def text(self) -> str:        # handy for tests
        return " ".join(w.text() for w in (self._name, self._meta, self._where)).strip()

    def update_info(
        self, entry: ImageEntry | None, collection: ImageCollection, where: str = ""
    ) -> None:
        if entry is None or collection.is_empty():
            self._name.setText(tr("no_images"))
            self._meta.setText("")
            self._where.setText(where)
            return
        parts = [
            entry.exif_date.strftime("%d %b %Y · %H:%M") if entry.exif_date else tr("no_date"),
            f"{entry.file_size / (1024 * 1024):.1f} MB",
        ]
        dims = image_dimensions(entry)
        if dims:
            parts.append(f"{dims[0]} × {dims[1]}")
        self._name.setText(entry.filename)
        self._meta.setText("   ·   ".join(parts))
        pos = tr("info_position").format(n=collection.cursor + 1, total=len(collection.entries))
        self._where.setText(f"{pos}  ·  {where}" if where else pos)
