"""Small overlays for the sorting screen: a toast that confirms each action,
a keyboard-shortcuts sheet, and a button with a key hint."""
from __future__ import annotations

from PyQt6.QtCore import QPropertyAnimation, Qt, QTimer
from PyQt6.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from i18n import tr
from widgets import theme


class KeyButton(QPushButton):
    """A button with its keyboard shortcut shown as a small key cap."""

    def __init__(self, text: str, key: str, style: str = theme.BUTTON,
                 primary: bool = False, parent=None):
        super().__init__(parent)
        self.setStyleSheet(style)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14 if not primary else 20, 0, 10, 0)
        lay.setSpacing(10)
        self._label = QLabel()
        self._key = QLabel()
        color = theme.ACCENT_TEXT if primary else theme.TEXT
        weight = "600" if primary else "400"
        size = "14px" if primary else "13px"
        key_color = "rgba(4,32,29,0.75)" if primary else theme.MUTED
        key_border = "rgba(4,32,29,0.45)" if primary else "#4a4a4a"
        self._label.setStyleSheet(
            f"QLabel {{ color: {color}; font-size: {size}; font-weight: {weight}; background: transparent; }}"
            f"QLabel:disabled {{ color: {theme.DIM}; }}")
        self._key.setStyleSheet(
            f"QLabel {{ color: {key_color}; border: 1px solid {key_border}; border-radius: 4px;"
            f" padding: 0px 5px; font-size: 11px; background: transparent; }}"
            f"QLabel:disabled {{ color: {theme.DIM}; border-color: #333; }}")
        self._key.setFixedHeight(18)
        for w in (self._label, self._key):
            w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            lay.addWidget(w, 0, Qt.AlignmentFlag.AlignVCenter)
        self.setMinimumHeight(38 if primary else 34)
        self.set_label(text, key)

    def set_label(self, text: str, key: str) -> None:
        self._label.setText(text)
        self._key.setText(key)
        self._key.setVisible(bool(key))
        self.setMinimumWidth(self.layout().sizeHint().width())

    def label_text(self) -> str:
        return self._label.text()


class Toast(QLabel):
    """Bottom-centre confirmation over the preview; fades out by itself."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setStyleSheet(
            "QLabel { background-color: rgba(20,20,20,0.92); color: #f0f0f0;"
            f" border: 1px solid #3a3a3a; border-radius: 8px; padding: 9px 16px; font-size: 13px; }}")
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._fx = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._fx)
        self._anim = QPropertyAnimation(self._fx, b"opacity", self)
        self._anim.setDuration(350)
        self._anim.finished.connect(self._after_fade)
        self._timer = QTimer(self, singleShot=True)
        self._timer.timeout.connect(self._fade)
        self.hide()

    def show_message(self, text: str, kind: str = "info", msecs: int = 2600) -> None:
        accent = {"ok": theme.ACCENT, "warn": theme.WARN, "danger": theme.DANGER}.get(kind)
        self.setText(f"<span style='color:{accent}'>●</span>&nbsp;&nbsp;{text}" if accent else text)
        self.adjustSize()
        self._place()
        self._anim.stop()
        self._fx.setOpacity(1.0)
        self.show()
        self.raise_()
        self._timer.start(msecs)

    def _place(self) -> None:
        p = self.parentWidget()
        self.move((p.width() - self.width()) // 2, p.height() - self.height() - 18)

    def _fade(self) -> None:
        self._anim.setStartValue(1.0)
        self._anim.setEndValue(0.0)
        self._anim.start()

    def _after_fade(self) -> None:
        if self._fx.opacity() == 0.0:
            self.hide()


SHORTCUTS = [
    ("section_sorting", None),
    ("← →", "sc_browse"),
    ("↑", "sc_keep"),
    ("↓", "sc_back"),
    ("Tab", "sc_switch"),
    ("Del", "sc_trash"),
    ("Ctrl+Z", "sc_undo"),
    ("R", "sc_rotate"),
    ("E", "sc_edit"),
    ("section_view", None),
    ("Wheel", "sc_zoom"),
    ("Drag", "sc_pan"),
    ("Double-click", "sc_fit"),
    ("Ctrl+K", "sc_palette"),
    ("? / F1", "sc_help"),
]


class ShortcutsSheet(QWidget):
    """Dimmed full-window overlay listing the keyboard shortcuts.
    Any key or click closes it."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("ShortcutsSheet { background-color: rgba(0,0,0,0.72); }")
        outer = QVBoxLayout(self)
        outer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card = QFrame()
        card.setObjectName("card")
        card.setStyleSheet(
            f"QFrame#card {{ background-color: #1d1d1d; border: 1px solid {theme.BORDER};"
            " border-radius: 12px; }"
            " QFrame#card QLabel { background: transparent; }")
        outer.addWidget(card, 0, Qt.AlignmentFlag.AlignCenter)
        v = QVBoxLayout(card)
        v.setContentsMargins(28, 22, 28, 22)
        title = QLabel(tr("shortcuts_title"))
        title.setStyleSheet(f"color: {theme.TEXT}; font-size: 17px; font-weight: 600;")
        v.addWidget(title)
        grid = QGridLayout()
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(7)
        row = 0
        for key, desc in SHORTCUTS:
            if desc is None:
                h = QLabel(tr(key).upper())
                h.setStyleSheet(f"color: {theme.ACCENT}; font-size: 11px; font-weight: 600;"
                                " padding-top: 10px; letter-spacing: 1px;")
                grid.addWidget(h, row, 0, 1, 2)
            else:
                k = QLabel(key)
                k.setStyleSheet(
                    f"color: {theme.TEXT}; border: 1px solid #4a4a4a; border-radius: 4px;"
                    " padding: 2px 7px; font-size: 12px; background-color: #262626;")
                d = QLabel(tr(desc))
                d.setStyleSheet(f"color: {theme.MUTED}; font-size: 13px;")
                grid.addWidget(k, row, 0, Qt.AlignmentFlag.AlignRight)
                grid.addWidget(d, row, 1)
            row += 1
        v.addLayout(grid)
        hint = QLabel(tr("shortcuts_close"))
        hint.setStyleSheet(f"color: {theme.DIM}; font-size: 11px; padding-top: 12px;")
        v.addWidget(hint, 0, Qt.AlignmentFlag.AlignCenter)
        self.hide()

    def toggle(self) -> None:
        if self.isVisible():
            self.hide()
            return
        self.setGeometry(self.parentWidget().rect())
        self.show()
        self.raise_()

    def mousePressEvent(self, event) -> None:
        self.hide()
