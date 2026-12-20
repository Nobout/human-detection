"""Thèmes clair et sombre (QSS) pour l'interface PySide6."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ThemePalette:
    name: str
    canvas_bg: str
    canvas_border: str
    placeholder_text: str
    box_color: str
    box_label_bg: str
    box_label_text: str
    qss: str


DARK_QSS = """
QMainWindow, QWidget {
    background-color: #121418;
    color: #E6EAF0;
    font-family: "Segoe UI", sans-serif;
    font-size: 13px;
}

QScrollArea#SidebarScroll {
    background-color: #181B21;
    border: none;
    border-right: 1px solid #262B34;
}

QWidget#SidebarContainer {
    background-color: #181B21;
}

QLabel#AppTitle {
    font-size: 16px;
    font-weight: 700;
    color: #F3F6FA;
}

QLabel#AppSubtitle {
    font-size: 11px;
    color: #8B95A5;
}

QFrame#SectionCard {
    background-color: #1E222A;
    border: 1px solid #2A303B;
    border-radius: 8px;
}

QLabel#SectionTitle {
    font-size: 11px;
    font-weight: 700;
    color: #93A0B4;
    text-transform: uppercase;
    letter-spacing: 0.6px;
    background: transparent;
}

QLabel#FieldLabel {
    font-size: 12px;
    color: #C4CCD8;
    background: transparent;
}

QLabel#HintLabel {
    font-size: 11px;
    color: #8B95A5;
    background: transparent;
}

QLabel#WarningLabel {
    font-size: 11px;
    color: #F59E0B;
    background: transparent;
}

QLabel#StatusLabel {
    font-size: 11px;
    color: #93A0B4;
    padding: 6px 8px;
    background-color: #15181E;
    border: 1px solid #262B34;
    border-radius: 6px;
}

QComboBox {
    background-color: #14171D;
    color: #E6EAF0;
    border: 1px solid #303744;
    border-radius: 6px;
    padding: 6px 10px;
    min-height: 20px;
}

QComboBox:hover {
    border-color: #4A566B;
}

QComboBox:disabled {
    color: #646E7E;
    background-color: #181B21;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox QAbstractItemView {
    background-color: #1E222A;
    color: #E6EAF0;
    border: 1px solid #303744;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
    outline: none;
}

QPushButton {
    background-color: #252B36;
    color: #E6EAF0;
    border: 1px solid #333B4A;
    border-radius: 6px;
    padding: 6px 10px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #2E3644;
    border-color: #4A566B;
}

QPushButton:pressed {
    background-color: #1F242D;
}

QPushButton:disabled {
    color: #5C6575;
    background-color: #1A1E25;
    border-color: #252A33;
}

QPushButton#PrimaryButton {
    background-color: #2563EB;
    color: #FFFFFF;
    border: 1px solid #3B82F6;
    padding: 9px 14px;
    font-weight: 600;
    font-size: 13px;
}

QPushButton#PrimaryButton:hover {
    background-color: #1D4ED8;
}

QPushButton#PrimaryButton[running="true"] {
    background-color: #DC2626;
    border-color: #EF4444;
}

QPushButton#PrimaryButton[running="true"]:hover {
    background-color: #B91C1C;
}

QPushButton[preset="true"] {
    padding: 5px 4px;
    font-size: 12px;
}

QPushButton[preset="true"]:checked {
    background-color: #2563EB;
    border-color: #3B82F6;
    color: #FFFFFF;
    font-weight: 600;
}

QSlider::groove:horizontal {
    height: 6px;
    background: #14171D;
    border: 1px solid #2A303B;
    border-radius: 3px;
}

QSlider::sub-page:horizontal {
    background: #2563EB;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #F3F6FA;
    border: 2px solid #2563EB;
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 8px;
}

QFrame#MetricTile {
    background-color: #14171D;
    border: 1px solid #262C36;
    border-radius: 6px;
}

QLabel#MetricName {
    font-size: 10px;
    color: #8B95A5;
    background: transparent;
}

QLabel#MetricValue {
    font-size: 16px;
    font-weight: 700;
    color: #F3F6FA;
    background: transparent;
}

QScrollBar:vertical {
    background: transparent;
    width: 6px;
    margin: 2px;
}

QScrollBar::handle:vertical {
    background: #333B4A;
    border-radius: 3px;
    min-height: 24px;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
"""


LIGHT_QSS = """
QMainWindow, QWidget {
    background-color: #F1F4F8;
    color: #1A202C;
    font-family: "Segoe UI", sans-serif;
    font-size: 13px;
}

QScrollArea#SidebarScroll {
    background-color: #FFFFFF;
    border: none;
    border-right: 1px solid #DCE2EB;
}

QWidget#SidebarContainer {
    background-color: #FFFFFF;
}

QLabel#AppTitle {
    font-size: 16px;
    font-weight: 700;
    color: #111827;
}

QLabel#AppSubtitle {
    font-size: 11px;
    color: #64748B;
}

QFrame#SectionCard {
    background-color: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
}

QLabel#SectionTitle {
    font-size: 11px;
    font-weight: 700;
    color: #475569;
    text-transform: uppercase;
    letter-spacing: 0.6px;
    background: transparent;
}

QLabel#FieldLabel {
    font-size: 12px;
    color: #334155;
    background: transparent;
}

QLabel#HintLabel {
    font-size: 11px;
    color: #64748B;
    background: transparent;
}

QLabel#WarningLabel {
    font-size: 11px;
    color: #D97706;
    background: transparent;
}

QLabel#StatusLabel {
    font-size: 11px;
    color: #475569;
    padding: 6px 8px;
    background-color: #F1F5F9;
    border: 1px solid #E2E8F0;
    border-radius: 6px;
}

QComboBox {
    background-color: #FFFFFF;
    color: #1A202C;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 6px 10px;
    min-height: 20px;
}

QComboBox:hover {
    border-color: #94A3B8;
}

QComboBox:disabled {
    color: #94A3B8;
    background-color: #F1F5F9;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    color: #1A202C;
    border: 1px solid #CBD5E1;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
    outline: none;
}

QPushButton {
    background-color: #FFFFFF;
    color: #1E293B;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 6px 10px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #F1F5F9;
    border-color: #94A3B8;
}

QPushButton:pressed {
    background-color: #E2E8F0;
}

QPushButton:disabled {
    color: #94A3B8;
    background-color: #F1F5F9;
    border-color: #E2E8F0;
}

QPushButton#PrimaryButton {
    background-color: #2563EB;
    color: #FFFFFF;
    border: 1px solid #1D4ED8;
    padding: 9px 14px;
    font-weight: 600;
    font-size: 13px;
}

QPushButton#PrimaryButton:hover {
    background-color: #1D4ED8;
}

QPushButton#PrimaryButton[running="true"] {
    background-color: #DC2626;
    border-color: #B91C1C;
}

QPushButton#PrimaryButton[running="true"]:hover {
    background-color: #B91C1C;
}

QPushButton[preset="true"] {
    padding: 5px 4px;
    font-size: 12px;
}

QPushButton[preset="true"]:checked {
    background-color: #2563EB;
    border-color: #1D4ED8;
    color: #FFFFFF;
    font-weight: 600;
}

QSlider::groove:horizontal {
    height: 6px;
    background: #E2E8F0;
    border: 1px solid #CBD5E1;
    border-radius: 3px;
}

QSlider::sub-page:horizontal {
    background: #2563EB;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #FFFFFF;
    border: 2px solid #2563EB;
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 8px;
}

QFrame#MetricTile {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 6px;
}

QLabel#MetricName {
    font-size: 10px;
    color: #64748B;
    background: transparent;
}

QLabel#MetricValue {
    font-size: 16px;
    font-weight: 700;
    color: #0F172A;
    background: transparent;
}

QScrollBar:vertical {
    background: transparent;
    width: 6px;
    margin: 2px;
}

QScrollBar::handle:vertical {
    background: #CBD5E1;
    border-radius: 3px;
    min-height: 24px;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
"""


DARK_THEME = ThemePalette(
    name="dark",
    canvas_bg="#0B0D11",
    canvas_border="#222730",
    placeholder_text="#7B8596",
    box_color="#22C55E",
    box_label_bg="#16A34A",
    box_label_text="#FFFFFF",
    qss=DARK_QSS,
)

LIGHT_THEME = ThemePalette(
    name="light",
    canvas_bg="#E2E8F0",
    canvas_border="#CBD5E1",
    placeholder_text="#475569",
    box_color="#16A34A",
    box_label_bg="#15803D",
    box_label_text="#FFFFFF",
    qss=LIGHT_QSS,
)
