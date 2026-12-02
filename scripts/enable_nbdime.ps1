<#
.SYNOPSIS
  Habilita nbdime como driver de diff/merge de notebooks para este repositorio.

.DESCRIPTION
  Configura solo .git/config local. No modifica .gitattributes, no hace git add
  y no afecta a nbstripout.

  Por defecto registra los comandos portables recomendados por nbdime:
    diff.jupyternotebook.command = git-nbdiffdriver diff
    merge.jupyternotebook.driver = git-nbmergedriver merge %O %A %B %L %P

  Esto evita guardar rutas absolutas al entorno Conda dentro del repositorio.
  Si necesitas rutas absolutas porque una GUI no hereda PATH, usa
  -UseAbsoluteDriverPaths; aun así se evita configurar textconv porque no es el
  contrato correcto para git-nbdiffdriver.

.NOTES
  nbdime documenta el registro manual con git-nbdiffdriver/git-nbmergedriver.
  Desde la raíz del repositorio, ejecutar después de .\scripts\setup_nbstripout_windows.ps1:
    pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\enable_nbdime.ps1
#>

param(
    [string]$CondaEnv = "",
    [string]$CondaEnvPath = "",
    [string]$PythonExe = "",
    [switch]$UseAbsoluteDriverPaths,
    [switch]$FixUserGitAttributesWarning
)

$ErrorActionPreference = "Stop"

function Write-Info([string]$msg) { Write-Host "[INFO]  $msg" -ForegroundColor Cyan }
function Write-Ok([string]$msg)   { Write-Host "[OK]    $msg" -ForegroundColor Green }
function Write-Warn([string]$msg) { Write-Host "[WARN]  $msg" -ForegroundColor Yellow }
function Write-Fail([string]$msg) { Write-Host "[ERROR] $msg" -ForegroundColor Red }

function Exit-WithHelp {
    param([string]$Message)
    Write-Fail $Message
    Write-Host ""
    Write-Host "Diagnóstico recomendado:" -ForegroundColor Yellow
    Write-Host "  git rev-parse --show-toplevel" -ForegroundColor Yellow
    Write-Host "  git check-attr filter diff merge -- *.ipynb" -ForegroundColor Yellow
    Write-Host "  git config --show-origin --get-regexp `"^(diff|merge)\.jupyternotebook`"" -ForegroundColor Yellow
    Write-Host "  where.exe git-nbdiffdriver" -ForegroundColor Yellow
    Write-Host "  where.exe git-nbmergedriver" -ForegroundColor Yellow
    Write-Host "  conda env list" -ForegroundColor Yellow
    Write-Host ""
    exit 1
}

function Ensure-GitRepoRoot {
    try {
        $root = (& git rev-parse --show-toplevel 2>$null).Trim()
    } catch {
        Exit-WithHelp "No estás dentro de un repositorio Git."
    }
    if ([string]::IsNullOrWhiteSpace($root)) {
        Exit-WithHelp "No se pudo resolver la raíz del repositorio Git."
    }
    Set-Location $root
    Write-Ok "Repositorio Git: $root"
}

function Convert-ToGitPath {
    param([Parameter(Mandatory = $true)][string]$Path)
    return $Path.Replace("\", "/")
}

function Resolve-PythonFromCondaEnv {
    param([Parameter(Mandatory = $true)][string]$EnvName)
    $py = & conda run -n $EnvName python -c "import sys; print(sys.executable)" 2>$null
    if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($py)) {
        return $null
    }
    return $py.Trim()
}

function Resolve-DriverFromPython {
    param(
        [Parameter(Mandatory = $true)][string]$Py,
        [Parameter(Mandatory = $true)][string]$DriverExeName
    )
    if (-not (Test-Path -LiteralPath $Py -PathType Leaf)) {
        return $null
    }
    $scriptDir = & $Py -c "import sysconfig; print(sysconfig.get_path('scripts'))" 2>$null
    if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($scriptDir)) {
        return $null
    }
    $candidate = Join-Path $scriptDir.Trim() $DriverExeName
    if (Test-Path -LiteralPath $candidate -PathType Leaf) {
        return $candidate
    }
    return $null
}

function Resolve-PythonFromLocalNbstripoutFilter {
    $clean = & git config --local --get filter.nbstripout.clean 2>$null
    if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($clean)) {
        return $null
    }

    $trimmed = $clean.Trim()
    if ($trimmed -match '^"([^"]+python\.exe)"\s+-m\s+nbstripout\b') {
        return $matches[1].Replace("/", "\")
    }
    if ($trimmed -match '^(\S+python\.exe)\s+-m\s+nbstripout\b') {
        return $matches[1].Replace("/", "\")
    }
    return $null
}

function Resolve-DriverCommand {
    param(
        [Parameter(Mandatory = $true)][string]$CommandName,
        [Parameter(Mandatory = $true)][string]$ExeName
    )

    if (-not $UseAbsoluteDriverPaths) {
        $cmd = Get-Command $CommandName -ErrorAction SilentlyContinue
        if ($cmd) {
            return $CommandName
        }

        Write-Warn "No se encontró $CommandName en PATH. Intentando resolverlo desde filter.nbstripout.clean..."
        $pythonFromFilter = Resolve-PythonFromLocalNbstripoutFilter
        if ($pythonFromFilter) {
            $driverFromFilter = Resolve-DriverFromPython -Py $pythonFromFilter -DriverExeName $ExeName
            if ($driverFromFilter) {
                Write-Ok "$CommandName resuelto desde el entorno de nbstripout: $driverFromFilter"
                return ('"' + (Convert-ToGitPath $driverFromFilter) + '"')
            }
        }

        Exit-WithHelp "No se encontró $CommandName en PATH ni junto al Python configurado en filter.nbstripout.clean. Activa el entorno o usa -UseAbsoluteDriverPaths con -CondaEnvPath/-PythonExe."
    }

    $python = $null
    if (-not [string]::IsNullOrWhiteSpace($PythonExe)) {
        $python = $PythonExe
    } elseif (-not [string]::IsNullOrWhiteSpace($CondaEnvPath)) {
        $python = Join-Path $CondaEnvPath "python.exe"
    } elseif (-not [string]::IsNullOrWhiteSpace($CondaEnv)) {
        $python = Resolve-PythonFromCondaEnv $CondaEnv
    } else {
        $activePy = & python -c "import sys; print(sys.executable)" 2>$null
        if ($LASTEXITCODE -eq 0 -and -not [string]::IsNullOrWhiteSpace($activePy)) {
            $python = $activePy.Trim()
        }
    }

    if (-not $python) {
        Exit-WithHelp "No se pudo resolver Python para buscar $ExeName."
    }

    $driver = Resolve-DriverFromPython -Py $python -DriverExeName $ExeName
    if (-not $driver) {
        Exit-WithHelp "No se encontró $ExeName junto a Python: $python"
    }
    return ('"' + (Convert-ToGitPath $driver) + '"')
}

function Invoke-GitConfigUnsetLocal {
    param([Parameter(Mandatory = $true)][string]$Key)
    & git config --local --unset-all $Key 2>$null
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
Write-Host " Activación local de nbdime para notebooks" -ForegroundColor Magenta
Write-Host "========================================================" -ForegroundColor Magenta
Write-Host ""

if ($env:OS -ne "Windows_NT") {
    Exit-WithHelp "Este script está pensado para Windows."
}

Ensure-GitRepoRoot
if ($FixUserGitAttributesWarning) {
    Ensure-UserGitAttributesFile
}

$diffDriver = Resolve-DriverCommand -CommandName "git-nbdiffdriver" -ExeName "git-nbdiffdriver.exe"
$mergeDriver = Resolve-DriverCommand -CommandName "git-nbmergedriver" -ExeName "git-nbmergedriver.exe"

Write-Info "Limpiando claves locales previas de jupyternotebook..."
Invoke-GitConfigUnsetLocal "diff.jupyternotebook.textconv"
Invoke-GitConfigUnsetLocal "diff.jupyternotebook.command"
Invoke-GitConfigUnsetLocal "merge.jupyternotebook.name"
Invoke-GitConfigUnsetLocal "merge.jupyternotebook.driver"

Write-Info "Configurando nbdime en .git/config local..."
& git config --local diff.jupyternotebook.command "$diffDriver diff"
& git config --local merge.jupyternotebook.name "jupyter notebook merge driver"
& git config --local merge.jupyternotebook.driver "$mergeDriver merge %O %A %B %L %P"

# No configurar diff.jupyternotebook.textconv. git-nbdiffdriver es un external
# diff driver, no un filtro textconv de un solo fichero.

Write-Ok "nbdime ACTIVADO localmente."
Write-Info "Configuración efectiva:"
& git config --show-origin --get-regexp "^(diff|merge)\.jupyternotebook"

Write-Info "Comprobando atributos notebook en .gitattributes..."
& git check-attr filter diff merge -- "*.ipynb"

Write-Host ""
Write-Host "Validación recomendada:" -ForegroundColor Yellow
Write-Host "  git diff -- <un_notebook_modificado.ipynb>"
Write-Host ""
