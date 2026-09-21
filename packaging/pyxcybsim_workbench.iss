; PyxCybSim Workbench -- D2 Windows installer (Inno Setup 6).
;
; This script PACKAGES the accepted D1 portable layout. It never rebuilds it:
; the payload directory is produced only by extracting the accepted, checksummed
; D1 archive, and every file below is copied byte-for-byte. No pip, no Conda, no
; dependency resolution happens here or at install time.
;
; The frozen D2 behaviour (doc/pyxcybsim_workbench_operational_layer.md 8.3):
;   per-user by default, into %LOCALAPPDATA%\Programs\PyxCybSim Workbench;
;   payload = the D1 layout unchanged; Start Menu shortcut to the same launcher
;   D1 uses, so one launch path is tested; upgrades install over the previous
;   version; the install directory holds no user state, so uninstall can remove
;   it without ever touching a user project or its .pyxcybsim/.
;
; Build (from the repository root), after staging the payload:
;   ISCC.exe /DPayloadDir=<extracted D1 dir> /DOutDir=<dir> packaging\pyxcybsim_workbench.iss

#ifndef PayloadDir
  #error PayloadDir must be defined: the extracted, checksum-verified D1 payload directory
#endif
#ifndef OutDir
  #define OutDir "..\dist\candidates"
#endif
#ifndef AppVersion
  #define AppVersion "1.2.0"
#endif
; Overridable so a deliberately-lower-versioned build can be produced to test
; upgrade mechanics. Such a build is a TEST FIXTURE, never a release artifact:
; it carries the same AppId and the same payload, and differs only in version
; metadata, which is exactly what makes it a test of the installer rather than
; of the product.
#ifndef OutputBase
  #define OutputBase "PyxCybSim-" + AppVersion + "-installer-win64"
#endif

#define AppName "PyxCybSim Workbench"
#define AppPublisher "Manuel Prado-Velasco"
#define AppURL "https://github.com/mpradovelasco/PyxCybSim"
#define LauncherName "PyxCybSim-Workbench.cmd"

[Setup]
; Stable identity. This GUID must never change: it is what lets a later
; installer recognise and replace this installation instead of producing a
; second, parallel one.
AppId={{8F3A1C42-7B6E-4D59-9E21-5A0C8D4F2B17}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
VersionInfoVersion={#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}
AppUpdatesURL={#AppURL}

; Per-user by default, so the common case needs no administrator rights.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
DefaultDirName={localappdata}\Programs\{#AppName}
DisableDirPage=no
DefaultGroupName=PyxCybSim
DisableProgramGroupPage=yes
AllowNoIcons=yes

; The payload is a win64 build: an embedded 64-bit CPython, 64-bit Qt, and
; 64-bit native libraries. Refuse to install anywhere it could not run.
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

; The product's own licence is shown during installation. INSTALL-TOOLCHAINS.md
; is deliberately not shown as a wizard page -- it is Markdown and would render
; as raw source -- but it is installed alongside the product, which is what the
; acceptance criterion requires.
LicenseFile={#PayloadDir}\LICENSE

SetupIconFile={#PayloadDir}\app\gui\pyxcybsim_workbench\resources\pyxcybsim.ico
UninstallDisplayIcon={app}\app\gui\pyxcybsim_workbench\resources\pyxcybsim.ico
UninstallDisplayName={#AppName} {#AppVersion}

OutputDir={#OutDir}
OutputBaseFilename={#OutputBase}
Compression=lzma2/normal
SolidCompression=yes
WizardStyle=modern

; Nothing here edits PATH or any environment variable, so Windows does not need
; to be told the environment changed.
ChangesEnvironment=no
ChangesAssociations=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; The whole accepted D1 layout, byte-for-byte. `ignoreversion` is deliberate:
; without it Inno would skip replacing a versioned DLL whose existing copy has
; an equal or higher version, which on an upgrade would silently leave a file
; that is not the one this payload was validated with. Qt, PyFMI and every other
; component stay discrete, replaceable files -- nothing is fused or rewritten.
Source: "{#PayloadDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
; The Start Menu entry runs the same launcher the portable route runs, so the
; installed and portable products exercise one launch path rather than two.
Name: "{group}\{#AppName}"; Filename: "{app}\{#LauncherName}"; WorkingDir: "{app}"; IconFilename: "{app}\app\gui\pyxcybsim_workbench\resources\pyxcybsim.ico"; Comment: "Launch the PyxCybSim Workbench"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#LauncherName}"; WorkingDir: "{app}"; IconFilename: "{app}\app\gui\pyxcybsim_workbench\resources\pyxcybsim.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\{#LauncherName}"; Description: "{cm:LaunchProgram,{#AppName}}"; WorkingDir: "{app}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Running the product makes Python write __pycache__ directories throughout the
; installation. Those are generated from installed files, so the uninstaller has
; no record of them and would otherwise leave the installation directory behind,
; non-empty. Removing {app} itself covers them at any depth.
;
; This is the frozen uninstall behaviour -- "removes the install directory only"
; -- and it is safe precisely because of the other frozen decision it depends
; on: the install directory holds no user state. User projects and their
; .pyxcybsim/ live outside it and are never touched. Inno processes
; [UninstallDelete] last, after the files it installed have already been
; removed, so this deletes leftovers rather than pre-empting the normal uninstall.
Type: filesandordirs; Name: "{app}"
