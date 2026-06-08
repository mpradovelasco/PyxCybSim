<#
enable_nbdime.ps1

Configura nbdime como driver local de diff/merge para notebooks.

Ejemplos:

    pwsh -NoProfile -ExecutionPolicy Bypass -File .\enable_nbdime.ps1

    pwsh -NoProfile -ExecutionPolicy Bypass -File .\enable_nbdime.ps1 `
        -CondaEnv om_env

    pwsh -NoProfile -ExecutionPolicy Bypass -File .\enable_nbdime.ps1 `
        -CondaEnvPath "C:\DesarrolloyDatos\Areas\Working\Python\om_env" ---- This is recommended

    pwsh -NoProfile -ExecutionPolicy Bypass -File .\enable_nbdime.ps1 `
        -PythonExe "C:\DesarrolloyDatos\Areas\Working\Python\om_env\python.exe"

Este script:
- no modifica .gitattributes;
- no hace git add;
- configura solo .git/config local;
- usa una ruta absoluta al git-nbdiffdriver de este equipo.
#>

param(
    [string]$CondaEnv = "",
    [string]$CondaEnvPath = "",
    [string]$PythonExe = "",
    [string]$DriverPath = ""
)

Write-Host "Activando nbdime..." -ForegroundColor Cyan

function Fail-WithHelp {
    param([string]$Message)

    Write-Host "ERROR: $Message" -ForegroundColor Red
    Write-Host ""
    Write-Host "Diagnóstico recomendado:" -ForegroundColor Yellow
    Write-Host "  Get-Location" -ForegroundColor Yellow
    Write-Host "  where.exe python" -ForegroundColor Yellow
    Write-Host "  python -c `"import sys; print(sys.executable)`"" -ForegroundColor Yellow
    Write-Host "  conda env list" -ForegroundColor Yellow
    Write-Host "  where.exe git-nbdiffdriver" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Ejemplos robustos:" -ForegroundColor Yellow
    Write-Host "  pwsh -NoProfile -ExecutionPolicy Bypass -File .\enable_nbdime.ps1 -CondaEnv om_env" -ForegroundColor Yellow
    Write-Host "  pwsh -NoProfile -ExecutionPolicy Bypass -File .\enable_nbdime.ps1 -CondaEnvPath `"C:\DesarrolloyDatos\Areas\Working\Python\om_env`"" -ForegroundColor Yellow
    Write-Host "  pwsh -NoProfile -ExecutionPolicy Bypass -File .\enable_nbdime.ps1 -PythonExe `"C:\DesarrolloyDatos\Areas\Working\Python\om_env\python.exe`"" -ForegroundColor Yellow
    exit 1
}

function Normalize-PathForGit {
    param([string]$Path)
    return $Path.Replace("\", "/")
}

function Find-DriverFromPython {
    param([string]$Py)

    if (-not (Test-Path $Py)) {
        return $null
    }

    $scriptDir = & $Py -c "import sysconfig; print(sysconfig.get_path('scripts'))" 2>$null
    if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($scriptDir)) {
        return $null
    }

    $candidate = Join-Path $scriptDir.Trim() "git-nbdiffdriver.exe"
    if (Test-Path $candidate) {
        return $candidate
    }

    return $null
}

function Find-PythonFromCondaEnv {
    param([string]$EnvName)

    $py = conda run -n $EnvName python -c "import sys; print(sys.executable)" 2>$null
    if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($py)) {
        return $null
    }

    return $py.Trim()
}

$resolvedDriver = $null

# 1) Explicit driver path
if (-not [string]::IsNullOrWhiteSpace($DriverPath)) {
    if (Test-Path $DriverPath) {
        $resolvedDriver = $DriverPath
    } else {
        Fail-WithHelp "DriverPath no existe: $DriverPath"
    }
}

# 2) Explicit Python executable
if (-not $resolvedDriver -and -not [string]::IsNullOrWhiteSpace($PythonExe)) {
    $resolvedDriver = Find-DriverFromPython $PythonExe
    if (-not $resolvedDriver) {
        Fail-WithHelp "No se encontró git-nbdiffdriver junto al Python indicado: $PythonExe"
    }
}

# 3) Explicit Conda environment path
if (-not $resolvedDriver -and -not [string]::IsNullOrWhiteSpace($CondaEnvPath)) {
    $py = Join-Path $CondaEnvPath "python.exe"
    $resolvedDriver = Find-DriverFromPython $py
    if (-not $resolvedDriver) {
        Fail-WithHelp "No se encontró git-nbdiffdriver en el entorno: $CondaEnvPath"
    }
}

# 4) Explicit Conda environment name
if (-not $resolvedDriver -and -not [string]::IsNullOrWhiteSpace($CondaEnv)) {
    $py = Find-PythonFromCondaEnv $CondaEnv
    if (-not $py) {
        Fail-WithHelp "No se pudo resolver Python para conda env: $CondaEnv"
    }

    $resolvedDriver = Find-DriverFromPython $py
    if (-not $resolvedDriver) {
        Fail-WithHelp "No se encontró git-nbdiffdriver en conda env: $CondaEnv"
    }
}

# 5) PATH
if (-not $resolvedDriver) {
    $cmd = Get-Command git-nbdiffdriver -ErrorAction SilentlyContinue
    if ($null -ne $cmd) {
        $resolvedDriver = $cmd.Source
    }
}

# 6) Active Python
if (-not $resolvedDriver) {
    $activePy = & python -c "import sys; print(sys.executable)" 2>$null
    if ($LASTEXITCODE -eq 0 -and -not [string]::IsNullOrWhiteSpace($activePy)) {
        $resolvedDriver = Find-DriverFromPython $activePy.Trim()
    }
}

if (-not $resolvedDriver) {
    Fail-WithHelp "git-nbdiffdriver no está disponible ni se pudo resolver desde Python/Conda."
}

$driverPathGit = Normalize-PathForGit $resolvedDriver

Write-Host "Usando git-nbdiffdriver:" -ForegroundColor DarkGray
Write-Host "  $driverPathGit" -ForegroundColor DarkGray

git config --local diff.jupyternotebook.command "`"$driverPathGit`" diff"
git config --local diff.jupyternotebook.textconv "`"$driverPathGit`" diff"
git config --local merge.jupyternotebook.name "jupyter notebook merge driver"
git config --local merge.jupyternotebook.driver "`"$driverPathGit`" merge %O %A %B %L"

Write-Host ""
Write-Host "nbdime ACTIVADO en .git/config local." -ForegroundColor Green
Write-Host ".gitattributes no se ha modificado." -ForegroundColor Green