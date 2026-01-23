"""
Font Generator UI Panel
=======================
UI for generating icon fonts from SVG files.
Integrates with the PNG to SVG converter for a complete workflow.
"""

import os
from pathlib import Path
from typing import Optional, List, Dict

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QSlider, QSpinBox, QDoubleSpinBox,
    QComboBox, QCheckBox, QGroupBox, QFileDialog, QMessageBox,
    QProgressBar, QListWidget, QListWidgetItem, QScrollArea,
    QTabWidget, QLineEdit, QTextEdit, QSplitter, QFrame,
    QSizePolicy, QApplication
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize, QTimer
from PyQt6.QtGui import QPixmap, QIcon
from PyQt6.QtSvg import QSvgRenderer

from core.font_generator import (
    FontGenerator, FontSettings, IconGlyph, SVGParser,
    is_fonttools_available, is_woff2_available
)


class FontGenerationWorker(QThread):
    """Worker thread for font generation."""
    
    progress = pyqtSignal(str)  # status message
    finished = pyqtSignal(dict)  # outputs dict
    error = pyqtSignal(str)
    
    def __init__(self, generator: FontGenerator, output_dir: Path):
        super().__init__()
        self.generator = generator
        self.output_dir = output_dir
    
    def run(self):
        try:
            self.progress.emit("Generating font files...")
            outputs = self.generator.generate(self.output_dir)
            self.finished.emit({str(k): str(v) for k, v in outputs.items()})
        except Exception as e:
            self.error.emit(str(e))


class IconPreviewWidget(QLabel):
    """Widget for displaying SVG icon preview."""
    
    def __init__(self):
        super().__init__()
        self.setMinimumSize(64, 64)
        self.setMaximumSize(64, 64)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("""
            QLabel {
                background-color: #2a2a3e;
                border: 1px solid #3a3a4e;
                border-radius: 8px;
            }
        """)
    
    def set_svg(self, svg_content: str):
        """Set SVG content to display."""
        try:
            renderer = QSvgRenderer(svg_content.encode('utf-8'))
            if renderer.isValid():
                pixmap = QPixmap(48, 48)
                pixmap.fill(Qt.GlobalColor.transparent)
                from PyQt6.QtGui import QPainter
                painter = QPainter(pixmap)
                renderer.render(painter)
                painter.end()
                self.setPixmap(pixmap)
            else:
                self.setText("?")
        except Exception:
            self.setText("?")


class FontSettingsPanel(QWidget):
    """Panel containing all font generation settings."""
    
    settings_changed = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        
        # Basic Settings
        basic_group = QGroupBox("Font Settings")
        basic_layout = QGridLayout(basic_group)
        
        # Font Name
        basic_layout.addWidget(QLabel("Font Name:"), 0, 0)
        self.font_name_edit = QLineEdit("iconfont")
        self.font_name_edit.setToolTip("Name of the generated font family")
        self.font_name_edit.textChanged.connect(self._on_setting_changed)
        basic_layout.addWidget(self.font_name_edit, 0, 1)
        
        # Class Prefix
        basic_layout.addWidget(QLabel("Class Prefix:"), 1, 0)
        self.class_prefix_edit = QLineEdit("icon-")
        self.class_prefix_edit.setToolTip("Prefix for CSS class names (e.g., 'icon-' → '.icon-home')")
        self.class_prefix_edit.textChanged.connect(self._on_setting_changed)
        basic_layout.addWidget(self.class_prefix_edit, 1, 1)
        
        # Class Suffix
        basic_layout.addWidget(QLabel("Class Suffix:"), 2, 0)
        self.class_suffix_edit = QLineEdit("")
        self.class_suffix_edit.setToolTip("Suffix for CSS class names (optional)")
        self.class_suffix_edit.textChanged.connect(self._on_setting_changed)
        basic_layout.addWidget(self.class_suffix_edit, 2, 1)
        
        # Version
        basic_layout.addWidget(QLabel("Version:"), 3, 0)
        self.version_edit = QLineEdit("1.0.0")
        self.version_edit.setToolTip("Font version string")
        self.version_edit.textChanged.connect(self._on_setting_changed)
        basic_layout.addWidget(self.version_edit, 3, 1)
        
        # Start Codepoint
        basic_layout.addWidget(QLabel("Start Codepoint:"), 4, 0)
        self.codepoint_edit = QLineEdit("E900")
        self.codepoint_edit.setToolTip("Starting Unicode codepoint (hex)")
        self.codepoint_edit.textChanged.connect(self._on_setting_changed)
        basic_layout.addWidget(self.codepoint_edit, 4, 1)
        
        layout.addWidget(basic_group)
        
        # CSS Selector
        css_group = QGroupBox("CSS Selector")
        css_layout = QVBoxLayout(css_group)
        
        self.css_selector_combo = QComboBox()
        self.css_selector_combo.addItems([
            "Use attribute selectors [class^='icon-']",
            "Use i element (i.icon-name)",
            "Use class selector (.icon-)"
        ])
        self.css_selector_combo.setToolTip(
            "How CSS selectors are generated:\n"
            "• Attribute: [class^='icon-'] - Most flexible\n"
            "• i element: i.icon-name - Traditional icon approach\n"
            "• Class: .icon- - Simple class prefix"
        )
        self.css_selector_combo.currentIndexChanged.connect(self._on_setting_changed)
        css_layout.addWidget(self.css_selector_combo)
        
        layout.addWidget(css_group)
        
        # Browser Support
        browser_group = QGroupBox("Browser Support")
        browser_layout = QVBoxLayout(browser_group)
        
        self.ie8_check = QCheckBox("Support IE 8")
        self.ie8_check.setToolTip("Include legacy CSS for Internet Explorer 8")
        self.ie8_check.stateChanged.connect(self._on_setting_changed)
        browser_layout.addWidget(self.ie8_check)
        
        self.ie6_check = QCheckBox("Support IE 7 && IE 6")
        self.ie6_check.setToolTip("Include legacy CSS for Internet Explorer 6/7")
        self.ie6_check.stateChanged.connect(self._on_setting_changed)
        browser_layout.addWidget(self.ie6_check)
        
        self.embed_check = QCheckBox("Embed font in CSS (base64)")
        self.embed_check.setToolTip("Embed font data directly in CSS file")
        self.embed_check.stateChanged.connect(self._on_setting_changed)
        browser_layout.addWidget(self.embed_check)
        
        self.empty_glyph_check = QCheckBox('Add empty glyph "0" (for ch unit)')
        self.empty_glyph_check.setToolTip("Add empty glyph for CSS ch unit support")
        self.empty_glyph_check.stateChanged.connect(self._on_setting_changed)
        browser_layout.addWidget(self.empty_glyph_check)
        
        layout.addWidget(browser_group)
        
        # Font Metrics
        metrics_group = QGroupBox("Font Metrics")
        metrics_layout = QGridLayout(metrics_group)
        
        metrics_layout.addWidget(QLabel("Em Square (power of 2):"), 0, 0)
        self.em_square_spin = QSpinBox()
        self.em_square_spin.setRange(256, 4096)
        self.em_square_spin.setValue(1024)
        self.em_square_spin.setSingleStep(256)
        self.em_square_spin.setToolTip("Units per em (typically 1024 or 2048)")
        self.em_square_spin.valueChanged.connect(self._on_setting_changed)
        metrics_layout.addWidget(self.em_square_spin, 0, 1)
        
        metrics_layout.addWidget(QLabel("Baseline Height (% Em):"), 1, 0)
        self.baseline_spin = QDoubleSpinBox()
        self.baseline_spin.setRange(0, 50)
        self.baseline_spin.setValue(6.25)
        self.baseline_spin.setSingleStep(0.5)
        self.baseline_spin.setToolTip("Baseline position as percentage of em square")
        self.baseline_spin.valueChanged.connect(self._on_setting_changed)
        metrics_layout.addWidget(self.baseline_spin, 1, 1)
        
        metrics_layout.addWidget(QLabel("Whitespace Width (% Em):"), 2, 0)
        self.whitespace_spin = QSpinBox()
        self.whitespace_spin.setRange(10, 100)
        self.whitespace_spin.setValue(50)
        self.whitespace_spin.setToolTip("Width of space character")
        self.whitespace_spin.valueChanged.connect(self._on_setting_changed)
        metrics_layout.addWidget(self.whitespace_spin, 2, 1)
        
        layout.addWidget(metrics_group)
        
        # Output Formats
        formats_group = QGroupBox("Output Formats")
        formats_layout = QVBoxLayout(formats_group)
        
        # Font formats
        font_label = QLabel("Font Files:")
        font_label.setStyleSheet("font-weight: bold;")
        formats_layout.addWidget(font_label)
        
        self.ttf_check = QCheckBox("TTF (TrueType)")
        self.ttf_check.setChecked(True)
        self.ttf_check.setEnabled(is_fonttools_available())
        self.ttf_check.stateChanged.connect(self._on_setting_changed)
        formats_layout.addWidget(self.ttf_check)
        
        self.woff_check = QCheckBox("WOFF (Web Open Font Format)")
        self.woff_check.setChecked(True)
        self.woff_check.setEnabled(is_fonttools_available())
        self.woff_check.stateChanged.connect(self._on_setting_changed)
        formats_layout.addWidget(self.woff_check)
        
        self.woff2_check = QCheckBox("WOFF2 (Compressed)")
        self.woff2_check.setChecked(is_woff2_available())
        self.woff2_check.setEnabled(is_woff2_available())
        self.woff2_check.stateChanged.connect(self._on_setting_changed)
        formats_layout.addWidget(self.woff2_check)
        
        self.eot_check = QCheckBox("EOT (Embedded OpenType - IE)")
        self.eot_check.setChecked(True)
        self.eot_check.setEnabled(is_fonttools_available())
        self.eot_check.stateChanged.connect(self._on_setting_changed)
        formats_layout.addWidget(self.eot_check)
        
        self.svg_font_check = QCheckBox("SVG Font")
        self.svg_font_check.setChecked(True)
        self.svg_font_check.stateChanged.connect(self._on_setting_changed)
        formats_layout.addWidget(self.svg_font_check)
        
        # Stylesheet formats
        style_label = QLabel("Stylesheets:")
        style_label.setStyleSheet("font-weight: bold; margin-top: 8px;")
        formats_layout.addWidget(style_label)
        
        self.sass_check = QCheckBox("Sass (.scss)")
        self.sass_check.setChecked(True)
        self.sass_check.stateChanged.connect(self._on_setting_changed)
        formats_layout.addWidget(self.sass_check)
        
        self.less_check = QCheckBox("Less (.less)")
        self.less_check.setChecked(True)
        self.less_check.stateChanged.connect(self._on_setting_changed)
        formats_layout.addWidget(self.less_check)
        
        self.stylus_check = QCheckBox("Stylus (.styl)")
        self.stylus_check.stateChanged.connect(self._on_setting_changed)
        formats_layout.addWidget(self.stylus_check)
        
        layout.addWidget(formats_group)
        
        # Mobile Platforms
        mobile_group = QGroupBox("Mobile Platforms")
        mobile_layout = QVBoxLayout(mobile_group)
        mobile_group.setStyleSheet("""
            QGroupBox {
                border: 2px solid #6366f1;
                border-radius: 8px;
                margin-top: 8px;
                padding-top: 8px;
            }
            QGroupBox::title {
                color: #a5b4fc;
            }
        """)
        
        self.dart_check = QCheckBox("Flutter/Dart (.dart)")
        self.dart_check.setChecked(True)
        self.dart_check.setToolTip("Generate Dart class for Flutter with IconData constants")
        self.dart_check.stateChanged.connect(self._on_setting_changed)
        mobile_layout.addWidget(self.dart_check)
        
        self.kotlin_check = QCheckBox("Kotlin/Android (.kt)")
        self.kotlin_check.setChecked(True)
        self.kotlin_check.setToolTip("Generate Kotlin object for Android/Jetpack Compose")
        self.kotlin_check.stateChanged.connect(self._on_setting_changed)
        mobile_layout.addWidget(self.kotlin_check)
        
        self.swift_check = QCheckBox("SwiftUI/iOS (.swift)")
        self.swift_check.setChecked(True)
        self.swift_check.setToolTip("Generate Swift enum for SwiftUI")
        self.swift_check.stateChanged.connect(self._on_setting_changed)
        mobile_layout.addWidget(self.swift_check)
        
        layout.addWidget(mobile_group)
        
        # Metadata
        meta_group = QGroupBox("Metadata")
        meta_layout = QGridLayout(meta_group)
        
        meta_layout.addWidget(QLabel("Author:"), 0, 0)
        self.author_edit = QLineEdit()
        self.author_edit.setPlaceholderText("Your name or organization")
        self.author_edit.textChanged.connect(self._on_setting_changed)
        meta_layout.addWidget(self.author_edit, 0, 1)
        
        meta_layout.addWidget(QLabel("License:"), 1, 0)
        self.license_edit = QLineEdit()
        self.license_edit.setPlaceholderText("e.g., MIT, CC BY 4.0")
        self.license_edit.textChanged.connect(self._on_setting_changed)
        meta_layout.addWidget(self.license_edit, 1, 1)
        
        meta_layout.addWidget(QLabel("Description:"), 2, 0)
        self.description_edit = QLineEdit()
        self.description_edit.setPlaceholderText("Brief description")
        self.description_edit.textChanged.connect(self._on_setting_changed)
        meta_layout.addWidget(self.description_edit, 2, 1)
        
        self.metadata_check = QCheckBox("Include metadata in fonts")
        self.metadata_check.setChecked(True)
        self.metadata_check.stateChanged.connect(self._on_setting_changed)
        meta_layout.addWidget(self.metadata_check, 3, 0, 1, 2)
        
        layout.addWidget(meta_group)
        
        # Add stretch
        layout.addStretch()
        
        # Check fontTools availability
        if not is_fonttools_available():
            warning = QLabel("⚠ fontTools not installed. Binary font generation disabled.")
            warning.setStyleSheet("color: #f59e0b; padding: 8px;")
            warning.setWordWrap(True)
            layout.insertWidget(0, warning)
    
    def _on_setting_changed(self):
        self.settings_changed.emit()
    
    def get_settings(self) -> FontSettings:
        """Get current settings from UI."""
        css_selector_map = {0: 'attribute', 1: 'i', 2: 'class'}
        
        try:
            start_codepoint = int(self.codepoint_edit.text(), 16)
        except ValueError:
            start_codepoint = 0xE900
        
        return FontSettings(
            font_name=self.font_name_edit.text() or 'iconfont',
            class_prefix=self.class_prefix_edit.text(),
            class_suffix=self.class_suffix_edit.text(),
            version=self.version_edit.text() or '1.0.0',
            start_codepoint=start_codepoint,
            support_ie8=self.ie8_check.isChecked(),
            support_ie6=self.ie6_check.isChecked(),
            embed_font=self.embed_check.isChecked(),
            add_empty_glyph=self.empty_glyph_check.isChecked(),
            css_selector=css_selector_map.get(self.css_selector_combo.currentIndex(), 'attribute'),
            em_square=self.em_square_spin.value(),
            baseline_height=self.baseline_spin.value(),
            whitespace_width=self.whitespace_spin.value(),
            generate_ttf=self.ttf_check.isChecked(),
            generate_woff=self.woff_check.isChecked(),
            generate_woff2=self.woff2_check.isChecked(),
            generate_eot=self.eot_check.isChecked(),
            generate_svg_font=self.svg_font_check.isChecked(),
            generate_sass=self.sass_check.isChecked(),
            generate_less=self.less_check.isChecked(),
            generate_stylus=self.stylus_check.isChecked(),
            generate_dart=self.dart_check.isChecked(),
            generate_kotlin=self.kotlin_check.isChecked(),
            generate_swiftui=self.swift_check.isChecked(),
            include_metadata=self.metadata_check.isChecked(),
            font_author=self.author_edit.text(),
            font_license=self.license_edit.text(),
            font_description=self.description_edit.text(),
        )
    
    def set_settings(self, settings: FontSettings):
        """Apply settings to UI."""
        self.font_name_edit.setText(settings.font_name)
        self.class_prefix_edit.setText(settings.class_prefix)
        self.class_suffix_edit.setText(settings.class_suffix)
        self.version_edit.setText(settings.version)
        self.codepoint_edit.setText(format(settings.start_codepoint, 'X'))
        
        self.ie8_check.setChecked(settings.support_ie8)
        self.ie6_check.setChecked(settings.support_ie6)
        self.embed_check.setChecked(settings.embed_font)
        self.empty_glyph_check.setChecked(settings.add_empty_glyph)
        
        selector_map = {'attribute': 0, 'i': 1, 'class': 2}
        self.css_selector_combo.setCurrentIndex(selector_map.get(settings.css_selector, 0))
        
        self.em_square_spin.setValue(settings.em_square)
        self.baseline_spin.setValue(settings.baseline_height)
        self.whitespace_spin.setValue(settings.whitespace_width)
        
        self.ttf_check.setChecked(settings.generate_ttf)
        self.woff_check.setChecked(settings.generate_woff)
        self.woff2_check.setChecked(settings.generate_woff2)
        self.eot_check.setChecked(settings.generate_eot)
        self.svg_font_check.setChecked(settings.generate_svg_font)
        
        self.sass_check.setChecked(settings.generate_sass)
        self.less_check.setChecked(settings.generate_less)
        self.stylus_check.setChecked(settings.generate_stylus)
        
        self.dart_check.setChecked(settings.generate_dart)
        self.kotlin_check.setChecked(settings.generate_kotlin)
        self.swift_check.setChecked(settings.generate_swiftui)
        
        self.metadata_check.setChecked(settings.include_metadata)
        self.author_edit.setText(settings.font_author)
        self.license_edit.setText(settings.font_license)
        self.description_edit.setText(settings.font_description)


class FontGeneratorPanel(QWidget):
    """Main panel for font generation functionality."""
    
    def __init__(self):
        super().__init__()
        self.generator = FontGenerator()
        self.output_dir: Optional[Path] = None
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Left panel - Icon list
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        # Header
        header_layout = QHBoxLayout()
        header_layout.addWidget(QLabel("SVG Icons:"))
        
        self.icon_count_label = QLabel("0 icons")
        self.icon_count_label.setStyleSheet("color: #6b7280;")
        header_layout.addStretch()
        header_layout.addWidget(self.icon_count_label)
        left_layout.addLayout(header_layout)
        
        # Icon list
        self.icon_list = QListWidget()
        self.icon_list.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.icon_list.itemSelectionChanged.connect(self._on_icon_selected)
        left_layout.addWidget(self.icon_list)
        
        # Buttons
        btn_layout = QHBoxLayout()
        
        self.add_svg_btn = QPushButton("Add SVGs...")
        self.add_svg_btn.clicked.connect(self._add_svg_files)
        btn_layout.addWidget(self.add_svg_btn)
        
        self.add_folder_btn = QPushButton("Add Folder...")
        self.add_folder_btn.clicked.connect(self._add_svg_folder)
        btn_layout.addWidget(self.add_folder_btn)
        
        self.remove_btn = QPushButton("Remove")
        self.remove_btn.clicked.connect(self._remove_selected)
        self.remove_btn.setEnabled(False)
        btn_layout.addWidget(self.remove_btn)
        
        self.clear_btn = QPushButton("Clear")
        self.clear_btn.clicked.connect(self._clear_icons)
        btn_layout.addWidget(self.clear_btn)
        
        left_layout.addLayout(btn_layout)
        
        # Import from converter button
        self.import_btn = QPushButton("📥 Import from SVG Output Folder")
        self.import_btn.setToolTip("Import SVGs from the PNG→SVG converter output")
        self.import_btn.clicked.connect(self._import_from_converter)
        self.import_btn.setStyleSheet("""
            QPushButton {
                background-color: #4f46e5;
                color: white;
                padding: 8px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #4338ca;
            }
        """)
        left_layout.addWidget(self.import_btn)
        
        left_panel.setMinimumWidth(250)
        left_panel.setMaximumWidth(350)
        layout.addWidget(left_panel)
        
        # Center - Preview
        center_panel = QWidget()
        center_layout = QVBoxLayout(center_panel)
        center_layout.setContentsMargins(0, 0, 0, 0)
        
        center_layout.addWidget(QLabel("Preview:"))
        
        self.preview_area = QScrollArea()
        self.preview_area.setWidgetResizable(True)
        self.preview_area.setStyleSheet("""
            QScrollArea {
                background-color: #1e1e2e;
                border: 1px solid #3a3a4e;
                border-radius: 8px;
            }
        """)
        
        self.preview_widget = QWidget()
        self.preview_layout = QGridLayout(self.preview_widget)
        self.preview_layout.setSpacing(8)
        self.preview_area.setWidget(self.preview_widget)
        
        center_layout.addWidget(self.preview_area, 1)
        
        # Output controls
        output_layout = QHBoxLayout()
        output_layout.addWidget(QLabel("Output:"))
        
        self.output_label = QLabel("(Not set)")
        self.output_label.setStyleSheet("color: #6b7280;")
        output_layout.addWidget(self.output_label, 1)
        
        self.set_output_btn = QPushButton("Set Folder...")
        self.set_output_btn.clicked.connect(self._set_output_folder)
        output_layout.addWidget(self.set_output_btn)
        
        center_layout.addLayout(output_layout)
        
        # Generate button
        self.generate_btn = QPushButton("🔨 Generate Icon Font")
        self.generate_btn.setEnabled(False)
        self.generate_btn.clicked.connect(self._generate_font)
        self.generate_btn.setStyleSheet("""
            QPushButton {
                background-color: #10b981;
                color: white;
                padding: 12px 24px;
                border-radius: 6px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #059669;
            }
            QPushButton:disabled {
                background-color: #4a4a5a;
                color: #8a8a9a;
            }
        """)
        center_layout.addWidget(self.generate_btn)
        
        # Progress
        self.progress_label = QLabel("")
        self.progress_label.setStyleSheet("color: #6b7280;")
        center_layout.addWidget(self.progress_label)
        
        layout.addWidget(center_panel, 1)
        
        # Right panel - Settings
        right_scroll = QScrollArea()
        right_scroll.setWidgetResizable(True)
        right_scroll.setMinimumWidth(300)
        right_scroll.setMaximumWidth(380)
        
        self.settings_panel = FontSettingsPanel()
        self.settings_panel.settings_changed.connect(self._on_settings_changed)
        right_scroll.setWidget(self.settings_panel)
        
        layout.addWidget(right_scroll)
    
    def _add_svg_files(self):
        """Add SVG files via file dialog."""
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select SVG Files",
            "",
            "SVG Files (*.svg);;All Files (*)"
        )
        
        for file in files:
            self._add_svg(Path(file))
        
        self._update_preview()
        self._update_generate_button()
    
    def _add_svg_folder(self):
        """Add all SVG files from a folder."""
        folder = QFileDialog.getExistingDirectory(
            self,
            "Select Folder Containing SVG Files"
        )
        
        if folder:
            folder_path = Path(folder)
            for svg_file in sorted(folder_path.glob("*.svg")):
                self._add_svg(svg_file)
            
            self._update_preview()
            self._update_generate_button()
    
    def _add_svg(self, filepath: Path):
        """Add a single SVG file."""
        # Check if already added
        for i in range(self.icon_list.count()):
            item = self.icon_list.item(i)
            if item.data(Qt.ItemDataRole.UserRole) == str(filepath):
                return
        
        try:
            glyph = self.generator.add_svg_file(filepath)
            
            item = QListWidgetItem(glyph.name)
            item.setData(Qt.ItemDataRole.UserRole, str(filepath))
            item.setToolTip(f"{filepath.name}\nCodepoint: U+{glyph.codepoint_hex.upper()}")
            self.icon_list.addItem(item)
            
            self._update_icon_count()
        except Exception as e:
            print(f"Error adding SVG {filepath}: {e}")
    
    def _remove_selected(self):
        """Remove selected icons."""
        selected = self.icon_list.selectedItems()
        for item in selected:
            filepath = item.data(Qt.ItemDataRole.UserRole)
            # Remove from generator
            self.generator.icons = [
                icon for icon in self.generator.icons
                if str(icon.svg_path) != filepath
            ]
            # Remove from list
            self.icon_list.takeItem(self.icon_list.row(item))
        
        # Reassign codepoints
        for i, icon in enumerate(self.generator.icons):
            icon.codepoint = self.settings_panel.get_settings().start_codepoint + i
        
        self._update_preview()
        self._update_icon_count()
        self._update_generate_button()
    
    def _clear_icons(self):
        """Clear all icons."""
        self.generator.clear_icons()
        self.icon_list.clear()
        self._update_preview()
        self._update_icon_count()
        self._update_generate_button()
    
    def _on_icon_selected(self):
        """Handle icon selection."""
        has_selection = len(self.icon_list.selectedItems()) > 0
        self.remove_btn.setEnabled(has_selection)
    
    def _import_from_converter(self):
        """Import SVGs from the converter's output folder."""
        folder = QFileDialog.getExistingDirectory(
            self,
            "Select SVG Output Folder from Converter"
        )
        
        if folder:
            folder_path = Path(folder)
            count = 0
            for svg_file in sorted(folder_path.glob("*.svg")):
                self._add_svg(svg_file)
                count += 1
            
            if count > 0:
                self._update_preview()
                self._update_generate_button()
                QMessageBox.information(
                    self,
                    "Import Complete",
                    f"Imported {count} SVG file(s)."
                )
            else:
                QMessageBox.warning(
                    self,
                    "No SVGs Found",
                    "No SVG files found in the selected folder."
                )
    
    def _update_icon_count(self):
        """Update the icon count label."""
        count = len(self.generator.icons)
        self.icon_count_label.setText(f"{count} icon{'s' if count != 1 else ''}")
    
    def _update_preview(self):
        """Update the icon preview grid."""
        # Clear existing
        while self.preview_layout.count():
            item = self.preview_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # Add icons
        cols = 6
        for i, icon in enumerate(self.generator.icons):
            row = i // cols
            col = i % cols
            
            # Create preview widget
            container = QFrame()
            container.setStyleSheet("""
                QFrame {
                    background-color: #2a2a3e;
                    border: 1px solid #3a3a4e;
                    border-radius: 8px;
                    padding: 8px;
                }
                QFrame:hover {
                    border-color: #6366f1;
                    background-color: #3a3a4e;
                }
            """)
            container.setFixedSize(80, 90)
            
            container_layout = QVBoxLayout(container)
            container_layout.setContentsMargins(4, 4, 4, 4)
            container_layout.setSpacing(4)
            
            # SVG preview
            preview = IconPreviewWidget()
            preview.set_svg(icon.svg_content)
            container_layout.addWidget(preview, alignment=Qt.AlignmentFlag.AlignCenter)
            
            # Name label
            name_label = QLabel(icon.name[:10] + ('...' if len(icon.name) > 10 else ''))
            name_label.setStyleSheet("color: #9ca3af; font-size: 10px;")
            name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            name_label.setToolTip(icon.name)
            container_layout.addWidget(name_label)
            
            self.preview_layout.addWidget(container, row, col)
    
    def _on_settings_changed(self):
        """Handle settings change."""
        # Update codepoints
        settings = self.settings_panel.get_settings()
        for i, icon in enumerate(self.generator.icons):
            icon.codepoint = settings.start_codepoint + i
        
        self.generator.settings = settings
    
    def _set_output_folder(self):
        """Set the output folder."""
        folder = QFileDialog.getExistingDirectory(
            self,
            "Select Output Folder"
        )
        
        if folder:
            self.output_dir = Path(folder)
            self.output_label.setText(str(folder))
            self.output_label.setStyleSheet("color: #10b981;")
            self._update_generate_button()
    
    def _update_generate_button(self):
        """Update generate button state."""
        has_icons = len(self.generator.icons) > 0
        has_output = self.output_dir is not None
        self.generate_btn.setEnabled(has_icons and has_output)
    
    def _generate_font(self):
        """Generate the icon font."""
        if not self.output_dir:
            QMessageBox.warning(self, "No Output", "Please set an output folder first.")
            return
        
        if not self.generator.icons:
            QMessageBox.warning(self, "No Icons", "Please add some SVG icons first.")
            return
        
        # Update settings
        self.generator.settings = self.settings_panel.get_settings()
        
        # Disable UI
        self.generate_btn.setEnabled(False)
        self.progress_label.setText("Generating...")
        
        # Create worker thread
        self.worker = FontGenerationWorker(self.generator, self.output_dir)
        self.worker.progress.connect(self._on_progress)
        self.worker.finished.connect(self._on_finished)
        self.worker.error.connect(self._on_error)
        self.worker.start()
    
    def _on_progress(self, message: str):
        """Handle progress update."""
        self.progress_label.setText(message)
    
    def _on_finished(self, outputs: dict):
        """Handle generation complete."""
        self.generate_btn.setEnabled(True)
        self.progress_label.setText(f"Generated {len(outputs)} files!")
        
        # Show success message
        file_list = "\n".join(f"• {Path(v).name}" for v in outputs.values())
        QMessageBox.information(
            self,
            "Font Generated",
            f"Icon font generated successfully!\n\n"
            f"Output folder: {self.output_dir}\n\n"
            f"Files created:\n{file_list}"
        )
    
    def _on_error(self, error: str):
        """Handle generation error."""
        self.generate_btn.setEnabled(True)
        self.progress_label.setText("Error!")
        
        QMessageBox.critical(
            self,
            "Generation Error",
            f"Failed to generate font:\n\n{error}"
        )
    
    def add_svgs_from_paths(self, paths: List[Path]):
        """Add SVG files from a list of paths (for integration with converter)."""
        for path in paths:
            if path.suffix.lower() == '.svg':
                self._add_svg(path)
        
        self._update_preview()
        self._update_generate_button()
