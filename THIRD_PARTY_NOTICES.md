# Third-Party Notices

OmniForge is distributed under the **GNU AGPL-3.0** (see `LICENSE`). It bundles
the open-source components below. Each remains under its own license; the
versions and licenses here are read from the installed package metadata and are
provided for convenience — each project's own license text is authoritative.

| Package | Version | License |
|---|---|---|
| nicegui | 3.14.0 | MIT |
| uvicorn | 0.51.0 | BSD-3-Clause |
| pydantic | 2.13.4 | MIT |
| pywebview | 6.2.1 | BSD License |
| tinydb | 4.8.2 | MIT |
| psutil | 7.0.0 | BSD-3-Clause |
| PyMuPDF | 1.27.2.2 | Dual Licensed - GNU AFFERO GPL 3.0 or Artifex Commercial Lic |
| pdf2docx | 0.5.13 | MIT |
| reportlab | 5.0.0 | BSD License |
| Pillow | 12.1.1 | MIT-CMU |
| pillow-heif | 1.4.0 | BSD-3-Clause |
| svglib | 2.0.2 | LGPL-3.0-or-later |
| mistune | 3.1.3 | BSD-3-Clause |
| pygments | 2.20.0 | BSD-2-Clause |
| markdownify | 1.2.3 | MIT License |
| beautifulsoup4 | 4.13.4 | MIT License |
| PyYAML | 6.0.2 | MIT |
| openpyxl | 3.1.5 | MIT |
| xxhash | 3.8.1 | BSD-2-Clause |
| pathspec | 1.1.1 | Mozilla Public License 2.0 (MPL 2.0) |
| tiktoken | 0.13.0 | MIT License |

## Bundled design assets

| Asset | Version | License |
|---|---|---|
| Astryx design tokens and font stylesheet (Meta Platforms, Inc.) | 0.7.36 | MIT (`assets/astryx/LICENSE.txt`) |
| Figtree typeface | via `@astryxdesign/theme-neutral` 0.7.36 | SIL OFL 1.1 (`assets/astryx/fonts/figtree.LICENSE.txt`) |

## Notes

- **PyMuPDF** is dual-licensed **AGPL-3.0 or Artifex commercial**. OmniForge ships
  under AGPL-3.0, which satisfies the open-source arm — the whole app's source is
  published (see `docs/PUBLISHING.md`).
- **FFmpeg** is *not* bundled. Media Suite invokes a user-installed FFmpeg binary
  and degrades with an install guide when absent (rule B-06), so its (L)GPL terms
  are not triggered by redistribution.
- Before each public release, regenerate this file and run a license audit
  (e.g. `pip-licenses`) to catch transitive dependencies.

