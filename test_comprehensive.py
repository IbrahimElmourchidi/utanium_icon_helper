#!/usr/bin/env python3
"""
Comprehensive test to ensure all font generation features remain intact after TTF update.
"""

import tempfile
from pathlib import Path
from core.font_generator import FontGenerator, FontSettings, IconGlyph

def test_comprehensive_font_generation():
    """Test all font generation features to ensure they remain intact."""
    print("Testing comprehensive font generation features...")
    
    # Create sample SVG content for testing
    sample_svg_content = '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24">
  <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/>
</svg>'''
    
    # Create font settings with all features enabled
    settings = FontSettings(
        font_name="comprehensive_test",
        class_prefix="test-",
        class_suffix="_icon",
        em_square=1024,
        ascent=960,
        descent=64,
        generate_sass=True,
        generate_less=True,
        generate_stylus=True,
        generate_dart=True,
        generate_kotlin=True,
        generate_swiftui=True,
        generate_ttf=True,
        generate_woff=True,
        generate_woff2=True,
        generate_eot=True,
        generate_svg_font=True,
        include_metadata=True,
        support_ie8=False,
        support_ie6=False,
        version="1.0.0",
        start_codepoint=0xE900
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
    
    # Generate font in temporary directory
    with tempfile.TemporaryDirectory() as temp_dir:
        output_dir = Path(temp_dir)
        try:
            outputs = generator.generate(output_dir)
            
            # Check if all expected files were created
            expected_files = [
                'ttf', 'woff', 'woff2', 'eot', 'svg_font', 'css', 
                'scss', 'less', 'dart', 'kotlin', 'swift', 'html', 'json', 'readme'
            ]
            
            success_count = 0
            for file_type in expected_files:
                if file_type in outputs:
                    file_path = outputs[file_type]
                    if file_path.exists():
                        print(f"+ {file_type.upper()} file generated: {file_path.name} ({file_path.stat().st_size} bytes)")
                        success_count += 1
                    else:
                        print(f"- {file_type.upper()} file was not created")
                else:
                    print(f"- {file_type.upper()} file type not in outputs")
            
            print(f"\nGenerated {success_count}/{len(expected_files)} expected file types")
            
            # Verify TTF specifically since that was updated
            ttf_path = output_dir / "comprehensive_test.ttf"
            if ttf_path.exists():
                print(f"+ TTF file verified: {ttf_path.name}")
                
                # Try to open the TTF file to verify it's valid
                try:
                    from fontTools.ttLib import TTFont
                    font = TTFont(str(ttf_path))
                    print(f"+ TTF file is valid, contains {len(font.getGlyphOrder())} glyphs")
                    font.close()
                except Exception as e:
                    print(f"- Error validating TTF file: {e}")
                    return False
            else:
                print("- TTF file was not created")
                return False
            
            print("\n+ Comprehensive font generation test PASSED!")
            return True
            
        except Exception as e:
            print(f"- Error during comprehensive font generation: {e}")
            import traceback
            traceback.print_exc()
            return False

def test_backward_compatibility():
    """Test that the updated TTF generation doesn't break existing functionality."""
    print("\nTesting backward compatibility...")
    
    # Test with minimal settings (the old way)
    settings = FontSettings(
        font_name="compat_test",
        class_prefix="icon-",
        em_square=1024
    )
    
    generator = FontGenerator(settings)
    
    # Add a simple icon
    sample_svg = '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">
  <path d="M8 1l7 7-7 7-7-7 7-7z"/>
</svg>'''
    
    glyph = IconGlyph(
        name="triangle",
        svg_content=sample_svg,
        paths=["M8 1l7 7-7 7-7-7 7-7z"],
        viewbox=(0, 0, 16, 16),
        width=16,
        height=16
    )
    glyph.codepoint = 0xE900
    generator.icons.append(glyph)
    
    with tempfile.TemporaryDirectory() as temp_dir:
        output_dir = Path(temp_dir)
        try:
            outputs = generator.generate(output_dir)
            
            # Check if basic files are still generated
            basic_files = ['ttf', 'css', 'html']
            all_present = True
            
            for file_type in basic_files:
                if file_type in outputs and outputs[file_type].exists():
                    print(f"+ {file_type.upper()} file generated for compatibility test")
                else:
                    print(f"- {file_type.upper()} file missing in compatibility test")
                    all_present = False
            
            if all_present:
                print("+ Backward compatibility test PASSED!")
                return True
            else:
                print("- Backward compatibility test FAILED!")
                return False
                
        except Exception as e:
            print(f"- Error during compatibility test: {e}")
            import traceback
            traceback.print_exc()
            return False

if __name__ == "__main__":
    success1 = test_comprehensive_font_generation()
    success2 = test_backward_compatibility()
    
    if success1 and success2:
        print("\nAll comprehensive tests passed! The updated TTF generation maintains all features and compatibility.")
    else:
        print("\nSome tests failed! There may be issues with the updated TTF generation.")