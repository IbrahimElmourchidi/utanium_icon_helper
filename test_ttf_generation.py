#!/usr/bin/env python3
"""
Test script to verify the updated TTF generation functionality.
"""

import tempfile
from pathlib import Path
from core.font_generator import FontGenerator, FontSettings, IconGlyph

def test_ttf_generation():
    """Test the updated TTF generation functionality."""
    print("Testing TTF generation with updated logic...")
    
    # Create sample SVG content for testing
    sample_svg_content = '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24">
  <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/>
</svg>'''
    
    # Create font settings
    settings = FontSettings(
        font_name="test_font",
        class_prefix="test-",
        em_square=1024,
        ascent=960,
        descent=64
    )
    
    # Create font generator
    generator = FontGenerator(settings)
    
    # Add a sample icon
    glyph = IconGlyph(
        name="star",
        svg_content=sample_svg_content,
        paths=["M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"],
        viewbox=(0, 0, 24, 24),
        width=24,
        height=24
    )
    glyph.codepoint = 0xE900  # Start codepoint
    generator.icons.append(glyph)
    
    # Generate font in temporary directory
    with tempfile.TemporaryDirectory() as temp_dir:
        output_dir = Path(temp_dir)
        try:
            outputs = generator.generate(output_dir)
            
            # Check if TTF file was created
            ttf_path = output_dir / "test_font.ttf"
            if ttf_path.exists():
                print(f"+ TTF file generated successfully: {ttf_path}")
                print(f"+ File size: {ttf_path.stat().st_size} bytes")

                # Check other generated files
                for file_type, file_path in outputs.items():
                    if file_path.exists():
                        print(f"+ {file_type.upper()} file: {file_path.name} ({file_path.stat().st_size} bytes)")

                print("\n+ TTF generation test PASSED!")
                return True
            else:
                print("- TTF file was not created")
                return False
                
        except Exception as e:
            print(f"- Error during TTF generation: {e}")
            import traceback
            traceback.print_exc()
            return False

if __name__ == "__main__":
    success = test_ttf_generation()
    if success:
        print("\nAll tests passed! The updated TTF generation is working correctly.")
    else:
        print("\nTests failed! There may be issues with the updated TTF generation.")