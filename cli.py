#!/usr/bin/env python3
"""
Utanium Icon Helper - Command Line Interface
============================================
Batch convert PNG icons to SVG and generate icon fonts.

Usage:
    python cli.py convert [input_folder] [options]    # PNG to SVG conversion
    python cli.py font [svg_folder] [options]         # Generate icon font
    python cli.py --help
"""

import argparse
import sys
from pathlib import Path

from core.converter import (
    PNGtoSVGConverter, ConversionSettings, TurnPolicy, get_converter
)
from core.font_generator import (
    FontGenerator, FontSettings, is_fonttools_available, is_woff2_available
)


def cmd_convert(args):
    """Handle PNG to SVG conversion command."""
    converter, converter_name = get_converter()
    
    if args.check:
        if converter:
            print(f"✓ Converter available: {converter_name}")
            sys.exit(0)
        else:
            print("✗ No converter available")
            print("\nPlease install Potrace:")
            print("  Ubuntu/Debian: sudo apt install potrace")
            print("  macOS: brew install potrace")
            sys.exit(1)
    
    if not converter:
        print("Error: Potrace is not installed.")
        print("Install with: sudo apt install potrace (Linux) or brew install potrace (macOS)")
        sys.exit(1)
    
    # Resolve input folder
    input_dir = Path(args.input).resolve()
    if not input_dir.exists():
        print(f"Error: Input folder not found: {input_dir}")
        sys.exit(1)
    
    # Find PNG files
    png_files = sorted(input_dir.glob("*.png"))
    if not png_files:
        print(f"No PNG files found in {input_dir}")
        sys.exit(0)
    
    print(f"Found {len(png_files)} PNG file(s)")
    
    # Resolve output folder
    if args.output:
        output_dir = Path(args.output).resolve()
    else:
        output_dir = input_dir / "svgs"
    
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"Output folder: {output_dir}")
    
    # Build settings
    if args.preset == "high":
        settings = ConversionSettings.high_quality()
    elif args.preset == "sharp":
        settings = ConversionSettings.sharp_edges()
    else:
        settings = ConversionSettings.inkscape_quality()
    
    # Override with custom values
    settings.threshold = args.threshold
    settings.alphamax = args.smooth
    settings.turdsize = args.speckle
    settings.opttolerance = args.tolerance
    settings.blur_radius = args.blur
    settings.invert = args.invert
    settings.scale = args.scale
    
    if args.verbose:
        print(f"\nSettings:")
        print(f"  Threshold: {settings.threshold}")
        print(f"  Smoothness: {settings.alphamax}")
        print(f"  Speckle filter: {settings.turdsize}")
        print(f"  Tolerance: {settings.opttolerance}")
    
    # Convert files
    print("\nConverting...")
    print("-" * 50)
    
    success_count = 0
    fail_count = 0
    output_files = []
    
    for png_file in png_files:
        svg_name = png_file.stem + ".svg"
        svg_path = output_dir / svg_name
        
        print(f"  {png_file.name}", end=" ")
        
        ok, msg = converter.convert(png_file, svg_path, settings)
        
        if ok:
            success_count += 1
            output_files.append(svg_path)
            print(f"→ {svg_name} ✓")
        else:
            fail_count += 1
            print(f"✗ {msg}")
    
    print("-" * 50)
    print(f"Done: {success_count} succeeded, {fail_count} failed")
    
    if success_count > 0:
        print(f"\nSVG files ready in: {output_dir}")
        
        # Offer to generate font if requested
        if args.generate_font:
            print("\nGenerating icon font...")
            font_args = argparse.Namespace(
                input=str(output_dir),
                output=args.font_output or str(output_dir / "font"),
                name=args.font_name or "iconfont",
                prefix=args.font_prefix or "icon-",
                verbose=args.verbose
            )
            cmd_font(font_args)
    
    sys.exit(0 if fail_count == 0 else 1)


def cmd_font(args):
    """Handle font generation command."""
    if not is_fonttools_available():
        print("Warning: fontTools not installed. Binary font formats (TTF, WOFF) will not be generated.")
        print("Install with: pip install fonttools brotli")
    
    # Resolve input folder
    input_dir = Path(args.input).resolve()
    if not input_dir.exists():
        print(f"Error: Input folder not found: {input_dir}")
        sys.exit(1)
    
    # Find SVG files
    svg_files = sorted(input_dir.glob("*.svg"))
    if not svg_files:
        print(f"No SVG files found in {input_dir}")
        sys.exit(0)
    
    print(f"Found {len(svg_files)} SVG file(s)")
    
    # Resolve output folder
    output_dir = Path(args.output).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"Output folder: {output_dir}")
    
    # Create font settings
    settings = FontSettings(
        font_name=args.name,
        class_prefix=args.prefix,
        class_suffix=getattr(args, 'suffix', ''),
        version=getattr(args, 'version', '1.0.0'),
        start_codepoint=int(getattr(args, 'codepoint', 'E900'), 16),
        generate_sass=not getattr(args, 'no_sass', False),
        generate_less=not getattr(args, 'no_less', False),
        generate_dart=not getattr(args, 'no_dart', False),
        generate_kotlin=not getattr(args, 'no_kotlin', False),
        generate_swiftui=not getattr(args, 'no_swift', False),
        generate_woff2=is_woff2_available(),
    )
    
    if args.verbose:
        print(f"\nFont Settings:")
        print(f"  Name: {settings.font_name}")
        print(f"  Class Prefix: {settings.class_prefix}")
        print(f"  Start Codepoint: {hex(settings.start_codepoint)}")
    
    # Create generator and add SVGs
    generator = FontGenerator(settings)
    
    print("\nProcessing SVGs...")
    for svg_file in svg_files:
        try:
            glyph = generator.add_svg_file(svg_file)
            print(f"  + {glyph.name} (U+{glyph.codepoint_hex.upper()})")
        except Exception as e:
            print(f"  ✗ {svg_file.name}: {e}")
    
    if not generator.icons:
        print("No icons were successfully loaded.")
        sys.exit(1)
    
    # Generate font
    print(f"\nGenerating font with {len(generator.icons)} icons...")
    print("-" * 50)
    
    try:
        outputs = generator.generate(output_dir)
        
        print("\nGenerated files:")
        for file_type, file_path in sorted(outputs.items()):
            if file_path.exists():
                size = file_path.stat().st_size
                print(f"  ✓ {file_path.name} ({size:,} bytes)")
        
        print("-" * 50)
        print(f"Font generation complete!")
        print(f"\nFiles ready in: {output_dir}")
        
    except Exception as e:
        print(f"Error generating font: {e}")
        sys.exit(1)
    
    sys.exit(0)


def cmd_info(args):
    """Show system information."""
    print("Utanium Icon Helper")
    print("=" * 50)

    # Converter info
    converter, converter_name = get_converter()
    if converter:
        print(f"+ PNG->SVG Converter: {converter_name}")
        info = converter.get_binary_info()
        print(f"  Binary: {info.get('potrace_path', 'N/A')}")
    else:
        print("- PNG->SVG Converter: Not available")
        print("  Install Potrace: sudo apt install potrace")

    print()

    # Font tools info
    if is_fonttools_available():
        print("+ Font Generation: Available")
        if is_woff2_available():
            print("  + WOFF2 compression: Available")
        else:
            print("  - WOFF2 compression: Install brotli")
    else:
        print("- Font Generation: Not available")
        print("  Install: pip install fonttools brotli")
    
    print()
    print("Usage:")
    print("  python cli.py convert ./pngs          # Convert PNGs to SVGs")
    print("  python cli.py font ./svgs             # Generate icon font")
    print("  python cli.py convert ./pngs --font   # Convert and generate font")


def main():
    parser = argparse.ArgumentParser(
        description="PNG to SVG Converter & Icon Font Generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Commands:
    convert     Convert PNG files to SVG
    font        Generate icon font from SVG files
    info        Show system information

Examples:
    python cli.py convert ./icons                    # Convert PNGs in ./icons
    python cli.py convert ./icons -o ./svgs          # Custom output folder
    python cli.py convert ./icons --font             # Convert and generate font
    python cli.py font ./svgs -n myicons             # Generate font named 'myicons'
    python cli.py font ./svgs --prefix "fa-"         # Use 'fa-' class prefix
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # Convert command
    convert_parser = subparsers.add_parser("convert", help="Convert PNG files to SVG")
    convert_parser.add_argument("input", nargs="?", default=".", help="Input folder (default: current)")
    convert_parser.add_argument("-o", "--output", help="Output folder (default: 'svgs' subfolder)")
    convert_parser.add_argument("--preset", choices=["inkscape", "high", "sharp"], default="inkscape")
    convert_parser.add_argument("-t", "--threshold", type=int, default=128)
    convert_parser.add_argument("--smooth", type=float, default=1.0)
    convert_parser.add_argument("--speckle", type=int, default=2)
    convert_parser.add_argument("--tolerance", type=float, default=0.2)
    convert_parser.add_argument("--blur", type=float, default=0.0)
    convert_parser.add_argument("--invert", action="store_true")
    convert_parser.add_argument("--scale", type=float, default=1.0)
    convert_parser.add_argument("-v", "--verbose", action="store_true")
    convert_parser.add_argument("--check", action="store_true", help="Check converter availability")
    convert_parser.add_argument("--font", dest="generate_font", action="store_true",
                               help="Also generate icon font after conversion")
    convert_parser.add_argument("--font-output", help="Font output folder")
    convert_parser.add_argument("--font-name", default="iconfont", help="Font name")
    convert_parser.add_argument("--font-prefix", default="icon-", help="CSS class prefix")
    
    # Font command
    font_parser = subparsers.add_parser("font", help="Generate icon font from SVG files")
    font_parser.add_argument("input", help="Input folder containing SVG files")
    font_parser.add_argument("-o", "--output", default="./font", help="Output folder")
    font_parser.add_argument("-n", "--name", default="iconfont", help="Font name")
    font_parser.add_argument("--prefix", default="icon-", help="CSS class prefix")
    font_parser.add_argument("--suffix", default="", help="CSS class suffix")
    font_parser.add_argument("--version", default="1.0.0", help="Font version")
    font_parser.add_argument("--codepoint", default="E900", help="Start codepoint (hex)")
    font_parser.add_argument("--no-sass", action="store_true", help="Don't generate SCSS")
    font_parser.add_argument("--no-less", action="store_true", help="Don't generate LESS")
    font_parser.add_argument("--no-dart", action="store_true", help="Don't generate Dart/Flutter")
    font_parser.add_argument("--no-kotlin", action="store_true", help="Don't generate Kotlin")
    font_parser.add_argument("--no-swift", action="store_true", help="Don't generate SwiftUI")
    font_parser.add_argument("-v", "--verbose", action="store_true")
    
    # Info command
    info_parser = subparsers.add_parser("info", help="Show system information")
    
    args = parser.parse_args()
    
    if args.command == "convert":
        cmd_convert(args)
    elif args.command == "font":
        cmd_font(args)
    elif args.command == "info":
        cmd_info(args)
    else:
        parser.print_help()
        sys.exit(0)


if __name__ == "__main__":
    main()
