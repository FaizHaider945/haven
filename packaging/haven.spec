# PyInstaller recipe for Haven.exe.  Used by build.ps1:  pyinstaller packaging\haven.spec
#
# Choices that keep antivirus programs calm (fewer "false alarm" virus warnings):
#  - one folder, not one file: one-file .exes unpack themselves into a temp folder at
#    start-up, which looks like malware behaviour to many scanners.
#  - no UPX compression: packed .exes are a classic malware trick.
#  - full version information (name, company, description) inside the .exe.
#  - no hidden downloads, no admin rights, no changes outside Haven's own folders.
import os
import re

ROOT = os.path.dirname(SPECPATH)
PKG = os.path.join(ROOT, "haven")

with open(os.path.join(PKG, "__init__.py"), encoding="utf-8") as f:
    VERSION = re.search(r'__version__ = "([^"]+)"', f.read()).group(1)
nums = tuple(int(n) for n in VERSION.split(".")) + (0,) * (4 - len(VERSION.split(".")))

from PyInstaller.utils.win32.versioninfo import (  # noqa: E402
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct, VSVersionInfo)

version_info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=nums, prodvers=nums),
    kids=[
        StringFileInfo([StringTable("040904B0", [
            StringStruct("CompanyName", "Haven project"),
            StringStruct("FileDescription", "Haven - private, offline self-help companion"),
            StringStruct("FileVersion", VERSION),
            StringStruct("InternalName", "Haven"),
            StringStruct("OriginalFilename", "Haven.exe"),
            StringStruct("ProductName", "Haven"),
            StringStruct("ProductVersion", VERSION),
            StringStruct("LegalCopyright", "Haven project"),
        ])]),
        VarFileInfo([VarStruct("Translation", [1033, 1200])]),
    ],
)
os.makedirs(os.path.join(ROOT, "build"), exist_ok=True)
VERSION_FILE = os.path.join(ROOT, "build", "version_info.txt")
with open(VERSION_FILE, "w", encoding="utf-8") as f:
    f.write(str(version_info))

datas = [
    (os.path.join(PKG, "web"), "haven/web"),
    (os.path.join(PKG, "knowledge_base"), "haven/knowledge_base"),
    (os.path.join(PKG, "helplines.json"), "haven"),
]

# Natural voices (Kokoro): bundle the voice engine and its helpers if they are installed.
from PyInstaller.utils.hooks import collect_all  # noqa: E402
extra_datas, extra_bins, extra_hidden = [], [], []
for pkg in ("kokoro_onnx", "onnxruntime", "espeakng_loader", "phonemizer", "language_tags", "segments", "csvw"):
    try:
        d, b, h = collect_all(pkg)
        extra_datas += d
        extra_bins += b
        extra_hidden += h
    except Exception:
        pass

a = Analysis(
    [os.path.join(SPECPATH, "launcher.py")],
    pathex=[ROOT],
    datas=datas + extra_datas,
    binaries=extra_bins,
    hiddenimports=extra_hidden + ["haven.webapp", "haven.app", "webview.platforms.edgechromium",
                   "webview.platforms.winforms", "clr"],
    excludes=["PyQt5", "PyQt6", "PySide2", "PySide6", "gi", "matplotlib",
              "IPython", "pytest", "playwright"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="Haven",
    icon=os.path.join(SPECPATH, "haven.ico"),
    version=VERSION_FILE,
    console=False,
    upx=False,
    strip=False,
    debug=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="Haven", upx=False, strip=False)
