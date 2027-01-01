"""Tests for the writable-data-root resolution (RFC-free, shared/ change)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

import shared.constants as constants
from shared.constants import _resolve_app_root, _resolve_data_root, ensure_data_dirs


def _freeze(monkeypatch: pytest.MonkeyPatch, platform: str) -> None:
    """Make the resolver believe it is a frozen build on *platform*."""
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "platform", platform)


class TestDataRoot:
    def test_source_checkout_uses_the_app_root(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Unfrozen, writes stay in the repo tree exactly as before."""
        monkeypatch.setattr(sys, "frozen", False, raising=False)
        assert _resolve_data_root() == _resolve_app_root()

    def test_frozen_windows_uses_localappdata(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        _freeze(monkeypatch, "win32")
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
        assert _resolve_data_root() == tmp_path / "OmniForge"

    def test_frozen_macos_uses_application_support(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _freeze(monkeypatch, "darwin")
        expected = Path.home() / "Library" / "Application Support" / "OmniForge"
        assert _resolve_data_root() == expected

    def test_frozen_linux_honours_xdg_data_home(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        _freeze(monkeypatch, "linux")
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
        assert _resolve_data_root() == tmp_path / "omniforge"

    def test_frozen_linux_falls_back_to_local_share(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _freeze(monkeypatch, "linux")
        monkeypatch.delenv("XDG_DATA_HOME", raising=False)
        assert _resolve_data_root() == Path.home() / ".local" / "share" / "omniforge"


class TestAppRoot:
    def test_frozen_reads_from_meipass_not_the_exe_folder(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """Bundled modules/assets live in _MEIPASS (PyInstaller's _internal),
        not next to the executable — reading the exe folder finds no modules."""
        internal = tmp_path / "_internal"
        monkeypatch.setattr(sys, "frozen", True, raising=False)
        monkeypatch.setattr(sys, "_MEIPASS", str(internal), raising=False)
        assert _resolve_app_root() == internal

    def test_source_checkout_reads_from_the_repo_root(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(sys, "frozen", False, raising=False)
        assert (_resolve_app_root() / "shared" / "constants.py").is_file()


class TestEnsureDataDirs:
    def test_creates_the_whole_writable_tree(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        targets = {
            "EXPORTS_DIR": tmp_path / "exports",
            "TEMP_DIR": tmp_path / "temp",
            "DATA_DIR": tmp_path / "data",
            "LOG_DIR": tmp_path / "data" / "logs",
            "RECYCLE_DIR": tmp_path / "data" / "recycle",
        }
        for name, path in targets.items():
            monkeypatch.setattr(constants, name, str(path))

        ensure_data_dirs()

        for path in targets.values():
            assert path.is_dir()

    def test_is_idempotent(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        monkeypatch.setattr(constants, "EXPORTS_DIR", str(tmp_path / "exports"))
        ensure_data_dirs()
        ensure_data_dirs()  # must not raise on an existing tree
        assert (tmp_path / "exports").is_dir()
