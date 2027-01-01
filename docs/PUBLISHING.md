# Publishing OmniForge (Windows, AGPL-3.0, own-site)

The step-by-step release process. Steps marked **[once]** are one-time setup;
the rest you repeat for each release. CI (`.github/workflows/release.yml`) can do
the build for you, but **signing and hosting are always manual** — a signing key
must never live in CI.

---

## 0. Prerequisites **[once]**

| Tool | Why | Get it |
|---|---|---|
| Python 3.11 + deps | build | `make install-dev`, in a **clean virtualenv** (a global Python bloats the bundle) |
| PyInstaller | freeze the app | `pip install pyinstaller` |
| Inno Setup 6 | build the installer | https://jrsoftware.org/isdl.php |
| WebView2 bootstrapper | bundled into the installer | https://developer.microsoft.com/microsoft-edge/webview2/ → "Evergreen Bootstrapper" → save as `installer/MicrosoftEdgeWebview2Setup.exe` |
| Authenticode certificate | trust (no SmartScreen block) | see step 3 |

---

## 1. Bump the version

Update the version in **both** places (they are the single source of truth):
- `pyproject.toml` → `version`
- `shared/constants.py` → `APP_VERSION`

Also set `#define MyAppVersion` in `installer/omniforge.iss`, add a `CHANGELOG.md`
entry, and run the full gate:

```bash
make check          # ruff + mypy --strict + pytest — must be green
```

## 2. Build the app and installer

```bash
make build                                  # → dist/OmniForge/OmniForge.exe (onedir)
iscc installer\omniforge.iss                # → dist/installer/OmniForge-Setup-<ver>.exe
```

Smoke-test `dist/OmniForge/OmniForge.exe` before packaging: the splash shows and
closes, all modules load, a PDF merge writes output, and closing + relaunching
works (single-instance lock). Confirm user data lands in `%LOCALAPPDATA%\OmniForge`.

## 3. Sign the binaries **([once] for the cert, every release to run)**

Without a signature, Windows SmartScreen warns or blocks users.

- **Get a certificate.** An **OV** code-signing cert is cheapest but builds
  SmartScreen reputation slowly; an **EV** cert (or **Azure Trusted Signing**,
  pay-as-you-go) is trusted immediately. Buy from a CA (Sectigo, DigiCert, …).
- **Sign the app exe *and* the installer** with a timestamp (so signatures stay
  valid after the cert expires):

```powershell
$ts = "http://timestamp.digicert.com"
signtool sign /fd sha256 /tr $ts /td sha256 /a dist\OmniForge\OmniForge.exe
signtool sign /fd sha256 /tr $ts /td sha256 /a dist\installer\OmniForge-Setup-<ver>.exe
signtool verify /pa dist\installer\OmniForge-Setup-<ver>.exe
```

> Sign `OmniForge.exe` **before** building the installer so the signed exe is the
> one packaged; then sign the installer too.

## 4. Checksum

```powershell
Get-FileHash dist\installer\OmniForge-Setup-<ver>.exe -Algorithm SHA256
```

## 5. Publish to your site

1. Upload the **signed installer** to your host.
2. Edit `web/download.html` — replace `DOWNLOAD_URL`, `SHA256`, `SOURCE_URL`,
   `VERSION` — and upload it.
3. **Publish the source (AGPL requirement).** Anyone who receives the build is
   entitled to its complete corresponding source. Push this repository to a public
   Git host (or host a source tarball) and point `SOURCE_URL` at it. This is not
   optional under the AGPL.
4. Tag the release so it is reproducible:

```bash
git tag v<ver> && git push origin v<ver>     # CI builds the artifact to double-check
```

---

## How updates work (manual, in-place)

OmniForge stays 100% offline — the app never checks for or downloads updates
itself. **Shipping a new version is just repeating steps 1–5** with a higher
version number. Because the installer keeps a stable `AppId` and installs to the
same folder:

- Running the new `setup.exe` over an existing install **upgrades it in place** —
  it closes a running OmniForge (Restart Manager), removes the old bundle
  (`[InstallDelete]`), lays down the new one, and updates the shortcuts.
- **User settings and history survive** every upgrade and uninstall — they live
  in `%LOCALAPPDATA%\OmniForge`, separate from the program files.
- Users get the update by downloading the latest `setup.exe` from your landing
  page and running it. Keep the page pointing at the newest release, and list the
  version + `CHANGELOG` so people know when to update.

Nothing else is required for updateability. (If you ever want the app to *notify*
users of a new release, that is the opt-in in-app check noted under "Later" — it
would be the single sanctioned network call and is not part of this build.)

## Release checklist

- [ ] Version bumped in `pyproject.toml`, `shared/constants.py`, `omniforge.iss`
- [ ] `CHANGELOG.md` entry added
- [ ] `make check` green
- [ ] `THIRD_PARTY_NOTICES.md` regenerated; license audit clean
- [ ] App + installer built and smoke-tested
- [ ] Both binaries signed and verified
- [ ] SHA-256 recorded in `download.html`
- [ ] Installer + `download.html` uploaded; **source published**; tag pushed

## Later / optional

- **macOS** (`.app` + `.dmg`, notarization — needs a $99/yr Apple Developer
  account) and **Linux** (AppImage). Add matching PyInstaller specs + CI jobs.
- **Auto-update:** host a small `latest.json` (version + URL); have the app check
  it on startup and offer the download. Keep it opt-in and network-only-on-check
  to stay within the offline-by-default promise.
- **Microsoft Store** (MSIX) for discoverability.
