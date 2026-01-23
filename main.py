#!/usr/bin/env python3
"""
Utanium Icon Helper - GUI Application
=====================================
A professional tool for converting PNG icons to high-quality SVG files
and generating icon fonts for web and mobile platforms.

Complete IcoMoon replacement with extended Flutter, Kotlin, and SwiftUI support.

Author: Utanium
License: MIT
"""

import sys
import os

# Add the project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon

from ui.main_window import MainWindow


def main():
    """Main entry point for the application."""
    # Enable high DPI scaling
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    
    app = QApplication(sys.argv)
    app.setApplicationName("PNG to SVG & Icon Font Generator")
    app.setApplicationVersion("2.0.0")
    app.setOrganizationName("IconTools")
    
    # Set application style
    app.setStyle("Fusion")
    
    # Apply dark theme
    app.setStyleSheet("""
        QMainWindow, QWidget {
            background-color: #1e1e2e;
            color: #e0e0e0;
        }
        QGroupBox {
            border: 1px solid #3a3a4e;
            border-radius: 6px;
            margin-top: 12px;
            padding-top: 10px;
            font-weight: bold;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            subcontrol-position: top left;
            padding: 0 8px;
            color: #a5b4fc;
        }
        QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {
            background-color: #2a2a3e;
            border: 1px solid #3a3a4e;
            border-radius: 4px;
            padding: 6px;
            color: #e0e0e0;
        }
        QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {
            border-color: #6366f1;
        }
        QPushButton {
            background-color: #3a3a4e;
            border: 1px solid #4a4a5e;
            border-radius: 4px;
            padding: 8px 16px;
            color: #e0e0e0;
        }
        QPushButton:hover {
            background-color: #4a4a5e;
            border-color: #6366f1;
        }
        QPushButton:pressed {
            background-color: #5a5a6e;
        }
        QListWidget {
            background-color: #2a2a3e;
            border: 1px solid #3a3a4e;
            border-radius: 4px;
        }
        QListWidget::item {
            padding: 6px;
        }
        QListWidget::item:selected {
            background-color: #4f46e5;
        }
        QListWidget::item:hover {
            background-color: #3a3a4e;
        }
        QScrollArea {
            border: none;
        }
        QSlider::groove:horizontal {
            height: 6px;
            background: #3a3a4e;
            border-radius: 3px;
        }
        QSlider::handle:horizontal {
            background: #6366f1;
            width: 16px;
            margin: -5px 0;
            border-radius: 8px;
        }
        QCheckBox {
            spacing: 8px;
        }
        QCheckBox::indicator {
            width: 18px;
            height: 18px;
            border-radius: 4px;
            border: 1px solid #3a3a4e;
            background: #2a2a3e;
        }
        QCheckBox::indicator:checked {
            background: #6366f1;
            border-color: #6366f1;
        }
        QTabWidget::pane {
            border: 1px solid #3a3a4e;
            border-radius: 4px;
        }
        QTabBar::tab {
            background: #2a2a3e;
            border: 1px solid #3a3a4e;
            padding: 10px 20px;
            margin-right: 2px;
        }
        QTabBar::tab:selected {
            background: #4f46e5;
            border-color: #4f46e5;
        }
        QProgressBar {
            border: 1px solid #3a3a4e;
            border-radius: 4px;
            text-align: center;
        }
        QProgressBar::chunk {
            background: #10b981;
            border-radius: 3px;
        }
        QStatusBar {
            background: #1a1a2a;
            border-top: 1px solid #3a3a4e;
        }
        QMenuBar {
            background: #1a1a2a;
            border-bottom: 1px solid #3a3a4e;
        }
        QMenuBar::item:selected {
            background: #3a3a4e;
        }
        QMenu {
            background: #2a2a3e;
            border: 1px solid #3a3a4e;
        }
        QMenu::item:selected {
            background: #4f46e5;
        }
    """)
    
    # Create and show main window
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
