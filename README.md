# Utanium Icon Helper

A professional-grade tool for converting PNG icons to high-quality SVG files and generating icon fonts for web and mobile platforms. **Complete IcoMoon replacement** with extended support for Flutter, Kotlin, and SwiftUI.

![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)
![License MIT](https://img.shields.io/badge/license-MIT-green.svg)
![Platform Windows/macOS/Linux](https://img.shields.io/badge/platform-Windows%20|%20macOS%20|%20Linux-lightgrey.svg)

## Features

### PNG to SVG Conversion
- **Potrace Algorithm** - Same high-quality vectorization as Inkscape
- **Batch Processing** - Convert entire folders of icons
- **Live Preview** - See results before converting
- **Customizable Settings** - Threshold, smoothness, speckle filtering, and more
- **Profile System** - Save and reuse your preferred settings

### Icon Font Generation (IcoMoon Alternative)
- **All IcoMoon Features** - Complete feature parity
- **Font Formats** - TTF, WOFF, WOFF2, EOT, SVG Font
- **Stylesheets** - CSS, SCSS, LESS, Stylus
- **Mobile Platforms** - Flutter/Dart, Kotlin/Android, SwiftUI/iOS
- **Demo Page** - Auto-generated HTML reference

### Extended Platform Support
| Platform | Output | Usage |
|----------|--------|-------|
| Web | CSS, SCSS, LESS | `<i class="icon-name"></i>` |
| Flutter | Dart class | `Icon(MyIcons.name)` |
| Android | Kotlin object | `Text(MyIcons.NAME)` |
| iOS | Swift enum | `MyIcons.name.image` |

## Building on Different Platforms

### Windows
```bash
# Clone the repository
git clone https://github.com/IbrahimElmourchidi/utanium_icon_helper.git
cd utanium_icon_helper

# Install dependencies
pip install -r requirements.txt

# Install the package
pip install -e .
```

### Building Standalone Executable (Windows)

Create a distributable application with fast startup times using the optimized build process:

#### Step 1: Build with PyInstaller

```bash
# Install PyInstaller
pip install pyinstaller

# Build using the optimized spec file (uses --onedir for fast startup)
pyinstaller UtaniumIconHelper.spec
```

The output will be in `dist/UtaniumIconHelper/` folder.

#### Step 2: Create Installer (Recommended)

For professional distribution, create an installer using Inno Setup:

1. Download and install [Inno Setup](https://jrsoftware.org/isdl.php)
2. Open `installer.iss` in Inno Setup Compiler
3. Click **Build > Compile**
4. The installer will be created in `Output/UtaniumIconHelper_Setup_2.0.0.exe`

The installer provides:
- One-click installation to Program Files
- Start Menu and Desktop shortcuts
- Clean uninstaller
- Fast app startup (no extraction delay)

#### Why This Approach is Faster

| Method | Startup Time | Why |
|--------|-------------|-----|
| `--onefile` | Slow (3-10s) | Extracts all files to temp folder on every launch |
| `--onedir` + Installer | Fast (<1s) | Files are pre-installed, runs directly |

### Profile Storage

Profiles are stored in the `profiles/` folder next to the executable:
- The installer creates this folder automatically
- Profiles persist between application runs
- When running from source, profiles work in the project directory

### macOS
```bash
# Clone the repository
git clone https://github.com/IbrahimElmourchidi/utanium_icon_helper.git
cd utanium_icon_helper

# Install dependencies
pip install -r requirements.txt

# Install the package
pip install -e .
```

### Linux
```bash
# Clone the repository
git clone https://github.com/IbrahimElmourchidi/utanium_icon_helper.git
cd utanium_icon_helper

# Install dependencies
pip install -r requirements.txt

# Install the package
pip install -e .
```

## Usage

### GUI Application
```bash
python main.py
```

The GUI provides two tabs:
1. **PNG → SVG Converter** - Convert PNG icons to SVG
2. **Icon Font Generator** - Generate fonts from SVG files

### Command Line

#### Convert PNG to SVG
```bash
# Basic usage
python cli.py convert ./icons

# With custom output
python cli.py convert ./icons -o ./svgs

# High quality preset
python cli.py convert ./icons --preset high

# Convert and generate font
python cli.py convert ./icons --font --font-name myicons
```

#### Generate Icon Font
```bash
# Basic usage
python cli.py font ./svgs

# Custom settings
python cli.py font ./svgs -n myicons --prefix "mi-" -o ./output

# Skip certain outputs
python cli.py font ./svgs --no-dart --no-kotlin
```

#### Check System
```bash
python cli.py info
```

## Prerequisites

The tool includes Potrace binaries in the `bin/` folder for all major platforms:
- `potrace.exe` - Windows
- `potrace_mac` - macOS
- `potrace_linux` - Linux

The application will automatically detect and use the appropriate binary from the `bin/` folder. No external installation of Potrace is required.

For font generation, you may need to install additional dependencies:
```bash
pip install fonttools brotli
```

## License

MIT License - see LICENSE file.

## Git Configuration

To avoid committing generated files to your repository, create a `.gitignore` file with:

```
# Output folders
output/
outputs/
generated/
dist/
build/

# Generated fonts and icons
*.ttf
*.woff
*.woff2
*.eot
*.svg
*.css
*.scss
*.less
*.styl
*.dart
*.kt
*.swift
*.json
*.html
*.zip

# Temporary files
*.tmp
*.temp
.DS_Store
Thumbs.db

# Virtual environment
venv/
env/
.venv/