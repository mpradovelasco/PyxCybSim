# Inno Setup for Windows packaging

PyxCybSim qualifies its D2 per-user installer with **Inno Setup 6**. The D2
build copies the accepted D1 portable payload into an installer. Dependency
resolution and native builds happen before that packaging step. For the
automated build, native inputs, and release gates, see
[Windows release candidates](release_candidate_windows.md).

## Install Inno Setup 6

From a non-elevated PowerShell session, install the current-user edition and
verify the compiler's location and version.

```powershell
winget install --id JRSoftware.InnoSetup -e -s winget --scope user

$inno6 = Join-Path $env:LOCALAPPDATA 'Programs\Inno Setup 6'
Get-Item (Join-Path $inno6 'ISCC.exe') |
    Select-Object FullName, @{Name='ProductVersion';Expression={$_.VersionInfo.ProductVersion}}
Set-Alias iscc (Join-Path $inno6 'ISCC.exe')
iscc
```

For a different installation directory, set `$inno6` to that directory. The
session alias lets you run the compiler without editing `PATH`. For optional
interactive use, open the compiler IDE with `& (Join-Path $inno6 'Compil32.exe')`.

## Build D2 from the accepted D1 payload

Run from the root of a clean checkout. Set `$payloadDir` to the extracted,
accepted D1 directory and `$outDir` to an existing writable output directory.
Set `$appVersion` from the staged D1 Workbench launcher's `--version` output.
Copy the D1 `THIRD_PARTY_NOTICES.md` byte for byte to `installer-notices.txt`
in the output directory, then pass that copy to the compiler.

```powershell
$payloadDir = 'C:\path\to\accepted-d1'
$outDir = 'C:\path\to\output'
$appVersion = '<version from the staged D1 payload>'
$noticesFile = Join-Path $outDir 'installer-notices.txt'

& (Join-Path $payloadDir 'PyxCybSim-Workbench.cmd') --version
Copy-Item -LiteralPath (Join-Path $payloadDir 'THIRD_PARTY_NOTICES.md') -Destination $noticesFile
iscc "/DPayloadDir=$payloadDir" "/DOutDir=$outDir" "/DAppVersion=$appVersion" `
     "/DThirdPartyNoticesFile=$noticesFile" .\packaging\pyxcybsim_workbench.iss
```

[Installer source](../../packaging/pyxcybsim_workbench.iss) ·
[Candidate qualification](release_candidate_windows.md#calificar-antes-de-distribuir)

## Optional Inno Setup 7 evaluation

Inno Setup 7 can coexist with version 6. Use it for compatibility evaluation
and qualify the installer source and acceptance procedure before any change
to the release toolchain. Install the x64 edition for the current user as follows.

```powershell
winget install --id JRSoftware.InnoSetup.7 -e -s winget --scope user --architecture x64

$inno7 = Join-Path $env:LOCALAPPDATA 'Programs\Inno Setup 7'
Set-Alias iscc7 (Join-Path $inno7 'ISCC.exe')
Get-Item (Join-Path $inno7 'ISCC.exe') |
    Select-Object FullName, @{Name='ProductVersion';Expression={$_.VersionInfo.ProductVersion}}
& (Join-Path $inno7 'Compil32.exe')
```

To keep the aliases across sessions, open your PowerShell profile with
`notepad $PROFILE` and add these lines.

```powershell
Set-Alias iscc  "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
Set-Alias iscc7 "$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe"
```
