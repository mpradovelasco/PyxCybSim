<#
./pytotxt.ps1 -OutputDir ".\artifacts\txt"

.SYNOPSIS
Exporta todos los archivos Python de un paquete PKMetrics a ficheros .txt con nombre tipo módulo.

.DESCRIPTION
Este script recorre recursivamente la carpeta `pkmetrics` y genera, para cada archivo `.py`,
un fichero `.txt` en un directorio de salida.

El nombre del fichero de salida se construye a partir de la ruta relativa del archivo dentro
del paquete, usando notación de módulo Python:

    models\linmodels.py → pkmetrics.models.linmodels.txt

La carpeta raíz del paquete (`pkmetrics`) se detecta automáticamente si no se proporciona,
buscando hacia arriba desde la ubicación del script.

La salida se escribe por defecto en una carpeta `txt` situada en el root del proyecto
(carpeta padre de `pkmetrics`), pero puede configurarse.

.PARAMETER RutaPkmetrics
Ruta a la carpeta `pkmetrics`. Puede ser absoluta o relativa.

Si no se especifica, el script intentará localizarla automáticamente buscando hacia arriba
desde la carpeta donde se encuentra el script.

.PARAMETER OutputDir
Directorio donde se generarán los ficheros `.txt`.

- Si es relativo, se interpreta respecto al root del proyecto.
- Si no se especifica, se usa: <project_root>\txt

.PARAMETER Clean
Si se especifica, elimina el contenido previo del directorio de salida antes de generar
los nuevos archivos.

.PARAMETER Force
Sobrescribe los archivos existentes sin pedir confirmación.

.EXAMPLE
.\pytotxt.ps1

Auto-detecta la carpeta `pkmetrics` y genera los `.txt` en <project_root>\txt.

.EXAMPLE
.\pytotxt.ps1 -RutaPkmetrics "C:\PKMetrics\pkmetrics"

Usa una ruta explícita al paquete.

.EXAMPLE
.\pytotxt.ps1 -OutputDir ".\artifacts\txt" -Clean -Force

Genera los archivos en una carpeta personalizada, limpiando previamente el contenido.

.NOTES
- Excluye automáticamente carpetas como: __pycache__, .git, .venv, txt, artifacts.
- Los nombres generados son estables y siguen el namespace Python del paquete.
- Diseñado para facilitar inspección, documentación y procesamiento posterior del código.

Ejemplos


.\pytotxt_perfect.ps1


#>

[CmdletBinding()]
param(
    [string]$RutaPkmetrics,
    [string]$OutputDir,
    [string[]]$ExcludeDirectories = @('__pycache__', '.git', '.venv', 'venv', 'env', '.mypy_cache', '.pytest_cache', 'txt'),
    [switch]$Clean,
    [switch]$Force
)

$ErrorActionPreference = 'Stop'

function Write-Step {
    param([Parameter(Mandatory)][string]$Message)
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Write-Info {
    param([Parameter(Mandatory)][string]$Message)
    Write-Host "    $Message" -ForegroundColor Green
}

function Write-Skip {
    param([Parameter(Mandatory)][string]$Message)
    Write-Host "    $Message" -ForegroundColor Yellow
}

function Get-ScriptDirectory {
    if ($PSCommandPath) {
        return (Split-Path -Parent $PSCommandPath)
    }
    if ($MyInvocation.MyCommand.Path) {
        return (Split-Path -Parent $MyInvocation.MyCommand.Path)
    }
    return (Get-Location).Path
}

function Resolve-FullPath {
    param([Parameter(Mandatory)][string]$Path)

    if (-not (Test-Path -LiteralPath $Path)) {
        throw "Ruta no válida: $Path"
    }

    return [System.IO.Path]::GetFullPath((Resolve-Path -LiteralPath $Path).Path)
}

function Resolve-PkmetricsPath {
    param([string]$RutaPkmetrics)

    if ($RutaPkmetrics) {
        $resolved = Resolve-FullPath -Path $RutaPkmetrics
        if ((Split-Path -Leaf $resolved) -ne 'pkmetrics') {
            Write-Skip "La carpeta indicada no se llama 'pkmetrics': $resolved"
        }
        return $resolved
    }

    $scriptDir = Get-ScriptDirectory
    $current = [System.IO.Path]::GetFullPath($scriptDir)

    while ($true) {
        $candidate = Join-Path $current 'pkmetrics'
        if (Test-Path -LiteralPath $candidate) {
            return [System.IO.Path]::GetFullPath((Resolve-Path -LiteralPath $candidate).Path)
        }

        $parent = Split-Path -Parent $current
        if ([string]::IsNullOrWhiteSpace($parent) -or $parent -eq $current) {
            break
        }
        $current = $parent
    }

    throw "No se pudo localizar automáticamente la carpeta 'pkmetrics'. Usa -RutaPkmetrics."
}

function Test-IsExcludedPath {
    param(
        [Parameter(Mandatory)][string]$Path,
        [Parameter(Mandatory)][string[]]$ExcludedNames
    )

    foreach ($name in $ExcludedNames) {
        if ($Path -match "[\\/]" + [regex]::Escape($name) + "([\\/]|$)") {
            return $true
        }
    }

    return $false
}

function Get-OutputName {
    param(
        [Parameter(Mandatory)][string]$RutaPkmetrics,
        [Parameter(Mandatory)][string]$FilePath
    )

    $relativePath = [System.IO.Path]::GetRelativePath($RutaPkmetrics, $FilePath)
    $modulePath   = $relativePath -replace '\\', '.'
    $modulePath   = $modulePath -replace '/', '.'
    $modulePath   = $modulePath -replace '\.py$', ''

    $rootName = Split-Path -Leaf $RutaPkmetrics
    return "$rootName.$modulePath.txt"
}

$rutaPkmetricsAbs = Resolve-PkmetricsPath -RutaPkmetrics $RutaPkmetrics
$projectRoot      = Split-Path -Parent $rutaPkmetricsAbs

if (-not $OutputDir) {
    $OutputDir = Join-Path $projectRoot 'txt'
}
elseif (-not [System.IO.Path]::IsPathRooted($OutputDir)) {
    $OutputDir = Join-Path $projectRoot $OutputDir
}

$outputDirAbs = [System.IO.Path]::GetFullPath($OutputDir)

if ($outputDirAbs.StartsWith($rutaPkmetricsAbs, [System.StringComparison]::OrdinalIgnoreCase)) {
    $outputLeaf = Split-Path -Leaf $outputDirAbs
    if ($ExcludeDirectories -notcontains $outputLeaf) {
        $ExcludeDirectories += $outputLeaf
    }
}

Write-Step 'Configuración'
Write-Info "Proyecto raíz: $projectRoot"
Write-Info "Ruta pkmetrics: $rutaPkmetricsAbs"
Write-Info "Directorio de salida: $outputDirAbs"

if ($Clean -and (Test-Path -LiteralPath $outputDirAbs)) {
    Write-Step 'Limpiando directorio de salida'
    Remove-Item -LiteralPath $outputDirAbs -Recurse -Force
}

Write-Step 'Preparando directorio de salida'
New-Item -Path $outputDirAbs -ItemType Directory -Force | Out-Null

Write-Step 'Buscando archivos Python'
$pyFiles = Get-ChildItem -LiteralPath $rutaPkmetricsAbs -Filter '*.py' -File -Recurse |
    Where-Object { -not (Test-IsExcludedPath -Path $_.FullName -ExcludedNames $ExcludeDirectories) } |
    Sort-Object FullName

if (-not $pyFiles) {
    Write-Skip 'No se encontraron archivos .py para exportar.'
    return
}

Write-Step 'Exportando a .txt'
$count = 0

foreach ($file in $pyFiles) {
    $outputName  = Get-OutputName -RutaPkmetrics $rutaPkmetricsAbs -FilePath $file.FullName
    $destination = Join-Path $outputDirAbs $outputName

    if ((Test-Path -LiteralPath $destination) -and -not $Force) {
        Write-Skip "Ya existe, se omite: $destination"
        continue
    }

    Copy-Item -LiteralPath $file.FullName -Destination $destination -Force:$Force.IsPresent
    $count += 1
    Write-Info "$($file.FullName) -> $destination"
}

Write-Step 'Hecho'
Write-Info "Archivos exportados: $count"
