from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QListWidget,
    QListWidgetItem,
    QStyle,
    QStyledItemDelegate,
)

from image_collection import ImageCollection
from thumbnail_cache import ThumbnailLoader
from widgets import theme

_CELL_W = 124
_CELL_H = 86

# Custom item data roles
_FAIL_ROLE = Qt.ItemDataRole.UserRole + 1    # True when the cell failed the album print check
_PATH_ROLE = Qt.ItemDataRole.UserRole + 2    # str path, for the thumbnail loader


def _truncate(filename: str) -> str:
    if len(filename) > 20:
        return filename[:9] + "…" + filename[-9:]
    return filename


class _CellDelegate(QStyledItemDelegate):
    """Paints a photo thumbnail per cell: accent ring on the current photo, red
    ring + ✂ badge when it fails the album print check, and the whole strip
    dimmed while the other strip has keyboard focus."""

    def __init__(self, strip: "ThumbnailStrip"):
        super().__init__(strip)
        self._strip = strip

    def sizeHint(self, option, index) -> QSize:
        return QSize(_CELL_W, _CELL_H)

    def paint(self, painter: QPainter, option, index) -> None:
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        strip = self._strip
        rect = QRectF(option.rect).adjusted(3, 3, -3, -3)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
        failed = bool(index.data(_FAIL_ROLE))
        name = index.data(Qt.ItemDataRole.DisplayRole) or ""
        path = index.data(_PATH_ROLE)

        if not strip.is_focused() and not hovered:
            painter.setOpacity(0.45 if not selected else 0.8)

        clip = QPainterPath()
        clip.addRoundedRect(rect, 5, 5)
        painter.setClipPath(clip)
        painter.fillRect(rect, QColor("#232323"))

        pix = strip.loader.get(Path(path)) if (strip.loader and path) else None
        if pix is not None and not pix.isNull():
            # "cover" fit: fill the cell, crop the overflow, keep it centred
            scale = max(rect.width() / pix.width(), rect.height() / pix.height())
            w, h = pix.width() * scale, pix.height() * scale
            target = QRectF(rect.center().x() - w / 2, rect.center().y() - h / 2, w, h)
            painter.drawPixmap(target, pix, QRectF(pix.rect()))
        else:
            # still loading (or unreadable): show the name so the cell isn't blank
            painter.setPen(QColor(theme.MUTED))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, name)

        if selected or hovered:
            # name label on a soft bottom gradient
            band = QRectF(rect.left(), rect.bottom() - 22, rect.width(), 22)
            grad = QLinearGradient(band.topLeft(), band.bottomLeft())
            grad.setColorAt(0, QColor(0, 0, 0, 0))
            grad.setColorAt(1, QColor(0, 0, 0, 190))
            painter.fillRect(band, grad)
            painter.setPen(QColor("#ffffff"))
            painter.drawText(band.adjusted(6, 0, -6, -3),
                             Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter, name)
        painter.setClipping(False)

        # Rings — the print-check mark wins over selection
        ring = None
        if failed:
            ring = QPen(QColor(theme.DANGER), 2.5)
        elif selected:
            ring = QPen(QColor(theme.ACCENT if strip.is_focused() else "#7a8f8c"), 2.5)
        elif hovered:
            ring = QPen(QColor("#5a5a5a"), 1.0)
        if ring is not None:
            painter.setOpacity(1.0)
            painter.setPen(ring)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 5, 5)
            if failed and selected:          # still show which one is current
                painter.setPen(QPen(QColor(theme.ACCENT), 1.5))
                painter.drawRoundedRect(rect.adjusted(4, 4, -4, -4), 3, 3)

        if failed:
            badge = QRectF(rect.right() - 22, rect.top() + 4, 18, 18)
            painter.setOpacity(1.0)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(theme.DANGER))
            painter.drawEllipse(badge)
            painter.setPen(QColor("#ffffff"))
            painter.drawText(badge, Qt.AlignmentFlag.AlignCenter, "✂")
        painter.restore()


class ThumbnailStrip(QListWidget):
    cell_clicked = pyqtSignal(int)
    cell_activated = pyqtSignal(int)     # double-click

    def __init__(self, parent=None, loader: ThumbnailLoader | None = None):
        super().__init__(parent)
        self.loader = loader
        self._focused = False
        self.setFlow(QListWidget.Flow.LeftToRight)
        self.setWrapping(False)
        self.setFixedHeight(_CELL_H + 16)   # cell + slim scrollbar
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.setMovement(QListWidget.Movement.Static)
        self.setResizeMode(QListWidget.ResizeMode.Fixed)
        self.setSpacing(0)
        self.setUniformItemSizes(True)
        self.setMouseTracking(True)   # so hover state reaches the delegate

        font = QFont()
        font.setPixelSize(10)
        self.setFont(font)
        self.setItemDelegate(_CellDelegate(self))

        # Never steal keyboard focus — all key handling lives in MainWindow
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self._updating = False
        # itemClicked fires on every mouse click, even if the row is already selected.
        # currentRowChanged would miss clicks on the already-current row (e.g. first item
        # after load), so we use itemClicked exclusively.
        self.itemClicked.connect(self._on_item_clicked)
        self.itemDoubleClicked.connect(lambda it: self.cell_activated.emit(self.row(it)))
        if loader is not None:
            loader.loaded.connect(lambda _p: self.viewport().update())
        self._apply_style()

    def wheelEvent(self, event) -> None:
        # A horizontal strip: let the ordinary mouse wheel scroll sideways.
        bar = self.horizontalScrollBar()
        delta = event.angleDelta().y() or event.angleDelta().x()
        bar.setValue(bar.value() - delta)
        event.accept()

    def load(self, collection: ImageCollection, flagged: set | None = None) -> None:
        """Rebuild the strip. `flagged` is a set of paths that failed the album
        print check and should be marked red; None/empty marks nothing."""
        flagged = flagged or set()
        self._updating = True
        self.clear()
        for entry in collection.entries:
            item = QListWidgetItem(_truncate(entry.filename))
            item.setToolTip(entry.filename)
            item.setSizeHint(QSize(_CELL_W, _CELL_H))
            item.setData(_FAIL_ROLE, entry.path in flagged)
            item.setData(_PATH_ROLE, str(entry.path))
            self.addItem(item)
        self._updating = False

    def set_selected(self, index: int) -> None:
        self._updating = True
        self.setCurrentRow(index)
        item = self.item(index)
        if item:
            self.scrollToItem(item, QListWidget.ScrollHint.PositionAtCenter)
        self._updating = False

    def is_focused(self) -> bool:
        return self._focused

    def set_focused(self, focused: bool) -> None:
        if focused == self._focused and self.styleSheet():
            return
        self._focused = focused
        self._apply_style()
        self.viewport().update()

    def _apply_style(self) -> None:
        # Only the frame is styled here; cells are drawn by _CellDelegate.
        self.setStyleSheet(
            f"QListWidget {{ background-color: {theme.SURFACE}; border: none; "
            f"border-radius: 6px; outline: none; padding: 2px; }}" + theme.SCROLLBAR
        )

    def _on_item_clicked(self, item: QListWidgetItem) -> None:
        if not self._updating:
            index = self.row(item)
            if index >= 0:
                self.cell_clicked.emit(index)
