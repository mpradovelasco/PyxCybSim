# install-ai-shell
# Deploy ai-shell into the repository and PowerShell profiles.
# Usage:
#   ./install-ai-shell.ps1
#   ./install-ai-shell.ps1 -Force
# After installation, reload a profile, for example:
#   . $PROFILE.CurrentUserAllHosts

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

function Get-RelativePathSafe {
    param(
        [Parameter(Mandatory = $true)][string]$BasePath,
        [Parameter(Mandatory = $true)][string]$FullPath
    )

    $base = [System.IO.Path]::GetFullPath($BasePath)
    if (-not $base.EndsWith([System.IO.Path]::DirectorySeparatorChar.ToString())) {
        $base += [System.IO.Path]::DirectorySeparatorChar
    }

    $baseUri = New-Object System.Uri($base)
    $fullUri = New-Object System.Uri([System.IO.Path]::GetFullPath($FullPath))
    $relativeUri = $baseUri.MakeRelativeUri($fullUri).ToString()
    return [System.Uri]::UnescapeDataString($relativeUri).Replace('/', '\')
}

function Copy-TemplateTree {
    param(
        [Parameter(Mandatory = $true)][string]$SourceRoot,
        [Parameter(Mandatory = $true)][string]$DestinationRoot,
        [switch]$ForceOverwrite
    )

    if (-not (Test-Path -LiteralPath $SourceRoot)) {
        throw "Template tree not found: $SourceRoot"
    }

    $sourceRootResolved = (Resolve-Path -LiteralPath $SourceRoot).Path

    Get-ChildItem -LiteralPath $sourceRootResolved -Recurse -File | ForEach-Object {
    $relative = Get-RelativePathSafe -BasePath $sourceRootResolved -FullPath $_.FullName
    $dest = Join-Path $DestinationRoot $relative
    Copy-TemplateFile -Source $_.FullName -Destination $dest -ForceOverwrite:$ForceOverwrite
    }
}

function Unblock-TreeFiles {
    param(
        [Parameter(Mandatory)][string]$RootPath,
        [string[]]$Include = @("*.ps1", "*.psm1", "*.psd1", "*.md", "*.yml", "*.yaml")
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

function Remove-TaggedBlockIfPresent {
    param(
        [Parameter(Mandatory)][string]$ProfilePath,
        [Parameter(Mandatory)][string]$StartMarker,
        [Parameter(Mandatory)][string]$EndMarker,
        [string]$Description = "tagged block"
    )

    if (-not (Test-Path -LiteralPath $ProfilePath)) {
        return
    }

    [string]$content = ""
    $raw = Get-Content -LiteralPath $ProfilePath -Raw -ErrorAction SilentlyContinue
    if ($null -ne $raw) {
        [string]$content = $raw
    }

    $pattern = "(?s)" + [regex]::Escape($StartMarker) + ".*?" + [regex]::Escape($EndMarker)
    $newContent = [regex]::Replace($content, $pattern, "")

    if ($newContent -ceq $content) {
        return
    }

    Set-Content -LiteralPath $ProfilePath -Value $newContent -Encoding UTF8
    Write-Info "Removed legacy $Description from profile: $ProfilePath"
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
$promptDir   = Join-Path $aiShellRoot "prompts"

$userDocs = [Environment]::GetFolderPath("MyDocuments")
$canonicalProfile          = Join-Path $userDocs "PowerShell\Profile.ps1"
$pwshCurrentHostProfile    = Join-Path $userDocs "PowerShell\Microsoft.PowerShell_profile.ps1"
$winPsAllHostsProfile      = Join-Path $userDocs "WindowsPowerShell\Profile.ps1"
$winPsCurrentHostProfile   = Join-Path $userDocs "WindowsPowerShell\Microsoft.PowerShell_profile.ps1"

$binScripts = @(
    "ask.ps1",
    "explain.ps1",
    "ai-status.ps1",
    "ask-file.ps1",
    "ask-last.ps1",
    "ask-cmd.ps1",
    "ai-plan.ps1",
    "ai-arch.ps1"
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

$aiderConfigTemplate = Join-Path $templatesDir "aider.conf.yml"
$aiderConfigDest     = Join-Path $repoRoot ".aider.conf.yml"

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

Write-Step "Checking prerequisites"
Test-PowerShell7
Test-AiderInPath

Write-Step "Ensuring ai-shell directories"
Ensure-Directory -Path $aiShellRoot
Ensure-Directory -Path $binDir
Ensure-Directory -Path $configDir
Ensure-Directory -Path $logsDir
Ensure-Directory -Path $promptDir

Write-Step "Installing config and command scripts"
foreach ($item in $installItems) {
    Copy-TemplateFile -Source $item.Source -Destination $item.Destination -ForceOverwrite:$Force
}

Write-Step "Installing prompt files"
Copy-TemplateTree -SourceRoot (Join-Path $templatesDir "prompts") -DestinationRoot $promptDir -ForceOverwrite:$Force

Write-Step "Installing repo aider config"
Copy-TemplateFile -Source $aiderConfigTemplate -Destination $aiderConfigDest -ForceOverwrite:$Force

Write-Step "Ensuring user-local configuration"
if (Test-Path -LiteralPath $userLocal) {
    Write-Skip "Preserved existing user.local.ps1"
}
else {
    Copy-TemplateFile -Source $userLocalTemplate -Destination $userLocal -ForceOverwrite:$false
    Write-Info "Created user.local.ps1 from user.local.template.ps1"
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
Remove-TaggedBlockIfPresent `
    -ProfilePath $pwshCurrentHostProfile `
    -StartMarker "# >>> ai-shell start >>>" `
    -EndMarker   "# <<< ai-shell end <<<" `
    -Description "ai-shell function block"

Write-Step "Updating Windows PowerShell all-hosts loader"
Replace-TaggedBlock `
    -ProfilePath $winPsAllHostsProfile `
    -StartMarker "# >>> ai-shell host-loader start >>>" `
    -EndMarker   "# <<< ai-shell host-loader end <<<" `
    -Block $windowsPsHostLoaderBlock
Remove-TaggedBlockIfPresent `
    -ProfilePath $winPsAllHostsProfile `
    -StartMarker "# >>> ai-shell start >>>" `
    -EndMarker   "# <<< ai-shell end <<<" `
    -Description "ai-shell function block"

Write-Step "Updating Windows PowerShell current-host loader"
Replace-TaggedBlock `
    -ProfilePath $winPsCurrentHostProfile `
    -StartMarker "# >>> ai-shell host-loader start >>>" `
    -EndMarker   "# <<< ai-shell host-loader end <<<" `
    -Block $windowsPsHostLoaderBlock
Remove-TaggedBlockIfPresent `
    -ProfilePath $winPsCurrentHostProfile `
    -StartMarker "# >>> ai-shell start >>>" `
    -EndMarker   "# <<< ai-shell end <<<" `
    -Description "ai-shell function block"

Write-Step "Unblocking installed files"
Unblock-TreeFiles -RootPath $binDir
Unblock-TreeFiles -RootPath $configDir
Unblock-TreeFiles -RootPath $promptDir
try {
    Unblock-File -LiteralPath $aiderConfigDest -ErrorAction Stop
    Write-Info "Unblocked: $aiderConfigDest"
}
catch {
    Write-Warning "Could not unblock: $aiderConfigDest - $($_.Exception.Message)"
}

Write-Step "Done"
Write-Host ""
Write-Host "Installed ai-shell under: $aiShellRoot" -ForegroundColor Green
Write-Host "Canonical profile updated: $canonicalProfile" -ForegroundColor Green
Write-Host "PowerShell 7 current-host profile updated: $pwshCurrentHostProfile" -ForegroundColor Green
Write-Host "Windows PowerShell all-hosts profile updated: $winPsAllHostsProfile" -ForegroundColor Green
Write-Host "Windows PowerShell current-host profile updated: $winPsCurrentHostProfile" -ForegroundColor Green
Write-Host "Aider config template installed at: $aiderConfigDest" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. Restart PowerShell, or run: . `"$canonicalProfile`""
Write-Host "  2. Edit: `"$userLocal`""
Write-Host "  3. Set backend/model/provider API key in user.local.ps1 as needed"
