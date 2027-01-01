# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller build spec for OmniForge (Windows, onedir).

Run with:  pyinstaller omniforge.spec   (or `make build`)
Output:    dist/OmniForge/OmniForge.exe

Two things make this app non-trivial to freeze:

1. **Dynamic module discovery.** ``core/registry.py`` walks
   ``APP_ROOT/modules/**/manifest.json`` on disk *and* ``importlib.import_module``s
   each package. So the modules must be BOTH importable (frozen into the archive
   via hiddenimports) AND have their ``manifest.json`` present on disk next to the
   executable (shipped as data). ``collect_submodules('modules')`` covers the
   import side; the manifest loop below covers the disk side.

2. **NiceGUI ships a large static tree** (Vue, Quasar, Tailwind, fonts) plus native
   Quasar components. ``collect_all('nicegui')`` gathers all of it.
"""
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_submodules

_PROJECT = Path(SPECPATH)
# The bare `pyinstaller` command does not put the project on sys.path (only
# `python -m PyInstaller` does), and collect_submodules() then finds nothing.
sys.path.insert(0, str(_PROJECT))


def _not_tests(name: str) -> bool:
    """Keep every submodule except the test packages (they pull pytest)."""
    return ".tests" not in name and not name.endswith(".tests")


# ─── NiceGUI: static files, native components, submodules ──────────────────────
nicegui_datas, nicegui_binaries, nicegui_hidden = collect_all("nicegui")

# ─── Our plugin modules: freeze the code, ship the manifests ───────────────────
module_hidden = collect_submodules("modules", filter=_not_tests)
if not module_hidden:
    raise SystemExit("omniforge.spec: no feature modules found - refusing to build an empty app")
manifest_datas = [
    (str(p), str(p.parent.relative_to(_PROJECT)))
    for p in (_PROJECT / "modules").rglob("manifest.json")
]

# ─── Everything else ───────────────────────────────────────────────────────────
hiddenimports = (
    nicegui_hidden
    + module_hidden
    + collect_submodules("uvicorn")
    + collect_submodules("pygments")  # document_suite highlights code via pygments
    + ["pymupdf", "fitz", "PIL._tkinter_finder"]
)

datas = (
    nicegui_datas
    + manifest_datas
    + [("assets", "assets")]
    + collect_data_files("pillow_heif")
)

binaries = nicegui_binaries


a = Analysis(
    ["app.py"],
    pathex=[str(_PROJECT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    # Trim weight the app never uses. The parked tiers are not on the import
    # graph, but excluding them keeps a stray import from dragging them in.
    excludes=["_deferred", "pytest", "matplotlib", "numpy.testing"],
    noarchive=False,
)

pyz = PYZ(a.pure)

# The bootloader paints this the instant the .exe launches — before Python is
# ready — so the ~3s import cost happens behind it. shared/splash.py closes it
# via ``pyi_splash.close()`` once the shell renders.
splash = Splash(
    str(_PROJECT / "assets" / "splash.png"),
    binaries=a.binaries,
    datas=a.datas,
    always_on_top=True,
)

exe = EXE(
    pyz,
    a.scripts,
    splash,                     # splash resources travel with the exe
    [],
    exclude_binaries=True,      # onedir: binaries are gathered by COLLECT
    name="OmniForge",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,              # GUI app — no console window (file logging remains)
    disable_windowed_traceback=False,
    icon=str(_PROJECT / "assets" / "omniforge.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    splash.binaries,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="OmniForge",
)
