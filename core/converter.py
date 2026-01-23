"""
Core PNG to SVG Converter Module for Utanium Icon Helper
=======================================================
Uses Potrace algorithm for high-quality vectorization with smooth Bezier curves.
This is the same algorithm used by Inkscape for bitmap tracing.
"""

import io
import sys
import subprocess
import tempfile
import shutil
from pathlib import Path
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Tuple
import xml.etree.ElementTree as ET

from PIL import Image, ImageFilter, ImageOps, ImageEnhance
import numpy as np


class TurnPolicy(Enum):
    """Potrace turn policy for resolving ambiguous paths."""
    BLACK = "black"
    WHITE = "white"
    LEFT = "left"
    RIGHT = "right"
    MINORITY = "minority"
    MAJORITY = "majority"
    RANDOM = "random"


class OutputMode(Enum):
    """SVG output modes."""
    FILL = "fill"
    STROKE = "stroke"


@dataclass
class ConversionSettings:
    """Settings for PNG to SVG conversion."""
    # Preprocessing
    threshold: int = 128
    invert: bool = False
    blur_radius: float = 0.0
    denoise: bool = False
    
    # Potrace parameters
    turdsize: int = 2
    turnpolicy: TurnPolicy = TurnPolicy.MINORITY
    alphamax: float = 1.0
    opticurve: bool = True
    opttolerance: float = 0.2
    
    # Output
    output_mode: OutputMode = OutputMode.FILL
    stroke_width: float = 1.0
    scale: float = 1.0
    flat: bool = False
    
    # SVG options
    tight_bounds: bool = False
    preserve_aspect: bool = True
    unit: str = "px"
    
    @classmethod
    def inkscape_quality(cls) -> 'ConversionSettings':
        """Return settings that match Inkscape's default trace quality."""
        return cls(
            threshold=128,
            turdsize=2,
            alphamax=1.0,
            opticurve=True,
            opttolerance=0.2,
            turnpolicy=TurnPolicy.MINORITY,
        )
    
    @classmethod
    def high_quality(cls) -> 'ConversionSettings':
        """Return settings for maximum quality output."""
        return cls(
            threshold=128,
            turdsize=1,
            alphamax=1.334,
            opticurve=True,
            opttolerance=0.1,
            turnpolicy=TurnPolicy.MINORITY,
        )
    
    @classmethod
    def sharp_edges(cls) -> 'ConversionSettings':
        """Return settings for sharp, angular output."""
        return cls(
            threshold=128,
            turdsize=2,
            alphamax=0.0,
            opticurve=True,
            opttolerance=0.2,
            turnpolicy=TurnPolicy.MINORITY,
        )


class PNGtoSVGConverter:
    """
    High-quality PNG to SVG converter using Potrace.
    """
    
    def __init__(self):
        self.bin_dir = self._get_bin_directory()
        self.potrace_path = self._find_potrace()
        self.mkbitmap_path = self._find_mkbitmap()
    
    def _get_bin_directory(self) -> Path:
        """Get the bin directory path relative to the project."""
        possible_paths = [
            Path(__file__).parent.parent / "bin",
            Path.cwd() / "bin",
            Path(sys.argv[0]).parent / "bin" if sys.argv[0] else Path.cwd() / "bin",
        ]
        
        for path in possible_paths:
            if path.exists() and path.is_dir():
                return path.resolve()
        
        return possible_paths[0].resolve()
    
    def _get_platform_suffix(self) -> str:
        """Get the platform-specific suffix for binaries."""
        import platform
        system = platform.system().lower()
        
        if system == "windows":
            return ".exe"
        elif system == "darwin":
            return "_mac"
        else:
            return "_linux"
    
    def _find_potrace(self) -> Optional[str]:
        """Find potrace executable."""
        import platform
        system = platform.system().lower()
        
        if system == "windows":
            local_name = "potrace.exe"
        elif system == "darwin":
            local_name = "potrace_mac"
        else:
            local_name = "potrace_linux"
        
        local_path = self.bin_dir / local_name
        if local_path.exists():
            if system != "windows":
                try:
                    local_path.chmod(local_path.stat().st_mode | 0o111)
                except Exception:
                    pass
            return str(local_path)
        
        potrace = shutil.which("potrace")
        if potrace:
            return potrace
        
        common_paths = [
            "/usr/bin/potrace",
            "/usr/local/bin/potrace",
            "/opt/homebrew/bin/potrace",
            r"C:\Program Files\potrace\potrace.exe",
        ]
        
        for path in common_paths:
            if Path(path).exists():
                return path
        
        return None
    
    def _find_mkbitmap(self) -> Optional[str]:
        """Find mkbitmap executable."""
        import platform
        system = platform.system().lower()
        
        if system == "windows":
            local_name = "mkbitmap.exe"
        elif system == "darwin":
            local_name = "mkbitmap_mac"
        else:
            local_name = "mkbitmap_linux"
        
        local_path = self.bin_dir / local_name
        if local_path.exists():
            if system != "windows":
                try:
                    local_path.chmod(local_path.stat().st_mode | 0o111)
                except Exception:
                    pass
            return str(local_path)
        
        mkbitmap = shutil.which("mkbitmap")
        if mkbitmap:
            return mkbitmap
        
        return None
    
    def get_binary_info(self) -> dict:
        """Get information about the binaries being used."""
        return {
            "bin_directory": str(self.bin_dir),
            "potrace_path": self.potrace_path,
            "mkbitmap_path": self.mkbitmap_path,
            "potrace_available": self.potrace_path is not None,
            "mkbitmap_available": self.mkbitmap_path is not None,
        }
    
    def is_available(self) -> bool:
        """Check if potrace is available."""
        return self.potrace_path is not None
    
    def preprocess_image(
        self,
        image: Image.Image,
        settings: ConversionSettings
    ) -> Image.Image:
        """Preprocess image for optimal vectorization."""
        if image.mode != 'RGBA':
            image = image.convert('RGBA')
        
        r, g, b, alpha = image.split()
        
        if settings.blur_radius > 0:
            alpha = alpha.filter(
                ImageFilter.GaussianBlur(radius=settings.blur_radius)
            )
        
        if settings.denoise:
            alpha = alpha.filter(ImageFilter.MedianFilter(size=3))
        
        arr = np.array(alpha)
        alpha_threshold = settings.threshold
        binary_arr = np.where(arr >= alpha_threshold, 0, 255).astype(np.uint8)
        
        if settings.invert:
            binary_arr = 255 - binary_arr
        
        binary = Image.fromarray(binary_arr, mode='L')
        bitmap = binary.convert('1')
        
        return bitmap
    
    def convert(
        self,
        input_path: Path,
        output_path: Path,
        settings: Optional[ConversionSettings] = None
    ) -> Tuple[bool, str]:
        """Convert PNG to SVG using Potrace."""
        if not self.is_available():
            return False, "Potrace is not installed. Please install it first."
        
        if settings is None:
            settings = ConversionSettings.inkscape_quality()
        
        try:
            with Image.open(input_path) as img:
                original_size = img.size
                bitmap = self.preprocess_image(img, settings)
            
            with tempfile.NamedTemporaryFile(suffix='.pbm', delete=False) as tmp:
                tmp_path = tmp.name
                bitmap.save(tmp_path, format='PPM')
            
            try:
                cmd = [
                    self.potrace_path,
                    tmp_path,
                    '--svg',
                    f'--output={str(output_path)}',
                    f'--turdsize={settings.turdsize}',
                    f'--turnpolicy={settings.turnpolicy.value}',
                    f'--alphamax={settings.alphamax}',
                    f'--opttolerance={settings.opttolerance}',
                ]
                
                if not settings.opticurve:
                    cmd.append('--longcurve')
                
                if settings.flat:
                    cmd.append('--flat')
                
                if settings.tight_bounds:
                    cmd.append('--tight')
                
                width, height = original_size
                if settings.scale != 1.0:
                    scaled_width = width * settings.scale
                    scaled_height = height * settings.scale
                    cmd.extend(['--width', f'{scaled_width}pt'])
                    cmd.extend(['--height', f'{scaled_height}pt'])
                
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                
                if result.returncode != 0:
                    error_msg = result.stderr.strip() if result.stderr else "Unknown error"
                    cmd_str = ' '.join(cmd)
                    return False, f"Potrace error: {error_msg}\nCommand: {cmd_str}"
                
                self._postprocess_svg(output_path, settings)
                
                return True, "Conversion successful"
                
            finally:
                Path(tmp_path).unlink(missing_ok=True)
                
        except Exception as e:
            return False, f"Conversion error: {str(e)}"
    
    def convert_to_string(
        self,
        image: Image.Image,
        settings: Optional[ConversionSettings] = None
    ) -> Tuple[bool, str]:
        """Convert PIL Image to SVG string."""
        if not self.is_available():
            return False, "Potrace is not installed."
        
        if settings is None:
            settings = ConversionSettings.inkscape_quality()
        
        try:
            original_size = image.size
            bitmap = self.preprocess_image(image, settings)
            
            with tempfile.NamedTemporaryFile(suffix='.pbm', delete=False) as tmp_in:
                tmp_in_path = tmp_in.name
                bitmap.save(tmp_in_path, format='PPM')
            
            with tempfile.NamedTemporaryFile(suffix='.svg', delete=False) as tmp_out:
                tmp_out_path = tmp_out.name
            
            try:
                cmd = [
                    self.potrace_path,
                    tmp_in_path,
                    '--svg',
                    f'--output={tmp_out_path}',
                    f'--turdsize={settings.turdsize}',
                    f'--turnpolicy={settings.turnpolicy.value}',
                    f'--alphamax={settings.alphamax}',
                    f'--opttolerance={settings.opttolerance}',
                ]
                
                if not settings.opticurve:
                    cmd.append('--longcurve')
                
                if settings.tight_bounds:
                    cmd.append('--tight')
                
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
                
                if result.returncode != 0:
                    return False, f"Potrace error: {result.stderr}"
                
                with open(tmp_out_path, 'r', encoding='utf-8') as f:
                    svg_content = f.read()
                
                return True, svg_content
                
            finally:
                Path(tmp_in_path).unlink(missing_ok=True)
                Path(tmp_out_path).unlink(missing_ok=True)
                
        except Exception as e:
            return False, str(e)
    
    def _postprocess_svg(self, svg_path: Path, settings: ConversionSettings):
        """Post-process SVG for better compatibility."""
        try:
            ET.register_namespace('', 'http://www.w3.org/2000/svg')
            tree = ET.parse(svg_path)
            root = tree.getroot()
            
            for path in root.iter('{http://www.w3.org/2000/svg}path'):
                path.set('fill', '#000000')
                if settings.output_mode == OutputMode.FILL:
                    if 'stroke' in path.attrib:
                        del path.attrib['stroke']
            
            tree.write(svg_path, encoding='utf-8', xml_declaration=True)
            
        except Exception:
            pass


class FallbackConverter:
    """Fallback converter using pure Python when Potrace is not available."""
    
    def __init__(self):
        self._check_dependencies()
    
    def _check_dependencies(self):
        """Check if required dependencies are available."""
        self.has_skimage = False
        self.has_scipy = False
        
        try:
            import skimage
            self.has_skimage = True
        except ImportError:
            pass
        
        try:
            import scipy
            self.has_scipy = True
        except ImportError:
            pass
    
    def is_available(self) -> bool:
        """Check if fallback converter can be used."""
        return self.has_skimage and self.has_scipy
    
    def convert(
        self,
        input_path: Path,
        output_path: Path,
        settings: Optional[ConversionSettings] = None
    ) -> Tuple[bool, str]:
        """Convert using pure Python fallback method."""
        if not self.is_available():
            return False, "scikit-image and scipy are required for fallback conversion"
        
        try:
            from skimage import measure
            from scipy.interpolate import splprep, splev
            
            if settings is None:
                settings = ConversionSettings()
            
            img = Image.open(input_path)
            if img.mode != 'L':
                if img.mode == 'RGBA':
                    background = Image.new('RGBA', img.size, (255, 255, 255, 255))
                    img = Image.alpha_composite(background, img)
                img = img.convert('L')
            
            arr = np.array(img)
            binary = arr < settings.threshold
            
            if settings.invert:
                binary = ~binary
            
            contours = measure.find_contours(binary.astype(float), 0.5)
            
            height, width = binary.shape
            svg_parts = [
                f'<?xml version="1.0" encoding="UTF-8"?>',
                f'<svg xmlns="http://www.w3.org/2000/svg" '
                f'width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
            ]
            
            for contour in contours:
                if len(contour) < 4:
                    continue
                
                try:
                    contour = np.vstack([contour, contour[0]])
                    tck, u = splprep([contour[:, 1], contour[:, 0]], s=len(contour)/10, per=True)
                    u_new = np.linspace(0, 1, max(100, len(contour) * 2))
                    x_new, y_new = splev(u_new, tck)
                    
                    path_data = f'M {x_new[0]:.2f} {y_new[0]:.2f}'
                    for x, y in zip(x_new[1:], y_new[1:]):
                        path_data += f' L {x:.2f} {y:.2f}'
                    path_data += ' Z'
                    
                    svg_parts.append(f'<path d="{path_data}" fill="#000000"/>')
                    
                except Exception:
                    points = ' '.join(f'{p[1]:.2f},{p[0]:.2f}' for p in contour)
                    svg_parts.append(f'<polygon points="{points}" fill="#000000"/>')
            
            svg_parts.append('</svg>')
            
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(svg_parts))
            
            return True, "Conversion successful (fallback method)"
            
        except Exception as e:
            return False, f"Fallback conversion error: {str(e)}"


def get_converter() -> Tuple[object, str]:
    """Get the best available converter."""
    potrace = PNGtoSVGConverter()
    if potrace.is_available():
        return potrace, "Potrace"
    
    fallback = FallbackConverter()
    if fallback.is_available():
        return fallback, "Fallback (scikit-image)"
    
    return None, "None available"
