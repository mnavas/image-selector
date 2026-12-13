"""Shared colours and style sheets for the sorting screen.

One place for the palette so the header, strips, action bar and overlays read
as one design. Accent = the app's teal (icon + portfolio).
"""
from __future__ import annotations

BG = "#111111"          # window
SURFACE = "#1b1b1b"     # strips, info row
RAISED = "#262626"      # buttons
BORDER = "#3a3a3a"
TEXT = "#e6e6e6"
MUTED = "#8a8a8a"
DIM = "#5f5f5f"
ACCENT = "#14B8A6"
ACCENT_HOVER = "#2DD4BF"
ACCENT_TEXT = "#04201d"
DANGER = "#ef4444"
WARN = "#f59e0b"
OK = "#4ade80"

BUTTON = f"""
QPushButton {{
    background-color: {RAISED}; color: {TEXT}; border: 1px solid {BORDER};
    padding: 7px 14px; border-radius: 6px; font-size: 13px;
}}
QPushButton:hover {{ background-color: #303030; border-color: #4a4a4a; }}
QPushButton:pressed {{ background-color: #1c1c1c; }}
QPushButton:disabled {{ color: {DIM}; border-color: #2c2c2c; }}
"""

PRIMARY = f"""
QPushButton {{
    background-color: {ACCENT}; color: {ACCENT_TEXT}; border: none;
    padding: 9px 22px; border-radius: 6px; font-size: 14px; font-weight: 600;
}}
QPushButton:hover {{ background-color: {ACCENT_HOVER}; }}
QPushButton:pressed {{ background-color: #0F8F84; }}
QPushButton:disabled {{ background-color: #1f3b38; color: #4b6b67; }}
"""

DANGER_BUTTON = BUTTON + f"""
QPushButton:hover {{ background-color: #3a1717; border-color: {DANGER}; color: #fecaca; }}
"""

CHIP = f"""
QPushButton {{
    background-color: transparent; color: {TEXT}; border: 1px solid transparent;
    padding: 4px 10px; border-radius: 6px; font-size: 12px; text-align: left;
}}
QPushButton:hover {{ background-color: {RAISED}; border-color: {BORDER}; }}
"""

SWITCH = f"""
QPushButton {{
    background-color: transparent; color: {MUTED}; border: 1px solid {BORDER};
    padding: 5px 10px; border-radius: 6px; font-size: 12px;
}}
QPushButton:hover {{ color: {TEXT}; border-color: #4a4a4a; }}
QPushButton:checked {{ background-color: #0f2e2b; border-color: {ACCENT}; color: {ACCENT_HOVER}; }}
"""

COMBO = f"""
QComboBox {{
    background-color: {RAISED}; color: {TEXT}; border: 1px solid {BORDER};
    padding: 3px 8px; border-radius: 5px; font-size: 11px;
}}
QComboBox:hover {{ border-color: #4a4a4a; }}
QComboBox QAbstractItemView {{
    background-color: {RAISED}; color: {TEXT}; selection-background-color: #0f2e2b;
}}
"""

SCROLLBAR = f"""
QScrollBar:horizontal {{ background: transparent; height: 8px; margin: 0 4px 1px 4px; }}
QScrollBar::handle:horizontal {{ background: #3d3d3d; border-radius: 4px; min-width: 32px; }}
QScrollBar::handle:horizontal:hover {{ background: #555; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: none; }}
"""
