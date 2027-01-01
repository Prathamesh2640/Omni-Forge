"""The bundled design assets must exist and stay themeable and offline."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from shared.constants import APP_ROOT, ASSETS_DIR

_MANIFESTS = sorted((APP_ROOT / "modules").rglob("manifest.json"))
_STYLESHEETS = sorted((Path(ASSETS_DIR) / "astryx").glob("*.css"))


@pytest.mark.parametrize("manifest", _MANIFESTS, ids=lambda p: p.parent.name)
def test_module_icons_exist_and_follow_the_theme(manifest: Path) -> None:
    """A hard-coded stroke would stay one colour on every theme."""
    icon = APP_ROOT / json.loads(manifest.read_text(encoding="utf-8"))["icon"]
    markup = icon.read_text(encoding="utf-8")
    assert "currentColor" in markup
    assert not re.search(r'(stroke|fill)="#', markup)


@pytest.mark.parametrize("sheet", _STYLESHEETS, ids=lambda p: p.name)
def test_stylesheets_only_load_local_files(sheet: Path) -> None:
    """Nothing in the UI may reach the network (rule C-01)."""
    for target in re.findall(r"url\(['\"]?([^'\")]+)", sheet.read_text(encoding="utf-8")):
        assert (sheet.parent / target).is_file(), target
