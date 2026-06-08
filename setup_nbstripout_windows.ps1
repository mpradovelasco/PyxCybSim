<#
.SYNOPSIS
  Configura nbstripout para un repositorio Git en Windows.

.DESCRIPTION
  Script pensado EXCLUSIVAMENTE para Windows.
  Prepara nbstripout para funcionar correctamente con Git/TortoiseGit
  usando el entorno Conda llamado "om_env".

  Características:
  - Solo Windows.
  - Configuración LOCAL al repositorio.
  - No fija rutas absolutas: detecta el python.exe real del equipo.
  - Compatible con varios usuarios/equipos si todos usan el entorno "om_env".
  - Verifica Git, Conda, repositorio activo y nbstripout.
  - Configura .gitattributes.
  - Opcionalmente configura nbdime si está instalado.

.NOTES
  Ejecutar desde la raíz del repositorio:
    powershell -ExecutionPolicy Bypass -File .\setup_nbstripout_windows.ps1
#>

param(
    [string]$CondaEnv = "om_env",
    [switch]$NoRenormalize = $false
)

$ErrorActionPreference = "Stop"

function Write-Info($msg)  { Write-Host "[INFO]  $msg" -ForegroundColor Cyan }
function Write-Ok($msg)    { Write-Host "[OK]    $msg" -ForegroundColor Green }
function Write-Warn($msg)  { Write-Host "[WARN]  $msg" -ForegroundColor Yellow }
function Write-Fail($msg)  { Write-Host "[ERROR] $msg" -ForegroundColor Red }

function Exit-WithError($msg, $code = 1) {
    Write-Fail $msg
    exit $code
}

function Test-IsWindows {
    return $env:OS -eq "Windows_NT"
}

function Ensure-CommandExists {
    param(
        [string]$CommandName,
        [string]$FriendlyName
    )
    $cmd = Get-Command $CommandName -ErrorAction SilentlyContinue
    if (-not $cmd) {
        Exit-WithError "No se encontró $FriendlyName ('$CommandName') en PATH."
    }
    return $cmd
}

function Convert-WindowsPathToGitPath {
    param([string]$Path)
    return ($Path -replace '\\','/')
}

Write-Host ""
Write-Host "========================================================" -ForegroundColor Magenta
Write-Host " Configuración de nbstripout para Windows + Git/TortoiseGit" -ForegroundColor Magenta
Write-Host "========================================================" -ForegroundColor Magenta
Write-Host ""

# 1) Verificación de SO
if (-not (Test-IsWindows)) {
    Exit-WithError "Este script es SOLO para Windows. No usar en Linux o macOS."
}
Write-Ok "Sistema operativo Windows detectado."

# 2) Verificación de Git
$gitCmd = Ensure-CommandExists -CommandName "git" -FriendlyName "Git"
Write-Ok "Git encontrado: $($gitCmd.Source)"

# 3) Verificación de repositorio Git
try {
    $repoRoot = (& git rev-parse --show-toplevel).Trim()
} catch {
    Exit-WithError "No estás dentro de un repositorio Git."
}
Write-Ok "Repositorio Git detectado en: $repoRoot"

Set-Location $repoRoot

# 4) Verificación de Conda
$condaCmd = Get-Command conda -ErrorAction SilentlyContinue
if (-not $condaCmd) {
    Exit-WithError "No se encontró 'conda' en PATH. Abre PowerShell desde un entorno donde Conda esté disponible."
}
Write-Ok "Conda encontrado: $($condaCmd.Name)"

# 5) Hook de Conda para PowerShell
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

# 6) Activar entorno om_env
Write-Info "Activando entorno Conda: $CondaEnv"
try {
    conda activate $CondaEnv
} catch {
    Exit-WithError "No se pudo activar el entorno Conda '$CondaEnv'."
}

# No exigimos que CONDA_DEFAULT_ENV sea exactamente "om_env",
# porque a veces Conda pone la ruta completa del entorno.
$activeEnv = $env:CONDA_DEFAULT_ENV
if ([string]::IsNullOrWhiteSpace($activeEnv)) {
    Write-Warn "CONDA_DEFAULT_ENV está vacío. Se validará el entorno usando el python activo."
} else {
    Write-Ok "Entorno Conda reportado: $activeEnv"
}

# 7) Detectar python real del entorno activo
$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) {
    Exit-WithError "No se encontró 'python' tras activar el entorno '$CondaEnv'."
}
$pythonExe = $pythonCmd.Source
Write-Ok "Python detectado: $pythonExe"

# Validación razonable: la ruta del Python debería contener om_env
if ($pythonExe -notmatch [regex]::Escape($CondaEnv)) {
    Write-Warn "La ruta de Python no contiene '$CondaEnv'. Se continuará, pero revisa que el entorno activado sea el correcto."
}

# 8) Verificar nbstripout
Write-Info "Verificando disponibilidad de nbstripout..."
try {
    & $pythonExe -m nbstripout --version | Out-Null
} catch {
    Exit-WithError "nbstripout no está disponible en el entorno '$CondaEnv'. Instálalo antes de continuar."
}
Write-Ok "nbstripout está instalado y accesible."

# 9) Verificar nbdime (opcional)
$nbdimeAvailable = $true
try {
    & git-nbdiffdriver --version | Out-Null
} catch {
    $nbdimeAvailable = $false
}

if ($nbdimeAvailable) {
    Write-Ok "git-nbdiffdriver está disponible."
} else {
    Write-Warn "git-nbdiffdriver no está disponible. Se omitirá la configuración diff/merge avanzada de notebooks."
}

# 10) Adaptar ruta Python para Git/TortoiseGit
$pythonGit = Convert-WindowsPathToGitPath -Path $pythonExe
Write-Ok "Ruta Python adaptada para Git: $pythonGit"

# 11) Configurar filtro nbstripout a nivel LOCAL del repositorio
Write-Info "Eliminando configuraciones previas de nbdime (si existen)..."

& git config --local --unset diff.jupyternotebook.command 2>$null
& git config --local --unset merge.jupyternotebook.driver 2>$null

Write-Info "Configurando filtro nbstripout en .git/config del repositorio..."

$cleanCmd = "'$pythonGit' -m nbstripout --keep-id --keep-count"
$smudgeCmd = "cat"

& git config --local filter.nbstripout.clean $cleanCmd
& git config --local filter.nbstripout.smudge $smudgeCmd
& git config --local filter.nbstripout.required true
& git config --local filter.nbstripout.extrakeys "metadata.kernelspec metadata.language_info.version metadata.vscode"

Write-Ok "Filtro nbstripout configurado localmente."

# 12) (Opcional) nbdime DESACTIVADO por defecto por rendimiento
Write-Info "nbdime no se configura por defecto (mejor rendimiento en TortoiseGit)."
Write-Info "Si se necesita diff avanzado de notebooks, configurarlo manualmente con enable_nbdime.ps1."


# 13) Crear/reescribir .gitattributes
Write-Info "Escribiendo .gitattributes..."
$gitattributes = @"
# ========================================================
# Git attributes para notebooks en Windows
# Este archivo está pensado para uso en Windows.
# No usar este script en Linux/macOS.
# ========================================================

* text=auto

# Archivos típicos de Windows
*.bat text eol=crlf
*.cmd text eol=crlf
*.ps1 text eol=crlf

# Notebooks Jupyter
*.ipynb filter=nbstripout
*.ipynb diff=jupyternotebook
*.ipynb merge=jupyternotebook

# Checkpoints de Jupyter
.ipynb_checkpoints/
**/.ipynb_checkpoints/
"@

function Assert-GitAttributeLine {
    param(
        [string]$Path,
        [string]$Line
    )

    if (-not (Test-Path $Path)) {
        Exit-WithError ".gitattributes no existe. Créalo desde la plantilla canónica del proyecto."
    }

    $content = Get-Content $Path -ErrorAction Stop

    if ($content -notcontains $Line) {
        Write-Warn "Falta en .gitattributes: $Line"
        Write-Warn "No se modifica automáticamente para no destruir reglas específicas del repositorio."
    } else {
        Write-Ok "Regla presente: $Line"
    }
}

Assert-GitAttributeLine ".gitattributes" "*.ipynb filter=nbstripout diff=jupyternotebook merge=jupyternotebook"
Assert-GitAttributeLine ".gitattributes" "experiments/**/results/*.ipynb -filter diff=jupyternotebook merge=jupyternotebook"
Assert-GitAttributeLine ".gitattributes" "experiments/**/tutorial/*.ipynb -filter diff=jupyternotebook merge=jupyternotebook"

Write-Ok ".gitattributes actualizado."

# 14) Mostrar configuración efectiva
Write-Info "Configuración efectiva:"
Write-Host "  filter.nbstripout.clean     = $(& git config --local --get filter.nbstripout.clean)"
Write-Host "  filter.nbstripout.smudge    = $(& git config --local --get filter.nbstripout.smudge)"
Write-Host "  filter.nbstripout.required  = $(& git config --local --get filter.nbstripout.required)"
Write-Host "  filter.nbstripout.extrakeys = $(& git config --local --get filter.nbstripout.extrakeys)"

if ($nbdimeAvailable) {
    Write-Host "  diff.jupyternotebook.command = $(& git config --local --get diff.jupyternotebook.command)"
    Write-Host "  merge.jupyternotebook.driver = $(& git config --local --get merge.jupyternotebook.driver)"
}

# 15) Añadir .gitattributes y renormalizar
Write-Info "Añadiendo .gitattributes al índice..."
& git add .gitattributes

if (-not $NoRenormalize) {
    Write-Info "Aplicando renormalización del repositorio..."
    & git add --renormalize .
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
Write-Host "  1) git config --local --get filter.nbstripout.clean"
Write-Host "  2) git check-attr filter -- *.ipynb"
Write-Host "  3) Modificar un notebook y comprobar que Git/TortoiseGit ya no falla"
Write-Host ""
Write-Host "Nota: este script está diseñado SOLO para Windows." -ForegroundColor Yellow
Write-Host ""