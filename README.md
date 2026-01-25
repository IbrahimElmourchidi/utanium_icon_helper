# Utanium Icon Helper

A professional-grade tool for converting PNG icons to high-quality SVG files and generating icon fonts for web and mobile platforms. **Complete IcoMoon replacement** with extended support for Flutter, Kotlin, and SwiftUI.

![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)
![License MIT](https://img.shields.io/badge/license-MIT-green.svg)
![Platform Windows/macOS/Linux](https://img.shields.io/badge/platform-Windows%20|%20macOS%20|%20Linux-lightgrey.svg)
[![GitHub Release](https://img.shields.io/github/v/release/IbrahimElmourchidi/utanium_icon_helper)](https://github.com/IbrahimElmourchidi/utanium_icon_helper/releases)

## Download

### Windows

Download the latest release from the [Releases page](https://github.com/IbrahimElmourchidi/utanium_icon_helper/releases):

| Download | Description |
|----------|-------------|
| **UtaniumIconHelper_Setup_x.x.x.exe** | Windows Installer (Recommended) |
| **UtaniumIconHelper-Windows-Portable.zip** | Portable version (no installation) |

**Installation:**
1. Download the installer (`.exe`)
2. Run the installer and follow the prompts
3. Launch from Start Menu or Desktop shortcut

### macOS / Linux

Currently, pre-built binaries are available for Windows only. For macOS and Linux, please build from source (see below).

## Features

### PNG to SVG Conversion
- **Potrace Algorithm** - Same high-quality vectorization as Inkscape
- **Batch Processing** - Convert entire folders of icons
- **Live Preview** - See results before converting
- **Customizable Settings** - Threshold, smoothness, speckle filtering, and more
- **Profile System** - Save and reuse your preferred settings
- **Skip Duplicates** - Automatically skip numbered variants (e.g., icon-1, icon-2)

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

## Building from Source

### Requirements
- Python 3.8+
- pip

### Windows / macOS / Linux

```bash
# Clone the repository
git clone https://github.com/IbrahimElmourchidi/utanium_icon_helper.git
cd utanium_icon_helper

# Install dependencies
pip install -r requirements.txt

# Run the application
python main.py
```

## Building Windows Installer

To build the Windows installer for distribution:

### Quick Build (Automated)

```bash
# Install build dependencies
pip install pyinstaller

# Run the build script
python build_installer.py
```

This will:
1. Build the application with PyInstaller
2. Create the installer with Inno Setup (if installed)
3. Output the installer to `Output/UtaniumIconHelper_Setup_x.x.x.exe`

### Manual Build

#### Step 1: Build with PyInstaller

```bash
pip install pyinstaller
pyinstaller UtaniumIconHelper.spec
```

The output will be in `dist/UtaniumIconHelper/` folder.

#### Step 2: Create Installer with Inno Setup

1. Download and install [Inno Setup](https://jrsoftware.org/isdl.php)
2. Open `installer.iss` in Inno Setup Compiler
3. Click **Build > Compile**
4. The installer will be created in `Output/UtaniumIconHelper_Setup_2.0.0.exe`

### Why Installer vs Single-file EXE?

| Method | Startup Time | Why |
|--------|-------------|-----|
| `--onefile` | Slow (3-10s) | Extracts all files to temp folder on every launch |
| `--onedir` + Installer | Fast (<1s) | Files are pre-installed, runs directly |

## Creating a Release

Releases are built automatically via GitHub Actions when you push a version tag:

```bash
# Tag a new version
git tag v2.1.0
git push origin v2.1.0
```

This will trigger the build workflow which:
1. Builds the Windows application
2. Creates the installer
3. Creates a portable ZIP
4. Publishes a GitHub Release with both artifacts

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

The application will automatically detect and use the appropriate binary. No external installation required.

For font generation, install additional dependencies:
```bash
pip install fonttools brotli
```

## Profile Storage

Profiles are stored in the `profiles/` folder next to the executable:
- The installer creates this folder automatically
- Profiles persist between application runs
- When running from source, profiles are stored in the project directory

## License

MIT License - see LICENSE file.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Git Configuration

To avoid committing generated files, the `.gitignore` includes:

```
# Output folders
output/
dist/
build/
Output/

# Generated fonts and icons
*.ttf
*.woff
*.woff2
*.eot

# Temporary files
*.tmp
*.temp
```
