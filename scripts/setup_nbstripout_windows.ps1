<#
.SYNOPSIS
  Configura nbstripout para un repositorio Git en Windows.

.DESCRIPTION
  Script pensado para Windows/PowerShell. Configura nbstripout como filtro
  LOCAL del repositorio y mantiene las reglas versionadas de .gitattributes
  necesarias para notebooks.

  Política deliberada:
  - nbstripout se configura LOCALMENTE en .git/config porque depende del
    Python/Conda real de cada máquina.
  - nbdime NO se configura aquí. Este script elimina configuraciones locales
    residuales de jupyternotebook para evitar que rutas antiguas o mal citadas
    sobrescriban una configuración global válida.
  - Para habilitar nbdime localmente, ejecutar después .\scripts\enable_nbdime.ps1.
  - Para deshabilitar solo nbdime local, usar .\scripts\disable_nbdime.ps1.

.NOTES
  Ejecutar desde la raíz del repositorio:
    pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\setup_nbstripout_windows.ps1

  Ejemplo sin renormalización:
    pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\setup_nbstripout_windows.ps1 -NoRenormalize
#>

param(
    [string]$CondaEnv = "om_env",
    [switch]$NoRenormalize,
    [switch]$KeepLocalNbdime,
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

function Test-IsWindows {
    return $env:OS -eq "Windows_NT"
}

function Ensure-CommandExists {
    param(
        [Parameter(Mandatory = $true)][string]$CommandName,
        [Parameter(Mandatory = $true)][string]$FriendlyName
    )
    $cmd = Get-Command $CommandName -ErrorAction SilentlyContinue
    if (-not $cmd) {
        Exit-WithError "No se encontró $FriendlyName ('$CommandName') en PATH."
    }
    return $cmd
}

function Convert-ToGitPath {
    param([Parameter(Mandatory = $true)][string]$Path)
    return $Path.Replace("\", "/")
}

function Invoke-GitConfigUnsetLocal {
    param([Parameter(Mandatory = $true)][string]$Key)
    & git config --local --unset-all $Key 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Info "Eliminada configuración local: $Key"
    }
}

function Ensure-GitAttributesLine {
    param(
        [Parameter(Mandatory = $true)][string]$FilePath,
        [Parameter(Mandatory = $true)][string]$Line
    )

    if (-not (Test-Path $FilePath)) {
        Write-Info "Creando $FilePath."
        New-Item -Path $FilePath -ItemType File -Force | Out-Null
    }

    $content = Get-Content -LiteralPath $FilePath -ErrorAction Stop
    if ($content -contains $Line) {
        Write-Ok "Regla presente en .gitattributes: $Line"
        return
    }

    Write-Warn "Falta en .gitattributes; se añadirá sin reescribir reglas existentes: $Line"
    Add-Content -LiteralPath $FilePath -Value $Line -Encoding UTF8
}

function Repair-GitAttributesNotebookRules {
    param([Parameter(Mandatory = $true)][string]$FilePath)

    if (-not (Test-Path $FilePath)) {
        Write-Info "Creando $FilePath."
        New-Item -Path $FilePath -ItemType File -Force | Out-Null
    }

    $notebookRulePatterns = @(
        '^\s*# Jupyter notebooks\s*$',
        '^\s*\*\.ipynb\s+',
        '^\s*# The following notebooks are versioned with their outputs\s*$',
        '^\s*experiments/\*\*/results/\*\.ipynb\s+',
        '^\s*experiments/\*\*/tutorial/\*\.ipynb\s+',
        '^\s*# Jupyter checkpoint folders\s*$',
        '^\s*\.ipynb_checkpoints/\s*$',
        '^\s*\*\*/\.ipynb_checkpoints/\s*$'
    )

    $content = @(Get-Content -LiteralPath $FilePath -ErrorAction Stop)
    $filtered = @()
    foreach ($line in $content) {
        $isNotebookRule = $false
        foreach ($pattern in $notebookRulePatterns) {
            if ($line -match $pattern) {
                $isNotebookRule = $true
                break
            }
        }
        if (-not $isNotebookRule) {
            $filtered += $line
        }
    }

    while ($filtered.Count -gt 0 -and [string]::IsNullOrWhiteSpace($filtered[$filtered.Count - 1])) {
        if ($filtered.Count -eq 1) {
            $filtered = @()
        } else {
            $filtered = $filtered[0..($filtered.Count - 2)]
        }
    }

    $canonicalNotebookBlock = @(
        "",
        "# Jupyter notebooks",
        "*.ipynb filter=nbstripout diff=jupyternotebook merge=jupyternotebook",
        "",
        "# The following notebooks are versioned with their outputs",
        "experiments/**/results/*.ipynb -filter diff=jupyternotebook merge=jupyternotebook",
        "experiments/**/tutorial/*.ipynb -filter diff=jupyternotebook merge=jupyternotebook",
        "",
        "# Jupyter checkpoint folders",
        ".ipynb_checkpoints/",
        "**/.ipynb_checkpoints/"
    )

    $updated = @($filtered) + $canonicalNotebookBlock
    Set-Content -LiteralPath $FilePath -Value $updated -Encoding UTF8
    Write-Ok "Reglas notebook de .gitattributes normalizadas."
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
Write-Host " Configuración de nbstripout para Windows + Git" -ForegroundColor Magenta
Write-Host "========================================================" -ForegroundColor Magenta
Write-Host ""

if (-not (Test-IsWindows)) {
    Exit-WithError "Este script es SOLO para Windows. No usar en Linux o macOS."
}
Write-Ok "Sistema operativo Windows detectado."

$gitCmd = Ensure-CommandExists -CommandName "git" -FriendlyName "Git"
Write-Ok "Git encontrado: $($gitCmd.Source)"

try {
    $repoRoot = (& git rev-parse --show-toplevel 2>$null).Trim()
} catch {
    Exit-WithError "No estás dentro de un repositorio Git."
}
if ([string]::IsNullOrWhiteSpace($repoRoot)) {
    Exit-WithError "No se pudo resolver la raíz del repositorio Git."
}
Write-Ok "Repositorio Git detectado en: $repoRoot"
Set-Location $repoRoot

if ($FixUserGitAttributesWarning) {
    Ensure-UserGitAttributesFile
}

$condaCmd = Get-Command conda -ErrorAction SilentlyContinue
if (-not $condaCmd) {
    Exit-WithError "No se encontró 'conda' en PATH. Abre PowerShell desde un entorno donde Conda esté disponible."
}
Write-Ok "Conda encontrado: $($condaCmd.Source)"

Write-Info "Inicializando integración de Conda en PowerShell..."
try {
    $condaHook = (& conda shell.powershell hook) -join [Environment]::NewLine
    if ([string]::IsNullOrWhiteSpace($condaHook)) {
        Exit-WithError "No se pudo obtener el hook de Conda para PowerShell."
    }
    Invoke-Expression $condaHook
} catch {
    Exit-WithError "Falló la inicialización del hook de Conda: $($_.Exception.Message)"
}
Write-Ok "Hook de Conda cargado."

Write-Info "Activando entorno Conda: $CondaEnv"
try {
    conda activate $CondaEnv
} catch {
    Exit-WithError "No se pudo activar el entorno Conda '$CondaEnv'."
}

$activeEnv = $env:CONDA_DEFAULT_ENV
if ([string]::IsNullOrWhiteSpace($activeEnv)) {
    Write-Warn "CONDA_DEFAULT_ENV está vacío. Se validará con el python activo."
} else {
    Write-Ok "Entorno Conda reportado: $activeEnv"
}

$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) {
    Exit-WithError "No se encontró 'python' tras activar '$CondaEnv'."
}
$pythonExe = $pythonCmd.Source
Write-Ok "Python detectado: $pythonExe"

Write-Info "Verificando nbstripout..."
& $pythonExe -m nbstripout --version | Out-Null
if ($LASTEXITCODE -ne 0) {
    Exit-WithError "nbstripout no está disponible en el entorno '$CondaEnv'."
}
Write-Ok "nbstripout está instalado y accesible."

# nbdime es opcional en setup. Solo detectamos para informar.
$nbdimeDiffCmd = Get-Command git-nbdiffdriver -ErrorAction SilentlyContinue
$nbdimeMergeCmd = Get-Command git-nbmergedriver -ErrorAction SilentlyContinue
if ($nbdimeDiffCmd -and $nbdimeMergeCmd) {
    Write-Ok "nbdime está disponible en PATH actual. No se configurará localmente desde setup."
} else {
    Write-Warn "nbdime no está disponible completamente en PATH actual. Esto no afecta a nbstripout."
}

$pythonGit = Convert-ToGitPath -Path $pythonExe
Write-Ok "Ruta Python adaptada para Git: $pythonGit"

if (-not $KeepLocalNbdime) {
    Write-Info "Eliminando configuraciones locales residuales de nbdime/jupyternotebook..."
    Invoke-GitConfigUnsetLocal "diff.jupyternotebook.textconv"
    Invoke-GitConfigUnsetLocal "diff.jupyternotebook.command"
    Invoke-GitConfigUnsetLocal "merge.jupyternotebook.name"
    Invoke-GitConfigUnsetLocal "merge.jupyternotebook.driver"
    Write-Ok "Limpieza local de nbdime completada. La configuración global, si existe, queda intacta."
} else {
    Write-Warn "Se conserva configuración local de nbdime por petición del usuario (-KeepLocalNbdime)."
}

Write-Info "Configurando filtro nbstripout en .git/config local..."
$cleanCmd = "`"$pythonGit`" -m nbstripout --keep-id --keep-count"
$smudgeCmd = "cat"
& git config --local filter.nbstripout.clean $cleanCmd
& git config --local filter.nbstripout.smudge $smudgeCmd
& git config --local filter.nbstripout.required true
& git config --local filter.nbstripout.extrakeys "metadata.kernelspec metadata.language_info.version metadata.vscode"
Write-Ok "Filtro nbstripout configurado localmente."

Write-Info "Asegurando reglas mínimas en .gitattributes sin destruir contenido existente..."
Ensure-GitAttributesLine ".gitattributes" "* text=auto"
Ensure-GitAttributesLine ".gitattributes" "*.bat text eol=crlf"
Ensure-GitAttributesLine ".gitattributes" "*.cmd text eol=crlf"
Ensure-GitAttributesLine ".gitattributes" "*.ps1 text eol=crlf"
Repair-GitAttributesNotebookRules ".gitattributes"
Write-Ok ".gitattributes verificado/actualizado."

Write-Info "Configuración local efectiva de nbstripout:"
Write-Host "  filter.nbstripout.clean     = $(& git config --local --get filter.nbstripout.clean)"
Write-Host "  filter.nbstripout.smudge    = $(& git config --local --get filter.nbstripout.smudge)"
Write-Host "  filter.nbstripout.required  = $(& git config --local --get filter.nbstripout.required)"
Write-Host "  filter.nbstripout.extrakeys = $(& git config --local --get filter.nbstripout.extrakeys)"

Write-Info "Configuración efectiva de jupyternotebook (local/global, si existe):"
& git config --show-origin --get-regexp "^(diff|merge)\.jupyternotebook" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Warn "No hay configuración Git diff/merge.jupyternotebook efectiva. Ejecuta .\scripts\enable_nbdime.ps1 o configura nbdime globalmente si quieres diffs ricos."
}

Write-Info "Añadiendo .gitattributes al índice..."
& git add .gitattributes
if ($LASTEXITCODE -ne 0) {
    Exit-WithError "Falló 'git add .gitattributes'."
}

if (-not $NoRenormalize) {
    Write-Info "Aplicando renormalización del repositorio..."
    & git add --renormalize .
    if ($LASTEXITCODE -ne 0) {
        Exit-WithError "Falló 'git add --renormalize .'. Revisa el working tree."
    }
    Write-Ok "Renormalización aplicada."
} else {
    Write-Warn "Se ha omitido 'git add --renormalize .' por petición del usuario."
}

Write-Host ""
Write-Host "========================================================" -ForegroundColor Green
Write-Host " Configuración completada correctamente" -ForegroundColor Green
Write-Host "========================================================" -ForegroundColor Green
Write-Host ""
Write-Host "Validaciones recomendadas:"
Write-Host "  git config --local --get filter.nbstripout.clean"
Write-Host "  git check-attr filter diff merge -- *.ipynb"
Write-Host "  git config --show-origin --get-regexp `"^(diff|merge)\.jupyternotebook`""
Write-Host "  git status --short"
Write-Host ""
Write-Host "Nota: este script no habilita nbdime local. Ejecuta .\scripts\enable_nbdime.ps1 si lo necesitas." -ForegroundColor Yellow
Write-Host ""
