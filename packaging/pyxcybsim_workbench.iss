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
;   version when the existing files match the incoming layout. Uninstall
;   removes only registered files and leaves user projects and other additions.
;
; Build (from the repository root), after staging the payload:
;   ISCC.exe /DPayloadDir=<extracted D1 dir> /DOutDir=<dir> /DAppVersion=<D1 product version> /DThirdPartyNoticesFile=<verbatim UTF-8 installer-notices.txt> packaging\pyxcybsim_workbench.iss

#ifndef AppVersion
  #error AppVersion must be defined: supply /DAppVersion with the product version of the staged D1 payload
#endif
#ifndef PayloadDir
  #error PayloadDir must be defined: the extracted, checksum-verified D1 payload directory
#endif
#ifndef OutDir
  #define OutDir "..\dist\candidates"
#endif
#ifndef ThirdPartyNoticesFile
  #error ThirdPartyNoticesFile must name the UTF-8 installer-notices.txt copied verbatim from the accepted D1 notice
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
#define UninstallKey "Software\Microsoft\Windows\CurrentVersion\Uninstall\{{8F3A1C42-7B6E-4D59-9E21-5A0C8D4F2B17}_is1"
#define SafetyKey "Software\PyxCybSim\Installer"
#define SafetyName "PyxCybSimInstallerSafety"
#define SafetyVersion "ownership-log-v1"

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
; Plain-text presentation of the exact delivered notice, separate from BSD.
InfoBeforeFile={#ThirdPartyNoticesFile}

SetupIconFile={#PayloadDir}\app\gui\pyxcybsim_workbench\resources\pyxcybsim.ico
UninstallDisplayIcon={app}\app\gui\pyxcybsim_workbench\resources\pyxcybsim.ico
UninstallDisplayName={#AppName} {#AppVersion}

OutputDir={#OutDir}
OutputBaseFilename={#OutputBase}
Compression=lzma2/normal
SolidCompression=yes
WizardStyle=modern
SetupLogging=yes

; Nothing here edits PATH or any environment variable, so Windows does not need
; to be told the environment changed.
ChangesEnvironment=no
ChangesAssociations=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Extract this copy into Setup's temporary directory before any installation
; writes. The payload copy below also installs the original file verbatim.
Source: "{#PayloadDir}\D2-PAYLOAD-PATHS.txt"; DestName: "D2-COMPATIBILITY.txt"; Flags: dontcopy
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

[Registry]
; Inno recreates its own uninstall key during install. Keep this record in a
; product-owned sibling key and bind it to the actual installation directory.
Root: HKA; Subkey: "{#SafetyKey}"; ValueType: string; ValueName: "{#SafetyName}"; ValueData: "{#SafetyVersion}|{app}"; Flags: uninsdeletevalue uninsdeletekeyifempty

[Code]
var
  CodexRuntimeMessage: String;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Status: Integer;
begin
  if CurStep <> ssPostInstall then
    Exit;
  CodexRuntimeMessage := 'Optional Codex runtime: availability check could not run.';
  try
    if ExecAsOriginalUser(ExpandConstant('{app}\python\python.exe'),
        '-I -B -m gui.pyxcybsim_workbench.services.codex_local_runtime',
        ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, Status) then begin
      case Status of
        0: CodexRuntimeMessage := 'Optional Codex runtime: verified and compatible.';
        10: CodexRuntimeMessage := 'Optional Codex runtime: not found.';
        11: CodexRuntimeMessage := 'Optional Codex runtime: found but not verified.';
        12: CodexRuntimeMessage := 'Optional Codex runtime: multiple candidate locations.';
      end;
    end;
  except
    Log('Could not start the optional local Codex check as the original user.');
  end;
  Log(CodexRuntimeMessage);
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  if (CurPageID = wpFinished) and (CodexRuntimeMessage <> '') then begin
    WizardForm.FinishedLabel.Caption := WizardForm.FinishedLabel.Caption + #13#10#13#10 + CodexRuntimeMessage;
    WizardForm.AdjustLabelHeight(WizardForm.FinishedLabel);
  end;
end;

function IsUninstallerFile(const Name: String): Boolean;
var
  I: Integer;
begin
  Result := False;
  if (Length(Name) <> 12) or (Copy(Name, 1, 5) <> 'unins') then
    Exit;
  if (Copy(Name, 9, 4) <> '.exe') and (Copy(Name, 9, 4) <> '.dat') then
    Exit;
  for I := 6 to 8 do
    if (Name[I] < '0') or (Name[I] > '9') then
      Exit;
  Result := True;
end;

function UnexpectedExistingFile(const Root, Prefix: String;
  const Expected: TStringList): String;
var
  Entry: TFindRec;
  Relative: String;
begin
  Result := '';
  if not FindFirst(AddBackslash(Root) + Prefix + '*', Entry) then begin
    Result := Prefix + ' (approval requires a readable directory)';
    Exit;
  end;
  try
    repeat
      if (Entry.Name <> '.') and (Entry.Name <> '..') then begin
        Relative := Prefix + Entry.Name;
        if Entry.Attributes and FILE_ATTRIBUTE_REPARSE_POINT <> 0 then
          Result := Relative
        else if Entry.Attributes and FILE_ATTRIBUTE_DIRECTORY <> 0 then
          Result := UnexpectedExistingFile(Root, Relative + '\', Expected)
        else if (Expected.IndexOf(Relative) < 0) and
                not ((Prefix = '') and IsUninstallerFile(Lowercase(Entry.Name))) then
          Result := Relative;
      end;
    until (Result <> '') or not FindNext(Entry);
  finally
    FindClose(Entry);
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Root, Unexpected, RegisteredRoot, SafetyVersion: String;
  Expected: TStringList;
  Entry: TFindRec;
  Nonempty, Registered: Boolean;
begin
  Result := '';
  Root := WizardDirValue;
  if FindFirst(Root, Entry) then begin
    try
      if Entry.Attributes and FILE_ATTRIBUTE_REPARSE_POINT <> 0 then begin
        Result := 'Choose a real directory for the installation.';
        Exit;
      end;
    finally
      FindClose(Entry);
    end;
  end;
  Registered := RegQueryStringValue(HKA, ExpandConstant('{#UninstallKey}'),
                                     'Inno Setup: App Path', RegisteredRoot);
  if Registered and
     (not RegQueryStringValue(HKA, '{#SafetyKey}',
                              '{#SafetyName}', SafetyVersion) or
      (CompareText('{#SafetyVersion}|' + RemoveBackslashUnlessRoot(RegisteredRoot),
                   RemoveBackslashUnlessRoot(SafetyVersion)) <> 0)) then begin
    Result := 'A legacy installation is registered. Back up any additions in its ' +
      'installation directory before using its uninstaller, then run Setup again.';
    Exit;
  end;
  if Registered and (CompareText(RemoveBackslashUnlessRoot(Root),
                                  RemoveBackslashUnlessRoot(RegisteredRoot)) <> 0) then begin
    Result := 'Use the registered installation directory or uninstall the previous version first.';
    Exit;
  end;
  if not DirExists(Root) then
    Exit;
  if not FindFirst(AddBackslash(Root) + '*', Entry) then begin
    Result := 'Setup could not inspect the selected directory.';
    Exit;
  end;
  Nonempty := False;
  try
    repeat
      Nonempty := (Entry.Name <> '.') and (Entry.Name <> '..');
    until Nonempty or not FindNext(Entry);
  finally
    FindClose(Entry);
  end;
  if not Nonempty then
    Exit;
  if not Registered then begin
    Result := 'Choose an empty directory or the registered installation directory.';
    Exit;
  end;
  Expected := TStringList.Create;
  try
    ExtractTemporaryFile('D2-COMPATIBILITY.txt');
    Expected.LoadFromFile(ExpandConstant('{tmp}\D2-COMPATIBILITY.txt'));
    Expected.Sort;
    Unexpected := UnexpectedExistingFile(Root, '', Expected);
    if Unexpected <> '' then
      Result := 'The destination has a file outside this version: ' + Unexpected +
        '. Preserve the existing installation and choose an empty folder, or remove ' +
        'the previous installation after backing up its own additions.';
  finally
    Expected.Free;
  end;
end;
