# install-ai-deploy
# Despliegue de ai-shell en el perfil PowerShell
# Ejecutar como
# ./install-ai-deploy 
# Si se quiere reinstalar sobreescribiendo archivos de plantilla:
# ./install-ai-deploy -Force
# Tras la instalación recargar el perfil 
# . $PROFILE.CurrentUserAllHosts 
# o cerrar y volver a entrar en PowerShell

[CmdletBinding()]
param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Write-Info {
    param([string]$Message)
    Write-Host "    $Message" -ForegroundColor Green
}

function Write-Skip {
    param([string]$Message)
    Write-Host "    $Message" -ForegroundColor Yellow
}

function Ensure-Directory {
    param([Parameter(Mandatory)][string]$Path)

    if (-not (Test-Path -LiteralPath $Path)) {
        New-Item -ItemType Directory -Path $Path -Force | Out-Null
    }
}

function Ensure-ProfileFile {
    param([Parameter(Mandatory)][string]$ProfilePath)

    $profileDir = Split-Path -Parent $ProfilePath
    Ensure-Directory -Path $profileDir

    if (-not (Test-Path -LiteralPath $ProfilePath)) {
        New-Item -ItemType File -Path $ProfilePath -Force | Out-Null
        Write-Info "Created profile: $ProfilePath"
    }
}

function Copy-TemplateFile {
    param(
        [Parameter(Mandatory)][string]$Source,
        [Parameter(Mandatory)][string]$Destination,
        [switch]$ForceOverwrite
    )

    if (-not (Test-Path -LiteralPath $Source)) {
        throw "Template file not found: $Source"
    }

    if ((Test-Path -LiteralPath $Destination) -and -not $ForceOverwrite) {
        Write-Skip "Skipping existing file: $Destination"
        return
    }

    $destDir = Split-Path -Parent $Destination
    Ensure-Directory -Path $destDir

    Copy-Item -LiteralPath $Source -Destination $Destination -Force
    Write-Info "Installed: $Destination"
}

function Install-TemplateSet {
    param(
        [Parameter(Mandatory)][array]$Items,
        [switch]$ForceOverwrite
    )

    foreach ($item in $Items) {
        Copy-TemplateFile -Source $item.Source -Destination $item.Destination -ForceOverwrite:$ForceOverwrite
    }
}

function Unblock-TreeFiles {
    param(
        [Parameter(Mandatory)][string]$RootPath,
        [string[]]$Include = @("*.ps1", "*.psm1", "*.psd1")
    )

    if (-not (Test-Path -LiteralPath $RootPath)) {
        Write-Skip "Nothing to unblock. Path not found: $RootPath"
        return
    }

    $files = Get-ChildItem -LiteralPath $RootPath -Recurse -File | Where-Object {
        $name = $_.Name
        foreach ($pattern in $Include) {
            if ($name -like $pattern) { return $true }
        }
        return $false
    }

    if (-not $files) {
        Write-Skip "No matching files to unblock under: $RootPath"
        return
    }

    foreach ($file in $files) {
        try {
            Unblock-File -LiteralPath $file.FullName -ErrorAction Stop
            Write-Info "Unblocked: $($file.FullName)"
        }
        catch {
            Write-Warning "Could not unblock: $($file.FullName) - $($_.Exception.Message)"
        }
    }
}

function Replace-ProfileBlock {
    param(
        [Parameter(Mandatory)][string]$ProfilePath,
        [Parameter(Mandatory)][string]$Block
    )

    $startMarker = "# >>> ai-shell start >>>"
    $endMarker   = "# <<< ai-shell end <<<"

    [string]$content = ""

    if (Test-Path -LiteralPath $ProfilePath) {
        $raw = Get-Content -LiteralPath $ProfilePath -Raw -ErrorAction SilentlyContinue
        if ($null -ne $raw) {
            [string]$content = $raw
        }
    }

    $pattern = "(?s)" + [regex]::Escape($startMarker) + ".*?" + [regex]::Escape($endMarker)
    $match   = [regex]::Match($content, $pattern)

    if ($match.Success) {
        $before = $content.Substring(0, $match.Index)
        $after  = $content.Substring($match.Index + $match.Length)
        $newContent = $before + $Block + $after

        Set-Content -LiteralPath $ProfilePath -Value $newContent -Encoding UTF8
        Write-Info "Replaced existing ai-shell block in profile."
    }
    else {
        $prefix = if ([string]::IsNullOrWhiteSpace($content)) { "" } else { "`r`n" }
        Add-Content -LiteralPath $ProfilePath -Value ($prefix + $Block + "`r`n")
        Write-Info "Added ai-shell block to profile."
    }
}

function Test-PowerShell7 {
    $version = $PSVersionTable.PSVersion
    if ($version.Major -lt 7) {
        Write-Warning "You are not running PowerShell 7+. Current version: $version"
        Write-Warning "This setup is intended for PowerShell 7 or later."
    }
    else {
        Write-Info "PowerShell version OK: $version"
    }
}

function Test-AiderInPath {
    $cmd = Get-Command aider -ErrorAction SilentlyContinue
    if ($null -eq $cmd) {
        Write-Skip "Aider not found in PATH."
        Write-Skip "ai-shell will still be installed. Configure Aider later if needed."
    }
    else {
        Write-Info "Aider found: $($cmd.Source)"
    }
}

$scriptRoot   = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot     = Split-Path -Parent $scriptRoot
$templatesDir = Join-Path $scriptRoot "templates"

if (-not (Test-Path -LiteralPath $templatesDir)) {
    throw "Templates directory not found: $templatesDir"
}

$aiShellRoot = Join-Path $repoRoot "ai-shell"
$binDir      = Join-Path $aiShellRoot "bin"
$configDir   = Join-Path $aiShellRoot "config"
$logsDir     = Join-Path $aiShellRoot "logs"


$userDocs = [Environment]::GetFolderPath("MyDocuments")
$canonicalProfile = Join-Path $userDocs "PowerShell\Profile.ps1"
$pwshCurrentHostProfile = Join-Path $userDocs "PowerShell\Microsoft.PowerShell_profile.ps1"

$winPsAllHostsProfile = Join-Path $userDocs "WindowsPowerShell\Profile.ps1"
$winPsCurrentHostProfile = Join-Path $userDocs "WindowsPowerShell\Microsoft.PowerShell_profile.ps1"

$binScripts = @(
    "ask.ps1",
    "explain.ps1",
    "ai-status.ps1",
    "ask-file.ps1",
    "ask-last.ps1",
    "ask-cmd.ps1"
)

$configScripts = @(
    "ai-shell.ps1",
    "backend.ps1"
)

$installItems = @()

foreach ($name in $configScripts) {
    $installItems += [pscustomobject]@{
        Source      = Join-Path $templatesDir $name
        Destination = Join-Path $configDir $name
    }
}

foreach ($name in $binScripts) {
    $installItems += [pscustomobject]@{
        Source      = Join-Path $templatesDir $name
        Destination = Join-Path $binDir $name
    }
}

$userLocalTemplate = Join-Path $templatesDir "user.local.template.ps1"
$userLocal         = Join-Path $configDir "user.local.ps1"

$profileTemplatePath = Join-Path $templatesDir "profile.block.ps1"

if (-not (Test-Path -LiteralPath $profileTemplatePath)) {
    throw "Profile block template not found: $profileTemplatePath"
}

$profileBlock = Get-Content -LiteralPath $profileTemplatePath -Raw
$profileBlock = $profileBlock.Replace("__AI_SHELL_ROOT__", $aiShellRoot)

$pwshHostLoaderBlock = @"
# >>> ai-shell host-loader start >>>
`$canonicalProfile = "$canonicalProfile"
`$thisProfile = `$MyInvocation.MyCommand.Path

if (
    (Test-Path -LiteralPath `$canonicalProfile) -and
    (`$canonicalProfile -ne `$thisProfile)
) {
    . `$canonicalProfile
}
# <<< ai-shell host-loader end <<<
"@

$windowsPsHostLoaderBlock = @"
# >>> ai-shell host-loader start >>>
`$canonicalProfile = "$canonicalProfile"
`$thisProfile = `$MyInvocation.MyCommand.Path

if (
    (Test-Path -LiteralPath `$canonicalProfile) -and
    (`$canonicalProfile -ne `$thisProfile)
) {
    . `$canonicalProfile
}
# <<< ai-shell host-loader end <<<
"@

Write-Step "Checking PowerShell version"
Test-PowerShell7

Write-Step "Creating ai-shell directories"
Ensure-Directory -Path $aiShellRoot
Ensure-Directory -Path $binDir
Ensure-Directory -Path $configDir
Ensure-Directory -Path $logsDir

Write-Step "Installing template files"
Install-TemplateSet -Items $installItems -ForceOverwrite:$Force

Write-Step "Ensuring user-local configuration"
if (Test-Path -LiteralPath $userLocal) {
    Write-Skip "Preserved existing user.local.ps1"
}
else {
    if (-not (Test-Path -LiteralPath $userLocalTemplate)) {
        throw "Template file not found: $userLocalTemplate"
    }

    Copy-Item -LiteralPath $userLocalTemplate -Destination $userLocal -Force
    Write-Info "Created user.local.ps1 from user.local.template.ps1"
}

Write-Step "Unblocking ai-shell scripts"
Unblock-TreeFiles -RootPath $binDir
Unblock-TreeFiles -RootPath $configDir

function Replace-TaggedBlock {
    param(
        [Parameter(Mandatory)][string]$ProfilePath,
        [Parameter(Mandatory)][string]$StartMarker,
        [Parameter(Mandatory)][string]$EndMarker,
        [Parameter(Mandatory)][string]$Block
    )

    [string]$content = ""

    if (Test-Path -LiteralPath $ProfilePath) {
        $raw = Get-Content -LiteralPath $ProfilePath -Raw -ErrorAction SilentlyContinue
        if ($null -ne $raw) {
            [string]$content = $raw
        }
    }

    $pattern = "(?s)" + [regex]::Escape($StartMarker) + ".*?" + [regex]::Escape($EndMarker)
    $match   = [regex]::Match($content, $pattern)

    if ($match.Success) {
        $before = $content.Substring(0, $match.Index)
        $after  = $content.Substring($match.Index + $match.Length)
        $newContent = $before + $Block + $after

        Set-Content -LiteralPath $ProfilePath -Value $newContent -Encoding UTF8
        Write-Info "Replaced existing tagged block in profile."
    }
    else {
        $prefix = if ([string]::IsNullOrWhiteSpace($content)) { "" } else { "`r`n" }
        Add-Content -LiteralPath $ProfilePath -Value ($prefix + $Block + "`r`n")
        Write-Info "Added tagged block to profile."
    }
}

Write-Step "Ensuring PowerShell profiles exist"
Ensure-ProfileFile -ProfilePath $canonicalProfile
Ensure-ProfileFile -ProfilePath $pwshCurrentHostProfile
Ensure-ProfileFile -ProfilePath $winPsAllHostsProfile
Ensure-ProfileFile -ProfilePath $winPsCurrentHostProfile

Write-Step "Updating canonical PowerShell profile"
Replace-ProfileBlock -ProfilePath $canonicalProfile -Block $profileBlock

Write-Step "Updating PowerShell 7 current-host loader"
Replace-TaggedBlock `
    -ProfilePath $pwshCurrentHostProfile `
    -StartMarker "# >>> ai-shell host-loader start >>>" `
    -EndMarker   "# <<< ai-shell host-loader end <<<" `
    -Block $pwshHostLoaderBlock

Write-Step "Updating Windows PowerShell all-hosts loader"
Replace-TaggedBlock `
    -ProfilePath $winPsAllHostsProfile `
    -StartMarker "# >>> ai-shell host-loader start >>>" `
    -EndMarker   "# <<< ai-shell host-loader end <<<" `
    -Block $windowsPsHostLoaderBlock

Write-Step "Updating Windows PowerShell current-host loader"
Replace-TaggedBlock `
    -ProfilePath $winPsCurrentHostProfile `
    -StartMarker "# >>> ai-shell host-loader start >>>" `
    -EndMarker   "# <<< ai-shell host-loader end <<<" `
    -Block $windowsPsHostLoaderBlock

Write-Step "Checking optional backend availability"
Test-AiderInPath

Write-Step "Done"
Write-Host ""
Write-Host "Installed ai-shell under: $aiShellRoot" -ForegroundColor Green
Write-Host "Canonical profile updated: $canonicalProfile" -ForegroundColor Green
Write-Host "PowerShell 7 current-host profile updated: $pwshCurrentHostProfile" -ForegroundColor Green
Write-Host "Windows PowerShell all-hosts profile updated: $winPsAllHostsProfile" -ForegroundColor Green
Write-Host "Windows PowerShell current-host profile updated: $winPsCurrentHostProfile" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. Restart PowerShell, or run: . `"$canonicalProfile`""
Write-Host "  2. Edit: `"$userLocal`""
Write-Host "  3. Set backend/model/provider API key in user.local.ps1 as needed"