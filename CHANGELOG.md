# Changelog

All notable changes to OmniForge are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/), and the project adheres to
[Semantic Versioning](https://semver.org/).

## [1.0.0] — 2026-07-28

First public release — the **Offline Developer File Toolkit**.

### Modules
- **Converters:** PDF Suite (merge, split, compress, rotate, metadata, extract,
  to-DOCX), Document Suite (Markdown/HTML/CSV/JSON/YAML/Excel), Image Suite
  (convert, compress-to-target, resize, strip metadata, SVG export), Media Suite
  (compress, extract audio, thumbnails, loudness — requires FFmpeg).
- **Extractors:** LLM Packager (pack a codebase into one context file with token
  counts), File Filter, Duplicate Detective, Bulk Regex Renamer.

### Added
- **Startup splash** — instant visual feedback while the app loads (PyInstaller
  bootloader splash in packaged builds; a Tk splash in source runs).
- **Windows packaging** — PyInstaller spec, per-user Inno Setup installer with an
  automatic WebView2 check, a download page, and a release workflow.
- Degraded modules now appear **in place under their pillar**, disabled, with a
  "Needs <tool>" badge and a one-click install guide (RFC 0008).

- **New look** based on Meta's Astryx design system: Neutral dark and light
  themes, Figtree type, a new logo, module icons, and a home screen listing every
  tool. Fonts and styles are bundled, so the app still makes no network calls.

### Fixed
- Installed builds now write to a per-user data directory
  (`%LOCALAPPDATA%\OmniForge`) instead of the read-only install folder, so a
  standard install no longer fails on first write.
- LLM Packager can no longer reach the network: a partial or corrupt tiktoken
  cache used to trigger a vocabulary download; it now yields an estimate.
- LLM Packager no longer fails on source files containing text such as
  `<|endoftext|>`.
- Media Suite re-encodes once at a lower bitrate when a compressed video lands
  over its target size, so it fits the upload limit it was made for.
- File Filter's Move confirmation now describes what actually happens (files are
  relocated and can be put back with Undo Move).

### Notes
- 100% offline — no accounts, no telemetry, no network calls (rules C-01/C-02).
- Licensed under the GNU AGPL-3.0-or-later.

[1.0.0]: https://github.com/Prathamesh2640/Omni-Forge/releases/tag/v1.0.0
