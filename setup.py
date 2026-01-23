#!/usr/bin/env python3
"""
Setup script for PNG to SVG Converter & Icon Font Generator.
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README
readme_path = Path(__file__).parent / "README.md"
long_description = readme_path.read_text(encoding="utf-8") if readme_path.exists() else ""

setup(
    name="utanium-icon-helper",
    version="2.0.0",
    description="Professional PNG to SVG converter and icon font generator - Complete IcoMoon replacement",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Utanium",
    license="MIT",
    python_requires=">=3.8",
    packages=find_packages(),
    install_requires=[
        "PyQt6>=6.4.0",
        "Pillow>=9.0.0",
        "numpy>=1.21.0",
    ],
    extras_require={
        "fonts": [
            "fonttools>=4.38.0",
            "brotli>=1.0.9",  # For WOFF2 compression
        ],
        "fallback": [
            "scikit-image>=0.19.0",
            "scipy>=1.7.0",
        ],
        "full": [
            "fonttools>=4.38.0",
            "brotli>=1.0.9",
            "scikit-image>=0.19.0",
            "scipy>=1.7.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "png2svg=cli:main",
            "iconfont=cli:main",
        ],
        "gui_scripts": [
            "png2svg-gui=main:main",
            "iconfont-gui=main:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: X11 Applications :: Qt",
        "Intended Audience :: Developers",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Multimedia :: Graphics :: Graphics Conversion",
        "Topic :: Software Development :: Build Tools",
    ],
    keywords="png svg converter icons icomoon potrace vector graphics font ttf woff flutter kotlin swiftui",
)
