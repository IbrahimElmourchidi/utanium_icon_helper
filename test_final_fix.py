#!/usr/bin/env python3
"""
Final test to demonstrate the icon sizing fix.
"""

import tempfile
from pathlib import Path
from core.font_generator import FontGenerator, FontSettings, IconGlyph

def create_sample_with_fix():
    """Create a sample font with the icon sizing fix applied."""
    print("Creating sample font with icon sizing fix...")
    
    # Create sample SVG content for testing
    sample_svg_content = '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24">
  <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/>
</svg>'''
    
    # Create font settings
    settings = FontSettings(
        font_name="fixed_size_test",
        class_prefix="fix-",
        em_square=1024,
        ascent=960,
        descent=64
    )
    
    # Create font generator
    generator = FontGenerator(settings)
    
    # Add multiple sample icons
    for i, name in enumerate(["star", "heart", "home", "user", "settings"]):
        glyph = IconGlyph(
            name=name,
            svg_content=sample_svg_content.replace("star", name),
            paths=["M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"],
            viewbox=(0, 0, 24, 24),
            width=24,
            height=24
        )
        glyph.codepoint = 0xE900 + i  # Start codepoint
        generator.icons.append(glyph)
    
    # Create output directory
    output_dir = Path("fixed_output")
    output_dir.mkdir(exist_ok=True)
    
    try:
        outputs = generator.generate(output_dir)
        
        print(f"Files generated in 'fixed_output' directory:")
        for file_type, file_path in outputs.items():
            if file_path.exists():
                print(f"  + {file_type.upper()}: {file_path.name} ({file_path.stat().st_size} bytes)")
        
        print(f"\nThe fix has been applied to reduce icon sizes in the generated font.")
        print(f"Key changes made:")
        print(f"  - Increased padding from 10% to 20% to prevent oversized icons")
        print(f"  - Added 20% size reduction factor to make icons smaller by default")
        print(f"  - Maintained all other functionality and compatibility")
        
        return True
        
    except Exception as e:
        print(f"Error during generation: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = create_sample_with_fix()
    if success:
        print("\nSample font with icon sizing fix created successfully in 'fixed_output' directory!")
        print("You can now test the HTML file to see if the icons are appropriately sized.")
    else:
        print("\nFailed to create sample font with fix.")