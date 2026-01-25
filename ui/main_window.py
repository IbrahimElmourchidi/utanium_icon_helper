"""
Main Window for PNG to SVG Converter & Icon Font Generator
==========================================================
Professional GUI with preview panels, comprehensive controls,
and integrated font generation capabilities.
"""

import os
import re
from pathlib import Path
from typing import Optional, List, Dict, Tuple
from dataclasses import dataclass

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QSlider, QSpinBox, QDoubleSpinBox,
    QComboBox, QCheckBox, QGroupBox, QFileDialog, QMessageBox,
    QProgressBar, QStatusBar, QMenuBar, QMenu, QSplitter,
    QListWidget, QListWidgetItem, QScrollArea, QFrame,
    QTabWidget, QToolBar, QSizePolicy, QApplication, QInputDialog
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize, QTimer
from PyQt6.QtGui import (
    QPixmap, QImage, QPainter, QColor, QAction, QIcon,
    QDragEnterEvent, QDropEvent
)
from PyQt6.QtSvg import QSvgRenderer

from PIL import Image
import io

from core.converter import (
    PNGtoSVGConverter, ConversionSettings, TurnPolicy,
    OutputMode, get_converter
)
from core.profiles import ProfileManager, BUILTIN_PROFILES
from core.font_generator import is_fonttools_available


# Pattern to match numbered suffixes like -1, -2, -3
DUPLICATE_SUFFIX_PATTERN = re.compile(r'^(.+?)-(\d+)$')


def filter_duplicate_files(
    file_list: List[Path]
) -> Tuple[List[Path], List[Path]]:
    """
    Filter out duplicate files based on naming pattern.

    Files like 'icon-1.png', 'icon-2.png' are considered duplicates of 'icon.png'.
    The pattern is: {original_name}-{number}

    Returns:
        Tuple of (files_to_convert, skipped_files)
    """
    # Group files by potential base name
    groups: Dict[str, List[Tuple[Path, bool]]] = {}

    for path in file_list:
        stem = path.stem
        match = DUPLICATE_SUFFIX_PATTERN.match(stem)

        if match:
            base_name = match.group(1)
            is_original = False
        else:
            base_name = stem
            is_original = True

        if base_name not in groups:
            groups[base_name] = []
        groups[base_name].append((path, is_original))

    files_to_convert = []
    skipped_files = []

    for base_name, items in groups.items():
        originals = [p for p, is_orig in items if is_orig]
        variants = [p for p, is_orig in items if not is_orig]

        if originals:
            # Original exists - keep it, skip all variants
            files_to_convert.append(originals[0])
            skipped_files.extend(variants)
        else:
            # No original - keep all variants
            files_to_convert.extend(variants)

    # Preserve original order
    original_order = {p: i for i, p in enumerate(file_list)}
    files_to_convert.sort(key=lambda p: original_order.get(p, float('inf')))
    skipped_files.sort(key=lambda p: original_order.get(p, float('inf')))

    return files_to_convert, skipped_files


class ImagePreviewWidget(QLabel):
    """Widget for displaying image previews with zoom and pan."""
    
    def __init__(self, title: str = "Preview"):
        super().__init__()
        self.title = title
        self.setMinimumSize(200, 200)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("""
            QLabel {
                background-color: #f0f0f0;
                border: 2px solid #ccc;
                border-radius: 4px;
            }
        """)
        self.setText(f"No {title}")
        self.setAcceptDrops(True)
        
        self._pixmap = None
        self._svg_renderer = None
    
    def set_image(self, pixmap: QPixmap):
        """Set image from QPixmap."""
        self._pixmap = pixmap
        self._svg_renderer = None
        self._update_display()
    
    def set_svg(self, svg_data: bytes):
        """Set image from SVG data."""
        self._svg_renderer = QSvgRenderer(svg_data)
        self._pixmap = None
        self._update_display()
    
    def clear_image(self):
        """Clear the displayed image."""
        self._pixmap = None
        self._svg_renderer = None
        self.setText(f"No {self.title}")
    
    def _update_display(self):
        """Update the displayed image to fit the widget."""
        if self._pixmap:
            scaled = self._pixmap.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self.setPixmap(scaled)
        elif self._svg_renderer and self._svg_renderer.isValid():
            # Render SVG to pixmap
            size = self._svg_renderer.defaultSize()
            if size.isEmpty():
                size = QSize(256, 256)
            
            # Scale to fit widget while maintaining aspect ratio
            widget_size = self.size()
            scale = min(
                widget_size.width() / size.width(),
                widget_size.height() / size.height()
            )
            render_size = QSize(
                int(size.width() * scale),
                int(size.height() * scale)
            )
            
            pixmap = QPixmap(render_size)
            pixmap.fill(Qt.GlobalColor.white)
            
            painter = QPainter(pixmap)
            self._svg_renderer.render(painter)
            painter.end()
            
            self.setPixmap(pixmap)
    
    def resizeEvent(self, event):
        """Handle resize to update displayed image."""
        super().resizeEvent(event)
        self._update_display()


class ConversionWorker(QThread):
    """Worker thread for batch conversion."""
    
    progress = pyqtSignal(int, int, str)  # current, total, filename
    finished = pyqtSignal(int, int, list)  # success_count, fail_count, output_files
    error = pyqtSignal(str)
    
    def __init__(
        self,
        files: List[Path],
        output_dir: Path,
        settings: ConversionSettings
    ):
        super().__init__()
        self.files = files
        self.output_dir = output_dir
        self.settings = settings
        self._cancelled = False
    
    def cancel(self):
        """Request cancellation."""
        self._cancelled = True
    
    def run(self):
        """Run the batch conversion."""
        converter, _ = get_converter()
        if not converter:
            self.error.emit("No converter available")
            return
        
        success = 0
        failed = 0
        total = len(self.files)
        output_files = []
        
        for i, file_path in enumerate(self.files):
            if self._cancelled:
                break
            
            self.progress.emit(i + 1, total, file_path.name)
            
            output_path = self.output_dir / (file_path.stem + ".svg")
            
            ok, msg = converter.convert(file_path, output_path, self.settings)
            if ok:
                success += 1
                output_files.append(output_path)
            else:
                failed += 1
        
        self.finished.emit(success, failed, output_files)


class SettingsPanel(QWidget):
    """Panel containing all conversion settings."""
    
    settings_changed = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self.profile_manager = ProfileManager()
        self._setup_ui()
        self._refresh_profiles()
    
    def _setup_ui(self):
        """Setup the settings UI."""
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        
        # Profiles section
        profiles_group = QGroupBox("Profiles")
        profiles_layout = QVBoxLayout(profiles_group)
        
        # Profile dropdown
        profile_select_layout = QHBoxLayout()
        
        self.profile_combo = QComboBox()
        self.profile_combo.setToolTip(
            "Select a Profile\n\n"
            "Choose from built-in presets or your saved custom profiles.\n\n"
            "Built-in Presets:\n"
            "• Inkscape Quality: Balanced settings for most icons\n"
            "• High Quality: Maximum smoothness\n"
            "• Sharp Edges: Preserves angular corners\n\n"
            "Your custom profiles appear below the presets."
        )
        self.profile_combo.currentIndexChanged.connect(self._on_profile_changed)
        profile_select_layout.addWidget(self.profile_combo, 1)
        
        profiles_layout.addLayout(profile_select_layout)
        
        # Profile action buttons
        profile_btn_layout = QHBoxLayout()
        
        self.save_profile_btn = QPushButton("Save Profile...")
        self.save_profile_btn.setToolTip(
            "Save Current Settings as Profile\n\n"
            "Save your current settings as a named profile\n"
            "that you can reuse later."
        )
        self.save_profile_btn.clicked.connect(self._save_profile)
        profile_btn_layout.addWidget(self.save_profile_btn)
        
        self.delete_profile_btn = QPushButton("Delete")
        self.delete_profile_btn.setToolTip(
            "Delete Selected Profile\n\n"
            "Delete the currently selected custom profile.\n"
            "Built-in presets cannot be deleted."
        )
        self.delete_profile_btn.clicked.connect(self._delete_profile)
        self.delete_profile_btn.setEnabled(False)
        profile_btn_layout.addWidget(self.delete_profile_btn)
        
        profiles_layout.addLayout(profile_btn_layout)
        
        layout.addWidget(profiles_group)
        
        # Preprocessing
        preproc_group = QGroupBox("Preprocessing")
        preproc_layout = QGridLayout(preproc_group)
        
        # Threshold
        preproc_layout.addWidget(QLabel("Threshold:"), 0, 0)
        self.threshold_slider = QSlider(Qt.Orientation.Horizontal)
        self.threshold_slider.setRange(1, 254)
        self.threshold_slider.setValue(128)
        self.threshold_slider.setToolTip(
            "Opacity Threshold (1-254)\n\n"
            "Controls how semi-transparent pixels are handled."
        )
        self.threshold_slider.valueChanged.connect(self._on_setting_changed)
        preproc_layout.addWidget(self.threshold_slider, 0, 1)
        
        self.threshold_spin = QSpinBox()
        self.threshold_spin.setRange(1, 254)
        self.threshold_spin.setValue(128)
        self.threshold_spin.valueChanged.connect(self._sync_threshold_slider)
        preproc_layout.addWidget(self.threshold_spin, 0, 2)
        
        # Blur
        preproc_layout.addWidget(QLabel("Blur Radius:"), 1, 0)
        self.blur_spin = QDoubleSpinBox()
        self.blur_spin.setRange(0.0, 5.0)
        self.blur_spin.setSingleStep(0.1)
        self.blur_spin.setValue(0.0)
        self.blur_spin.valueChanged.connect(self._on_setting_changed)
        preproc_layout.addWidget(self.blur_spin, 1, 1, 1, 2)
        
        # Invert
        self.invert_check = QCheckBox("Invert Colors")
        self.invert_check.stateChanged.connect(self._on_setting_changed)
        preproc_layout.addWidget(self.invert_check, 2, 0, 1, 3)
        
        # Denoise
        self.denoise_check = QCheckBox("Denoise")
        self.denoise_check.stateChanged.connect(self._on_setting_changed)
        preproc_layout.addWidget(self.denoise_check, 3, 0, 1, 3)
        
        layout.addWidget(preproc_group)
        
        # Tracing Settings
        trace_group = QGroupBox("Tracing (Potrace)")
        trace_layout = QGridLayout(trace_group)
        
        # Speckle filter
        trace_layout.addWidget(QLabel("Suppress Speckles:"), 0, 0)
        self.turdsize_spin = QSpinBox()
        self.turdsize_spin.setRange(0, 100)
        self.turdsize_spin.setValue(2)
        self.turdsize_spin.valueChanged.connect(self._on_setting_changed)
        trace_layout.addWidget(self.turdsize_spin, 0, 1)
        
        # Corner smoothness (alphamax)
        trace_layout.addWidget(QLabel("Corner Smoothness:"), 1, 0)
        self.alphamax_slider = QSlider(Qt.Orientation.Horizontal)
        self.alphamax_slider.setRange(0, 134)
        self.alphamax_slider.setValue(100)
        self.alphamax_slider.valueChanged.connect(self._on_setting_changed)
        trace_layout.addWidget(self.alphamax_slider, 1, 1)
        
        self.alphamax_label = QLabel("1.00")
        trace_layout.addWidget(self.alphamax_label, 1, 2)
        
        # Curve optimization tolerance
        trace_layout.addWidget(QLabel("Curve Tolerance:"), 2, 0)
        self.opttolerance_spin = QDoubleSpinBox()
        self.opttolerance_spin.setRange(0.0, 2.0)
        self.opttolerance_spin.setSingleStep(0.05)
        self.opttolerance_spin.setValue(0.2)
        self.opttolerance_spin.valueChanged.connect(self._on_setting_changed)
        trace_layout.addWidget(self.opttolerance_spin, 2, 1, 1, 2)
        
        # Turn policy
        trace_layout.addWidget(QLabel("Turn Policy:"), 3, 0)
        self.turnpolicy_combo = QComboBox()
        self.turnpolicy_combo.addItems([
            "Minority", "Majority", "Black", "White", "Left", "Right", "Random"
        ])
        self.turnpolicy_combo.currentIndexChanged.connect(self._on_setting_changed)
        trace_layout.addWidget(self.turnpolicy_combo, 3, 1, 1, 2)
        
        # Optimize curves
        self.opticurve_check = QCheckBox("Optimize Curves")
        self.opticurve_check.setChecked(True)
        self.opticurve_check.stateChanged.connect(self._on_setting_changed)
        trace_layout.addWidget(self.opticurve_check, 4, 0, 1, 3)
        
        layout.addWidget(trace_group)
        
        # Output settings
        output_group = QGroupBox("Output")
        output_layout = QGridLayout(output_group)
        
        # Scale
        output_layout.addWidget(QLabel("Scale:"), 0, 0)
        self.scale_spin = QDoubleSpinBox()
        self.scale_spin.setRange(0.1, 10.0)
        self.scale_spin.setSingleStep(0.1)
        self.scale_spin.setValue(1.0)
        self.scale_spin.valueChanged.connect(self._on_setting_changed)
        output_layout.addWidget(self.scale_spin, 0, 1)
        
        # Tight bounds
        self.tight_check = QCheckBox("Tight Bounding Box")
        self.tight_check.setChecked(False)
        self.tight_check.stateChanged.connect(self._on_setting_changed)
        output_layout.addWidget(self.tight_check, 1, 0, 1, 2)

        # Skip duplicates
        self.skip_duplicates_check = QCheckBox("Skip Duplicates")
        self.skip_duplicates_check.setChecked(False)
        self.skip_duplicates_check.setToolTip(
            "Skip Duplicate Files\n\n"
            "When enabled, numbered variants like 'icon-1.png' and 'icon-2.png'\n"
            "will be skipped if the original 'icon.png' exists."
        )
        output_layout.addWidget(self.skip_duplicates_check, 2, 0, 1, 2)

        layout.addWidget(output_group)
        
        # Add stretch to push everything up
        layout.addStretch()
        
        # Connect slider to label update
        self.threshold_slider.valueChanged.connect(
            lambda v: self.threshold_spin.setValue(v)
        )
        self.alphamax_slider.valueChanged.connect(
            lambda v: self.alphamax_label.setText(f"{v/100:.2f}")
        )
    
    def _sync_threshold_slider(self, value):
        """Sync threshold slider with spinbox."""
        self.threshold_slider.blockSignals(True)
        self.threshold_slider.setValue(value)
        self.threshold_slider.blockSignals(False)
        self._on_setting_changed()
    
    def _refresh_profiles(self):
        """Refresh the profile dropdown with available profiles."""
        self.profile_combo.blockSignals(True)
        self.profile_combo.clear()
        
        # Add built-in presets first
        self.profile_combo.addItem("── Built-in Presets ──")
        self.profile_combo.model().item(0).setEnabled(False)
        
        self.profile_combo.addItem("Inkscape Quality (Recommended)")
        self.profile_combo.addItem("High Quality (Smoothest)")
        self.profile_combo.addItem("Sharp Edges")
        
        # Add separator and custom profiles
        saved_profiles = self.profile_manager.list_profiles()
        
        if saved_profiles:
            self.profile_combo.addItem("── Custom Profiles ──")
            separator_index = self.profile_combo.count() - 1
            self.profile_combo.model().item(separator_index).setEnabled(False)
            
            for profile in saved_profiles:
                self.profile_combo.addItem(f"📁 {profile['name']}")
        
        # Add Custom option at the end
        self.profile_combo.addItem("── Current ──")
        self.profile_combo.model().item(self.profile_combo.count() - 1).setEnabled(False)
        self.profile_combo.addItem("Custom (unsaved)")
        
        # Select first usable item
        self.profile_combo.setCurrentIndex(1)
        self.profile_combo.blockSignals(False)
    
    def _on_profile_changed(self, index):
        """Handle profile selection change."""
        text = self.profile_combo.currentText()
        
        if text.startswith("──"):
            return
        
        if text == "Inkscape Quality (Recommended)":
            settings = ConversionSettings.inkscape_quality()
            self.delete_profile_btn.setEnabled(False)
        elif text == "High Quality (Smoothest)":
            settings = ConversionSettings.high_quality()
            self.delete_profile_btn.setEnabled(False)
        elif text == "Sharp Edges":
            settings = ConversionSettings.sharp_edges()
            self.delete_profile_btn.setEnabled(False)
        elif text == "Custom (unsaved)":
            self.delete_profile_btn.setEnabled(False)
            return
        elif text.startswith("📁 "):
            profile_name = text.replace('📁 ', '')
            loaded_settings, msg = self.profile_manager.load_profile(profile_name)
            if loaded_settings:
                settings = loaded_settings
                self.delete_profile_btn.setEnabled(True)
            else:
                QMessageBox.warning(self, "Profile Error", msg)
                return
        else:
            return
        
        self._apply_settings(settings)
    
    def _save_profile(self):
        """Save current settings as a new profile."""
        name, ok = QInputDialog.getText(
            self, "Save Profile", "Enter a name for this profile:", text=""
        )
        
        if not ok or not name.strip():
            return
        
        name = name.strip()
        
        if self.profile_manager.profile_exists(name):
            reply = QMessageBox.question(
                self, "Profile Exists",
                f"A profile named '{name}' already exists.\n\nDo you want to replace it?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
        
        description, ok = QInputDialog.getText(
            self, "Profile Description",
            "Enter an optional description (or leave blank):", text=""
        )
        
        if not ok:
            description = ""
        
        settings = self.get_settings()
        success, msg = self.profile_manager.save_profile(name, settings, description)
        
        if success:
            QMessageBox.information(self, "Profile Saved", msg)
            self._refresh_profiles()
            for i in range(self.profile_combo.count()):
                if self.profile_combo.itemText(i) == f"📁 {name}":
                    self.profile_combo.setCurrentIndex(i)
                    break
        else:
            QMessageBox.warning(self, "Save Failed", msg)
    
    def _delete_profile(self):
        """Delete the currently selected profile."""
        text = self.profile_combo.currentText()
        
        if not text.startswith("📁 "):
            QMessageBox.warning(self, "Cannot Delete", "Built-in presets cannot be deleted.")
            return
        
        profile_name = text.replace('📁 ', '')
        
        reply = QMessageBox.question(
            self, "Delete Profile",
            f"Are you sure you want to delete the profile '{profile_name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            success, msg = self.profile_manager.delete_profile(profile_name)
            if success:
                QMessageBox.information(self, "Profile Deleted", msg)
                self._refresh_profiles()
            else:
                QMessageBox.warning(self, "Delete Failed", msg)
    
    def _apply_settings(self, settings: ConversionSettings):
        """Apply settings to UI controls."""
        # Block signals during update
        for widget in [self.threshold_slider, self.threshold_spin, self.blur_spin,
                       self.invert_check, self.denoise_check, self.turdsize_spin,
                       self.alphamax_slider, self.opttolerance_spin, self.opticurve_check,
                       self.scale_spin, self.tight_check]:
            widget.blockSignals(True)
        
        self.threshold_slider.setValue(settings.threshold)
        self.threshold_spin.setValue(settings.threshold)
        self.blur_spin.setValue(settings.blur_radius)
        self.invert_check.setChecked(settings.invert)
        self.denoise_check.setChecked(settings.denoise)
        self.turdsize_spin.setValue(settings.turdsize)
        self.alphamax_slider.setValue(int(settings.alphamax * 100))
        self.alphamax_label.setText(f"{settings.alphamax:.2f}")
        self.opttolerance_spin.setValue(settings.opttolerance)
        self.opticurve_check.setChecked(settings.opticurve)
        self.scale_spin.setValue(settings.scale)
        self.tight_check.setChecked(settings.tight_bounds)
        
        policy_map = {
            TurnPolicy.MINORITY: 0, TurnPolicy.MAJORITY: 1, TurnPolicy.BLACK: 2,
            TurnPolicy.WHITE: 3, TurnPolicy.LEFT: 4, TurnPolicy.RIGHT: 5, TurnPolicy.RANDOM: 6,
        }
        self.turnpolicy_combo.setCurrentIndex(policy_map.get(settings.turnpolicy, 0))
        
        # Unblock signals
        for widget in [self.threshold_slider, self.threshold_spin, self.blur_spin,
                       self.invert_check, self.denoise_check, self.turdsize_spin,
                       self.alphamax_slider, self.opttolerance_spin, self.opticurve_check,
                       self.scale_spin, self.tight_check]:
            widget.blockSignals(False)
        
        self.settings_changed.emit()
    
    def _on_setting_changed(self):
        """Handle any setting change."""
        self.profile_combo.blockSignals(True)
        for i in range(self.profile_combo.count()):
            if self.profile_combo.itemText(i) == "Custom (unsaved)":
                self.profile_combo.setCurrentIndex(i)
                break
        self.profile_combo.blockSignals(False)
        self.delete_profile_btn.setEnabled(False)
        self.settings_changed.emit()
    
    def get_settings(self) -> ConversionSettings:
        """Get current settings from UI controls."""
        policy_map = {
            0: TurnPolicy.MINORITY, 1: TurnPolicy.MAJORITY, 2: TurnPolicy.BLACK,
            3: TurnPolicy.WHITE, 4: TurnPolicy.LEFT, 5: TurnPolicy.RIGHT, 6: TurnPolicy.RANDOM,
        }
        
        return ConversionSettings(
            threshold=self.threshold_spin.value(),
            invert=self.invert_check.isChecked(),
            blur_radius=self.blur_spin.value(),
            denoise=self.denoise_check.isChecked(),
            turdsize=self.turdsize_spin.value(),
            turnpolicy=policy_map.get(self.turnpolicy_combo.currentIndex(), TurnPolicy.MINORITY),
            alphamax=self.alphamax_slider.value() / 100.0,
            opticurve=self.opticurve_check.isChecked(),
            opttolerance=self.opttolerance_spin.value(),
            scale=self.scale_spin.value(),
            tight_bounds=self.tight_check.isChecked(),
        )

    def get_skip_duplicates(self) -> bool:
        """Get the skip duplicates setting."""
        return self.skip_duplicates_check.isChecked()


class MainWindow(QMainWindow):
    """Main application window with tabbed interface."""
    
    def __init__(self):
        super().__init__()
        
        self.current_file: Optional[Path] = None
        self.file_list: List[Path] = []
        self.converter, self.converter_name = get_converter()
        self.last_output_files: List[Path] = []
        self._skipped_duplicates: List[Path] = []

        self._setup_ui()
        self._setup_menu()
        self._check_converter()
    
    def _setup_ui(self):
        """Setup the main UI."""
        self.setWindowTitle("PNG to SVG Converter & Icon Font Generator")
        self.setMinimumSize(1100, 750)
        self.resize(1300, 850)
        
        # Central widget with tabs
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # Tab widget
        self.tab_widget = QTabWidget()
        self.tab_widget.setStyleSheet("""
            QTabWidget::pane {
                border: none;
            }
            QTabBar::tab {
                padding: 10px 20px;
                font-size: 13px;
                font-weight: bold;
            }
            QTabBar::tab:selected {
                background-color: #4f46e5;
                color: white;
            }
        """)
        
        # PNG to SVG Converter Tab
        converter_widget = self._create_converter_tab()
        self.tab_widget.addTab(converter_widget, "📷 PNG → SVG Converter")
        
        # Font Generator Tab
        from ui.font_generator_panel import FontGeneratorPanel
        self.font_generator = FontGeneratorPanel()
        self.tab_widget.addTab(self.font_generator, "🔤 Icon Font Generator")
        
        main_layout.addWidget(self.tab_widget)
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.status_bar.addPermanentWidget(self.progress_bar)
        
        self._update_status_bar()
        
        # Enable drag and drop
        self.setAcceptDrops(True)
    
    def _create_converter_tab(self) -> QWidget:
        """Create the PNG to SVG converter tab."""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setSpacing(10)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Left panel - File list
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        left_layout.addWidget(QLabel("Input Files:"))
        
        self.file_list_widget = QListWidget()
        self.file_list_widget.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.file_list_widget.itemSelectionChanged.connect(self._on_file_selected)
        left_layout.addWidget(self.file_list_widget)
        
        # File buttons
        file_btn_layout = QHBoxLayout()
        
        self.add_files_btn = QPushButton("Add Files...")
        self.add_files_btn.clicked.connect(self._add_files)
        file_btn_layout.addWidget(self.add_files_btn)
        
        self.add_folder_btn = QPushButton("Add Folder...")
        self.add_folder_btn.clicked.connect(self._add_folder)
        file_btn_layout.addWidget(self.add_folder_btn)
        
        self.clear_btn = QPushButton("Clear")
        self.clear_btn.clicked.connect(self._clear_files)
        file_btn_layout.addWidget(self.clear_btn)
        
        left_layout.addLayout(file_btn_layout)
        
        left_panel.setMaximumWidth(250)
        layout.addWidget(left_panel)
        
        # Center - Preview panels
        center_panel = QWidget()
        center_layout = QVBoxLayout(center_panel)
        center_layout.setContentsMargins(0, 0, 0, 0)
        
        # Preview splitter
        preview_splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Original preview
        original_container = QWidget()
        original_layout = QVBoxLayout(original_container)
        original_layout.setContentsMargins(0, 0, 0, 0)
        original_layout.addWidget(QLabel("Original PNG:"))
        self.original_preview = ImagePreviewWidget("Image")
        original_layout.addWidget(self.original_preview)
        preview_splitter.addWidget(original_container)
        
        # Converted preview
        converted_container = QWidget()
        converted_layout = QVBoxLayout(converted_container)
        converted_layout.setContentsMargins(0, 0, 0, 0)
        converted_layout.addWidget(QLabel("Converted SVG:"))
        self.converted_preview = ImagePreviewWidget("Preview")
        converted_layout.addWidget(self.converted_preview)
        preview_splitter.addWidget(converted_container)
        
        center_layout.addWidget(preview_splitter, 1)
        
        # Buttons row
        btn_row = QHBoxLayout()
        
        self.preview_btn = QPushButton("Update Preview")
        self.preview_btn.clicked.connect(self._update_preview)
        self.preview_btn.setEnabled(False)
        btn_row.addWidget(self.preview_btn)
        
        btn_row.addStretch()
        
        # Output folder
        btn_row.addWidget(QLabel("Output:"))
        self.output_label = QLabel("(Same as input)")
        self.output_label.setStyleSheet("color: #666;")
        btn_row.addWidget(self.output_label)
        
        self.change_output_btn = QPushButton("Change...")
        self.change_output_btn.clicked.connect(self._change_output_dir)
        btn_row.addWidget(self.change_output_btn)
        
        btn_row.addStretch()
        
        self.convert_btn = QPushButton("Convert All")
        self.convert_btn.setMinimumWidth(120)
        self.convert_btn.clicked.connect(self._convert_all)
        self.convert_btn.setEnabled(False)
        self.convert_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-weight: bold;
                padding: 8px 16px;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #45a049; }
            QPushButton:disabled { background-color: #cccccc; }
        """)
        btn_row.addWidget(self.convert_btn)
        
        center_layout.addLayout(btn_row)
        
        # Send to Font Generator button
        self.send_to_font_btn = QPushButton("📤 Send SVGs to Font Generator")
        self.send_to_font_btn.setEnabled(False)
        self.send_to_font_btn.clicked.connect(self._send_to_font_generator)
        self.send_to_font_btn.setStyleSheet("""
            QPushButton {
                background-color: #6366f1;
                color: white;
                font-weight: bold;
                padding: 8px 16px;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #4f46e5; }
            QPushButton:disabled { background-color: #cccccc; color: #888; }
        """)
        center_layout.addWidget(self.send_to_font_btn)
        
        layout.addWidget(center_panel, 1)
        
        # Right panel - Settings
        right_panel = QScrollArea()
        right_panel.setWidgetResizable(True)
        right_panel.setMaximumWidth(320)
        right_panel.setMinimumWidth(280)
        
        self.settings_panel = SettingsPanel()
        self.settings_panel.settings_changed.connect(self._on_settings_changed)
        right_panel.setWidget(self.settings_panel)
        
        layout.addWidget(right_panel)
        
        self.output_dir: Optional[Path] = None
        
        return widget
    
    def _setup_menu(self):
        """Setup the menu bar."""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("&File")
        
        add_action = QAction("&Add Files...", self)
        add_action.setShortcut("Ctrl+O")
        add_action.triggered.connect(self._add_files)
        file_menu.addAction(add_action)
        
        add_folder_action = QAction("Add &Folder...", self)
        add_folder_action.triggered.connect(self._add_folder)
        file_menu.addAction(add_folder_action)
        
        file_menu.addSeparator()
        
        convert_action = QAction("&Convert All", self)
        convert_action.setShortcut("Ctrl+Return")
        convert_action.triggered.connect(self._convert_all)
        file_menu.addAction(convert_action)
        
        file_menu.addSeparator()
        
        quit_action = QAction("&Quit", self)
        quit_action.setShortcut("Ctrl+Q")
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)
        
        # Tools menu
        tools_menu = menubar.addMenu("&Tools")
        
        font_gen_action = QAction("&Font Generator", self)
        font_gen_action.triggered.connect(lambda: self.tab_widget.setCurrentIndex(1))
        tools_menu.addAction(font_gen_action)
        
        # Help menu
        help_menu = menubar.addMenu("&Help")
        
        about_action = QAction("&About", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
    
    def _check_converter(self):
        """Check if converter is available."""
        if not self.converter:
            QMessageBox.warning(
                self, "Converter Not Found",
                "Potrace is not installed.\n\n"
                "Please install Potrace:\n"
                "• Ubuntu/Debian: sudo apt install potrace\n"
                "• macOS: brew install potrace\n"
                "• Windows: Download from potrace.sourceforge.net"
            )
    
    def _update_status_bar(self):
        """Update the status bar."""
        parts = []
        if self.converter:
            parts.append(f"Converter: {self.converter_name}")
        else:
            parts.append("⚠ No converter - Install Potrace")
        
        if is_fonttools_available():
            parts.append("Font Tools: ✓")
        else:
            parts.append("Font Tools: ✗ (pip install fonttools)")
        
        self.status_bar.showMessage(" | ".join(parts))
    
    def _add_files(self):
        """Add files via file dialog."""
        files, _ = QFileDialog.getOpenFileNames(
            self, "Select PNG Files", "",
            "PNG Images (*.png);;All Files (*)"
        )
        for file in files:
            self._add_file(Path(file))
    
    def _add_folder(self):
        """Add all PNG files from a folder."""
        folder = QFileDialog.getExistingDirectory(self, "Select Folder Containing PNG Files")
        if folder:
            for png_file in Path(folder).glob("*.png"):
                self._add_file(png_file)
    
    def _add_file(self, file_path: Path):
        """Add a single file to the list."""
        if file_path not in self.file_list:
            self.file_list.append(file_path)
            item = QListWidgetItem(file_path.name)
            item.setData(Qt.ItemDataRole.UserRole, file_path)
            self.file_list_widget.addItem(item)
            self._update_convert_button()
    
    def _clear_files(self):
        """Clear all files from the list."""
        self.file_list.clear()
        self.file_list_widget.clear()
        self.current_file = None
        self.original_preview.clear_image()
        self.converted_preview.clear_image()
        self._update_convert_button()
    
    def _on_file_selected(self):
        """Handle file selection change."""
        items = self.file_list_widget.selectedItems()
        if items:
            file_path = items[0].data(Qt.ItemDataRole.UserRole)
            self.current_file = file_path
            self._load_preview(file_path)
            self.preview_btn.setEnabled(True)
        else:
            self.current_file = None
            self.original_preview.clear_image()
            self.converted_preview.clear_image()
            self.preview_btn.setEnabled(False)
    
    def _load_preview(self, file_path: Path):
        """Load and display the original image."""
        try:
            pixmap = QPixmap(str(file_path))
            self.original_preview.set_image(pixmap)
            self._update_preview()
        except Exception as e:
            self.original_preview.setText(f"Error:\n{e}")
    
    def _update_preview(self):
        """Update the SVG preview."""
        if not self.current_file or not self.converter:
            return
        
        try:
            with Image.open(self.current_file) as img:
                settings = self.settings_panel.get_settings()
                success, result = self.converter.convert_to_string(img, settings)
                
                if success:
                    self.converted_preview.set_svg(result.encode('utf-8'))
                else:
                    self.converted_preview.setText(f"Error:\n{result}")
        except Exception as e:
            self.converted_preview.setText(f"Error:\n{e}")
    
    def _on_settings_changed(self):
        """Handle settings change."""
        if self.current_file and self.converter:
            if not hasattr(self, '_preview_timer'):
                self._preview_timer = QTimer()
                self._preview_timer.setSingleShot(True)
                self._preview_timer.timeout.connect(self._update_preview)
            self._preview_timer.start(300)
    
    def _update_convert_button(self):
        """Update the convert button state."""
        has_files = len(self.file_list) > 0
        has_converter = self.converter is not None
        self.convert_btn.setEnabled(has_files and has_converter)
    
    def _change_output_dir(self):
        """Change the output directory."""
        folder = QFileDialog.getExistingDirectory(self, "Select Output Folder")
        if folder:
            self.output_dir = Path(folder)
            self.output_label.setText(folder)
            self.output_label.setStyleSheet("color: #333;")
        else:
            self.output_dir = None
            self.output_label.setText("(Same as input)")
            self.output_label.setStyleSheet("color: #666;")
    
    def _convert_all(self):
        """Convert all files in the list."""
        if not self.file_list or not self.converter:
            return

        # Apply duplicate filtering if enabled
        skip_duplicates = self.settings_panel.get_skip_duplicates()
        if skip_duplicates:
            files_to_convert, skipped_files = filter_duplicate_files(self.file_list)
            self._skipped_duplicates = skipped_files
        else:
            files_to_convert = self.file_list.copy()
            self._skipped_duplicates = []

        if not files_to_convert:
            QMessageBox.information(
                self, "No Files to Convert",
                "All files were identified as duplicates and skipped."
            )
            return

        # Show pre-conversion info if duplicates will be skipped
        if self._skipped_duplicates:
            converting = len(files_to_convert)
            skipping = len(self._skipped_duplicates)
            self.status_bar.showMessage(
                f"Converting {converting} files ({skipping} duplicates will be skipped)..."
            )

        if self.output_dir:
            output_dir = self.output_dir
        else:
            output_dir = files_to_convert[0].parent / "svgs"

        output_dir.mkdir(exist_ok=True)

        settings = self.settings_panel.get_settings()

        self.convert_btn.setEnabled(False)
        self.add_files_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setMaximum(len(files_to_convert))
        self.progress_bar.setValue(0)

        self.worker = ConversionWorker(files_to_convert, output_dir, settings)
        self.worker.progress.connect(self._on_conversion_progress)
        self.worker.finished.connect(self._on_conversion_finished)
        self.worker.error.connect(self._on_conversion_error)
        self.worker.start()
    
    def _on_conversion_progress(self, current: int, total: int, filename: str):
        """Handle conversion progress."""
        self.progress_bar.setValue(current)
        self.status_bar.showMessage(f"Converting {current}/{total}: {filename}")
    
    def _on_conversion_finished(self, success: int, failed: int, output_files: list):
        """Handle conversion completion."""
        self.progress_bar.setVisible(False)
        self.convert_btn.setEnabled(True)
        self.add_files_btn.setEnabled(True)

        self.last_output_files = [Path(f) for f in output_files]
        self.send_to_font_btn.setEnabled(len(self.last_output_files) > 0)

        # Build status message with duplicate info
        skipped_count = len(self._skipped_duplicates)
        if skipped_count > 0:
            status_msg = f"Done: {success} succeeded, {failed} failed, {skipped_count} duplicates skipped"
        else:
            status_msg = f"Done: {success} succeeded, {failed} failed"
        self.status_bar.showMessage(status_msg)

        if failed == 0:
            output_dir = self.output_dir or (self.file_list[0].parent / 'svgs')

            # Build completion message
            msg_parts = [f"Successfully converted {success} file(s)."]
            if skipped_count > 0:
                msg_parts.append(f"\n{skipped_count} duplicate(s) were skipped.")
            msg_parts.append(f"\n\nOutput: {output_dir}")
            msg_parts.append("\n\nWould you like to send these SVGs to the Font Generator?")

            reply = QMessageBox.question(
                self, "Conversion Complete",
                "".join(msg_parts),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                self._send_to_font_generator()
        else:
            msg = f"{success} succeeded, {failed} failed."
            if skipped_count > 0:
                msg += f"\n{skipped_count} duplicate(s) were skipped."
            QMessageBox.warning(self, "Conversion Complete", msg)
    
    def _on_conversion_error(self, error: str):
        """Handle conversion error."""
        self.progress_bar.setVisible(False)
        self.convert_btn.setEnabled(True)
        self.add_files_btn.setEnabled(True)
        QMessageBox.critical(self, "Conversion Error", error)
    
    def _send_to_font_generator(self):
        """Send converted SVGs to font generator tab."""
        if self.last_output_files:
            self.font_generator.add_svgs_from_paths(self.last_output_files)
            self.tab_widget.setCurrentIndex(1)
            QMessageBox.information(
                self, "SVGs Imported",
                f"Imported {len(self.last_output_files)} SVG file(s) to Font Generator."
            )
    
    def _show_about(self):
        """Show about dialog."""
        QMessageBox.about(
            self, "About",
            "<h3>PNG to SVG Converter & Icon Font Generator</h3>"
            "<p>Version 2.0.0</p>"
            "<p>A complete solution for converting PNG icons to SVG "
            "and generating icon fonts for web and mobile platforms.</p>"
            "<hr>"
            "<p><b>Features:</b></p>"
            "<ul>"
            "<li>PNG to SVG conversion (Potrace)</li>"
            "<li>Icon font generation (TTF, WOFF, WOFF2)</li>"
            "<li>Flutter, Kotlin, SwiftUI support</li>"
            "<li>Full IcoMoon replacement</li>"
            "</ul>"
        )
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        """Handle drag enter."""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
    
    def dropEvent(self, event: QDropEvent):
        """Handle drop."""
        for url in event.mimeData().urls():
            file_path = Path(url.toLocalFile())
            if file_path.suffix.lower() == '.png':
                self._add_file(file_path)
            elif file_path.is_dir():
                for png_file in file_path.glob("*.png"):
                    self._add_file(png_file)
