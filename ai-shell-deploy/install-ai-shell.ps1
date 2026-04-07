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

function Ensure-Directory {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) {
        New-Item -ItemType Directory -Path $Path -Force | Out-Null
    }
}

function Copy-TemplateFile {
    param(
        [string]$Source,
        [string]$Destination,
        [switch]$ForceOverwrite
    )

    if (-not (Test-Path -LiteralPath $Source)) {
        throw "Template file not found: $Source"
    }

    if ((Test-Path -LiteralPath $Destination) -and -not $ForceOverwrite) {
        Write-Host "    Skipping existing file: $Destination" -ForegroundColor Yellow
        return
    }

    Copy-Item -LiteralPath $Source -Destination $Destination -Force
    Write-Host "    Installed: $Destination" -ForegroundColor Green
}

function Ensure-ProfileFile {
    param([string]$ProfilePath)

    $profileDir = Split-Path -Parent $ProfilePath
    Ensure-Directory -Path $profileDir

    if (-not (Test-Path -LiteralPath $ProfilePath)) {
        New-Item -ItemType File -Path $ProfilePath -Force | Out-Null
        Write-Host "    Created profile: $ProfilePath" -ForegroundColor Green
    }
}

function Replace-ProfileBlock {
    param(
        [string]$ProfilePath,
        [string]$Block
    )

    $startMarker = "# >>> ai-shell start >>>"
    $endMarker   = "# <<< ai-shell end <<<"

    $content = ""
    if (Test-Path -LiteralPath $ProfilePath) {
        $content = Get-Content -LiteralPath $ProfilePath -Raw
    }

    $pattern = "(?s)" + [regex]::Escape($startMarker) + ".*?" + [regex]::Escape($endMarker)

    if ($content -match $pattern) {
        $newContent = [regex]::Replace($content, $pattern, $Block)
        Set-Content -LiteralPath $ProfilePath -Value $newContent -Encoding UTF8
        Write-Host "    Replaced existing ai-shell block in profile." -ForegroundColor Green
    } else {
        $prefix = if ([string]::IsNullOrWhiteSpace($content)) { "" } else { "`r`n" }
        Add-Content -LiteralPath $ProfilePath -Value ($prefix + $Block + "`r`n")
        Write-Host "    Added ai-shell block to profile." -ForegroundColor Green
    }
}

function Test-PowerShell7 {
    $version = $PSVersionTable.PSVersion
    if ($version.Major -lt 7) {
        Write-Warning "You are not running PowerShell 7+. Current version: $version"
        Write-Warning "This setup is intended for PowerShell 7 or later."
    } else {
        Write-Host "    PowerShell version OK: $version" -ForegroundColor Green
    }
}

function Test-AiderInPath {
    $cmd = Get-Command aider -ErrorAction SilentlyContinue
    if ($null -eq $cmd) {
        Write-Host "    Aider not found in PATH." -ForegroundColor Yellow
        Write-Host "    ai-shell will still be installed. Configure Aider later if needed." -ForegroundColor Yellow
    } else {
        Write-Host "    Aider found: $($cmd.Source)" -ForegroundColor Green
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

$profilePath = $PROFILE.CurrentUserAllHosts
if ([string]::IsNullOrWhiteSpace($profilePath)) {
    $profilePath = $PROFILE
}

$profileBlock = @"
# >>> ai-shell start >>>
`$AiShellRoot = "$aiShellRoot"
`$AiShellCfg  = Join-Path `$AiShellRoot "config"
`$AiShellBin  = Join-Path `$AiShellRoot "bin"

if (Test-Path (Join-Path `$AiShellCfg "ai-shell.ps1")) {
    . (Join-Path `$AiShellCfg "ai-shell.ps1")
}

if (Test-Path (Join-Path `$AiShellCfg "backend.ps1")) {
    . (Join-Path `$AiShellCfg "backend.ps1")
}

if (Test-Path (Join-Path `$AiShellCfg "user.local.ps1")) {
    . (Join-Path `$AiShellCfg "user.local.ps1")
}

function ask {
    param(
        [Parameter(ValueFromRemainingArguments = `$true)]
        [string[]]`$Query
    )
    & (Join-Path `$AiShellBin "ask.ps1") @Query
}
# <<< ai-shell end <<<
"@

Write-Step "Checking PowerShell version"
Test-PowerShell7

Write-Step "Creating ai-shell directories"
Ensure-Directory -Path $aiShellRoot
Ensure-Directory -Path $binDir
Ensure-Directory -Path $configDir
Ensure-Directory -Path $logsDir

Write-Step "Installing template files"
Copy-TemplateFile -Source (Join-Path $templatesDir "ai-shell.ps1") -Destination (Join-Path $configDir "ai-shell.ps1") -ForceOverwrite:$Force
Copy-TemplateFile -Source (Join-Path $templatesDir "backend.ps1")  -Destination (Join-Path $configDir "backend.ps1")  -ForceOverwrite:$Force
Copy-TemplateFile -Source (Join-Path $templatesDir "ask.ps1")      -Destination (Join-Path $binDir "ask.ps1")       -ForceOverwrite:$Force

$userLocalTemplate = Join-Path $templatesDir "user.local.template.ps1"
$userLocal         = Join-Path $configDir "user.local.ps1"

Write-Step "Ensuring user-local configuration"
if (Test-Path -LiteralPath $userLocal) {
    Write-Host "    Preserved existing user.local.ps1" -ForegroundColor Yellow
} else {
    if (-not (Test-Path -LiteralPath $userLocalTemplate)) {
        throw "Template file not found: $userLocalTemplate"
    }

    Copy-Item -LiteralPath $userLocalTemplate -Destination $userLocal -Force
    Write-Host "    Created user.local.ps1 from user.local.template.ps1" -ForegroundColor Green
}

Write-Step "Ensuring PowerShell profile exists"
Ensure-ProfileFile -ProfilePath $profilePath

Write-Step "Updating PowerShell profile"
Replace-ProfileBlock -ProfilePath $profilePath -Block $profileBlock

Write-Step "Checking optional backend availability"
Test-AiderInPath

Write-Step "Done"
Write-Host ""
Write-Host "Installed ai-shell under: $aiShellRoot" -ForegroundColor Green
Write-Host "Profile updated: $profilePath" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. Restart PowerShell, or run: . `"$profilePath`""
Write-Host "  2. Edit: `"$userLocal`""
Write-Host "  3. Set backend/model/provider API key in user.local.ps1 as needed"