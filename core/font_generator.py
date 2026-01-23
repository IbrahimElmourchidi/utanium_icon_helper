"""
Icon Font Generator Module for Utanium Icon Helper
=================================================
Generates icon fonts from SVG files with support for multiple output formats.
Complete IcoMoon replacement with Flutter, Kotlin, and SwiftUI support.
"""

import os
import re
import json
import struct
import hashlib
import zipfile
import tempfile
from pathlib import Path
from datetime import datetime
from xml.etree import ElementTree as ET
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Tuple, Any
import math

# Font generation imports
try:
    from fontTools.fontBuilder import FontBuilder
    from fontTools.ttLib import TTFont
    from fontTools.pens.t2CharStringPen import T2CharStringPen
    from fontTools.svgLib.path import SVGPath
    from fontTools.pens.recordingPen import RecordingPen
    from fontTools.pens.svgPathPen import SVGPathPen
    HAS_FONTTOOLS = True
except ImportError:
    HAS_FONTTOOLS = False

try:
    import brotli
    HAS_BROTLI = True
except ImportError:
    HAS_BROTLI = False


@dataclass
class FontSettings:
    """Configuration for font generation - matches all IcoMoon options."""
    # Basic settings
    font_name: str = "iconfont"
    class_prefix: str = "icon-"
    class_suffix: str = ""
    version: str = "1.0.0"
    start_codepoint: int = 0xE900
    
    # Browser support
    support_ie8: bool = False
    support_ie6: bool = False
    
    # Output options
    include_metadata: bool = True
    embed_font: bool = False
    generate_sass: bool = True
    generate_less: bool = True
    generate_stylus: bool = False
    generate_dart: bool = True
    generate_kotlin: bool = True
    generate_swiftui: bool = True
    add_empty_glyph: bool = False
    
    # CSS Selector type: 'i', 'attribute', 'class'
    css_selector: str = "attribute"
    
    # Font Metrics (IcoMoon-compatible defaults)
    em_square: int = 1024
    baseline_height: float = 6.25  # Results in ascent=960, descent=64
    whitespace_width: int = 50
    descent: int = 64  # IcoMoon uses 64
    ascent: int = 960  # IcoMoon uses 960
    
    # Metadata
    font_author: str = ""
    font_license: str = ""
    font_description: str = ""
    
    # Output formats
    generate_ttf: bool = True
    generate_woff: bool = True
    generate_woff2: bool = True
    generate_eot: bool = True
    generate_svg_font: bool = True
    
    # Normalize icons to fill em square
    normalize: bool = True
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'FontSettings':
        """Create FontSettings from dictionary."""
        # Filter out unknown keys
        valid_keys = {f.name for f in cls.__dataclass_fields__.values()}
        filtered_data = {k: v for k, v in data.items() if k in valid_keys}
        return cls(**filtered_data)
    
    @classmethod
    def from_json(cls, path: str) -> 'FontSettings':
        """Load FontSettings from JSON file."""
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return cls.from_dict(data)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)
    
    def to_json(self, path: str):
        """Save FontSettings to JSON file."""
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, indent=2)


@dataclass
class IconGlyph:
    """Represents a single icon glyph."""
    name: str
    svg_content: str
    svg_path: Optional[Path] = None
    paths: List[str] = field(default_factory=list)
    viewbox: Tuple[float, float, float, float] = (0, 0, 1024, 1024)
    width: float = 1024
    height: float = 1024
    codepoint: int = 0
    
    @property
    def unicode_char(self) -> str:
        return chr(self.codepoint)
    
    @property
    def codepoint_hex(self) -> str:
        return format(self.codepoint, 'x')
    
    @property
    def safe_name(self) -> str:
        """Get a safe name for use in code."""
        return re.sub(r'[^a-zA-Z0-9_]', '_', self.name)


class SVGParser:
    """Parse SVG files and extract path data."""
    
    @staticmethod
    def parse_file(filepath: Path) -> IconGlyph:
        """Parse an SVG file and return an IconGlyph."""
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        name = filepath.stem
        name = re.sub(r'[^a-zA-Z0-9_-]', '-', name).lower()
        name = re.sub(r'-+', '-', name).strip('-')
        
        glyph = SVGParser.parse_content(content, name)
        glyph.svg_path = filepath
        return glyph
    
    @staticmethod
    def parse_content(svg_content: str, name: str) -> IconGlyph:
        """Parse SVG content and extract paths."""
        # Remove namespaces for easier parsing
        svg_clean = re.sub(r'xmlns[^"]*"[^"]*"', '', svg_content)
        svg_clean = re.sub(r'<\?xml[^>]*\?>', '', svg_clean)
        
        try:
            root = ET.fromstring(svg_clean)
        except ET.ParseError as e:
            print(f"Warning: Could not parse SVG for {name}: {e}")
            return IconGlyph(name=name, svg_content=svg_content)
        
        # Get viewBox
        viewbox_str = root.get('viewBox', '')
        if viewbox_str:
            try:
                parts = viewbox_str.replace(',', ' ').split()
                viewbox = tuple(float(x) for x in parts[:4])
            except (ValueError, IndexError):
                viewbox = (0, 0, 1024, 1024)
        else:
            # Try to get width/height
            width = SVGParser._parse_dimension(root.get('width', '1024'))
            height = SVGParser._parse_dimension(root.get('height', '1024'))
            viewbox = (0, 0, width, height)
        
        # Extract all paths
        paths = SVGParser._extract_paths(root)
        
        return IconGlyph(
            name=name,
            svg_content=svg_content,
            paths=paths,
            viewbox=viewbox,
            width=viewbox[2] - viewbox[0],
            height=viewbox[3] - viewbox[1]
        )
    
    @staticmethod
    def _parse_dimension(value: str) -> float:
        """Parse a dimension value, removing units."""
        if not value:
            return 1024
        # Remove units
        value = re.sub(r'[a-zA-Z%]+', '', value).strip()
        try:
            return float(value) if value else 1024
        except ValueError:
            return 1024
    
    @staticmethod
    def _extract_paths(element, transform: str = '') -> List[str]:
        """Recursively extract path data from SVG elements."""
        paths = []
        
        tag = element.tag.split('}')[-1]  # Remove namespace
        
        if tag == 'path':
            d = element.get('d', '')
            if d:
                paths.append(d)
        
        elif tag == 'circle':
            cx = float(element.get('cx', 0))
            cy = float(element.get('cy', 0))
            r = float(element.get('r', 0))
            if r > 0:
                # Convert circle to path
                d = f"M{cx-r},{cy}a{r},{r} 0 1,0 {r*2},0a{r},{r} 0 1,0 -{r*2},0"
                paths.append(d)
        
        elif tag == 'ellipse':
            cx = float(element.get('cx', 0))
            cy = float(element.get('cy', 0))
            rx = float(element.get('rx', 0))
            ry = float(element.get('ry', 0))
            if rx > 0 and ry > 0:
                d = f"M{cx-rx},{cy}a{rx},{ry} 0 1,0 {rx*2},0a{rx},{ry} 0 1,0 -{rx*2},0"
                paths.append(d)
        
        elif tag == 'rect':
            x = float(element.get('x', 0))
            y = float(element.get('y', 0))
            w = float(element.get('width', 0))
            h = float(element.get('height', 0))
            rx = float(element.get('rx', 0))
            ry = float(element.get('ry', rx))
            
            if w > 0 and h > 0:
                if rx > 0 or ry > 0:
                    # Rounded rectangle
                    d = (f"M{x+rx},{y}"
                         f"h{w-2*rx}"
                         f"a{rx},{ry} 0 0 1 {rx},{ry}"
                         f"v{h-2*ry}"
                         f"a{rx},{ry} 0 0 1 -{rx},{ry}"
                         f"h-{w-2*rx}"
                         f"a{rx},{ry} 0 0 1 -{rx},-{ry}"
                         f"v-{h-2*ry}"
                         f"a{rx},{ry} 0 0 1 {rx},-{ry}z")
                else:
                    d = f"M{x},{y}h{w}v{h}h-{w}z"
                paths.append(d)
        
        elif tag == 'polygon':
            points = element.get('points', '')
            if points:
                coords = points.strip().replace(',', ' ').split()
                if len(coords) >= 4:
                    d = f"M{coords[0]},{coords[1]}"
                    for i in range(2, len(coords), 2):
                        if i + 1 < len(coords):
                            d += f"L{coords[i]},{coords[i+1]}"
                    d += "Z"
                    paths.append(d)
        
        elif tag == 'polyline':
            points = element.get('points', '')
            if points:
                coords = points.strip().replace(',', ' ').split()
                if len(coords) >= 4:
                    d = f"M{coords[0]},{coords[1]}"
                    for i in range(2, len(coords), 2):
                        if i + 1 < len(coords):
                            d += f"L{coords[i]},{coords[i+1]}"
                    paths.append(d)
        
        elif tag == 'line':
            x1 = float(element.get('x1', 0))
            y1 = float(element.get('y1', 0))
            x2 = float(element.get('x2', 0))
            y2 = float(element.get('y2', 0))
            d = f"M{x1},{y1}L{x2},{y2}"
            paths.append(d)
        
        # Recursively process children
        for child in element:
            paths.extend(SVGParser._extract_paths(child, transform))
        
        return paths


class FontGenerator:
    """
    Generates icon fonts from SVG files.
    
    Supports:
    - TTF, WOFF, WOFF2, EOT, SVG font formats
    - CSS, SCSS, LESS, Stylus stylesheets
    - Dart (Flutter), Kotlin (Android), SwiftUI (iOS) code generation
    """
    
    def __init__(self, settings: Optional[FontSettings] = None):
        self.settings = settings or FontSettings()
        self.icons: List[IconGlyph] = []
    
    def add_svg_file(self, filepath: Path) -> IconGlyph:
        """Add an SVG file to the font."""
        glyph = SVGParser.parse_file(filepath)
        glyph.codepoint = self.settings.start_codepoint + len(self.icons)
        self.icons.append(glyph)
        return glyph
    
    def add_svg_content(self, content: str, name: str) -> IconGlyph:
        """Add SVG content directly."""
        glyph = SVGParser.parse_content(content, name)
        glyph.codepoint = self.settings.start_codepoint + len(self.icons)
        self.icons.append(glyph)
        return glyph
    
    def add_svg_folder(self, folder: Path) -> List[IconGlyph]:
        """Add all SVG files from a folder."""
        added = []
        svg_files = sorted(folder.glob("*.svg"))
        for svg_file in svg_files:
            glyph = self.add_svg_file(svg_file)
            added.append(glyph)
        return added
    
    def clear_icons(self):
        """Clear all icons."""
        self.icons.clear()
    
    def generate(self, output_dir: Path) -> Dict[str, Path]:
        """
        Generate all font files and code.
        
        Returns dict mapping file type to output path.
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        outputs = {}
        s = self.settings
        
        # Generate font files
        if HAS_FONTTOOLS:
            if s.generate_ttf:
                ttf_path = output_dir / f"{s.font_name}.ttf"
                self._generate_ttf(ttf_path)
                outputs['ttf'] = ttf_path
                
                if s.generate_woff:
                    woff_path = output_dir / f"{s.font_name}.woff"
                    self._convert_to_woff(ttf_path, woff_path)
                    outputs['woff'] = woff_path
                
                if s.generate_woff2 and HAS_BROTLI:
                    woff2_path = output_dir / f"{s.font_name}.woff2"
                    self._convert_to_woff2(ttf_path, woff2_path)
                    outputs['woff2'] = woff2_path
                
                if s.generate_eot:
                    eot_path = output_dir / f"{s.font_name}.eot"
                    self._convert_to_eot(ttf_path, eot_path)
                    outputs['eot'] = eot_path
        
        if s.generate_svg_font:
            svg_font_path = output_dir / f"{s.font_name}.svg"
            self._generate_svg_font(svg_font_path)
            outputs['svg_font'] = svg_font_path
        
        # Generate CSS
        css_path = output_dir / f"{s.font_name}.css"
        self._generate_css(css_path)
        outputs['css'] = css_path
        
        # Generate preprocessor files
        if s.generate_sass:
            scss_path = output_dir / f"_{s.font_name}.scss"
            self._generate_scss(scss_path)
            outputs['scss'] = scss_path
        
        if s.generate_less:
            less_path = output_dir / f"{s.font_name}.less"
            self._generate_less(less_path)
            outputs['less'] = less_path
        
        if s.generate_stylus:
            styl_path = output_dir / f"{s.font_name}.styl"
            self._generate_stylus(styl_path)
            outputs['stylus'] = styl_path
        
        # Generate mobile platform code
        if s.generate_dart:
            dart_path = output_dir / f"{s.font_name}.dart"
            self._generate_dart(dart_path)
            outputs['dart'] = dart_path
        
        if s.generate_kotlin:
            class_name = self._to_class_name(s.font_name)
            kotlin_path = output_dir / f"{class_name}.kt"
            self._generate_kotlin(kotlin_path)
            outputs['kotlin'] = kotlin_path
        
        if s.generate_swiftui:
            class_name = self._to_class_name(s.font_name)
            swift_path = output_dir / f"{class_name}.swift"
            self._generate_swiftui(swift_path)
            outputs['swift'] = swift_path
        
        # Generate demo HTML
        html_path = output_dir / "demo.html"
        self._generate_html(html_path)
        outputs['html'] = html_path
        
        # Generate JSON metadata
        json_path = output_dir / f"{s.font_name}.json"
        self._generate_json(json_path)
        outputs['json'] = json_path
        
        # Generate README
        readme_path = output_dir / "README.md"
        self._generate_readme(readme_path, outputs)
        outputs['readme'] = readme_path
        
        return outputs
    
    def generate_zip(self, output_path: Path) -> Path:
        """Generate all files and package into a ZIP."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            outputs = self.generate(tmp_path)
            
            with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                for file_type, file_path in outputs.items():
                    if file_path.exists():
                        zf.write(file_path, file_path.name)
        
        return output_path
    
    def _to_class_name(self, name: str) -> str:
        """Convert font name to a valid class name."""
        # Remove non-alphanumeric, capitalize words
        words = re.sub(r'[^a-zA-Z0-9]+', ' ', name).split()
        return ''.join(word.capitalize() for word in words)
    
    def _generate_ttf(self, output_path: Path):
        """Generate TTF font file using fontTools."""
        if not HAS_FONTTOOLS:
            raise RuntimeError("fontTools is required for TTF generation")

        from fontTools.pens.ttGlyphPen import TTGlyphPen
        from fontTools.pens.transformPen import TransformPen
        from fontTools.pens.cu2quPen import Cu2QuPen
        from fontTools.svgLib.path import SVGPath

        s = self.settings

        # Create font builder
        fb = FontBuilder(s.em_square, isTTF=True)

        # Glyph order MUST start with .notdef
        glyph_names = ['.notdef'] + [icon.name for icon in self.icons]
        fb.setupGlyphOrder(glyph_names)

        # Setup character mapping - map each icon's codepoint to its glyph name
        cmap = {}
        for icon in self.icons:
            cmap[icon.codepoint] = icon.name
        fb.setupCharacterMap(cmap)

        # Setup glyf table - this creates the glyf table in the font
        glyf_dict = {}

        # Create .notdef glyph (simple rectangle)
        notdef_pen = TTGlyphPen(None)
        notdef_pen.moveTo((100, 0))
        notdef_pen.lineTo((100, s.em_square - 100))
        notdef_pen.lineTo((s.em_square - 100, s.em_square - 100))
        notdef_pen.lineTo((s.em_square - 100, 0))
        notdef_pen.closePath()
        glyf_dict['.notdef'] = notdef_pen.glyph()

        # Create icon glyphs with improved transformation
        for icon in self.icons:
            if not icon.paths:
                # Create empty glyph if no paths
                empty_pen = TTGlyphPen(None)
                glyf_dict[icon.name] = empty_pen.glyph()
                continue

            # Parse SVG content to get viewbox metrics
            try:
                # Create a temporary SVG file to work with
                import tempfile
                import xml.etree.ElementTree as ET

                # Parse the SVG content to get viewbox or dimensions
                svg_content = icon.svg_content
                # Remove namespaces for easier parsing
                svg_clean = re.sub(r'xmlns[^"]*"[^"]*"', '', svg_content)
                svg_clean = re.sub(r'<\?xml[^>]*\?>', '', svg_clean)

                root = ET.fromstring(svg_clean)
                viewbox_str = root.get('viewBox', '')

                if viewbox_str:
                    parts = viewbox_str.replace(',', ' ').split()
                    if len(parts) >= 4:
                        x, y, w, h = map(float, parts[:4])
                    else:
                        x, y, w, h = 0, 0, s.em_square, s.em_square
                else:
                    # Try to get width/height
                    width_attr = root.get('width', str(s.em_square))
                    height_attr = root.get('height', str(s.em_square))

                    # Remove units like 'px', 'em', etc.
                    width = float(re.sub(r'[^\d.-]+', '', width_attr)) if re.search(r'\d', width_attr) else s.em_square
                    height = float(re.sub(r'[^\d.-]+', '', height_attr)) if re.search(r'\d', height_attr) else s.em_square

                    x, y, w, h = 0, 0, width, height
            except:
                # Default values if parsing fails
                x, y, w, h = 0, 0, s.em_square, s.em_square

            # Calculate transformation parameters
            # Use 40% padding to significantly reduce icon size and match typical icon font behavior
            padding = s.em_square * 0.4
            target_size = s.em_square - (padding * 2)

            # Scale to fit whichever dimension is larger
            scale = min(target_size / w, target_size / h) if w > 0 and h > 0 else 1.0

            # Further reduce scale to prevent oversized icons (typical icon fonts use ~50-60% of em-square)
            scale *= 0.5  # Reduce by 50% to make icons more appropriately sized like standard icon fonts

            # Calculate centering
            scaled_w = w * scale
            scaled_h = h * scale

            x_offset = (s.em_square - scaled_w) / 2 - (x * scale)

            # Flip vertically for font coordinate system (SVG y-down vs Font y-up)
            y_scale = -scale
            # Center vertically in the em square
            y_offset = (s.em_square / 2) + (scaled_h / 2) + (y * scale)

            transform = (scale, 0, 0, y_scale, x_offset, y_offset)

            # Create pens for drawing the glyph
            tt_pen = TTGlyphPen(None)
            # Use Cu2QuPen to convert cubic curves to quadratic (TrueType requirement)
            cu2qu_pen = Cu2QuPen(tt_pen, max_err=1.0, reverse_direction=True)
            transform_pen = TransformPen(cu2qu_pen, transform)

            # Combine all paths in the icon
            combined_path_data = ' '.join(icon.paths)

            # Create a temporary SVG file with the combined path to process
            with tempfile.NamedTemporaryFile(mode='w', suffix='.svg', delete=False) as temp_svg:
                temp_svg_path = temp_svg.name
                # Create a minimal SVG with the path data
                temp_svg.write(f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">
<path d="{combined_path_data}"/>
</svg>''')

            try:
                # Draw the SVG path using the transformation
                svg_path = SVGPath(temp_svg_path)
                svg_path.draw(transform_pen)
                glyf_dict[icon.name] = tt_pen.glyph()
            except Exception as e:
                print(f"Failed to process glyph {icon.name}: {e}")
                # Create an empty glyph as fallback
                empty_pen = TTGlyphPen(None)
                glyf_dict[icon.name] = empty_pen.glyph()
            finally:
                # Clean up temporary file
                import os
                os.unlink(temp_svg_path)

        # Setup glyf table
        fb.setupGlyf(glyf_dict)

        # Setup horizontal metrics
        metrics = {'.notdef': (s.em_square, 0)}
        for icon in self.icons:
            metrics[icon.name] = (s.em_square, 0)
        fb.setupHorizontalMetrics(metrics)

        # Setup head table
        fb.setupHead(unitsPerEm=s.em_square)

        # Setup horizontal header with IcoMoon-compatible metrics
        # ascent=960, descent=-64 for em_square=1024
        ascent = s.ascent
        descent = s.descent
        fb.setupHorizontalHeader(ascent=ascent, descent=-descent)

        # Setup maxp
        fb.setupMaxp()

        # Setup OS/2 with proper bounds
        fb.setupOS2(
            sTypoAscender=ascent,
            sTypoDescender=-descent,
            sTypoLineGap=0,
            usWinAscent=ascent,
            usWinDescent=descent,
            sxHeight=int(s.em_square * 0.5),
            sCapHeight=int(s.em_square * 0.7),
        )

        # Setup post table
        fb.setupPost()

        # Setup name table
        name_strings = {
            'familyName': s.font_name,
            'styleName': 'Regular',
        }
        if s.font_author:
            name_strings['copyright'] = f"Copyright {s.font_author}"
        if s.font_description:
            name_strings['description'] = s.font_description
        if s.version:
            name_strings['version'] = f"Version {s.version}"

        fb.setupNameTable(name_strings)

        # Save
        fb.save(str(output_path))
    
    def _draw_icon_glyph(self, fb, glyf_table, icon: IconGlyph):
        """Draw an icon glyph from its SVG paths.
        
        IcoMoon-compatible coordinate transformation:
        - Uses ascent=960, descent=-64 (total=1024=em_square)
        - Icons fill the em square with Y from descent to ascent
        - Y transformation: font_y = ascent - (svg_y * scale)
        - X centered horizontally
        """
        from fontTools.pens.ttGlyphPen import TTGlyphPen
        
        s = self.settings
        pen = TTGlyphPen(None)
        
        # Font metrics (IcoMoon-compatible)
        ascent = s.ascent  # Default 960
        
        if not icon.paths:
            # Empty glyph - create a minimal glyph at origin
            pen.moveTo((0, 0))
            pen.lineTo((0, 100))
            pen.lineTo((100, 100))
            pen.lineTo((100, 0))
            pen.closePath()
            glyf_table[icon.name] = pen.glyph()
            return
        
        # Get viewbox dimensions (default to 24x24 for Feather icons)
        if icon.viewbox and len(icon.viewbox) >= 4:
            vb_x, vb_y, vb_width, vb_height = icon.viewbox[:4]
        else:
            vb_x, vb_y, vb_width, vb_height = 0, 0, 24, 24
        
        # Collect all points to find actual bounds in SVG space
        all_points = []
        for path_d in icon.paths:
            points = self._extract_points_from_path(path_d)
            all_points.extend(points)
        
        if not all_points:
            # No valid points, create empty glyph
            pen.moveTo((0, 0))
            pen.lineTo((0, 100))
            pen.lineTo((100, 100))
            pen.lineTo((100, 0))
            pen.closePath()
            glyf_table[icon.name] = pen.glyph()
            return
        
        # Use viewbox for scaling (IcoMoon approach)
        # Scale based on viewbox to fill em square
        scale = s.em_square / max(vb_width, vb_height)
        
        # Ensure scale doesn't create coordinates outside valid range
        xs = [p[0] for p in all_points]
        ys = [p[1] for p in all_points]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        
        max_coord = max(abs(max_x), abs(max_y)) * scale
        if max_coord > 15000:
            scale = 15000 / max(abs(max_x), abs(max_y))
        
        # Calculate centering offset for X
        # IcoMoon centers icons horizontally
        svg_width = max_x - min_x
        scaled_width = svg_width * scale
        offset_x = (s.em_square - scaled_width) / 2 - min_x * scale
        
        has_drawn = False
        for path_d in icon.paths:
            try:
                drew = self._draw_path_icomoon(pen, path_d, scale, offset_x, ascent)
                if drew:
                    has_drawn = True
            except Exception as e:
                print(f"Warning: Could not draw path for {icon.name}: {e}")
        
        if not has_drawn:
            # Fallback empty glyph
            pen.moveTo((0, 0))
            pen.lineTo((0, 100))
            pen.lineTo((100, 100))
            pen.lineTo((100, 0))
            pen.closePath()
        
        glyf_table[icon.name] = pen.glyph()
    
    def _draw_path_icomoon(self, pen, path_d: str, scale: float, offset_x: float, 
                           ascent: int) -> bool:
        """
        Draw an SVG path using IcoMoon-compatible coordinate transformation.
        
        IcoMoon transformation:
        - font_x = svg_x * scale + offset_x (centered horizontally)
        - font_y = ascent - (svg_y * scale) (Y flipped, positioned at ascent)
        
        Returns True if any paths were drawn.
        """
        commands = self._parse_path(path_d)
        if not commands:
            return False
        
        current_x, current_y = 0.0, 0.0
        start_x, start_y = 0.0, 0.0
        path_started = False
        drew_anything = False
        
        def transform(x, y):
            """Transform SVG coordinates to TrueType coordinates (IcoMoon style)."""
            # Scale and center X
            tx = x * scale + offset_x
            # IcoMoon Y transformation: font_y = ascent - (svg_y * scale)
            ty = ascent - (y * scale)
            # Round to integers and clamp to valid range
            tx = max(-16000, min(16000, int(round(tx))))
            ty = max(-16000, min(16000, int(round(ty))))
            return (tx, ty)
        
        for cmd, args in commands:
            cmd_upper = cmd.upper()
            is_relative = cmd.islower()
            
            if cmd_upper == 'M':
                # Move to - starts a new contour
                i = 0
                while i + 1 < len(args):
                    x, y = args[i], args[i + 1]
                    if is_relative and path_started:
                        x += current_x
                        y += current_y
                    
                    pt = transform(x, y)
                    
                    if i == 0:
                        # First point is moveTo
                        pen.moveTo(pt)
                        start_x, start_y = x, y
                        path_started = True
                        drew_anything = True
                    else:
                        # Subsequent points are implicit lineTo
                        pen.lineTo(pt)
                    
                    current_x, current_y = x, y
                    i += 2
            
            elif cmd_upper == 'L':
                # Line to
                i = 0
                while i + 1 < len(args):
                    x, y = args[i], args[i + 1]
                    if is_relative:
                        x += current_x
                        y += current_y
                    
                    pen.lineTo(transform(x, y))
                    current_x, current_y = x, y
                    i += 2
            
            elif cmd_upper == 'H':
                # Horizontal line
                for x in args:
                    if is_relative:
                        x += current_x
                    pen.lineTo(transform(x, current_y))
                    current_x = x
            
            elif cmd_upper == 'V':
                # Vertical line
                for y in args:
                    if is_relative:
                        y += current_y
                    pen.lineTo(transform(current_x, y))
                    current_y = y
            
            elif cmd_upper == 'C':
                # Cubic bezier curve
                i = 0
                while i + 5 < len(args):
                    x1, y1 = args[i], args[i + 1]
                    x2, y2 = args[i + 2], args[i + 3]
                    x, y = args[i + 4], args[i + 5]
                    
                    if is_relative:
                        x1 += current_x
                        y1 += current_y
                        x2 += current_x
                        y2 += current_y
                        x += current_x
                        y += current_y
                    
                    pen.curveTo(transform(x1, y1), transform(x2, y2), transform(x, y))
                    current_x, current_y = x, y
                    i += 6
            
            elif cmd_upper == 'S':
                # Smooth cubic bezier - first control point is reflection
                i = 0
                while i + 3 < len(args):
                    x2, y2 = args[i], args[i + 1]
                    x, y = args[i + 2], args[i + 3]
                    
                    if is_relative:
                        x2 += current_x
                        y2 += current_y
                        x += current_x
                        y += current_y
                    
                    # First control point is current point (simplified)
                    x1, y1 = current_x, current_y
                    
                    pen.curveTo(transform(x1, y1), transform(x2, y2), transform(x, y))
                    current_x, current_y = x, y
                    i += 4
            
            elif cmd_upper == 'Q':
                # Quadratic bezier - convert to cubic
                i = 0
                while i + 3 < len(args):
                    x1, y1 = args[i], args[i + 1]
                    x, y = args[i + 2], args[i + 3]
                    
                    if is_relative:
                        x1 += current_x
                        y1 += current_y
                        x += current_x
                        y += current_y
                    
                    # Convert quadratic to cubic control points
                    cx1 = current_x + 2/3 * (x1 - current_x)
                    cy1 = current_y + 2/3 * (y1 - current_y)
                    cx2 = x + 2/3 * (x1 - x)
                    cy2 = y + 2/3 * (y1 - y)
                    
                    pen.curveTo(transform(cx1, cy1), transform(cx2, cy2), transform(x, y))
                    current_x, current_y = x, y
                    i += 4
            
            elif cmd_upper == 'T':
                # Smooth quadratic bezier
                i = 0
                while i + 1 < len(args):
                    x, y = args[i], args[i + 1]
                    
                    if is_relative:
                        x += current_x
                        y += current_y
                    
                    # Control point is current point (simplified)
                    x1, y1 = current_x, current_y
                    
                    cx1 = current_x + 2/3 * (x1 - current_x)
                    cy1 = current_y + 2/3 * (y1 - current_y)
                    cx2 = x + 2/3 * (x1 - x)
                    cy2 = y + 2/3 * (y1 - y)
                    
                    pen.curveTo(transform(cx1, cy1), transform(cx2, cy2), transform(x, y))
                    current_x, current_y = x, y
                    i += 2
            
            elif cmd_upper == 'A':
                # Arc - approximate with line to endpoint
                i = 0
                while i + 6 < len(args):
                    # rx, ry, rotation, large_arc, sweep, x, y
                    x, y = args[i + 5], args[i + 6]
                    
                    if is_relative:
                        x += current_x
                        y += current_y
                    
                    pen.lineTo(transform(x, y))
                    current_x, current_y = x, y
                    i += 7
            
            elif cmd_upper == 'Z':
                # Close path - ONLY call closePath
                pen.closePath()
                current_x, current_y = start_x, start_y
                path_started = False
        
        # If path wasn't closed with Z, close it automatically
        if path_started:
            pen.closePath()
        
        return drew_anything
    
    def _extract_points_from_path(self, path_d: str) -> List[Tuple[float, float]]:
        """Extract all coordinate points from an SVG path for bounds calculation."""
        points = []
        commands = self._parse_path(path_d)
        
        current_x, current_y = 0.0, 0.0
        
        for cmd, args in commands:
            cmd_upper = cmd.upper()
            is_relative = cmd.islower()
            
            if cmd_upper == 'M' or cmd_upper == 'L':
                for i in range(0, len(args), 2):
                    if i + 1 < len(args):
                        x, y = args[i], args[i + 1]
                        if is_relative:
                            x += current_x
                            y += current_y
                        points.append((x, y))
                        current_x, current_y = x, y
            
            elif cmd_upper == 'H':
                for x in args:
                    if is_relative:
                        x += current_x
                    points.append((x, current_y))
                    current_x = x
            
            elif cmd_upper == 'V':
                for y in args:
                    if is_relative:
                        y += current_y
                    points.append((current_x, y))
                    current_y = y
            
            elif cmd_upper == 'C':
                for i in range(0, len(args), 6):
                    if i + 5 < len(args):
                        coords = list(args[i:i+6])
                        if is_relative:
                            for j in range(0, 6, 2):
                                coords[j] += current_x
                                coords[j+1] += current_y
                        points.extend([(coords[0], coords[1]), 
                                      (coords[2], coords[3]), 
                                      (coords[4], coords[5])])
                        current_x, current_y = coords[4], coords[5]
            
            elif cmd_upper == 'S':
                for i in range(0, len(args), 4):
                    if i + 3 < len(args):
                        coords = list(args[i:i+4])
                        if is_relative:
                            for j in range(0, 4, 2):
                                coords[j] += current_x
                                coords[j+1] += current_y
                        points.extend([(coords[0], coords[1]), 
                                      (coords[2], coords[3])])
                        current_x, current_y = coords[2], coords[3]
            
            elif cmd_upper == 'Q':
                for i in range(0, len(args), 4):
                    if i + 3 < len(args):
                        coords = list(args[i:i+4])
                        if is_relative:
                            for j in range(0, 4, 2):
                                coords[j] += current_x
                                coords[j+1] += current_y
                        points.extend([(coords[0], coords[1]), 
                                      (coords[2], coords[3])])
                        current_x, current_y = coords[2], coords[3]
            
            elif cmd_upper == 'T':
                for i in range(0, len(args), 2):
                    if i + 1 < len(args):
                        x, y = args[i], args[i + 1]
                        if is_relative:
                            x += current_x
                            y += current_y
                        points.append((x, y))
                        current_x, current_y = x, y
            
            elif cmd_upper == 'A':
                for i in range(0, len(args), 7):
                    if i + 6 < len(args):
                        x, y = args[i + 5], args[i + 6]
                        if is_relative:
                            x += current_x
                            y += current_y
                        points.append((x, y))
                        current_x, current_y = x, y
        
        return points
    
    def _draw_path_to_pen(self, pen, path_d: str, scale: float, offset_x: float, 
                          offset_y: float, em: int) -> bool:
        """
        Draw an SVG path to a TTGlyphPen.
        
        TrueType coordinate system:
        - Origin at bottom-left
        - Y increases upward
        - All coordinates must be integers
        
        SVG coordinate system:
        - Origin at top-left
        - Y increases downward
        
        Returns True if any paths were drawn.
        """
        commands = self._parse_path(path_d)
        if not commands:
            return False
        
        current_x, current_y = 0.0, 0.0
        start_x, start_y = 0.0, 0.0
        path_started = False
        drew_anything = False
        
        def transform(x, y):
            """Transform SVG coordinates to TrueType coordinates."""
            # Scale and offset
            tx = x * scale + offset_x
            ty = y * scale + offset_y
            # Flip Y axis: TrueType Y goes up, SVG Y goes down
            ty = em - ty
            # Round to integers and clamp to valid range
            tx = max(-16000, min(16000, int(round(tx))))
            ty = max(-16000, min(16000, int(round(ty))))
            return (tx, ty)
        
        for cmd, args in commands:
            cmd_upper = cmd.upper()
            is_relative = cmd.islower()
            
            if cmd_upper == 'M':
                # Move to - starts a new contour
                i = 0
                while i + 1 < len(args):
                    x, y = args[i], args[i + 1]
                    if is_relative and path_started:
                        x += current_x
                        y += current_y
                    
                    pt = transform(x, y)
                    
                    if i == 0:
                        # First point is moveTo
                        pen.moveTo(pt)
                        start_x, start_y = x, y
                        path_started = True
                        drew_anything = True
                    else:
                        # Subsequent points are implicit lineTo
                        pen.lineTo(pt)
                    
                    current_x, current_y = x, y
                    i += 2
            
            elif cmd_upper == 'L':
                # Line to
                i = 0
                while i + 1 < len(args):
                    x, y = args[i], args[i + 1]
                    if is_relative:
                        x += current_x
                        y += current_y
                    
                    pen.lineTo(transform(x, y))
                    current_x, current_y = x, y
                    i += 2
            
            elif cmd_upper == 'H':
                # Horizontal line
                for x in args:
                    if is_relative:
                        x += current_x
                    pen.lineTo(transform(x, current_y))
                    current_x = x
            
            elif cmd_upper == 'V':
                # Vertical line
                for y in args:
                    if is_relative:
                        y += current_y
                    pen.lineTo(transform(current_x, y))
                    current_y = y
            
            elif cmd_upper == 'C':
                # Cubic bezier curve
                i = 0
                while i + 5 < len(args):
                    x1, y1 = args[i], args[i + 1]
                    x2, y2 = args[i + 2], args[i + 3]
                    x, y = args[i + 4], args[i + 5]
                    
                    if is_relative:
                        x1 += current_x
                        y1 += current_y
                        x2 += current_x
                        y2 += current_y
                        x += current_x
                        y += current_y
                    
                    pen.curveTo(transform(x1, y1), transform(x2, y2), transform(x, y))
                    current_x, current_y = x, y
                    i += 6
            
            elif cmd_upper == 'S':
                # Smooth cubic bezier - first control point is reflection
                i = 0
                while i + 3 < len(args):
                    x2, y2 = args[i], args[i + 1]
                    x, y = args[i + 2], args[i + 3]
                    
                    if is_relative:
                        x2 += current_x
                        y2 += current_y
                        x += current_x
                        y += current_y
                    
                    # First control point is current point (simplified)
                    x1, y1 = current_x, current_y
                    
                    pen.curveTo(transform(x1, y1), transform(x2, y2), transform(x, y))
                    current_x, current_y = x, y
                    i += 4
            
            elif cmd_upper == 'Q':
                # Quadratic bezier - convert to cubic
                i = 0
                while i + 3 < len(args):
                    x1, y1 = args[i], args[i + 1]
                    x, y = args[i + 2], args[i + 3]
                    
                    if is_relative:
                        x1 += current_x
                        y1 += current_y
                        x += current_x
                        y += current_y
                    
                    # Convert quadratic to cubic control points
                    cx1 = current_x + 2/3 * (x1 - current_x)
                    cy1 = current_y + 2/3 * (y1 - current_y)
                    cx2 = x + 2/3 * (x1 - x)
                    cy2 = y + 2/3 * (y1 - y)
                    
                    pen.curveTo(transform(cx1, cy1), transform(cx2, cy2), transform(x, y))
                    current_x, current_y = x, y
                    i += 4
            
            elif cmd_upper == 'T':
                # Smooth quadratic bezier
                i = 0
                while i + 1 < len(args):
                    x, y = args[i], args[i + 1]
                    
                    if is_relative:
                        x += current_x
                        y += current_y
                    
                    # Control point is current point (simplified)
                    x1, y1 = current_x, current_y
                    
                    cx1 = current_x + 2/3 * (x1 - current_x)
                    cy1 = current_y + 2/3 * (y1 - current_y)
                    cx2 = x + 2/3 * (x1 - x)
                    cy2 = y + 2/3 * (y1 - y)
                    
                    pen.curveTo(transform(cx1, cy1), transform(cx2, cy2), transform(x, y))
                    current_x, current_y = x, y
                    i += 2
            
            elif cmd_upper == 'A':
                # Arc - approximate with line to endpoint
                i = 0
                while i + 6 < len(args):
                    # rx, ry, rotation, large_arc, sweep, x, y
                    x, y = args[i + 5], args[i + 6]
                    
                    if is_relative:
                        x += current_x
                        y += current_y
                    
                    pen.lineTo(transform(x, y))
                    current_x, current_y = x, y
                    i += 7
            
            elif cmd_upper == 'Z':
                # Close path - ONLY call closePath, not endPath
                pen.closePath()
                current_x, current_y = start_x, start_y
        
        return drew_anything
    
    def _parse_path(self, d: str) -> List[Tuple[str, List[float]]]:
        """Parse SVG path data into commands."""
        commands = []
        
        # Split into command + arguments
        pattern = r'([MmLlHhVvCcSsQqTtAaZz])([^MmLlHhVvCcSsQqTtAaZz]*)'
        
        for match in re.finditer(pattern, d):
            cmd = match.group(1)
            args_str = match.group(2).strip()
            
            if args_str:
                # Parse numbers (handle negative numbers and decimals)
                args = []
                for num_match in re.finditer(r'-?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?', args_str):
                    args.append(float(num_match.group()))
            else:
                args = []
            
            commands.append((cmd, args))
        
        return commands
    
    def _convert_to_woff(self, ttf_path: Path, woff_path: Path):
        """Convert TTF to WOFF."""
        font = TTFont(str(ttf_path))
        font.flavor = 'woff'
        font.save(str(woff_path))
    
    def _convert_to_woff2(self, ttf_path: Path, woff2_path: Path):
        """Convert TTF to WOFF2."""
        font = TTFont(str(ttf_path))
        font.flavor = 'woff2'
        font.save(str(woff2_path))
    
    def _convert_to_eot(self, ttf_path: Path, eot_path: Path):
        """Convert TTF to EOT (simplified version)."""
        # Read TTF file
        with open(ttf_path, 'rb') as f:
            ttf_data = f.read()
        
        # Create basic EOT header
        # This is a simplified EOT that may not work in all IE versions
        ttf_size = len(ttf_data)
        
        # EOT header structure (simplified)
        header = struct.pack('<I', ttf_size + 82)  # EOTSize
        header += struct.pack('<I', ttf_size)       # FontDataSize
        header += struct.pack('<I', 0x00020001)     # Version
        header += struct.pack('<I', 0)              # Flags
        header += b'\x00' * 10                      # FontPANOSE
        header += b'\x00'                           # Charset
        header += b'\x01'                           # Italic
        header += struct.pack('<I', 400)            # Weight
        header += struct.pack('<H', 0)              # fsType
        header += struct.pack('<H', 0x504C)         # MagicNumber
        header += struct.pack('<I', 0)              # UnicodeRange1
        header += struct.pack('<I', 0)              # UnicodeRange2
        header += struct.pack('<I', 0)              # UnicodeRange3
        header += struct.pack('<I', 0)              # UnicodeRange4
        header += struct.pack('<I', 0)              # CodePageRange1
        header += struct.pack('<I', 0)              # CodePageRange2
        header += struct.pack('<I', 0)              # CheckSumAdjustment
        header += struct.pack('<I', 0)              # Reserved1
        header += struct.pack('<I', 0)              # Reserved2
        header += struct.pack('<I', 0)              # Reserved3
        header += struct.pack('<I', 0)              # Reserved4
        header += struct.pack('<H', 0)              # Padding1
        header += struct.pack('<H', 0)              # FamilyNameSize
        header += struct.pack('<H', 0)              # StyleNameSize
        header += struct.pack('<H', 0)              # VersionNameSize
        header += struct.pack('<H', 0)              # FullNameSize
        header += struct.pack('<H', 0)              # RootStringSize
        
        with open(eot_path, 'wb') as f:
            f.write(header)
            f.write(ttf_data)
    
    def _generate_svg_font(self, output_path: Path):
        """Generate SVG font file (IcoMoon-compatible)."""
        s = self.settings
        ascent = s.ascent  # 960
        descent = s.descent  # 64
        
        lines = [
            '<?xml version="1.0" standalone="no"?>',
            '<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">',
            '<svg xmlns="http://www.w3.org/2000/svg">',
            f'<metadata>Generated by IconForge v{s.version}</metadata>',
            '<defs>',
            f'<font id="{s.font_name}" horiz-adv-x="{s.em_square}">',
            f'<font-face font-family="{s.font_name}" font-weight="400" font-stretch="normal" '
            f'units-per-em="{s.em_square}" ascent="{ascent}" descent="-{descent}"/>',
            f'<missing-glyph horiz-adv-x="{s.em_square}"/>',
        ]
        
        if s.add_empty_glyph:
            lines.append(f'<glyph glyph-name="space" unicode=" " horiz-adv-x="{s.whitespace_width * s.em_square // 100}"/>')
            lines.append(f'<glyph glyph-name="zero" unicode="0" horiz-adv-x="{s.em_square}"/>')
        
        for icon in self.icons:
            codepoint_hex = format(icon.codepoint, 'x')
            path_data = ' '.join(icon.paths) if icon.paths else ''
            
            # Transform path for SVG font (IcoMoon-compatible)
            transformed_path = self._transform_path_for_svg_font_icomoon(path_data, icon.viewbox, s.em_square, ascent)
            
            lines.append(
                f'<glyph glyph-name="{icon.name}" unicode="&#x{codepoint_hex};" '
                f'd="{transformed_path}" horiz-adv-x="{s.em_square}"/>'
            )
        
        lines.extend([
            '</font>',
            '</defs>',
            '</svg>'
        ])
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
    
    def _transform_path_for_svg_font_icomoon(self, path_d: str, viewbox: Tuple, em: int, ascent: int) -> str:
        """Transform SVG path for use in SVG font (IcoMoon-compatible).
        
        Uses same transformation as TTF:
        - font_x = svg_x * scale + offset_x
        - font_y = ascent - (svg_y * scale)
        """
        if not path_d:
            return ''
        
        # Get viewbox dimensions
        if viewbox and len(viewbox) >= 4:
            vb_x, vb_y, vb_width, vb_height = viewbox[:4]
        else:
            vb_x, vb_y, vb_width, vb_height = 0, 0, 24, 24
        
        # First extract all points to get actual bounds
        all_points = self._extract_points_from_path(path_d)
        
        if not all_points:
            return path_d
        
        # Calculate actual bounds
        xs = [p[0] for p in all_points]
        ys = [p[1] for p in all_points]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        
        # Scale based on viewbox to fill em square (IcoMoon approach)
        scale = em / max(vb_width, vb_height)
        
        # Calculate centering offset for X
        svg_width = max_x - min_x
        scaled_width = svg_width * scale
        offset_x = (em - scaled_width) / 2 - min_x * scale
        
        # Parse and transform
        commands = self._parse_path(path_d)
        result = []
        
        current_x, current_y = 0.0, 0.0
        
        def transform(x, y):
            tx = x * scale + offset_x
            ty = ascent - (y * scale)  # IcoMoon Y transformation
            return f'{tx:.1f}', f'{ty:.1f}'
        
        for cmd, args in commands:
            cmd_upper = cmd.upper()
            is_relative = cmd.islower()
            
            if cmd_upper == 'Z':
                result.append('z')
                continue
            
            transformed_args = []
            
            if cmd_upper == 'M' or cmd_upper == 'L':
                for i in range(0, len(args), 2):
                    if i + 1 >= len(args):
                        break
                    x, y = args[i], args[i + 1]
                    if is_relative and result:  # Not first move
                        x += current_x
                        y += current_y
                    
                    tx, ty = transform(x, y)
                    transformed_args.extend([tx, ty])
                    current_x, current_y = x, y
                
                result.append(cmd_upper + ' '.join(transformed_args))
            
            elif cmd_upper == 'H':
                for x in args:
                    if is_relative:
                        x += current_x
                    tx, _ = transform(x, current_y)
                    ty = transform(current_x, current_y)[1]  # Keep Y
                    # Convert to L command
                    transformed_args.extend([tx, ty])
                    current_x = x
                
                if transformed_args:
                    result.append('L' + ' '.join(transformed_args))
            
            elif cmd_upper == 'V':
                for y in args:
                    if is_relative:
                        y += current_y
                    tx, ty = transform(current_x, y)
                    # Convert to L command
                    transformed_args.extend([tx, ty])
                    current_y = y
                
                if transformed_args:
                    result.append('L' + ' '.join(transformed_args))
            
            elif cmd_upper == 'C':
                for i in range(0, len(args), 6):
                    if i + 5 >= len(args):
                        break
                    x1, y1 = args[i], args[i + 1]
                    x2, y2 = args[i + 2], args[i + 3]
                    x, y = args[i + 4], args[i + 5]
                    
                    if is_relative:
                        x1 += current_x
                        y1 += current_y
                        x2 += current_x
                        y2 += current_y
                        x += current_x
                        y += current_y
                    
                    tx1, ty1 = transform(x1, y1)
                    tx2, ty2 = transform(x2, y2)
                    tx, ty = transform(x, y)
                    transformed_args.extend([tx1, ty1, tx2, ty2, tx, ty])
                    current_x, current_y = x, y
                
                if transformed_args:
                    result.append('C' + ' '.join(transformed_args))
            
            elif cmd_upper == 'S':
                for i in range(0, len(args), 4):
                    if i + 3 >= len(args):
                        break
                    x2, y2 = args[i], args[i + 1]
                    x, y = args[i + 2], args[i + 3]
                    
                    if is_relative:
                        x2 += current_x
                        y2 += current_y
                        x += current_x
                        y += current_y
                    
                    tx2, ty2 = transform(x2, y2)
                    tx, ty = transform(x, y)
                    transformed_args.extend([tx2, ty2, tx, ty])
                    current_x, current_y = x, y
                
                if transformed_args:
                    result.append('S' + ' '.join(transformed_args))
            
            elif cmd_upper == 'Q':
                for i in range(0, len(args), 4):
                    if i + 3 >= len(args):
                        break
                    x1, y1 = args[i], args[i + 1]
                    x, y = args[i + 2], args[i + 3]
                    
                    if is_relative:
                        x1 += current_x
                        y1 += current_y
                        x += current_x
                        y += current_y
                    
                    tx1, ty1 = transform(x1, y1)
                    tx, ty = transform(x, y)
                    transformed_args.extend([tx1, ty1, tx, ty])
                    current_x, current_y = x, y
                
                if transformed_args:
                    result.append('Q' + ' '.join(transformed_args))
            
            elif cmd_upper == 'A':
                for i in range(0, len(args), 7):
                    if i + 6 >= len(args):
                        break
                    rx, ry = args[i], args[i + 1]
                    rotation = args[i + 2]
                    large_arc = args[i + 3]
                    sweep = args[i + 4]
                    x, y = args[i + 5], args[i + 6]
                    
                    if is_relative:
                        x += current_x
                        y += current_y
                    
                    tx, ty = transform(x, y)
                    # Scale radii
                    trx = f'{rx * scale:.1f}'
                    try_val = f'{ry * scale:.1f}'
                    transformed_args.extend([trx, try_val, f'{rotation:.1f}', 
                                            f'{int(large_arc)}', f'{int(sweep)}', tx, ty])
                    current_x, current_y = x, y
                
                if transformed_args:
                    result.append('A' + ' '.join(transformed_args))
        
        return ''.join(result)
    
    def _generate_css(self, output_path: Path):
        """Generate CSS file."""
        s = self.settings
        
        lines = [
            f'/* {s.font_name} Icon Font */',
            f'/* Generated by IconForge - IcoMoon Alternative */',
            '',
        ]
        
        # Font-face declaration
        font_src_parts = []
        if s.generate_eot:
            font_src_parts.append(f"url('{s.font_name}.eot?v={s.version}')")
        
        modern_src = []
        if s.generate_eot:
            modern_src.append(f"url('{s.font_name}.eot?#iefix&v={s.version}') format('embedded-opentype')")
        if s.generate_woff2:
            modern_src.append(f"url('{s.font_name}.woff2?v={s.version}') format('woff2')")
        if s.generate_woff:
            modern_src.append(f"url('{s.font_name}.woff?v={s.version}') format('woff')")
        if s.generate_ttf:
            modern_src.append(f"url('{s.font_name}.ttf?v={s.version}') format('truetype')")
        if s.generate_svg_font:
            modern_src.append(f"url('{s.font_name}.svg?v={s.version}#{s.font_name}') format('svg')")
        
        lines.append('@font-face {')
        lines.append(f"  font-family: '{s.font_name}';")
        if font_src_parts:
            lines.append(f"  src: {font_src_parts[0]};")
        if modern_src:
            lines.append(f"  src: {','.join(modern_src)};")
        lines.append('  font-weight: normal;')
        lines.append('  font-style: normal;')
        lines.append('  font-display: block;')
        lines.append('}')
        lines.append('')
        
        # Base selector
        if s.css_selector == 'i':
            base_selector = f'[class^="{s.class_prefix}"], [class*=" {s.class_prefix}"]'
        elif s.css_selector == 'attribute':
            base_selector = f'[class^="{s.class_prefix}"], [class*=" {s.class_prefix}"]'
        else:
            base_selector = f'.{s.class_prefix}'
        
        lines.append(f'{base_selector} {{')
        lines.append(f"  font-family: '{s.font_name}' !important;")
        lines.append('  speak: never;')
        lines.append('  font-style: normal;')
        lines.append('  font-weight: normal;')
        lines.append('  font-variant: normal;')
        lines.append('  text-transform: none;')
        lines.append('  line-height: 1;')
        lines.append('  -webkit-font-smoothing: antialiased;')
        lines.append('  -moz-osx-font-smoothing: grayscale;')
        lines.append('}')
        lines.append('')
        
        # Individual icons
        for icon in self.icons:
            class_name = f"{s.class_prefix}{icon.name}{s.class_suffix}"
            codepoint_hex = format(icon.codepoint, 'x')
            
            if s.css_selector == 'i':
                lines.append(f'i.{class_name}:before {{')
            else:
                lines.append(f'.{class_name}:before {{')
            lines.append(f'  content: "\\{codepoint_hex}";')
            lines.append('}')
        
        # IE8 support
        if s.support_ie8:
            lines.append('')
            lines.append('/* IE8 Support */')
            for icon in self.icons:
                class_name = f"{s.class_prefix}{icon.name}{s.class_suffix}"
                codepoint_hex = format(icon.codepoint, 'x')
                lines.append(f".ie8 .{class_name} {{ content: '&#x{codepoint_hex};'; }}")
        
        # IE6/7 support
        if s.support_ie6:
            lines.append('')
            lines.append('/* IE6/7 Support */')
            lines.append(f'* html [class^="{s.class_prefix}"] {{ zoom: expression(this.runtimeStyle.zoom="1", '
                        f'this.innerHTML = "&#x" + this.className.match(/{s.class_prefix}([^\\s]+)/)[1] + ";"); }}')
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
    
    def _generate_scss(self, output_path: Path):
        """Generate SCSS file."""
        s = self.settings
        
        lines = [
            f'// {s.font_name} Icon Font - SCSS Variables',
            '// Generated by IconForge',
            '',
            f'${s.font_name}-font-family: "{s.font_name}" !default;',
            f'${s.font_name}-font-path: "./" !default;',
            f'${s.font_name}-class-prefix: "{s.class_prefix}" !default;',
            '',
            '// Icon Variables',
        ]
        
        for icon in self.icons:
            codepoint_hex = format(icon.codepoint, 'x')
            var_name = icon.name.replace('-', '_')
            lines.append(f'${s.class_prefix}{var_name}: "\\{codepoint_hex}";')
        
        lines.append('')
        lines.append('// Icon Map')
        lines.append(f'${s.font_name}-icons: (')
        
        for i, icon in enumerate(self.icons):
            codepoint_hex = format(icon.codepoint, 'x')
            comma = ',' if i < len(self.icons) - 1 else ''
            lines.append(f'  "{icon.name}": "\\{codepoint_hex}"{comma}')
        
        lines.append(');')
        lines.append('')
        lines.append('// Mixin for including icons')
        lines.append(f'@mixin {s.font_name}-icon($icon) {{')
        lines.append(f'  font-family: ${s.font_name}-font-family;')
        lines.append(f'  content: map-get(${s.font_name}-icons, $icon);')
        lines.append('}')
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
    
    def _generate_less(self, output_path: Path):
        """Generate LESS file."""
        s = self.settings
        
        lines = [
            f'// {s.font_name} Icon Font - LESS Variables',
            '// Generated by IconForge',
            '',
            f'@{s.font_name}-font-family: "{s.font_name}";',
            f'@{s.font_name}-font-path: "./";',
            f'@{s.font_name}-class-prefix: {s.class_prefix};',
            '',
            '// Icon Variables',
        ]
        
        for icon in self.icons:
            codepoint_hex = format(icon.codepoint, 'x')
            var_name = icon.name.replace('-', '_')
            lines.append(f'@{s.class_prefix}{var_name}: "\\{codepoint_hex}";')
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
    
    def _generate_stylus(self, output_path: Path):
        """Generate Stylus file."""
        s = self.settings
        
        lines = [
            f'// {s.font_name} Icon Font - Stylus Variables',
            '// Generated by IconForge',
            '',
            f'{s.font_name}-font-family = "{s.font_name}"',
            f'{s.font_name}-font-path = "./"',
            f'{s.font_name}-class-prefix = "{s.class_prefix}"',
            '',
            '// Icon Variables',
        ]
        
        for icon in self.icons:
            codepoint_hex = format(icon.codepoint, 'x')
            var_name = icon.name.replace('-', '_')
            lines.append(f'{s.class_prefix}{var_name} = "\\{codepoint_hex}"')
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
    
    def _generate_dart(self, output_path: Path):
        """Generate Dart/Flutter file."""
        s = self.settings
        class_name = self._to_class_name(s.font_name)
        
        lines = [
            f'// {s.font_name} Icon Font - Flutter/Dart',
            '// Generated by IconForge',
            f'// Usage: Icon({class_name}.iconName)',
            '',
            "import 'package:flutter/widgets.dart';",
            '',
            f'class {class_name} {{',
            f'  {class_name}._();',
            '',
            f"  static const String _fontFamily = '{s.font_name}';",
            '  static const String? _fontPackage = null;',
            '',
        ]
        
        for icon in self.icons:
            codepoint_hex = format(icon.codepoint, 'x')
            icon_name = icon.safe_name
            lines.append(
                f'  static const IconData {icon_name} = IconData(0x{codepoint_hex}, '
                f'fontFamily: _fontFamily, fontPackage: _fontPackage);'
            )
        
        lines.append('}')
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
    
    def _generate_kotlin(self, output_path: Path):
        """Generate Kotlin/Android file."""
        s = self.settings
        class_name = self._to_class_name(s.font_name)
        package_name = s.font_name.lower().replace('-', '').replace('_', '')
        
        lines = [
            f'// {s.font_name} Icon Font - Kotlin/Android',
            '// Generated by IconForge',
            f'// Usage: {class_name}.ICON_NAME',
            '',
            f'package com.example.{package_name}',
            '',
            f'object {class_name} {{',
            f'    const val FONT_FILE = "{s.font_name}.ttf"',
            '',
        ]
        
        for icon in self.icons:
            codepoint_hex = format(icon.codepoint, 'X').zfill(4)
            icon_name = icon.safe_name.upper()
            lines.append(f"    const val {icon_name}: Char = '\\u{codepoint_hex}'")
        
        lines.append('')
        lines.append('    // Helper function for Jetpack Compose')
        lines.append('    fun getIconChar(name: String): Char? {')
        lines.append('        return when (name) {')
        
        for icon in self.icons:
            icon_name = icon.safe_name.upper()
            lines.append(f'            "{icon.name}" -> {icon_name}')
        
        lines.append('            else -> null')
        lines.append('        }')
        lines.append('    }')
        lines.append('}')
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
    
    def _generate_swiftui(self, output_path: Path):
        """Generate SwiftUI/iOS file."""
        s = self.settings
        class_name = self._to_class_name(s.font_name)
        
        lines = [
            f'// {s.font_name} Icon Font - SwiftUI',
            '// Generated by IconForge',
            f'// Usage: {class_name}.iconName.image or Text({class_name}.iconName.rawValue)',
            '',
            'import SwiftUI',
            '',
            f'enum {class_name}: String, CaseIterable {{',
        ]
        
        for icon in self.icons:
            codepoint_hex = format(icon.codepoint, 'X')
            # Convert to camelCase for Swift
            parts = icon.name.replace('_', '-').split('-')
            icon_name = parts[0] + ''.join(p.capitalize() for p in parts[1:])
            lines.append(f'    case {icon_name} = "\\u{{{codepoint_hex}}}"')
        
        lines.append('')
        lines.append(f'    static let fontName = "{s.font_name}"')
        lines.append('')
        lines.append('    var image: some View {')
        lines.append('        Text(self.rawValue)')
        lines.append(f'            .font(.custom({class_name}.fontName, size: 24))')
        lines.append('    }')
        lines.append('')
        lines.append('    func image(size: CGFloat) -> some View {')
        lines.append('        Text(self.rawValue)')
        lines.append(f'            .font(.custom({class_name}.fontName, size: size))')
        lines.append('    }')
        lines.append('}')
        lines.append('')
        lines.append('// Font Registration Extension')
        lines.append('extension Font {')
        func_name = s.font_name.lower().replace('-', '').replace('_', '')
        lines.append(f'    static func {func_name}(size: CGFloat) -> Font {{')
        lines.append(f'        .custom("{s.font_name}", size: size)')
        lines.append('    }')
        lines.append('}')
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
    
    def _generate_html(self, output_path: Path):
        """Generate demo HTML file."""
        s = self.settings
        
        html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{s.font_name} - Icon Reference</title>
    <link rel="stylesheet" href="{s.font_name}.css">
    <style>
        * {{ box-sizing: border-box; }}
        body {{ 
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; 
            padding: 2rem; 
            background: #1a1a2e;
            color: #e0e0e0;
            margin: 0;
        }}
        h1 {{ 
            text-align: center; 
            color: #a5b4fc; 
            margin-bottom: 0.5rem;
            font-size: 2rem;
        }}
        .subtitle {{
            text-align: center;
            color: #6b7280;
            margin-bottom: 2rem;
        }}
        .grid {{ 
            display: grid; 
            grid-template-columns: repeat(auto-fill, minmax(120px, 1fr)); 
            gap: 1rem;
            max-width: 1200px;
            margin: 0 auto;
        }}
        .icon-item {{ 
            background: rgba(255,255,255,0.05); 
            border-radius: 12px; 
            padding: 1.5rem 1rem; 
            text-align: center; 
            border: 1px solid rgba(255,255,255,0.1);
            transition: all 0.2s;
            cursor: pointer;
        }}
        .icon-item:hover {{ 
            transform: translateY(-2px); 
            background: rgba(99, 102, 241, 0.2);
            border-color: rgba(99, 102, 241, 0.5);
        }}
        .icon-item i, .icon-item span[class^="{s.class_prefix}"] {{ 
            font-size: 2rem; 
            color: #fff; 
            display: block; 
            margin-bottom: 0.75rem; 
        }}
        .icon-name {{ 
            font-size: 0.7rem; 
            color: #9ca3af; 
            word-break: break-all;
            font-family: 'JetBrains Mono', monospace;
        }}
        .icon-code {{ 
            font-size: 0.65rem; 
            color: #6b7280; 
            font-family: monospace; 
            margin-top: 0.25rem; 
        }}
        .search-box {{
            max-width: 400px;
            margin: 0 auto 2rem;
        }}
        .search-box input {{
            width: 100%;
            padding: 0.75rem 1rem;
            border: 1px solid rgba(255,255,255,0.2);
            border-radius: 8px;
            background: rgba(255,255,255,0.05);
            color: #fff;
            font-size: 1rem;
        }}
        .search-box input::placeholder {{
            color: #6b7280;
        }}
        .search-box input:focus {{
            outline: none;
            border-color: #6366f1;
        }}
    </style>
</head>
<body>
    <h1>{s.font_name}</h1>
    <p class="subtitle">{len(self.icons)} icons • Version {s.version}</p>
    
    <div class="search-box">
        <input type="text" id="search" placeholder="Search icons..." oninput="filterIcons()">
    </div>
    
    <div class="grid" id="icon-grid">
'''
        
        for icon in self.icons:
            codepoint_hex = format(icon.codepoint, 'x')
            class_name = f"{s.class_prefix}{icon.name}{s.class_suffix}"
            html += f'''        <div class="icon-item" data-name="{icon.name}" onclick="copyClass('{class_name}')">
            <i class="{class_name}"></i>
            <div class="icon-name">{icon.name}</div>
            <div class="icon-code">\\{codepoint_hex}</div>
        </div>
'''
        
        html += '''    </div>
    
    <script>
        function filterIcons() {
            const query = document.getElementById('search').value.toLowerCase();
            const items = document.querySelectorAll('.icon-item');
            items.forEach(item => {
                const name = item.dataset.name.toLowerCase();
                item.style.display = name.includes(query) ? 'block' : 'none';
            });
        }
        
        function copyClass(className) {
            navigator.clipboard.writeText(className).then(() => {
                // Visual feedback
                event.target.closest('.icon-item').style.background = 'rgba(16, 185, 129, 0.3)';
                setTimeout(() => {
                    event.target.closest('.icon-item').style.background = '';
                }, 300);
            });
        }
    </script>
</body>
</html>
'''
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html)
    
    def _generate_json(self, output_path: Path):
        """Generate JSON metadata file."""
        s = self.settings
        
        data = {
            'fontName': s.font_name,
            'version': s.version,
            'classPrefix': s.class_prefix,
            'classSuffix': s.class_suffix,
            'generatedAt': datetime.now().isoformat(),
            'generatedBy': 'IconForge',
            'settings': s.to_dict(),
            'icons': [
                {
                    'name': icon.name,
                    'className': f"{s.class_prefix}{icon.name}{s.class_suffix}",
                    'codepoint': icon.codepoint,
                    'codepointHex': format(icon.codepoint, 'x'),
                    'unicode': chr(icon.codepoint)
                }
                for icon in self.icons
            ]
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def _generate_readme(self, output_path: Path, outputs: Dict[str, Path]):
        """Generate README file."""
        s = self.settings
        class_name = self._to_class_name(s.font_name)
        
        lines = [
            f'# {s.font_name} Icon Font',
            '',
            f'Generated by IconForge • {len(self.icons)} icons • Version {s.version}',
            '',
            '## Files Included',
            '',
        ]
        
        for file_type, file_path in sorted(outputs.items()):
            if file_path.exists():
                lines.append(f'- `{file_path.name}` - {file_type.upper()}')
        
        lines.extend([
            '',
            '## Usage',
            '',
            '### HTML/CSS',
            '```html',
            f'<link rel="stylesheet" href="{s.font_name}.css">',
            f'<i class="{s.class_prefix}icon-name"></i>',
            '```',
            '',
            '### Flutter/Dart',
            '```dart',
            f"import '{s.font_name}.dart';",
            '',
            f'Icon({class_name}.iconName)',
            '```',
            '',
            '### Kotlin/Android',
            '```kotlin',
            f'// Add {s.font_name}.ttf to assets/fonts/',
            f'Text(',
            f'    text = {class_name}.ICON_NAME.toString(),',
            f'    fontFamily = FontFamily(Font(R.font.{s.font_name.replace("-", "_")}))',
            ')',
            '```',
            '',
            '### SwiftUI/iOS',
            '```swift',
            f'// Register font in Info.plist',
            f'{class_name}.iconName.image',
            f'{class_name}.iconName.image(size: 32)',
            '```',
            '',
            '## Icon List',
            '',
            '| Icon | Name | Class | Codepoint |',
            '|------|------|-------|-----------|',
        ])
        
        for icon in self.icons:
            codepoint_hex = format(icon.codepoint, 'x')
            class_name_icon = f"{s.class_prefix}{icon.name}{s.class_suffix}"
            lines.append(f'| {chr(icon.codepoint)} | {icon.name} | `{class_name_icon}` | `\\{codepoint_hex}` |')
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))


def is_fonttools_available() -> bool:
    """Check if fontTools is available."""
    return HAS_FONTTOOLS


def is_woff2_available() -> bool:
    """Check if WOFF2 compression is available."""
    return HAS_FONTTOOLS and HAS_BROTLI
