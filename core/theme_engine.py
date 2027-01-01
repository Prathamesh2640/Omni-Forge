"""Theme engine — Dark (default), Light, and Cyberpunk variants (rule E-07).

Colours are delivered as CSS custom properties on ``:root``. Every UI file
references them indirectly through the ``COLOR_*`` constants in
:mod:`shared.constants`, each of which is a ``var(--of-*)`` reference rather
than a literal. Switching a theme therefore only rewrites one ``<style>``
element — no widget is rebuilt and no restart is needed.

Adding a token means adding it to *every* palette;
``test_theme_engine.py`` fails the build if a palette falls behind.

Usage::

    from core.theme_engine import Theme, apply_theme, inject_theme, load_theme

    inject_theme(load_theme())      # once, while building the page head
    apply_theme(Theme.CYBERPUNK)    # later, from the theme switcher
"""
from __future__ import annotations

import enum
import json
from typing import Final

from nicegui import ui

from core.logger import get_logger
from core.storage import store_get, store_set
from shared.constants import (
    APP_VERSION,
    ASSETS_ROUTE,
    STORAGE_KEY_THEME,
    STORAGE_TABLE_APP,
    THEME_STYLE_ELEMENT_ID,
)

logger = get_logger(__name__)


class Theme(enum.StrEnum):
    """The available colour themes."""

    DARK = "dark"
    LIGHT = "light"
    CYBERPUNK = "cyberpunk"


DEFAULT_THEME: Final[Theme] = Theme.DARK

#: Token name → colour, one entry per theme. Token names correspond to the
#: ``var(--of-<token>)`` references in :mod:`shared.constants`.
PALETTES: Final[dict[Theme, dict[str, str]]] = {
    # Dark and Light are the Neutral theme of Meta's Astryx design system
    # (@astryxdesign/theme-neutral 0.7.36, MIT), resolved from its tokens.
    Theme.DARK: {
        "primary": "#f1f1f1",
        "on-primary": "#111111",
        "secondary": "#b870c9",
        "accent": "#a1caff",
        "positive": "#90ca90",
        "negative": "#ff705d",
        "on-negative": "#111111",
        "warning": "#eec448",
        "info": "#6d9cfe",
        "bg": "#1b1b1b",
        "surface": "#262626",
        "field": "#1b1b1b",
        "border": "rgba(255, 255, 255, 0.10)",
        "border-strong": "#525252",
        "text-primary": "#ffffff",
        "text-muted": "#b9b9b9",
        "text-dim": "#9e9e9e",
        "primary-soft": "rgba(255, 255, 255, 0.10)",
        "negative-soft": "rgba(255, 152, 144, 0.14)",
        "overlay": "rgba(255, 255, 255, 0.05)",
        "scrim": "rgba(0, 0, 0, 0.80)",
        "shadow": "0 4px 6px rgba(0, 0, 0, 0.50), 0 12px 24px rgba(0, 0, 0, 0.70)",
    },
    Theme.LIGHT: {
        "primary": "#1b1b1b",
        "on-primary": "#ffffff",
        "secondary": "#9f3cb5",
        "accent": "#0067ce",
        "positive": "#2f7d33",
        "negative": "#c9303a",
        "on-negative": "#ffffff",
        "warning": "#836700",
        "info": "#0074e2",
        "bg": "#f1f1f1",
        "surface": "#ffffff",
        "field": "#ffffff",
        "border": "rgba(0, 0, 0, 0.08)",
        "border-strong": "#d4d4d4",
        "text-primary": "#000000",
        "text-muted": "#474747",
        "text-dim": "#6a6a6a",
        "primary-soft": "rgba(0, 0, 0, 0.06)",
        "negative-soft": "rgba(201, 48, 58, 0.08)",
        "overlay": "rgba(0, 0, 0, 0.04)",
        "scrim": "rgba(0, 0, 0, 0.50)",
        "shadow": "0 4px 6px rgba(0, 0, 0, 0.10), 0 12px 24px rgba(0, 0, 0, 0.15)",
    },
    # OmniForge's own palette, on the same Astryx component shapes.
    Theme.CYBERPUNK: {
        "primary": "#f0db4f",
        "on-primary": "#0a0012",
        "on-negative": "#0a0012",
        "field": "#0a0012",
        "border-strong": "#5f35a0",
        "scrim": "rgba(0, 0, 0, 0.80)",
        "shadow": "0 12px 32px rgba(0, 0, 0, 0.70)",
        "secondary": "#ff2e88",
        "accent": "#00f0ff",
        "positive": "#39ff14",
        "negative": "#ff3131",
        "warning": "#ffa500",
        "info": "#00f0ff",
        "bg": "#0a0012",
        "surface": "#15082b",
        "border": "#3d1f6b",
        "text-primary": "#e9d5ff",
        "text-muted": "#a78bfa",
        "text-dim": "#9a7fd6",
        "primary-soft": "rgba(240, 219, 79, 0.15)",
        "negative-soft": "rgba(255, 49, 49, 0.10)",
        "overlay": "rgba(0, 0, 0, 0.35)",
    },
}


def build_css(theme: Theme) -> str:
    """Render *theme* as a ``:root`` CSS custom-property block.

    Args:
        theme: The theme to render.

    Returns:
        A CSS string such as ``:root { --of-primary: #6366f1; ... }``.
    """
    declarations = " ".join(
        f"--of-{token}: {value};" for token, value in PALETTES[theme].items()
    )
    return f":root {{ {declarations} }}"


def is_dark(theme: Theme) -> bool:
    """Return True when *theme* is a dark variant.

    Used to keep Quasar's own light/dark switch in step with the palette.

    Args:
        theme: The theme to inspect.
    """
    return theme is not Theme.LIGHT


def load_theme() -> Theme:
    """Return the persisted theme, falling back to the default.

    An unrecognised stored value (e.g. from an older build) is discarded
    rather than raising.

    Returns:
        The active theme.
    """
    stored = store_get(STORAGE_TABLE_APP, STORAGE_KEY_THEME, default=DEFAULT_THEME.value)
    try:
        return Theme(str(stored))
    except ValueError:
        logger.warning("theme.unknown_stored_value — value=%s", stored)
        return DEFAULT_THEME


def save_theme(theme: Theme) -> None:
    """Persist *theme* as the user's choice.

    Args:
        theme: The theme to store.
    """
    store_set(STORAGE_TABLE_APP, STORAGE_KEY_THEME, theme.value)
    logger.info("theme.saved — theme=%s", theme.value)


def inject_theme(theme: Theme) -> None:
    """Add the theme's style element to the page head.

    Call once while the page is being built. Use :func:`apply_theme` to
    change the theme afterwards.

    Args:
        theme: The theme to render into the page.
    """
    for sheet in ("fonts.css", "omniforge.css"):
        ui.add_head_html(
            f'<link rel="stylesheet" href="{ASSETS_ROUTE}/astryx/{sheet}?v={APP_VERSION}">'
        )
    ui.add_head_html(
        f'<style id="{THEME_STYLE_ELEMENT_ID}">{build_css(theme)}</style>'
    )


def apply_theme(theme: Theme) -> None:
    """Switch the live page to *theme* and persist the choice.

    Rewrites the existing style element in place, so the change is instant
    and no widget is rebuilt (rule E-07).

    Args:
        theme: The theme to activate.
    """
    save_theme(theme)
    ui.run_javascript(
        f"(() => {{"
        f"  let el = document.getElementById({json.dumps(THEME_STYLE_ELEMENT_ID)});"
        f"  if (!el) {{"
        f"    el = document.createElement('style');"
        f"    el.id = {json.dumps(THEME_STYLE_ELEMENT_ID)};"
        f"    document.head.appendChild(el);"
        f"  }}"
        f"  el.textContent = {json.dumps(build_css(theme))};"
        f"}})()"
    )
