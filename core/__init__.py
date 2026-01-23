"""
Core module for Utanium Icon Helper - PNG to SVG conversion and Font Generation.
"""

from .converter import (
    PNGtoSVGConverter,
    FallbackConverter,
    ConversionSettings,
    TurnPolicy,
    OutputMode,
    get_converter,
)

from .profiles import (
    ProfileManager,
    BUILTIN_PROFILES,
)

from .font_generator import (
    FontGenerator,
    FontSettings,
    IconGlyph,
    SVGParser,
    is_fonttools_available,
    is_woff2_available,
)

__all__ = [
    # Converter
    'PNGtoSVGConverter',
    'FallbackConverter', 
    'ConversionSettings',
    'TurnPolicy',
    'OutputMode',
    'get_converter',
    # Profiles
    'ProfileManager',
    'BUILTIN_PROFILES',
    # Font Generator
    'FontGenerator',
    'FontSettings',
    'IconGlyph',
    'SVGParser',
    'is_fonttools_available',
    'is_woff2_available',
]
