"""OmniForge — application entry point.

Startup sequence:
1. Show a splash (instant), then pay the heavy ``import nicegui`` cost behind it.
2. Ensure the writable data tree exists.
3. Validate platform dependencies (WebView2 on Windows).
4. Acquire the single-instance file lock (``<data>/omniforge.lock``).
5. Register the page + async startup/shutdown hooks.
6. Launch the NiceGUI native window on port 8765.

NiceGUI (and everything that transitively imports it — the registry and the
shell) is imported *inside* :func:`main`, after the splash is on screen, so the
~3-second import happens behind the splash rather than in front of a blank
screen. The splash is retired the moment the shell actually renders.

Flags:
    --browser   Run in a browser tab instead of a native window (skips WebView2).
"""
from __future__ import annotations

import asyncio
import multiprocessing
import sys
from pathlib import Path

from core import recycle_store, single_instance, storage
from core.dependency_checker import validate_startup
from core.logger import get_logger
from core.sandbox import shutdown_process_pool
from shared.constants import (
    APP_HOST,
    APP_PORT,
    APP_TITLE,
    APP_VERSION,
    ASSETS_DIR,
    ASSETS_ROUTE,
    LOCK_FILE_PATH,
    MB_ICONERROR,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    ensure_data_dirs,
)
from shared.splash import close_splash, show_splash

logger = get_logger(__name__)

_LOCK = Path(LOCK_FILE_PATH)
#: The startup splash handle, set in :func:`main` and retired once the UI renders.
_splash: object | None = None


# ─── NiceGUI page ─────────────────────────────────────────────────────────────


def _register_page() -> None:
    """Register the root page.

    Deferred into a function (rather than a module-level ``@ui.page``) so that
    importing NiceGUI — the dominant startup cost — happens inside
    :func:`main`, behind the splash, instead of at module import time.
    """
    from nicegui import app, ui

    from core.registry import registry
    from ui.shell import Shell

    app.add_static_files(ASSETS_ROUTE, ASSETS_DIR)

    @ui.page("/")
    async def index() -> None:
        """Root page: discover modules and render the application shell."""
        await registry.discover_and_load()
        Shell(
            modules=registry.all_modules(),
            degraded=registry.degraded_detail(),
            metadata=registry.all_metadata(),
        ).render()
        # The real UI is now painting — retire the splash with no blank gap.
        close_splash(_splash)


# ─── Lifecycle hooks ──────────────────────────────────────────────────────────


async def _on_startup() -> None:
    """Async startup hook — runs before any page is served.

    Expired recycle batches are purged here. Without this the store only ever
    grew: a "purge" moved bytes into ``<data>/recycle`` and nothing ever
    released them, so the 24-hour retention window (rule B-04) never expired.
    """
    logger.info("app.startup — version=%s port=%d", APP_VERSION, APP_PORT)
    purged = await asyncio.to_thread(recycle_store.purge_expired)
    if purged:
        logger.info("app.recycle_purged — batches=%d", purged)


async def _on_shutdown() -> None:
    """Async shutdown hook — unloads modules and releases the lock.

    Settings are written back before exit: ``core.storage`` defers writes to a
    background thread so typing a path never stutters the event loop, so a
    clean shutdown has to wait for that queue to drain (RFC 0005).
    """
    from core.registry import registry

    logger.info("app.shutdown")
    await registry.unload_all()
    shutdown_process_pool()
    if not await asyncio.to_thread(storage.flush):
        logger.warning("app.storage_flush_timeout — some settings may be unsaved")
    single_instance.release(_LOCK)


# ─── Entry point ──────────────────────────────────────────────────────────────


def main() -> None:
    """Show the splash, validate the environment, acquire the lock, start the UI.

    Pass ``--browser`` to open in the default browser instead of a native
    window (bypasses WebView2, useful for debugging or CI).
    """
    global _splash

    browser_mode: bool = "--browser" in sys.argv

    # Instant feedback first, then pay the heavy import cost behind the splash.
    _splash = show_splash()
    # Materialise the writable data tree before the lock or any output is written
    # (under a freeze this is a per-user dir that will not exist on first run).
    ensure_data_dirs()

    # Importing NiceGUI is the ~3s startup cost; it happens here, behind the
    # splash, not at module load — see the module docstring and _register_page.
    from nicegui import app, ui

    if not browser_mode:
        errors = validate_startup()
        if errors:
            close_splash(_splash)
            for msg in errors:
                logger.error("app.startup_validation_failed — %s", msg)
            # On Windows, show a simple message box before exiting.
            if sys.platform == "win32":
                try:
                    import ctypes

                    ctypes.windll.user32.MessageBoxW(  # type: ignore[attr-defined,unused-ignore]
                        0, "\n\n".join(errors), "OmniForge — Missing Dependency", MB_ICONERROR
                    )
                except OSError as exc:
                    # The dialog is a courtesy — the errors are already logged.
                    logger.error("app.messagebox_failed", exc_info=exc)
            sys.exit(1)

    if not single_instance.acquire(_LOCK):
        close_splash(_splash)
        logger.error("app.single_instance_violation — another OmniForge is running")
        sys.exit(1)

    _register_page()
    app.on_startup(_on_startup)
    app.on_shutdown(_on_shutdown)

    if browser_mode:
        logger.info("app.browser_mode — native window disabled")
        ui.run(
            title=APP_TITLE,
            host=APP_HOST,
            port=APP_PORT,
            native=False,
            reload=False,
            show=True,
            dark=True,
            favicon=Path(ASSETS_DIR) / "favicon.svg",
        )
    else:
        # pywebview disables downloads by default, which silently drops every
        # ui.download() in the native window. Nothing here leaves the machine —
        # a "download" is the app handing the user a file it just produced.
        app.native.settings["ALLOW_DOWNLOADS"] = True
        ui.run(
            title=APP_TITLE,
            host=APP_HOST,
            port=APP_PORT,
            native=True,
            window_size=(WINDOW_WIDTH, WINDOW_HEIGHT),
            reload=False,
            show=False,
            dark=True,
            favicon=Path(ASSETS_DIR) / "favicon.svg",
        )


if __name__ == "__main__":
    # Required before any other multiprocessing use on a spawn-based platform
    # (Windows, macOS) once PyInstaller freezes this into a single binary —
    # otherwise each worker process launched by core.sandbox.run_in_process
    # would try to re-execute the whole application. A no-op everywhere else.
    multiprocessing.freeze_support()
    main()
