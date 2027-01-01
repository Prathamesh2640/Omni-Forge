; Inno Setup script for OmniForge (Windows, per-user install).
;
; Build:  iscc installer\omniforge.iss   (after `make build` produces dist\OmniForge\)
; Output: dist\installer\OmniForge-Setup-<version>.exe
;
; Per-user (no admin): installs under %LOCALAPPDATA%\Programs\OmniForge and the app
; writes to %LOCALAPPDATA%\OmniForge (see shared/constants._resolve_data_root), so a
; standard user can install and run without elevation. If WebView2 (required by the
; native window) is missing, the bundled Evergreen bootstrapper installs it silently.

#define MyAppName "OmniForge"
#define MyAppVersion "1.0.0"
; Shown in Windows Settings > Apps. Change these if you publish from your own site.
#define MyAppPublisher "OmniForge Project"
#define MyAppURL "https://github.com/Prathamesh2640/Omni-Forge"
#define MyAppExeName "OmniForge.exe"

[Setup]
; Keep AppId stable across versions so upgrades replace in place. Generate your
; own once (Tools > Generate GUID in the Inno IDE) and never change it again.
AppId={{B7E2F3A1-5C4D-4E6F-9A8B-1D2E3F4A5B6C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist\installer
OutputBaseFilename=OmniForge-Setup-{#MyAppVersion}
SetupIconFile=..\assets\omniforge.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
LicenseFile=..\LICENSE
; WebView2 needs Windows 10 1809+.
MinVersion=10.0.17763
; ── Upgrades ──────────────────────────────────────────────────────────────
; A stable AppId + same install dir means re-running a newer setup upgrades the
; existing install in place. Version metadata lets Windows show the version and
; lets the installer recognise an upgrade.
VersionInfoVersion={#MyAppVersion}
VersionInfoProductVersion={#MyAppVersion}
; Close a running OmniForge (via Restart Manager) before overwriting its files,
; so an upgrade never fails on a locked exe/DLL, and don't relaunch it mid-setup.
CloseApplications=yes
RestartApplications=no
; User settings/history live in %LOCALAPPDATA%\OmniForge (separate from {app}),
; so upgrades and uninstalls never disturb them.

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

; On an upgrade, remove the previous build's bundle before copying the new one.
; PyInstaller's onedir file list changes between versions, and Inno does not
; delete files that vanished from a release — without this, stale DLLs and data
; from the old version would pile up inside {app}\_internal. Runs before [Files].
[InstallDelete]
Type: files; Name: "{app}\{#MyAppExeName}"
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\OmniForge\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
; Download from https://developer.microsoft.com/microsoft-edge/webview2/ (the
; "Evergreen Bootstrapper") and place it next to this .iss before compiling.
Source: "MicrosoftEdgeWebview2Setup.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall; Check: not IsWebView2Installed

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{userdesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{tmp}\MicrosoftEdgeWebview2Setup.exe"; Parameters: "/silent /install"; StatusMsg: "Installing the WebView2 Runtime..."; Flags: waituntilterminated; Check: not IsWebView2Installed
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[Code]
{ Pascal Script only allows constants at the top level. }
const
  KEY = 'SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';
  WOW = 'SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';

{ WebView2 registers under this GUID (same one dependency_checker.py probes).
  A false "not installed" is harmless — the Evergreen bootstrapper is idempotent
  and simply exits when the runtime is already present. }
function IsWebView2Installed(): Boolean;
var
  value: string;
begin
  Result :=
    RegQueryStringValue(HKLM, WOW, 'pv', value) or
    RegQueryStringValue(HKLM, KEY, 'pv', value) or
    RegQueryStringValue(HKCU, KEY, 'pv', value);
end;
