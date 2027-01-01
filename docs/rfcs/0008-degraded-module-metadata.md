# RFC 0008 — Degraded modules retain metadata for an in-place, actionable UI

**Status:** Accepted
**Rule affected:** A-06 (`core/` is immutable without an RFC)

## Problem

When a module fails to load — the common case being an external binary that
is not installed (Media Suite without FFmpeg, rule B-06) — the registry
recorded only `{module_id: reason}` (`degraded_modules()`). That is all the
sidebar had to work with, and it produced two bad outcomes:

1. **The degraded entry did not render at all.** `ui/shell.py` wrapped the
   entry in `with ui.tooltip(reason): ui.label(...)`, which makes the label the
   *content of a tooltip* rather than a visible row. With no parent element to
   anchor the tooltip to, neither the tooltip nor the label rendered. The user
   saw a bare **"Degraded"** heading with nothing beneath it — verified live in
   the DOM (no visible node, zero `.q-tooltip` in the drawer).

2. **Even rendered, it could not be placed or made actionable.** A degraded
   module has no `ModuleMetadata` (metadata is only retained for *loaded*
   modules), so the shell had no name and no pillar for it — it could not show
   "Media Suite" under Converters, and it had nothing structured to drive an
   install-guide dialog.

The product decision (confirmed with the user) is to show a not-yet-enabled
feature **in place, disabled**: it stays under its pillar, greyed, with a
"Needs FFmpeg" badge, and clicking it opens a one-step install guide. That
needs the module's name, pillar, and which binaries are missing — none of which
survived the degrade path.

## Decision

### 1. A `DegradedModule` model (`core/models.py`)

```python
class DegradedModule(BaseModel):
    module_id: str
    name: str            # falls back to module_id when the manifest never parsed
    pillar: str          # "" when unknown — the shell groups these separately
    reason: str          # the human-readable failure / install guide
    external_binaries: list[str]   # e.g. ["ffmpeg", "ffprobe"]; drives the badge
```

### 2. The registry retains it (`core/registry.py`)

`_load_from_manifest` now captures the manifest's `name`, `pillar` and
`external_binaries` into locals as soon as they are parsed (the same pattern
already used for `module_id`, which is seeded to `"<unknown>"` before the
`try`). On any failure the `except` block builds a `DegradedModule` from
whatever was parsed and stores it in `self._degraded_meta`, alongside the
existing `self._degraded` reason map.

- `degraded_modules() -> dict[str, str]` is **unchanged** — existing callers
  and tests keep working.
- `degraded_detail() -> list[DegradedModule]` is added for the shell.

A malformed manifest (parse failed before `name`/`pillar` were read) yields a
`DegradedModule` with `name == module_id` (or `"<unknown>"`) and `pillar == ""`;
the shell renders those under a small "Needs attention" group rather than a
pillar, so nothing is ever silently dropped.

### 3. The shell renders and acts on it (`ui/shell.py`, not `core/`)

The broken `ui.tooltip`-wrapped label is removed. Degraded modules are grouped
by pillar together with the loaded ones, and rendered as a disabled row (dimmed,
warning-tinted, a "Needs <binary>" badge). Clicking opens an install-guide
dialog that shows the reason and a **Copy command** button that places the
current platform's install line on the clipboard (parsed from the reason;
falls back to the whole text). `app.py` passes `registry.degraded_detail()` in
place of the bare reason map.

## Alternatives considered

- **Have `app.py` (non-`core/`) re-read manifests for degraded IDs.** Rejected —
  it duplicates the registry's discovery and manifest parsing outside the one
  place that owns it, and would drift from the registry's validation rules.
- **Detect missing binaries from the manifest at discovery time without
  importing the module.** Rejected for now — it duplicates each module's own
  `on_load` dependency check and changes B-06 semantics (the module is the
  authority on what it needs). Retaining what the existing degrade path already
  knows is smaller and keeps `on_load` the single source of truth.
- **Keep the separate "Degraded" section, just fix the rendering.** Rejected —
  a technical "Degraded" heading is developer jargon that alarms end users
  (the original report was "why show that to the end user?"). In-place + disabled
  communicates "this feature exists and here's how to turn it on".
