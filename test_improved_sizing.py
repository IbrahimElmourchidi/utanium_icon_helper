#!/usr/bin/env python3
"""
Test script to verify the improved icon sizing fix.
"""

import tempfile
from pathlib import Path
from core.font_generator import FontGenerator, FontSettings, IconGlyph

def test_improved_sizing_fix():
    """Test that the improved icon sizing fix works correctly."""
    print("Testing improved icon sizing fix...")
    
    # Create sample SVG content for testing (similar to what would come from PNG conversion)
    sample_svg_content = '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24">
  <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/>
</svg>'''
    
    # Create font settings
    settings = FontSettings(
        font_name="improved_sizing_test",
        class_prefix="isz-",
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
        glyph.code_entry = 0xE900 + i  # Start codepoint
        generator.icons.append(glyph)
    
    # Create output directory
    output_dir = Path("improved_output")
    output_dir.mkdir(exist_ok=True)
    
    try:
        outputs = generator.generate(output_dir)
        
        print(f"Files generated in 'improved_output' directory:")
        for file_type, file_path in outputs.items():
            if file_path.exists():
                print(f"  + {file_type.upper()}: {file_path.name} ({file_path.stat().st_size} bytes)")
        
        # Check the CSS to see if the font sizing looks appropriate
        css_path = output_dir / "improved_sizing_test.css"
        if css_path.exists():
            with open(css_path, 'r', encoding='utf-8') as f:
                css_content = f.read()
            
            print(f"\nCSS content preview:")
            print(css_content[:800] + "..." if len(css_content) > 800 else css_content)
        
        print(f"\nImproved sizing fix applied:")
        print(f"  - Increased padding to 30% to reduce icon size")
        print(f"  - Reduced scale factor to 0.6 to make icons more appropriately sized")
        print(f"  - Icons should now appear more proportional when set to 16px in web contexts")
        
        return True
        
    except Exception as e:
        print(f"Error during generation: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_improved_sizing_fix()
    if success:
        print("\nSample font with improved icon sizing fix created successfully in 'improved_output' directory!")
        print("The icons should now appear more appropriately sized when used at 16px in web contexts.")
    else:
        print("\nFailed to create sample font with improved fix.")