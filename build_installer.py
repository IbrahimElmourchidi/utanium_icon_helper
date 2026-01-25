#!/usr/bin/env python3
"""
Build script for Utanium Icon Helper Windows Installer
=======================================================

This script automates the complete build process:
1. Builds the application using PyInstaller
2. Creates the installer using Inno Setup

Requirements:
- PyInstaller: pip install pyinstaller
- Inno Setup: https://jrsoftware.org/isdl.php (must be installed)

Usage:
    python build_installer.py
"""

import subprocess
import sys
import shutil
from pathlib import Path


def find_inno_setup():
    """Find Inno Setup compiler path."""
    common_paths = [
        r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        r"C:\Program Files\Inno Setup 6\ISCC.exe",
        r"C:\Program Files (x86)\Inno Setup 5\ISCC.exe",
        r"C:\Program Files\Inno Setup 5\ISCC.exe",
    ]

    for path in common_paths:
        if Path(path).exists():
            return path

    # Try to find via PATH
    iscc = shutil.which("ISCC")
    if iscc:
        return iscc

    return None


def main():
    project_dir = Path(__file__).parent
    spec_file = project_dir / "UtaniumIconHelper.spec"
    iss_file = project_dir / "installer.iss"
    dist_dir = project_dir / "dist"

    print("=" * 60)
    print("Utanium Icon Helper - Build Installer")
    print("=" * 60)

    # Step 1: Clean previous builds
    print("\n[1/3] Cleaning previous builds...")
    if dist_dir.exists():
        shutil.rmtree(dist_dir)
    build_dir = project_dir / "build"
    if build_dir.exists():
        shutil.rmtree(build_dir)
    print("  Done.")

    # Step 2: Build with PyInstaller
    print("\n[2/3] Building application with PyInstaller...")
    try:
        result = subprocess.run(
            [sys.executable, "-m", "PyInstaller", str(spec_file)],
            cwd=project_dir,
            check=True
        )
        print("  PyInstaller build completed.")
    except subprocess.CalledProcessError as e:
        print(f"  ERROR: PyInstaller failed with code {e.returncode}")
        sys.exit(1)
    except FileNotFoundError:
        print("  ERROR: PyInstaller not found. Install with: pip install pyinstaller")
        sys.exit(1)

    # Verify build output
    app_dir = dist_dir / "UtaniumIconHelper"
    if not app_dir.exists():
        print(f"  ERROR: Expected output not found: {app_dir}")
        sys.exit(1)

    # Step 3: Build installer with Inno Setup
    print("\n[3/3] Creating installer with Inno Setup...")
    iscc_path = find_inno_setup()

    if not iscc_path:
        print("  WARNING: Inno Setup not found!")
        print("  Download from: https://jrsoftware.org/isdl.php")
        print(f"\n  The application was built successfully at:")
        print(f"    {app_dir}")
        print("\n  To create the installer manually:")
        print(f"    1. Open {iss_file} in Inno Setup Compiler")
        print("    2. Click Build > Compile")
        sys.exit(0)

    try:
        result = subprocess.run(
            [iscc_path, str(iss_file)],
            cwd=project_dir,
            check=True
        )
        print("  Installer created successfully.")
    except subprocess.CalledProcessError as e:
        print(f"  ERROR: Inno Setup failed with code {e.returncode}")
        sys.exit(1)

    # Show result
    output_dir = project_dir / "Output"
    installers = list(output_dir.glob("*.exe")) if output_dir.exists() else []

    print("\n" + "=" * 60)
    print("BUILD COMPLETE!")
    print("=" * 60)

    if installers:
        print(f"\nInstaller created:")
        for installer in installers:
            size_mb = installer.stat().st_size / (1024 * 1024)
            print(f"  {installer.name} ({size_mb:.1f} MB)")
        print(f"\nLocation: {output_dir}")

    print(f"\nApplication folder: {app_dir}")


if __name__ == "__main__":
    main()
