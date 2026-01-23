# Binaries Folder

This folder contains platform-specific binaries for Potrace and MkBitmap.

## Required Files

Place the appropriate binaries in this folder based on your operating system:

### Windows
- `potrace.exe` - Main tracing tool
- `mkbitmap.exe` - Bitmap preprocessing tool (optional)

### macOS
- `potrace_mac` - Main tracing tool
- `mkbitmap_mac` - Bitmap preprocessing tool (optional)

### Linux
- `potrace_linux` - Main tracing tool
- `mkbitmap_linux` - Bitmap preprocessing tool (optional)

## Download Sources

You can download the Potrace binaries from:
- **Official Website**: https://potrace.sourceforge.net/#downloading
- **GitHub Releases**: https://github.com/skyrpex/potrace

### Windows
1. Download `potrace-X.XX.win64.zip` from the official website
2. Extract `potrace.exe` and `mkbitmap.exe` to this folder

### macOS
1. Install via Homebrew: `brew install potrace`
2. Copy the binaries: 
   ```bash
   cp $(which potrace) ./potrace_mac
   cp $(which mkbitmap) ./mkbitmap_mac
   ```
   
Or download pre-compiled binaries and rename them.

### Linux
1. Install via package manager: `sudo apt install potrace`
2. Copy the binaries:
   ```bash
   cp $(which potrace) ./potrace_linux
   cp $(which mkbitmap) ./mkbitmap_linux
   ```

Or download pre-compiled binaries and rename them.

## Permissions

On macOS and Linux, ensure the binaries are executable:
```bash
chmod +x potrace_mac mkbitmap_mac
chmod +x potrace_linux mkbitmap_linux
```

## Fallback

If binaries are not found in this folder, the application will attempt to use 
system-installed versions from your PATH.
