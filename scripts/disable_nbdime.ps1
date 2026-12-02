<#
.SYNOPSIS
  Desactiva la configuración LOCAL de nbdime para este repositorio.

.DESCRIPTION
  Elimina de .git/config local las claves diff/merge.jupyternotebook.
  No modifica .gitattributes, no afecta a nbstripout y no elimina la
  configuración global de usuario.

  Desde la raíz del repositorio:
    pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\disable_nbdime.ps1
#>

param(
    [switch]$FixUserGitAttributesWarning
)

$ErrorActionPreference = "Stop"

function Write-Info([string]$msg) { Write-Host "[INFO]  $msg" -ForegroundColor Cyan }
function Write-Ok([string]$msg)   { Write-Host "[OK]    $msg" -ForegroundColor Green }
function Write-Warn([string]$msg) { Write-Host "[WARN]  $msg" -ForegroundColor Yellow }
function Write-Fail([string]$msg) { Write-Host "[ERROR] $msg" -ForegroundColor Red }

function Exit-WithError {
    param([string]$Message, [int]$Code = 1)
    Write-Fail $Message
    exit $Code
}

function Ensure-GitRepoRoot {
    try {
        $root = (& git rev-parse --show-toplevel 2>$null).Trim()
    } catch {
        Exit-WithError "No estás dentro de un repositorio Git."
    }
    if ([string]::IsNullOrWhiteSpace($root)) {
        Exit-WithError "No se pudo resolver la raíz del repositorio Git."
    }
    Set-Location $root
    Write-Ok "Repositorio Git: $root"
}

function Unset-GitConfigLocalIfPresent {
    param([Parameter(Mandatory = $true)][string]$Key)

    $values = & git config --local --get-all $Key 2>$null
    if ($LASTEXITCODE -eq 0 -and $null -ne $values -and ($values | Where-Object { $_ -ne "" }).Count -gt 0) {
        & git config --local --unset-all $Key 2>$null
        Write-Info "Eliminado de .git/config local: $Key"
    } else {
        Write-Info "No configurado localmente: $Key"
    }
}

function Ensure-UserGitAttributesFile {
    $dir = Join-Path $env:USERPROFILE ".config\git"
    $file = Join-Path $dir "attributes"
    try {
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
        New-Item -ItemType File -Force -Path $file | Out-Null
        Write-Ok "Fichero global de atributos de usuario disponible: $file"
    } catch {
        Write-Warn "No se pudo crear $file. Revisa permisos de $dir. Detalle: $($_.Exception.Message)"
    }
}

Write-Host ""
Write-Host "========================================================" -ForegroundColor Magenta
Write-Host " Desactivación local de nbdime" -ForegroundColor Magenta
Write-Host "========================================================" -ForegroundColor Magenta
Write-Host ""

Ensure-GitRepoRoot
if ($FixUserGitAttributesWarning) {
    Ensure-UserGitAttributesFile
}

Unset-GitConfigLocalIfPresent "diff.jupyternotebook.textconv"
Unset-GitConfigLocalIfPresent "diff.jupyternotebook.command"
Unset-GitConfigLocalIfPresent "merge.jupyternotebook.name"
Unset-GitConfigLocalIfPresent "merge.jupyternotebook.driver"

Write-Host ""
Write-Ok "nbdime local DESACTIVADO. .gitattributes y nbstripout no se han modificado."
Write-Info "Configuración jupyternotebook que queda efectiva por otros niveles, si existe:"
& git config --show-origin --get-regexp "^(diff|merge)\.jupyternotebook" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Warn "No queda configuración diff/merge.jupyternotebook efectiva. Si .gitattributes usa esos atributos, Git hará diff/merge sin nbdime hasta que se configure global o localmente."
}

Write-Host ""
Write-Host "Validación recomendada:" -ForegroundColor Yellow
Write-Host "  git config --show-origin --get-regexp `"^(diff|merge)\.jupyternotebook`""
Write-Host "  git status --short"
Write-Host ""
