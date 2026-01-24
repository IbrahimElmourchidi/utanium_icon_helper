# -*- mode: python ; coding: utf-8 -*-
"""
Optimized PyInstaller spec file for Utanium Icon Helper
========================================================
Uses --onedir mode for FAST startup times (no extraction delay).

Build command:
    pyinstaller UtaniumIconHelper.spec

Output will be in: dist/UtaniumIconHelper/
Then use Inno Setup with installer.iss to create the installer.
"""

block_cipher = None

# Exclude heavy unused PyQt6 modules to reduce size and startup time
excluded_modules = [
    'PyQt6.QtWebEngine',
    'PyQt6.QtWebEngineCore',
    'PyQt6.QtWebEngineWidgets',
    'PyQt6.QtMultimedia',
    'PyQt6.QtMultimediaWidgets',
    'PyQt6.QtBluetooth',
    'PyQt6.QtNetwork',
    'PyQt6.QtNetworkAuth',
    'PyQt6.QtSql',
    'PyQt6.Qt3DCore',
    'PyQt6.Qt3DRender',
    'PyQt6.Qt3DInput',
    'PyQt6.Qt3DLogic',
    'PyQt6.Qt3DAnimation',
    'PyQt6.Qt3DExtras',
    'PyQt6.QtQuick',
    'PyQt6.QtQuick3D',
    'PyQt6.QtQuickWidgets',
    'PyQt6.QtQml',
    'PyQt6.QtPositioning',
    'PyQt6.QtLocation',
    'PyQt6.QtSensors',
    'PyQt6.QtSerialPort',
    'PyQt6.QtTest',
    'PyQt6.QtHelp',
    'PyQt6.QtPdf',
    'PyQt6.QtPdfWidgets',
    'PyQt6.QtCharts',
    'PyQt6.QtDataVisualization',
    'PyQt6.QtRemoteObjects',
    'PyQt6.QtTextToSpeech',
    # Exclude unused standard library modules
    'tkinter',
    'unittest',
    'test',
    'distutils',
    'lib2to3',
    'idlelib',
    'xmlrpc',
    'pydoc',
    'doctest',
]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[('bin', 'bin')],
    hiddenimports=[
        'PyQt6.QtCore',
        'PyQt6.QtGui',
        'PyQt6.QtWidgets',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excluded_modules,
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],  # Empty - binaries go to COLLECT for --onedir mode
    exclude_binaries=True,  # THIS enables --onedir mode (fast startup)
    name='UtaniumIconHelper',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,  # Set to 'icon.ico' if you have an icon file
)

# COLLECT step - this is what makes it --onedir mode
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='UtaniumIconHelper',
)
