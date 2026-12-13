from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
from PyQt6.QtCore import Qt, QEvent
from PyQt6.QtGui import QAction, QActionGroup

import commands
from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenuBar,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

import i18n
from i18n import tr
from image_collection import ImageEntry
from widgets.edit_panel import EditPanel
from thumbnail_cache import ThumbnailLoader
from widgets import theme
from widgets.info_bar import InfoBar
from widgets.overlays import KeyButton, ShortcutsSheet, Toast
from widgets.preview_widget import PreviewWidget
from widgets.thumbnail_strip import ThumbnailStrip

if TYPE_CHECKING:
    from app_controller import AppController


class MainWindow(QMainWindow):
    def __init__(self, controller: AppController, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.setWindowTitle(tr("window_title"))
        self.resize(1280, 820)
        self.setStyleSheet(f"background-color: {theme.BG}; color: {theme.TEXT};")

        self._editing = False
        self._build_ui()
        controller.set_window(self)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self._control = None
        self._maybe_start_control_server()

    def _maybe_start_control_server(self):
        """Start the loopback control bridge if IMAGE_SELECTOR_CONTROL is set.

        Value "1" picks a free port; a number binds it. Port+token are written to
        ~/.cache/image-selector/control.json for `mcp_server.py --bridge`.
        """
        import os
        val = os.environ.get("IMAGE_SELECTOR_CONTROL")
        if not val:
            return
        try:
            from control_server import ControlServer
            port = int(val) if val.isdigit() else 0
            self._control = ControlServer(self._edit_panel, port=port)
            print(f"[image-selector] control server on 127.0.0.1:{self._control.port}")
        except Exception as e:
            print(f"[image-selector] control server failed to start: {e}")

    def closeEvent(self, event):
        if self._control is not None:
            self._control.close()
        super().closeEvent(event)

    # ------------------------------------------------------------------
    # Public interface used by AppController
    # ------------------------------------------------------------------

    def set_folder_labels(self, library_path: str, album_path: str) -> None:
        self._lib_label.setText(tr("library_label").format(path=library_path))
        self._alb_label.setText(tr("album_label").format(path=album_path))
        for chip, path, key, tip in (
            (self._lib_chip, library_path, "chip_library", "tooltip_change_library"),
            (self._alb_chip, album_path, "chip_album", "tooltip_change_album"),
        ):
            name = Path(path).name if path else "—"
            chip.setText(f"📁  {tr(key)}  {name}  ▾")
            chip.setToolTip(f"{path}\n{tr(tip)}" if path else tr(tip))

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def show_edit_panel(self, entry: ImageEntry, img: np.ndarray) -> None:
        self._editing = True
        self._edit_panel.load(entry, img)
        self._edit_panel.setGeometry(self.centralWidget().rect())
        self._edit_panel.show()
        self._edit_panel.raise_()
        self._edit_panel.activateWindow()
        self._edit_panel.setFocus(Qt.FocusReason.OtherFocusReason)

    def hide_edit_panel(self) -> None:
        self._editing = False
        self._edit_panel.hide()
        self.setFocus()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if hasattr(self, "_edit_panel") and self._edit_panel.isVisible():
            self._edit_panel.setGeometry(self.centralWidget().rect())
        if hasattr(self, "_shortcuts") and self._shortcuts.isVisible():
            self._shortcuts.setGeometry(self.centralWidget().rect())

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(10, 6, 10, 10)
        root.setSpacing(6)

        # Menu bar
        self._build_menu()

        # Header: Library → Album folder chips, then shortcuts + language
        header = QWidget()
        fl = QHBoxLayout(header)
        fl.setContentsMargins(0, 0, 0, 0)
        fl.setSpacing(4)
        self._lib_chip = QPushButton()
        self._lib_chip.setStyleSheet(theme.CHIP)
        self._lib_chip.setToolTip(tr("tooltip_change_library"))
        self._lib_chip.clicked.connect(self._on_change_library)
        flow = QLabel("→")
        flow.setStyleSheet(f"color: {theme.DIM}; font-size: 14px;")
        self._alb_chip = QPushButton()
        self._alb_chip.setStyleSheet(theme.CHIP)
        self._alb_chip.setToolTip(tr("tooltip_change_album"))
        self._alb_chip.clicked.connect(self._on_change_album)
        keys_btn = QPushButton(f"⌨  {tr('btn_shortcuts')}")
        keys_btn.setStyleSheet(theme.CHIP)
        keys_btn.setToolTip("? / F1")
        keys_btn.clicked.connect(lambda: self._shortcuts.toggle())
        lang_btn = QPushButton(f"🌐  {tr(f'lang_{i18n.get_language()}')}")
        lang_btn.setStyleSheet(theme.CHIP)
        lang_btn.setToolTip(tr("menu_language"))
        lang_btn.clicked.connect(self._show_language_menu)
        fl.addWidget(self._lib_chip)
        fl.addWidget(flow)
        fl.addWidget(self._alb_chip)
        fl.addStretch()
        fl.addWidget(keys_btn)
        fl.addWidget(lang_btn)
        root.addWidget(header)
        # kept for callers/tests that read the old labels
        self._lib_label = QLabel()
        self._alb_label = QLabel()
        self.set_folder_labels("", "")

        # Large preview
        self.preview = PreviewWidget()
        self.preview.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        root.addWidget(self.preview, stretch=1)
        self._toast = Toast(self.preview)

        # Info line
        self.info_bar = InfoBar()
        root.addWidget(self.info_bar)

        # Thumbnail strips
        self.thumbs = ThumbnailLoader(self)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(10)
        splitter.setStyleSheet("QSplitter::handle { background: transparent; }")
        self.library_strip = ThumbnailStrip(loader=self.thumbs)
        self.album_strip = ThumbnailStrip(loader=self.thumbs)
        lib_box, self._lib_head = self._labeled_strip(tr("library_strip_title"), self.library_strip)
        alb_box, self._alb_head = self._labeled_strip(
            tr("album_strip_title"), self.album_strip, self._build_album_check_controls())
        splitter.addWidget(lib_box)
        splitter.addWidget(alb_box)
        splitter.setSizes([700, 560])
        root.addWidget(splitter)

        # Action bar
        root.addWidget(self._build_action_bar())

        # Wire thumbnail click signals
        self.library_strip.cell_clicked.connect(
            lambda idx: self.controller.set_cursor_in("library", idx)
        )
        self.album_strip.cell_clicked.connect(
            lambda idx: self.controller.set_cursor_in("album", idx)
        )
        for name, strip in (("library", self.library_strip), ("album", self.album_strip)):
            strip.cell_activated.connect(
                lambda idx, n=name: (self.controller.set_cursor_in(n, idx),
                                     self.controller.open_edit_mode()))

        # Edit panel — overlays the entire central widget
        self._edit_panel = EditPanel(self.controller, parent=central)
        self._edit_panel.hide()
        self._shortcuts = ShortcutsSheet(central)

    def _labeled_strip(
        self, title: str, strip: ThumbnailStrip, header_extra: QWidget | None = None
    ) -> tuple[QWidget, dict]:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)

        header = QWidget()
        hb = QHBoxLayout(header)
        hb.setContentsMargins(2, 0, 0, 0)
        hb.setSpacing(8)
        bar = QLabel()
        bar.setFixedSize(3, 14)
        lbl = QLabel(title)
        count = QLabel("0")
        hint = QLabel(tr("strip_tab_hint"))
        hint.setStyleSheet(f"color: {theme.DIM}; font-size: 11px;")
        hb.addWidget(bar)
        hb.addWidget(lbl)
        hb.addWidget(count)
        hb.addWidget(hint)
        hb.addStretch()
        if header_extra is not None:
            hb.addWidget(header_extra)
        layout.addWidget(header)
        layout.addWidget(strip)
        return container, {"bar": bar, "title": lbl, "count": count, "hint": hint}

    def update_panels(self, focus: str, n_library: int, n_album: int) -> None:
        """Header styling for the strips: the active one is lit in the accent
        colour with its count; the other shows a 'Tab to switch' hint. Also
        re-labels the main action for the active side."""
        for name, head, n in (("library", self._lib_head, n_library),
                              ("album", self._alb_head, n_album)):
            on = name == focus
            head["bar"].setStyleSheet(
                f"background-color: {theme.ACCENT if on else 'transparent'}; border-radius: 1px;")
            head["title"].setStyleSheet(
                f"color: {theme.TEXT if on else theme.MUTED}; font-size: 11px;"
                " font-weight: 600; letter-spacing: 1px;")
            head["count"].setText(str(n))
            head["count"].setStyleSheet(
                f"color: {theme.ACCENT_TEXT if on else theme.MUTED};"
                f" background-color: {theme.ACCENT if on else '#262626'};"
                " border-radius: 8px; padding: 0px 7px; font-size: 11px; font-weight: 600;")
            head["hint"].setVisible(not on)
        c = self.controller
        if focus == "library":
            self._primary.set_label(tr("btn_keep_album_copy" if c.copy_mode else "btn_keep_album"), "↑")
            self._primary.setToolTip(tr("tooltip_to_album"))
            self._primary.setEnabled(n_library > 0)
        else:
            self._primary.set_label(tr("btn_back_library_copy" if c.copy_mode else "btn_back_library"), "↓")
            self._primary.setToolTip(tr("tooltip_to_library"))
            self._primary.setEnabled(n_album > 0)
        has = (n_library if focus == "library" else n_album) > 0
        for b in (self._edit_btn, self._rotate_btn, self._trash_btn):
            b.setEnabled(has)
        self._undo_btn.setEnabled(c.ops.can_undo())

    def notify(self, text: str, kind: str = "info") -> None:
        """Short confirmation toast over the preview."""
        self._toast.show_message(text, kind)

    def _build_album_check_controls(self) -> QWidget:
        """Print check for the album: pick a size and the album is checked at
        once — photos that need cropping get a red ring + ✂."""
        bar = QWidget()
        hb = QHBoxLayout(bar)
        hb.setContentsMargins(0, 0, 2, 0)
        hb.setSpacing(6)

        self._album_check_status = QLabel("")
        self._album_check_status.setStyleSheet(f"font-size: 11px; color: {theme.MUTED};")

        lbl = QLabel(tr("check_label"))
        lbl.setStyleSheet(f"font-size: 11px; color: {theme.MUTED};")
        self._album_check_combo = QComboBox()
        self._album_check_combo.setStyleSheet(theme.COMBO)
        self._album_check_combo.setToolTip(tr("tooltip_album_check"))
        self._album_check_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self._album_check_combo.addItem(tr("check_off"), "none")
        self._album_check_combo.addItem(tr("check_4r"), "4r")
        self._album_check_combo.addItem(tr("check_instax"), "instax")
        self._album_check_combo.currentIndexChanged.connect(
            lambda _i: self.controller.run_album_check(self._album_check_combo.currentData()))

        hb.addWidget(self._album_check_status)
        hb.addWidget(lbl)
        hb.addWidget(self._album_check_combo)
        return bar

    def _on_run_album_check(self) -> None:
        self.controller.run_album_check(self._album_check_combo.currentData())

    def _on_clear_album_check(self) -> None:
        self._album_check_combo.setCurrentIndex(0)

    def update_album_check_status(self, check_id: str, n_fail: int, n_total: int) -> None:
        """Reflect the active album check so the user knows why cells are marked."""
        if check_id not in ("4r", "instax"):
            self._album_check_status.setText("")
            return
        if n_fail == 0:
            self._album_check_status.setText(tr("check_status_ready"))
            self._album_check_status.setStyleSheet(f"font-size: 11px; color: {theme.OK};")
        else:
            self._album_check_status.setText(tr("check_status_crop").format(count=n_fail))
            self._album_check_status.setStyleSheet(f"font-size: 11px; color: {theme.DANGER};")

    def _build_action_bar(self) -> QWidget:
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 2, 0, 0)
        layout.setSpacing(6)
        c = self.controller

        prev_btn = QPushButton("←")
        prev_btn.setStyleSheet(theme.BUTTON)
        prev_btn.setToolTip(tr("btn_prev"))
        prev_btn.clicked.connect(lambda: c.navigate(-1))
        next_btn = QPushButton("→")
        next_btn.setStyleSheet(theme.BUTTON)
        next_btn.setToolTip(tr("btn_next"))
        next_btn.clicked.connect(lambda: c.navigate(+1))
        layout.addWidget(prev_btn)
        layout.addWidget(next_btn)
        layout.addStretch()

        self._primary = KeyButton(tr("btn_keep_album"), "↑", theme.PRIMARY, primary=True)
        self._primary.clicked.connect(
            lambda: c.send_to_album() if c.focus == "library" else c.send_to_library())
        layout.addWidget(self._primary)

        self._copy_toggle = QPushButton(tr("btn_copy_mode"))
        self._copy_toggle.setCheckable(True)
        self._copy_toggle.setStyleSheet(theme.SWITCH)
        self._copy_toggle.setToolTip(tr("tooltip_copy_mode"))
        self._copy_toggle.setChecked(c.copy_mode)
        self._copy_toggle.toggled.connect(self._on_copy_mode_toggled)
        layout.addWidget(self._copy_toggle)
        layout.addStretch()

        self._edit_btn = KeyButton(tr("btn_edit"), "E")
        self._edit_btn.setToolTip(tr("tooltip_edit"))
        self._edit_btn.clicked.connect(c.open_edit_mode)
        self._rotate_btn = KeyButton(tr("btn_rotate"), "R")
        self._rotate_btn.setToolTip(tr("tooltip_rotate"))
        self._rotate_btn.clicked.connect(c.quick_rotate)
        self._undo_btn = KeyButton(tr("btn_undo"), "Ctrl+Z")
        self._undo_btn.setToolTip(tr("tooltip_undo"))
        self._undo_btn.clicked.connect(c.undo)
        self._trash_btn = KeyButton(tr("btn_delete"), "Del", theme.DANGER_BUTTON)
        self._trash_btn.setToolTip(tr("tooltip_delete"))
        self._trash_btn.clicked.connect(c.delete_current)
        for b in (self._edit_btn, self._rotate_btn, self._undo_btn, self._trash_btn):
            layout.addWidget(b)
        return row

    def _build_menu(self) -> None:
        mb = self.menuBar()
        file_menu = mb.addMenu(tr("menu_file"))

        change_lib = file_menu.addAction(tr("menu_change_library"))
        change_lib.triggered.connect(self._on_change_library)

        change_alb = file_menu.addAction(tr("menu_change_album"))
        change_alb.triggered.connect(self._on_change_album)

        lang_menu = file_menu.addMenu(tr("menu_language"))
        self._populate_language_menu(lang_menu)

        self._build_edit_menus(mb)

    def _build_edit_menus(self, mb) -> None:
        """Generate edit-mode menus straight from the command registry (parity
        with image-editor's menu bar).

        The items act on the live edit session and are enabled only while a photo
        is open in Edit mode. Labels/placement come from each CommandSpec — the
        same table the palette, MCP server and bridge use — so a new command shows
        up here automatically. Running an item routes through the edit panel's
        palette runner (params dialog + apply_command).
        """
        self._edit_menu_actions: list = []               # [(QAction, spec)]
        order = ["Edit", "Image"]
        groups: dict[str, list] = {}
        for spec in commands.REGISTRY.values():
            if not spec.menu:                            # queries etc. aren't menu items
                continue
            groups.setdefault(spec.menu[0], []).append(spec)
        for name in order + [g for g in groups if g not in order]:
            specs = groups.get(name)
            if not specs:
                continue
            menu = mb.addMenu(name)
            menu.setToolTipsVisible(True)                # show disabled reasons
            for spec in specs:
                act = QAction(spec.label, self)
                act.triggered.connect(
                    lambda _checked=False, cid=spec.id: self._run_edit_command(cid))
                menu.addAction(act)
                self._edit_menu_actions.append((act, spec))
            menu.aboutToShow.connect(self._sync_edit_menu)
        self._sync_edit_menu()

    def _sync_edit_menu(self) -> None:
        panel = getattr(self, "_edit_panel", None)       # may not exist yet at build time
        session = panel.registry_session() if (self._editing and panel) else None
        for act, spec in self._edit_menu_actions:
            ok = session is not None and spec.enabled(session)
            act.setEnabled(ok)
            act.setToolTip("" if ok else (
                "open a photo in Edit mode" if session is None
                else spec.disabled_reason(session)))

    def _run_edit_command(self, cmd_id: str) -> None:
        if self._editing and getattr(self, "_edit_panel", None) is not None:
            self._edit_panel._run_palette_command(cmd_id)

    def _populate_language_menu(self, menu) -> None:
        group = QActionGroup(self)
        group.setExclusive(True)
        current = i18n.get_language()
        for code in i18n.available_languages():
            action = menu.addAction(tr(f"lang_{code}"))
            action.setCheckable(True)
            action.setChecked(code == current)
            group.addAction(action)
            action.triggered.connect(lambda checked, c=code: self._on_change_language(c))

    def _show_language_menu(self) -> None:
        from PyQt6.QtWidgets import QMenu
        menu = QMenu(self)
        self._populate_language_menu(menu)
        sender = self.sender()
        pos = sender.mapToGlobal(sender.rect().bottomLeft())
        menu.exec(pos)

    def _on_change_language(self, code: str) -> None:
        if code == i18n.get_language():
            return
        from config import Config
        cfg = Config.load()
        cfg.language = code
        cfg.save()
        QMessageBox.information(
            self,
            tr("menu_language"),
            tr("restart_required"),
        )

    # ------------------------------------------------------------------
    # Menu actions
    # ------------------------------------------------------------------

    def _on_change_library(self) -> None:
        path = QFileDialog.getExistingDirectory(
            self, tr("select_library_folder"), self.controller.library.path or ""
        )
        if not path:
            return
        self.controller.library.load(path)
        self.set_folder_labels(path, self.controller.album.path or "")
        self.controller._refresh_collections()
        self._persist_paths()

    def _on_change_album(self) -> None:
        path = QFileDialog.getExistingDirectory(
            self, tr("select_album_folder"), self.controller.album.path or ""
        )
        if not path:
            return
        self.controller.album.load(path)
        self.set_folder_labels(self.controller.library.path or "", path)
        self.controller._refresh_collections()
        self._persist_paths()

    def _persist_paths(self) -> None:
        from config import Config
        cfg = Config.load()
        cfg.library_path = self.controller.library.path
        cfg.album_path = self.controller.album.path
        cfg.save()

    def _on_copy_mode_toggled(self, checked: bool) -> None:
        self.controller.copy_mode = checked
        self.controller._refresh_selection()
        from config import Config
        cfg = Config.load()
        cfg.copy_when_moving = checked
        cfg.save()

    # ------------------------------------------------------------------
    # Keyboard handling
    # ------------------------------------------------------------------

    def event(self, event: QEvent) -> bool:
        # While edit mode is open, swallow all key events so triage actions
        # can't fire in the background.
        if event.type() == QEvent.Type.KeyPress:
            if self._edit_panel.isVisible():
                self._edit_panel.setFocus()
                self._edit_panel.keyPressEvent(event)  # type: ignore[arg-type]
                return True
            from PyQt6.QtGui import QKeyEvent
            ke: QKeyEvent = event  # type: ignore[assignment]
            if self._shortcuts.isVisible():
                self._shortcuts.hide()
                return True
            if ke.key() == Qt.Key.Key_Tab:
                self.controller.switch_focus()
                return True
            if ke.key() in (Qt.Key.Key_F1, Qt.Key.Key_Question):
                self._shortcuts.toggle()
                return True
        return super().event(event)

    def keyPressEvent(self, event) -> None:
        key = event.key()
        mods = event.modifiers()
        c = self.controller

        if key == Qt.Key.Key_Left:
            c.navigate(-1)
        elif key == Qt.Key.Key_Right:
            c.navigate(+1)
        elif key == Qt.Key.Key_Up:
            c.send_to_album()
        elif key == Qt.Key.Key_Down:
            c.send_to_library()
        elif key in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            c.delete_current()
        elif key == Qt.Key.Key_Z and mods & Qt.KeyboardModifier.ControlModifier:
            c.undo()
        elif key == Qt.Key.Key_E:
            c.open_edit_mode()
        elif key == Qt.Key.Key_R:
            c.quick_rotate()
        else:
            super().keyPressEvent(event)
