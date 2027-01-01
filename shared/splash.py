"""Startup splash — instant visual feedback while the app loads.

Importing NiceGUI costs roughly three seconds, which the user would otherwise
spend looking at nothing before the window appears. Showing a splash *before*
that import makes startup feel immediate.

Two backends, chosen automatically, both strictly best-effort — a splash must
never be the reason the application fails to start:

- **Frozen (PyInstaller):** the real splash is declared in ``omniforge.spec`` and
  painted by the bootloader the instant the executable launches, before Python is
  even ready. Here we only *close* it (``pyi_splash.close()``).
- **Source checkout:** a borderless Tk window in a daemon thread, torn down once
  the UI has rendered (or after a failsafe timeout, so an error during startup
  never strands it on screen).
"""
from __future__ import annotations

import logging
import sys
import threading

from shared.constants import APP_ROOT, LOG_ROOT_NAME

# ``shared`` is the lowest layer and must not import ``core`` (rule A-07), so the
# logger is built directly against the ``omniforge`` tree that core.logger
# configures at startup — the same pattern the other shared modules use.
logger = logging.getLogger(f"{LOG_ROOT_NAME}.shared.splash")

# Brand colours as literal hex — Tk needs real colours, and the app-wide
# ``COLOR_*`` constants are CSS variables (``var(--of-primary)``) that only mean
# anything inside the running web UI. These mirror the default dark theme's
# palette (core.theme_engine) so the splash matches the window it precedes.
_BG_HEX = "#1b1b1b"
_PRIMARY_HEX = "#ffffff"
_MUTED_HEX = "#9e9e9e"

#: Sentinel handle meaning "the PyInstaller bootloader splash is showing".
_FROZEN_SPLASH = "pyi"
#: A dev splash tears itself down after this long even if nothing signals it, so
#: a startup that errors before the UI renders never leaves an orphaned window.
_DEV_SPLASH_TIMEOUT_MS = 20_000
_POLL_MS = 100
_SPLASH_WIDTH = 420
_SPLASH_HEIGHT = 240


class _DevSplash:
    """A borderless Tk splash running in its own daemon thread."""

    def __init__(self) -> None:
        self._closed = threading.Event()
        self._thread = threading.Thread(
            target=self._run, name="omniforge-splash", daemon=True
        )

    def start(self) -> None:
        """Begin painting the splash on its own thread."""
        self._thread.start()

    def close(self) -> None:
        """Ask the splash thread to tear the window down. Safe to call twice."""
        self._closed.set()

    def _run(self) -> None:
        """Build and pump the Tk window until asked to close or the timeout hits."""
        try:
            import tkinter as tk

            root = tk.Tk()
            root.overrideredirect(True)
            root.attributes("-topmost", True)
            x = (root.winfo_screenwidth() - _SPLASH_WIDTH) // 2
            y = (root.winfo_screenheight() - _SPLASH_HEIGHT) // 2
            root.geometry(f"{_SPLASH_WIDTH}x{_SPLASH_HEIGHT}+{x}+{y}")
            root.configure(bg=_BG_HEX)

            # Kept in a local for the window's lifetime: Tk drops collected images.
            mark = tk.PhotoImage(file=str(APP_ROOT / "assets" / "splash_mark.png"))
            tk.Label(root, image=mark, bg=_BG_HEX, bd=0).pack(pady=(44, 10))
            tk.Label(
                root, text="OmniForge", bg=_BG_HEX, fg=_PRIMARY_HEX,
                font=("Segoe UI", 22, "bold"),
            ).pack()
            tk.Label(
                root, text="Starting…", bg=_BG_HEX, fg=_MUTED_HEX,
                font=("Segoe UI", 10),
            ).pack(pady=(6, 0))

            def _poll() -> None:
                if self._closed.is_set():
                    root.destroy()
                    return
                root.after(_POLL_MS, _poll)

            root.after(_POLL_MS, _poll)
            root.after(_DEV_SPLASH_TIMEOUT_MS, root.destroy)
            root.mainloop()
        except Exception as exc:
            # A splash is a courtesy; never let it break startup. Debug-only so a
            # headless box (no Tk/display) starts silently.
            logger.debug("splash.dev_unavailable — %s", exc)


def show_splash() -> object | None:
    """Show the startup splash and return a handle for :func:`close_splash`.

    Best-effort: on any failure this returns ``None`` and the application starts
    without a splash rather than not at all.

    Returns:
        An opaque handle to pass to :func:`close_splash`, or ``None``.
    """
    if getattr(sys, "frozen", False):
        return _FROZEN_SPLASH
    try:
        splash = _DevSplash()
        splash.start()
        return splash
    except Exception as exc:
        logger.debug("splash.unavailable — %s", exc)
        return None


def close_splash(handle: object | None) -> None:
    """Close the splash shown by :func:`show_splash`. Safe to call more than once.

    Args:
        handle: Whatever :func:`show_splash` returned.
    """
    if handle is None:
        return
    if handle == _FROZEN_SPLASH:
        try:
            import pyi_splash  # type: ignore[import-untyped, unused-ignore]

            pyi_splash.close()
        except Exception as exc:
            logger.debug("splash.pyi_close_skipped — %s", exc)
        return
    if isinstance(handle, _DevSplash):
        handle.close()
