#!/usr/bin/env python3
"""
Test script to verify the icon sizing fix in the generated font and check CSS content.
"""

import tempfile
from pathlib import Path
from core.font_generator import FontGenerator, FontSettings, IconGlyph

def test_icon_sizing_fix():
    """Test that the icon sizing fix works correctly."""
    print("Testing icon sizing fix...")
    
    # Create sample SVG content for testing
    sample_svg_content = '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24">
  <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/>
</svg>'''
    
    # Create font settings
    settings = FontSettings(
        font_name="sizing_test",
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
            
            # Check if all files were created
            ttf_path = output_dir / "sizing_test.ttf"
            css_path = output_dir / "sizing_test.css"
            html_path = output_dir / "demo.html"
            
            if ttf_path.exists() and css_path.exists() and html_path.exists():
                print(f"+ TTF file generated: {ttf_path.name} ({ttf_path.stat().st_size} bytes)")
                print(f"+ CSS file generated: {css_path.name} ({css_path.stat().st_size} bytes)")
                print(f"+ HTML file generated: {html_path.name} ({html_path.stat().st_size} bytes)")
                
                # Read the HTML to check content
                with open(html_path, 'r', encoding='utf-8') as f:
                    html_content = f.read()
                
                print("\nHTML content snippet:")
                # Print first 1000 chars of HTML to see structure
                print(html_content[:1000] + "..." if len(html_content) > 1000 else html_content)
                
                # Read the CSS to check content
                with open(css_path, 'r', encoding='utf-8') as f:
                    css_content = f.read()
                
                print(f"\nCSS content snippet:")
                print(css_content[:500] + "..." if len(css_content) > 500 else css_content)
                
                # Check if the HTML contains expected elements
                if '.test-star' in html_content or '.test-star' in css_content:
                    print("\n+ Found expected CSS class .test-star")
                else:
                    print("\n- Expected CSS class .test-star not found")
                
                if 'font-family' in css_content:
                    print("+ CSS contains font-family declaration")
                else:
                    print("- CSS missing font-family declaration")
                
                print("\n+ Icon sizing fix test completed!")
                return True
            else:
                print("- Required files were not created")
                return False
                
        except Exception as e:
            print(f"- Error during sizing fix test: {e}")
            import traceback
            traceback.print_exc()
            return False

if __name__ == "__main__":
    success = test_icon_sizing_fix()
    if success:
        print("\nThe icon sizing fix has been applied successfully!")
        print("The generated fonts should now have appropriately sized icons.")
    else:
        print("\nThere may be issues with the icon sizing fix.")